"""Real offline Codex -> DevEco requests, read-only policy, failure and cancellation."""
import asyncio
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import psutil

from core.ai_module.ai_config import default_config, save_config
from core.ai_module.config import AIConfig
from core.ai_module.providers import SPECS, available_providers

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless('deveco' in SPECS, 'Optional adapter not installed')
class AnalysisTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / 'example_auto').mkdir()
        cfg = default_config()
        cfg.extensions = {'deveco': {'enabled': True, 'tools': {'enabled': True}, 'agent': {'enabled': False}}}
        cfg.service_profiles['deveco'] = {'model': 'fixture/model',
            'provider_options': {'cli_path': str(ROOT / 'tests/fixtures/deveco_server.py')},
            'env_vars': [{'key': 'WORKNODE_DEVECO_CONTRACT', 'value': str(ROOT / 'externals/mcp/deveco/worknode_deveco/contracts/deveco-0.2.4.json')},
                         {'key': 'WORKNODE_DEVECO_TRACE', 'value': str(self.root / 'deveco-rpc.jsonl')},
                         {'key': 'WORKNODE_DEVECO_PID', 'value': str(self.root / 'pid.txt')}]}
        self.saved = cfg
        save_config(str(self.root), cfg)
        self.parent = AIConfig(provider='chatgpt', cwd=str(self.root), model='caller-model',
            enable_hypium=False, enable_actions=False, enable_ask_user=False, enable_user_tool=False,
            enable_history=False, enable_harmony_docs=False, extensions=cfg.extensions,
            provider_options={'cli_path': 'must-not-use-caller-cli'},
            env_vars=[{'key': 'CALLER_SECRET', 'value': 'must-not-inherit'}])

    def scenario(self, name):
        self.saved.service_profiles['deveco']['env_vars'].append({'key': 'WORKNODE_DEVECO_SCENARIO', 'value': name})
        save_config(str(self.root), self.saved)

    def service(self):
        from worknode_deveco.tools import HarmonyTools
        return HarmonyTools(self.parent, self.parent.extensions['deveco'])

    def trace(self):
        return [json.loads(line) for line in (self.root / 'deveco-rpc.jsonl').read_text(encoding='utf-8').splitlines()]

    def assert_reaped(self):
        self.assertFalse(psutil.pid_exists(int((self.root / 'pid.txt').read_text())))

    async def test_real_plan_uses_saved_service_and_returns_analysis_session_and_usage(self):
        result = await self.service().invoke('analyze', {'question': 'Analyze installed-package checks.', 'project': 'example_auto'})
        self.assertFalse(result['is_error'], result)
        value = json.loads(result['content'][0]['text'])
        self.assertEqual(value['analysis'], 'DevEco fixture response')
        self.assertTrue(value['session_id'].startswith('ses_'))
        self.assertEqual(value['usage'][0]['provider'], 'deveco')
        request = next(row for row in self.trace() if row['path'].endswith('/prompt_async'))
        self.assertEqual(request['body']['agent'], 'plan')
        self.assertEqual(request['body']['model'], {'providerID': 'fixture', 'modelID': 'model'})
        self.assertIn(str(self.root / 'example_auto'), request['body']['system'])
        self.assertEqual(request['permission']['bash'], 'deny')
        self.assertEqual(request['permission']['edit'], 'deny')
        self.assertEqual(request['permission']['task'], 'deny')
        self.assertEqual(request['permission']['worknode_*'], 'deny')
        self.assertFalse(any(row['path'] == '/mcp' for row in self.trace()))
        self.assertTrue((self.root / '.worknode/deveco/sessions' / (value['session_id'] + '.jsonl')).exists())
        self.assertFalse((self.root / 'example_auto/.worknode').exists())
        usage = json.loads((self.root / '.worknode/usage.jsonl').read_text(encoding='utf-8'))
        self.assertEqual(usage['step'], 'DevEco 方案分析')
        self.assertEqual(usage['provider'], 'deveco')
        self.assert_reaped()

    async def test_config_is_isolated_and_does_not_enable_standalone_backend(self):
        from worknode_deveco.analysis import analysis_config
        cfg = analysis_config(self.parent, '.')
        self.assertEqual(cfg.model, 'fixture/model')
        self.assertFalse(any(row['key'] == 'CALLER_SECRET' for row in cfg.env_vars))
        self.assertEqual(cfg.permission_mode, 'plan')
        self.assertFalse(cfg.extensions['deveco']['tools']['enabled'])
        self.assertTrue(cfg.extensions['deveco']['agent']['enabled'])
        self.assertFalse(self.parent.extensions['deveco']['agent']['enabled'])
        self.assertNotIn('deveco', available_providers(self.parent))
        self.assertEqual(cfg.mcp_servers, [])
        self.assertIsNone(cfg.on_ask_user)

    async def test_project_escape_fails_before_launch(self):
        result = await self.service().invoke('analyze', {'question': 'Analyze.', 'project': '..'})
        self.assertTrue(result['is_error'])
        self.assertFalse((self.root / 'pid.txt').exists())
        empty = await self.service().invoke('analyze', {'question': '  '})
        self.assertTrue(empty['is_error'])
        self.assertFalse((self.root / 'pid.txt').exists())

    async def test_empty_or_failed_response_is_not_reported_as_completed(self):
        for name in ('empty', 'error'):
            self.scenario(name)
            result = await self.service().invoke('analyze', {'question': 'Analyze.'})
            self.assertTrue(result['is_error'], result)
            self.assertNotIn('"status": "completed"', str(result))
            self.assert_reaped()

    async def test_cancel_and_timeout_reap_owned_server(self):
        self.scenario('wait')
        for timeout in (False, True):
            (self.root / 'deveco-rpc.jsonl').unlink(missing_ok=True)
            task = asyncio.create_task(self.service().invoke('analyze', {'question': 'Wait.', 'timeout': 1 if timeout else 300}))
            if timeout:
                result = await asyncio.wait_for(task, 8)
                self.assertTrue(result['is_error'], result)
                self.assertIn('超时', result['content'][0]['text'])
            else:
                async with asyncio.timeout(8):
                    while not (self.root / 'deveco-rpc.jsonl').exists() or not any(row['path'].endswith('/prompt_async') for row in self.trace()):
                        await asyncio.sleep(.02)
                task.cancel()
                await asyncio.sleep(0)
                task.cancel()
                with self.assertRaises(asyncio.CancelledError):
                    await asyncio.wait_for(task, 8)
            self.assert_reaped()

    async def test_tool_only_installation_can_discover_models_for_configuration(self):
        from core.integrations.agent_tool_host import service_config
        from worknode_deveco.provider.models import list_models
        cfg = service_config(self.parent, 'deveco')
        self.assertFalse(cfg.extensions['deveco']['agent']['enabled'])
        models = await list_models(cfg)
        self.assertEqual([model.id for model in models], ['fixture/model'])
        self.assertNotIn('deveco', available_providers(cfg))
        self.assert_reaped()

    async def test_resumed_codex_discovers_deveco_and_actually_delegates_analysis(self):
        from core.ai_module.chatgpt.client import ChatGPTAIClient
        from core.bridge.ask_user import AskUserBridge
        from core.bridge.permission import PermissionBridge
        from tests.test_ai_providers import fixture_config, FIXTURE
        cfg = fixture_config(str(self.root), 'deveco-analysis', resume=True, session_id='old-source',
                             extensions=self.parent.extensions)
        errors, outputs, sessions = [], [], []
        with patch('core.ai_module.chatgpt.client.codex_command', return_value=[sys.executable, '-X', 'utf8', str(FIXTURE)]):
            await ChatGPTAIClient()._run_with_sdk('Use DevEco to analyze F03.', cfg,
                lambda text, kind: outputs.append((text, kind)), errors.append, on_session_id=sessions.append,
                ask_bridge=AskUserBridge(), perm_bridge=PermissionBridge())
        self.assertEqual(errors, [''])
        trace = [json.loads(line) for line in (self.root / 'rpc.jsonl').read_text(encoding='utf-8').splitlines()]
        start = next(row['params'] for row in trace if row.get('method') == 'thread/start')
        self.assertIn('worknode_deveco_describe_', str(start['dynamicTools']))
        self.assertIn('analyze', str(start['dynamicTools']))
        self.assertNotIn('向用户提问并等待答复', str(start['dynamicTools']))
        prompt = next(row['params']['input'][0]['text'] for row in trace if row.get('method') == 'turn/start')
        self.assertIn('Keep the previous requirement.', prompt)
        self.assertIn('DevEco fixture response', str(outputs))
        self.assertNotEqual(sessions, ['old-source'])
        self.assertTrue((self.root / 'native-old-source.jsonl').exists())
        self.assert_reaped()
