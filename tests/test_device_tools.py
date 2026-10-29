"""Resolve live system variables rather than the stale process environment."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from core.devices.tools import ToolPaths, system_environment


class LiveToolDiscoveryTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.paths = ToolPaths(self.root / 'device-tools.json')

    def tool(self, name):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b'test executable')
        if os.name != 'nt':
            path.chmod(0o755)
        return path

    def test_new_system_path_takes_precedence_over_saved_fallback(self):
        suffix = '.exe' if os.name == 'nt' else ''
        fallback = self.tool('old/hdc' + suffix)
        fresh = self.tool('fresh/hdc' + suffix)
        self.paths.save({'hdc': str(fallback)})
        with patch('core.devices.tools.build_environment', return_value={'PATH': str(fresh.parent)}):
            self.assertEqual(self.paths.resolve('harmony'), str(fresh.resolve()))

    @unittest.skipUnless(os.name == 'nt', 'Windows registry variable expansion')
    def test_nested_and_case_insensitive_system_variables_expand(self):
        with patch('core.devices.tools.build_environment', return_value={
            'Tool_Home': str(self.root), 'DEVECO_HOME': '%tool_home%/deveco',
            'DEVECO_SDK_HOME': '%DEVECO_HOME%/sdk', 'Path': '%DEVECO_SDK_HOME%/toolchains'}):
            env = system_environment()
        self.assertEqual(env['PATH'], str(self.root) + '/deveco/sdk/toolchains')
        self.assertNotIn('%', env['DEVECO_SDK_HOME'])

    def test_sdk_and_java_home_are_discovered_without_path_or_manual_config(self):
        suffix = '.exe' if os.name == 'nt' else ''
        hdc = self.tool('sdk/default/openharmony/toolchains/hdc' + suffix)
        java = self.tool('jdk/bin/java' + suffix)
        with patch('core.devices.tools.system_environment', return_value={
                'PATH': '', 'DEVECO_SDK_HOME': str(self.root / 'sdk'), 'JAVA_HOME': str(self.root / 'jdk')}):
            self.assertEqual(self.paths.resolve('hdc'), str(hdc.resolve()))
            self.assertEqual(self.paths.resolve('java'), str(java.resolve()))

    def test_environment_is_refreshed_on_the_next_discovery(self):
        first, second = self.tool('first.exe'), self.tool('second.exe')
        env = {'WORKNODE_HDC': str(first), 'PATH': ''}
        with patch('core.devices.tools.system_environment', side_effect=lambda: dict(env)):
            self.assertEqual(self.paths.resolve('hdc'), str(first.resolve()))
            env['WORKNODE_HDC'] = str(second)
            self.assertEqual(self.paths.resolve('hdc'), str(second.resolve()))


if __name__ == '__main__':
    unittest.main()
