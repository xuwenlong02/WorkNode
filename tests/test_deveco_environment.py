"""Live tool discovery and directory overrides without executing any SDK."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from core.ai_module.config import AIConfig
from core.ai_module.providers import refresh_providers

refresh_providers()  # Register unpacked packages before direct imports.
from worknode_deveco.environment import tool_environment, inspect_environment
from worknode_deveco.launchers import find_entry, tool_command, agent_command


class EnvironmentTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def file(self, name):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b'fake')
        if os.name != 'nt':
            path.chmod(0o755)
        return path

    def test_cli_home_and_selected_npm_directory_locate_both_entries(self):
        cli = self.file('npm/node_modules/@deveco/deveco-cli/cli.js')
        agent = self.file('npm/node_modules/@deveco/deveco-code/bin/deveco.exe')
        node = self.file('node.exe')
        env = {'PATH': '', 'DEVECO_CLI_HOME': str(cli.parent), 'DEVECO_CODE_HOME': str(agent.parent)}
        with patch('worknode_deveco.launchers.shutil.which', return_value=str(node)):
            self.assertEqual(tool_command(env=env), [str(node), str(cli)])
            self.assertEqual(agent_command(env=env), [str(agent)])
            self.assertEqual(tool_command(str(self.root/'npm'), env), [str(node), str(cli)])
            self.assertEqual(agent_command(str(self.root/'npm'), env), [str(agent)])

    def test_live_environment_is_refreshed_between_discovery_calls(self):
        first = self.file('first/cli.js')
        second = self.file('second/cli.js')
        env = {'PATH': '', 'DEVECO_CLI_HOME': str(first.parent)}
        with patch('core.devices.tools.system_environment', side_effect=lambda: dict(env)):
            self.assertEqual(find_entry('devecocli')[0], first)
            env['DEVECO_CLI_HOME'] = str(second.parent)
            self.assertEqual(find_entry('devecocli')[0], second)

    def test_npm_shell_and_windows_shims_resolve_to_package_binary(self):
        agent = self.file('npm/node_modules/@deveco/deveco-code/bin/deveco.exe')
        shell = self.file('npm/deveco')
        shell.write_text('#!/bin/sh\nbasedir=$(dirname "$0")\n', encoding='utf-8')
        shim = self.file('npm/deveco.cmd')
        for selected in (shell.parent, shell, shim) if os.name == 'nt' else (shell.parent, shell):
            self.assertEqual(agent_command(str(selected), {'PATH': ''}), [str(agent)])
        with patch('worknode_deveco.launchers.shutil.which', return_value=str(shell)):
            self.assertEqual(find_entry('deveco', env={'PATH': 'fixture'})[0], agent)

    def test_extensionless_node_launcher_uses_node_and_bare_shell_shim_is_rejected(self):
        launcher = self.file('package/bin/deveco')
        launcher.write_text('#!/usr/bin/env node\nconsole.log("fixture");', encoding='utf-8')
        node = self.file('node.exe')
        with patch('worknode_deveco.launchers.shutil.which', return_value=str(node)):
            self.assertEqual(agent_command(str(launcher), {'PATH': ''}), [str(node), str(launcher)])
        shim = self.file('missing-package/deveco')
        shim.write_text('#!/bin/sh\nexit 0', encoding='utf-8')
        with self.assertRaises(RuntimeError):
            agent_command(str(shim), {'PATH': ''})

    def test_studio_clt_and_project_env_are_used_in_actual_tool_environment(self):
        studio, clt = self.root/'studio', self.root/'clt'
        studio.mkdir()
        clt.mkdir()
        with patch('worknode_deveco.environment.system_environment', return_value={
                'PATH': 'fresh-path', 'DEVECO_HOME': str(studio), 'HOS_CLT_PATH': str(clt)}):
            env = tool_environment(AIConfig(env_vars=[{'key': 'EXAMPLE', 'value': 'project'}]), {})
            self.assertEqual(env['DEVECO_CLI_STUDIO_PATH'], str(studio))
            self.assertEqual(env['DEVECO_CLI_CLT_PATH'], str(clt))
            self.assertEqual(env['PATH'], 'fresh-path')
            self.assertEqual(env['EXAMPLE'], 'project')
            selected = self.root/'selected'
            selected.mkdir()
            self.assertEqual(tool_environment(AIConfig(), {'studio_path': str(selected)})['DEVECO_CLI_STUDIO_PATH'], str(selected))

    def test_displayed_discovery_and_execution_agree_on_missing_selected_directory(self):
        settings = {'tools': {'cli_path': str(self.root/'missing'), 'studio_path': str(self.root/'missing')}}
        report = inspect_environment(AIConfig(), settings)
        self.assertIn('error', report['tool_cli'])
        self.assertIn('error', report['studio'])
        with self.assertRaises(RuntimeError):
            tool_environment(AIConfig(), settings['tools'])
        with self.assertRaises(RuntimeError):
            tool_command(settings['tools']['cli_path'])
