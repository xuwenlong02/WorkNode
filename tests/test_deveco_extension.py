"""Optional registration, offline wire integration and shared tool ownership."""
import asyncio
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from core.ai_module.config import AIConfig
from core.ai_module.providers import SPECS, refresh_providers

ROOT = Path(__file__).resolve().parents[1]
INSTALLED = 'deveco' in SPECS


def config(project, **overrides):
    result = AIConfig(provider='deveco', cwd=project, enable_hypium=False, enable_actions=False,
                      enable_user_tool=False, enable_ask_user=False, enable_history=False,
                      enable_harmony_docs=False, extensions={'deveco': {'enabled': True, 'agent': {'enabled': True}}},
                      provider_options={'cli_path': str(ROOT/'tests/fixtures/deveco_server.py')},
                      model='fixture/model', permission_mode='plan')
    contract = ROOT/'externals/mcp/deveco/worknode_deveco/contracts/deveco-0.2.4.json'
    result.env_vars = [{'key': 'WORKNODE_DEVECO_CONTRACT', 'value': str(contract)}]
    for name, value in overrides.items():
        setattr(result, name, value)
    return result


class OptionalRegistrationTests(unittest.TestCase):
    def test_disabled_registration_does_not_import_adapter_or_start_process(self):
        code = """import sys
from core.ai_module.providers import available_providers
from core.ai_module.extensions import tool_servers
from core.ai_module.config import AIConfig
assert available_providers() == ('claude', 'chatgpt', 'opencode')
assert tool_servers(AIConfig()) == {}
assert 'worknode_deveco' not in sys.modules
assert 'claude_agent_sdk' not in sys.modules
"""
        run = subprocess.run([sys.executable, '-X', 'utf8', '-c', code], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stderr)

    def test_uninstalled_history_is_readable_and_never_falls_back_to_claude(self):
        from core.ai_module.local_transcripts import append_message
        from core.ai_module.session_providers import record_session_provider
        from core.ai_module.session_services import messages
        from core.ai_module.pricing import usage_cost
        from core.ai_module.ai_config import default_config
        self.addCleanup(refresh_providers)
        with tempfile.TemporaryDirectory() as folder, patch('core.ai_module.extensions.package_directory', return_value=Path(folder)/'absent'):
            refresh_providers()
            self.assertNotIn('deveco', SPECS)
            record_session_provider(folder, 'ses_old', 'deveco')
            append_message(folder, 'ses_old', 'assistant', 'saved result', 'deveco')
            rows = messages(folder, 'ses_old')
            self.assertEqual(rows[0].message['content'][0]['text'], 'saved result')
            self.assertEqual(usage_cost({'provider': 'deveco', 'cost_usd': .12}, default_config())[0], .12)


@unittest.skipUnless(INSTALLED, 'Install the optional adapter to exercise its contracts')
class DevEcoTests(unittest.TestCase):
    def test_profile_options_and_planning_preserve_independent_settings(self):
        from core.ai_module.ai_config import default_config, from_dict, to_dict
        from core.ai_module.service_profiles import config_for_service
        from core.ai_module.specification import planning_config
        base = default_config()
        base.service_profiles['deveco'] = {'model': 'p/model', 'provider_options': {'agent': 'build'}}
        base.extensions = config('.').extensions
        loaded = from_dict(to_dict(base))
        view = config_for_service(loaded, 'deveco')
        self.assertEqual(view.model, 'p/model')
        self.assertEqual(view.provider_options, {'agent': 'build'})
        self.assertEqual(loaded.model, base.model)
        draft = planning_config(config('.'))
        self.assertEqual(draft.provider_options['agent'], 'plan')
        self.assertFalse(draft.extensions['deveco']['tools']['enabled'])
        self.assertTrue(draft.extensions['deveco']['agent']['enabled'])

    def run_fixture(self, folder, scenario=''):
        from core.ai_module import run_ai, remove_client
        from core.bridge.ask_user import resolve_any
        from core.bridge.permission import resolve_any as permit
        outputs, errors, sessions, usages = [], [], [], []
        done = threading.Event()
        cfg = config(folder)
        cfg.env_vars.append({'key': 'WORKNODE_DEVECO_SCENARIO', 'value': scenario})
        cfg.on_ask_user = lambda qid, payload: resolve_any(qid, {'answer': ['A']})
        cfg.on_permission_request = lambda qid, payload: permit(qid, 'allow')
        try:
            run_ai('offline request', cfg, client_key=folder,
                   on_output=lambda text, kind: outputs.append((text, kind)), on_error=errors.append,
                   on_session_id=sessions.append, on_usage=usages.append, on_finished=lambda _: done.set())
            self.assertTrue(done.wait(20), 'Fixture did not complete')
            self.assertEqual(errors, [''])
            self.assertEqual([text for text, kind in outputs if kind == 'success'], ['DevEco fixture response'])
            self.assertEqual(usages[0]['provider'], 'deveco')
            self.assertEqual(usages[0]['input_tokens'], 10)
            self.assertEqual(len(sessions), 1)
            self.assertTrue(Path(folder, '.worknode/deveco/sessions', sessions[0]+'.jsonl').is_file())
            self.assertFalse(Path(folder, '.worknode/opencode').exists())
        finally:
            remove_client(folder)

    def test_real_subprocess_stream_usage_and_transcript(self):
        with tempfile.TemporaryDirectory() as folder:
            self.run_fixture(folder)

    def test_question_uses_existing_user_bridge(self):
        with tempfile.TemporaryDirectory() as folder:
            self.run_fixture(folder, 'question')

    def test_permission_uses_existing_permission_bridge(self):
        with tempfile.TemporaryDirectory() as folder:
            self.run_fixture(folder, 'permission')

    def test_stop_while_question_waits_reaps_process(self):
        from core.ai_module import run_ai, request_stop_ai, remove_client, is_ai_running
        done, asked = threading.Event(), threading.Event()
        with tempfile.TemporaryDirectory() as folder:
            cfg = config(folder, on_ask_user=lambda *_: asked.set())
            cfg.env_vars.append({'key': 'WORKNODE_DEVECO_SCENARIO', 'value': 'question'})
            outputs = []
            try:
                run_ai('wait', cfg, client_key=folder, on_output=lambda text, kind: outputs.append((text, kind)),
                       on_finished=lambda _: done.set())
                self.assertTrue(asked.wait(10))
                self.assertTrue(request_stop_ai(folder))
                self.assertTrue(done.wait(10))
                deadline = time.monotonic() + 2
                while is_ai_running(folder) and time.monotonic() < deadline:
                    time.sleep(.01)
                self.assertFalse(is_ai_running(folder))
                self.assertFalse(any(kind == 'success' for _, kind in outputs))
            finally:
                remove_client(folder)

    def test_disabled_backend_fails_before_launch(self):
        from core.ai_module.model_catalog import list_model_choices
        with tempfile.TemporaryDirectory() as folder, patch('asyncio.create_subprocess_exec') as spawn:
            cfg = config(folder, extensions={})
            with self.assertRaisesRegex(RuntimeError, '未启用'):
                list_model_choices(cfg)
            spawn.assert_not_called()

    def test_contract_drift_is_rejected(self):
        from worknode_deveco.contracts import verify
        with self.assertRaisesRegex(RuntimeError, '缺少接口'):
            verify({'paths': {}}, '0.2.4')

    def test_native_scope_refuses_active_mirror_and_releases_own_lease(self):
        from core.devices import DeviceRef, DeviceService
        from core.devices.leases import DeviceLeaseRegistry
        from worknode_deveco.provider.runtime import device_scope
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        service = DeviceService(lease_registry=DeviceLeaseRegistry(temporary.name))
        service_patch = patch('core.devices.get_device_service', return_value=service)
        service_patch.start()
        self.addCleanup(service_patch.stop)
        mirror = service.acquire(DeviceRef('harmony', 'fixture-device'), 'fixture-mirror', '设备投屏')
        async def check():
            with self.assertRaisesRegex(RuntimeError, '正由'):
                async with device_scope(config('.', permission_mode='acceptEdits')):
                    self.fail('Conflicting scope acquired')
        try:
            asyncio.run(check())
        finally:
            service.release(mirror)
        async def success():
            async with device_scope(config('.', permission_mode='acceptEdits')):
                self.assertEqual(len(service.leases()), 1)
            self.assertEqual(service.leases(), [])
        asyncio.run(success())
