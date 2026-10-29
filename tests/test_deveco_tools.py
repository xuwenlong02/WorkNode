"""Real child processes, cancellation, SDK publication and device contention."""
import asyncio
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core.ai_module.config import AIConfig
from core.ai_module.providers import SPECS


@unittest.skipUnless('deveco' in SPECS, 'Optional adapter not installed')
class ToolTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root/'build-profile.json5').write_text('{}', 'utf-8')
        self.cli = self.root/'cli.py'
        self.cli.write_text(
            "import sys,json,os,time\n"
            "from pathlib import Path\n"
            "Path('started.txt').write_text(str(os.getpid()))\n"
            "print(json.dumps(sys.argv[1:], ensure_ascii=False),flush=True)\n"
            "if os.environ.get('DEVECO_TOOL_SLEEP'): time.sleep(60)\n", 'utf-8')
        self.config = AIConfig(cwd=str(self.root), permission_mode='acceptEdits',
            enable_hypium=False, enable_harmony_docs=False, enable_actions=False,
            enable_ask_user=False, enable_user_tool=False, enable_history=False,
            extensions={'deveco': {'enabled': True, 'tools': {'enabled': True, 'cli_path': str(self.cli)}}})

    async def test_build_argv_logs_and_no_duplicate_execution(self):
        from worknode_deveco.tools import HarmonyTools
        service = HarmonyTools(self.config, self.config.extensions['deveco'])
        result = await service.invoke('build', {'product': 'phone', 'mode': 'release', 'modules': ['entry']})
        data = json.loads(result['content'][0]['text'])
        self.assertFalse(result['is_error'])
        self.assertEqual(data['state'], 'succeeded')
        self.assertEqual(json.loads(data['output']), ['build', '--product', 'phone', '--build-mode', 'release', '--modules', 'entry'])
        self.assertTrue(Path(data['log_path']).is_file())
        self.assertEqual(len(list((self.root/'.worknode/output').glob('*.log'))), 1)

    async def test_command_arguments_do_not_interpret_shell_metacharacters(self):
        from worknode_deveco.tools import HarmonyTools
        service = HarmonyTools(self.config, self.config.extensions['deveco'])
        value = '中文 & $(echo injected) ' + chr(96) + 'echo literal' + chr(96)
        result = await service.invoke('docs_search', {'query': value})
        data = json.loads(result['content'][0]['text'])
        self.assertEqual(json.loads(data['output'])[2], value)

    async def test_plan_rejects_preparation_and_check_path_cannot_escape(self):
        from worknode_deveco.tools import HarmonyTools
        service = HarmonyTools(self.config, self.config.extensions['deveco'])
        self.config.permission_mode = 'plan'
        self.assertTrue((await service.invoke('build', {}))['is_error'])
        self.assertFalse((self.root/'started.txt').exists())
        self.config.permission_mode = 'acceptEdits'
        self.assertTrue((await service.invoke('check', {'kind': 'arkts', 'path': '../outside.ets'}))['is_error'])
        self.assertFalse((self.root/'started.txt').exists())

    async def test_device_operation_respects_mirror_lease(self):
        from core.devices import DeviceRef, get_device_service
        from worknode_deveco.tools import HarmonyTools
        devices = get_device_service()
        lease = devices.acquire(DeviceRef('harmony', 'test-serial'), 'mirror', '设备投屏')
        try:
            result = await HarmonyTools(self.config, self.config.extensions['deveco']).invoke('run', {'device': 'test-serial'})
            self.assertTrue(result['is_error'])
            self.assertIn('正由', result['content'][0]['text'])
            self.assertFalse((self.root/'started.txt').exists())
        finally:
            devices.release(lease)

    async def test_device_alias_cannot_bypass_serial_lease(self):
        from core.devices import DeviceRef, get_device_service
        from worknode_deveco.tools import HarmonyTools
        service = HarmonyTools(self.config, self.config.extensions['deveco'])
        with patch.object(get_device_service(), 'discover', return_value=[DeviceRef('harmony', 'real-serial', 'Phone')]):
            result = await service.invoke('log', {'device': 'Phone'})
            self.assertTrue(result['is_error'])
            self.assertFalse((self.root/'started.txt').exists())
            valid = await service.invoke('log', {'device': 'real-serial', 'tail': 12})
            data = json.loads(valid['content'][0]['text'])
            self.assertEqual(json.loads(data['output']), ['log', '--device', 'real-serial', '--tail', '12'])

    async def test_cancel_reaps_child_releases_project_lock_and_keeps_log(self):
        from worknode_deveco.tools import HarmonyTools
        self.config.env_vars = [{'key': 'DEVECO_TOOL_SLEEP', 'value': '1'}]
        service = HarmonyTools(self.config, self.config.extensions['deveco'])
        task = asyncio.create_task(service.invoke('build', {}))
        async with asyncio.timeout(5):
            while not (self.root/'started.txt').exists():
                await asyncio.sleep(.02)
        busy = await service.invoke('build', {})
        self.assertTrue(busy['is_error'])
        task.cancel()
        await asyncio.sleep(0)
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertTrue(list((self.root/'.worknode/output').glob('*.log')))
        self.config.env_vars = []
        result = await service.invoke('build', {})
        self.assertFalse(result['is_error'])

    async def test_same_extension_publishes_to_claude_and_shared_host(self):
        from core.ai_module.toolkit import tool_backend
        from core.ai_module.extensions import tool_servers
        from core.ai_module.host_tools import HostTools
        with tool_backend('claude'):
            servers = tool_servers(self.config)
        self.assertIn('deveco', servers)
        self.assertEqual(servers['deveco']['type'], 'sdk')
        async with HostTools(self.config, None, lambda *_: None) as host:
            self.assertTrue(any(name.startswith('mcp__deveco__') for name in host.handlers))
        self.config.disallowed_tools = ['mcp__deveco']
        async with HostTools(self.config, None, lambda *_: None) as host:
            self.assertEqual(host.handlers, {})
        self.config.extensions['deveco']['enabled'] = False
        self.assertEqual(tool_servers(self.config), {})
        async with HostTools(self.config, None, lambda *_: None) as host:
            self.assertEqual(host.handlers, {})

    async def test_language_preparation_retries_within_the_same_owned_connection(self):
        from worknode_deveco.tools import HarmonyTools
        cli = Path(__file__).parent/'fixtures/deveco_mcp.py'
        self.config.extensions['deveco']['tools'].update(cli_path=str(cli.resolve()), language_service=True)
        service = HarmonyTools(self.config, self.config.extensions['deveco'])
        result = await service.invoke('language', {'tool': 'hover', 'arguments': {}})
        self.assertFalse(result['is_error'], result)
        self.assertIn('type: string', result['content'][0]['text'])
        self.assertEqual((self.root/'language-calls.txt').read_text(), '2')
