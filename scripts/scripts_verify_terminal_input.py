"""Verify PTY command submission and startup sizing without a WebEngine window."""
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ui.terminal_widget import TerminalWidget, command_enter


class TerminalInputTests(unittest.TestCase):
    def terminal(self, name='PowerShell'):
        return SimpleNamespace(name=name, _pty=Mock(), _bridge=SimpleNamespace(writeData=Mock()),
            _command_history=[], _terminal_size=(24, 80), _pending_cwd='')

    def test_programmatic_command_is_one_enter_without_extra_echo(self):
        terminal = self.terminal()
        self.assertTrue(TerminalWidget.execute_command_directly(terminal, 'Get-Location'))
        terminal._pty.write.assert_called_once_with('Get-Location\r')
        terminal._bridge.writeData.emit.assert_not_called()

    def test_directory_request_never_overwrites_active_input(self):
        terminal = self.terminal()
        TerminalWidget.set_working_directory(terminal, "E:/project's files/[src]")
        terminal._pty.write.assert_not_called()
        self.assertEqual(terminal._pending_cwd, "E:/project's files/[src]")

    def test_startup_size_is_retained_before_pty_exists(self):
        terminal = self.terminal()
        terminal._pty = None
        TerminalWidget._on_resize(terminal, 132, 37)
        self.assertEqual(terminal._terminal_size, (37, 132))
        TerminalWidget._on_resize(terminal, 0, 0)
        self.assertEqual(terminal._terminal_size, (37, 132))
        terminal._pty = Mock()
        TerminalWidget._on_resize(terminal, 120, 30)
        terminal._pty.setwinsize.assert_called_once_with(30, 120)

    def test_manual_input_stays_unmodified(self):
        terminal = self.terminal()
        for value in ('c', '\t', '\x1b[A', '\r'):
            TerminalWidget._on_user_input(terminal, value)
            terminal._pty.write.assert_called_with(value)

    def test_shell_enter_conventions(self):
        self.assertEqual(command_enter('PowerShell'), '\r')
        self.assertEqual(command_enter('WSL'), '\r')
        self.assertEqual(command_enter('GitBash'), '\n')


if __name__ == '__main__':
    unittest.main()
