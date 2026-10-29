"""Codex discovery works in a GUI environment without an editor-provided PATH."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

from core.ai_module.chatgpt.executable import codex_command, resolve_codex


class CodexExecutableTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory(prefix='worknode codex ')
        self.addCleanup(self.folder.cleanup)
        self.home = Path(self.folder.name)
        self.env = {'USERPROFILE': str(self.home), 'PATH': ''}
        self.addCleanup(patch.stopall)
        patch('core.ai_module.chatgpt.executable.sys.platform', 'win32').start()
        patch('core.ai_module.chatgpt.executable.platform.machine', return_value='AMD64').start()

    def binary(self, path):
        path = self.home / path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('@echo off\necho %1 %2\n', encoding='ascii')
        return str(path.resolve())

    def extension(self, version, editor='.vscode', target='windows-x86_64'):
        return self.binary(f'{editor}/extensions/openai.chatgpt-{version}/bin/{target}/codex.exe')

    def test_without_path_uses_newest_installed_native_extension(self):
        self.extension('0.9.0-win32-x64')
        newest = self.extension('0.10.0-win32-x64')
        self.extension('0.11.0', target='linux-x86_64')
        self.assertEqual(resolve_codex(env=self.env), newest)

    def test_insiders_and_cursor_extensions_are_also_discovered(self):
        self.extension('1.0.0', editor='.vscode-insiders')
        newest = self.extension('1.1.0', editor='.cursor')
        self.assertEqual(resolve_codex(env=self.env), newest)

    def test_removed_extension_is_ignored(self):
        previous = self.extension('1.0.0')
        self.extension('1.1.0')
        (self.home / '.vscode/extensions/.obsolete').write_text(
            '{"openai.chatgpt-1.1.0":true}', encoding='utf-8')
        self.assertEqual(resolve_codex(env=self.env), previous)

    def test_child_path_takes_priority_over_fallbacks(self):
        self.extension('1.0.0')
        installed = self.binary('custom path/codex.exe')
        self.env['Path'] = str(Path(installed).parent)
        self.assertEqual(resolve_codex(env=self.env), installed)

    def test_effective_environment_does_not_search_parent_process_path(self):
        installed = self.binary('parent-only/codex.exe')
        fallback = self.extension('1.0.0')
        with patch.dict(os.environ, {'PATH': str(Path(installed).parent)}):
            self.assertEqual(resolve_codex(env=self.env), fallback)

    def test_explicit_path_overrides_environment_and_path(self):
        configured = self.binary('configured/codex.exe')
        self.env['CODEX_CLI_PATH'] = self.binary('environment/codex.exe')
        self.assertEqual(resolve_codex('"' + configured + '"', self.env), configured)
        self.assertEqual(resolve_codex(env=self.env), self.env['CODEX_CLI_PATH'])

    def test_invalid_explicit_path_does_not_silently_use_another_installation(self):
        self.extension('1.0.0')
        with self.assertRaisesRegex(RuntimeError, 'CODEX_CLI_PATH'):
            resolve_codex(str(self.home / 'missing/codex.exe'), self.env)

    def test_explicit_command_name_resolves_on_child_path(self):
        installed = self.binary('custom path/my-codex.exe')
        self.env['PATH'] = str(Path(installed).parent)
        self.assertEqual(resolve_codex('my-codex.exe', self.env), installed)

    def test_common_user_installations_without_path(self):
        for location in ('AppData/Roaming/npm/codex.cmd', '.local/bin/codex.exe',
                         'AppData/Local/Microsoft/WinGet/Links/codex.exe'):
            with self.subTest(location=location):
                installed = self.binary(location)
                self.assertEqual(resolve_codex(env=self.env), installed)
                Path(installed).unlink()

    def test_arm64_prefers_native_and_can_use_x64_fallback(self):
        compatible = self.extension('2.0.0')
        native = self.extension('1.0.0', target='windows-aarch64')
        self.env['PROCESSOR_ARCHITEW6432'] = 'ARM64'
        self.assertEqual(resolve_codex(env=self.env), native)
        Path(native).unlink()
        self.assertEqual(resolve_codex(env=self.env), compatible)

    def test_missing_cli_gives_actionable_error(self):
        with self.assertRaisesRegex(RuntimeError, 'CODEX_CLI_PATH'):
            resolve_codex(env=self.env)

    @unittest.skipUnless(os.name == 'nt', 'Windows cmd launch integration')
    def test_npm_command_wrapper_launches_from_path_with_spaces(self):
        installed = self.binary('AppData/Roaming/npm/codex.cmd')
        self.env['COMSPEC'] = os.environ['COMSPEC']
        command = codex_command(env=self.env)
        self.assertEqual(command[-3:], [installed, 'app-server', '--stdio'])
        result = subprocess.run(command, capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW, timeout=5)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), b'app-server --stdio')

    def test_transport_keeps_compatible_command_import(self):
        from core.ai_module.chatgpt.transport import codex_command as legacy_command
        self.assertIs(legacy_command, codex_command)

    @unittest.skipUnless(os.name == 'nt', 'Windows offline app-server launch integration')
    def test_catalog_and_turn_share_discovery_without_path_or_command_mock(self):
        from core.ai_module.client import remove_client, run_ai
        from core.ai_module.model_catalog import list_model_choices
        from tests.test_ai_providers import FIXTURE, fixture_config
        shim = Path(self.binary('AppData/Roaming/npm/codex.cmd'))
        shim.write_text('@echo off\n' + subprocess.list2cmdline([sys.executable, '-X', 'utf8', str(FIXTURE)]) + '\n',
                        encoding='utf-8')
        config = fixture_config(str(self.home))
        environment = {**self.env, 'APPDATA': str(self.home / 'AppData/Roaming'),
                       'CODEX_CLI_PATH': '', 'CODEX_API_KEY': '', 'OPENAI_API_KEY': ''}
        config.env_vars.extend({'key': key, 'value': value} for key, value in environment.items())
        self.assertEqual([model.id for model in list_model_choices(config)], ['codex-one', 'codex-two'])
        done, errors, exits = threading.Event(), [], []
        def finished(code):
            exits.append(code)
            done.set()
        try:
            run_ai('offline request', config, client_key=str(self.home),
                   on_error=errors.append, on_finished=finished)
            self.assertTrue(done.wait(8), errors)
            self.assertEqual(errors, [''])
            self.assertEqual(exits, [0])
        finally:
            remove_client(str(self.home))


if __name__ == '__main__':
    unittest.main()
