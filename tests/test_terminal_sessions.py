"""Native widget state and fake PTYs; never instantiate a WebEngine view or shell."""
import json
import os
from pathlib import Path
import queue
import shlex
import sys
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# Import WebEngine before QApplication, but replace the widget's entire UI setup.
import ui.terminal_widget as terminals
import ui.remote_terminal as remote
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication


class FakePty:
    def __init__(self):
        self.alive = True
        self.writes = []
        self.sizes = []
        self.closed = 0
        self.reads = 0

    def isalive(self):
        return self.alive

    def read(self, size):
        self.reads += 1
        raise EOFError()

    def write(self, value):
        self.writes.append(value)
        return len(value)

    def setwinsize(self, rows, cols):
        self.sizes.append((rows, cols))

    def close(self, force=True):
        self.closed += 1
        self.alive = False


def fake_ui(widget):
    widget._bridge = SimpleNamespace(**{key: SimpleNamespace(emit=Mock()) for key in
        ('writeData', 'renderData', 'resetTerminal', 'terminalOptions')})
    widget.web = Mock()


class TerminalSessionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def make(self, name='PowerShell', program='powershell.exe', args=None, **kwargs):
        with patch.object(terminals.TerminalWidget, '_init_ui', fake_ui):
            widget = terminals.TerminalWidget(name, program, args, **kwargs)
        self.addCleanup(widget.stop)
        return widget

    def make_remote(self):
        with patch.object(terminals.TerminalWidget, '_init_ui', fake_ui):
            widget = remote.RemoteTerminalWidget(Mock())
        self.addCleanup(widget.stop)
        return widget

    def spawn(self, widget, environment=None):
        pty = FakePty()
        with patch.object(terminals, '_build_full_environment',
                          return_value=environment or {'PATH': 'fresh-path'}), \
             patch.object(terminals.shutil, 'which', return_value='C:/chosen/shell.exe') as which, \
             patch.object(terminals.PtyProcess, 'spawn', return_value=pty) as spawn, \
             patch.object(terminals.threading, 'Thread'):
            widget._init_pty()
        return pty, which.call_args, spawn.call_args

    def test_file_link_directory_tracks_the_running_shell_without_typing_cd(self):
        widget = self.make()
        with tempfile.TemporaryDirectory() as folder:
            nested = Path(folder) / 'nested'
            nested.mkdir()
            widget.set_working_directory(folder)
            pty,_,_ = self.spawn(widget)
            widget.set_working_directory(str(nested))
            self.assertEqual(widget.get_link_directory(),folder)
            widget._on_link_directory_changed(terminals.QUrl.fromLocalFile(str(nested)).toString())
            self.assertEqual(Path(widget.get_link_directory()),nested)
            widget._on_link_directory_changed('https://example.test/not-a-directory')
            self.assertEqual(Path(widget.get_link_directory()),nested)
            self.assertEqual(pty.writes,[])

    def test_custom_name_and_generic_shell_do_not_require_a_factory_entry(self):
        widget = self.make('My shell', 'custom.exe')
        self.assertEqual(widget.family, 'generic')
        self.assertEqual(widget._strategy.name, 'My shell')

    def test_resolved_launch_does_not_discover_a_program_from_display_name(self):
        with patch.object(terminals, 'find_git_bash', side_effect=AssertionError('Unexpected discovery')):
            widget = self.make('GitBash', 'custom-bash.exe', family='bash')
        self.assertEqual(widget._strategy.shell, 'custom-bash.exe')

    def test_spawn_resolves_with_final_environment_and_initializes_ps_via_argv(self):
        widget = self.make('PowerShell 7', 'pwsh.exe', ['-NoLogo'], family='powershell',
                           env={'Path': 'override-path', 'CUSTOM_TEST': 'yes'})
        widget.set_working_directory("E:/project's files/[src]")
        pty, which, spawn = self.spawn(widget)
        self.assertEqual(which.kwargs['path'], 'override-path')
        argv = spawn.args[0]
        self.assertEqual(argv[0], 'C:/chosen/shell.exe')
        self.assertIn('-NoLogo', argv)
        self.assertIn('-NoExit', argv)
        self.assertNotIn('-NoProfile', argv)
        self.assertIn('InputEncoding', argv[-1])
        self.assertIn('OutputEncoding', argv[-1])
        self.assertIn('$global:OutputEncoding', argv[-1])
        self.assertEqual(spawn.kwargs['cwd'], "E:/project's files/[src]")
        self.assertEqual(spawn.kwargs['env']['CUSTOM_TEST'], 'yes')
        self.assertEqual(spawn.kwargs['dimensions'], (24, 80))
        self.assertEqual(pty.writes, [])
        widget.web.page.return_value.runJavaScript.assert_not_called()
        widget._bridge.resetTerminal.emit.assert_called_once_with()

    def test_wsl_cwd_is_an_option_after_distribution_before_command(self):
        widget = self.make('Ubuntu', 'wsl.exe', ['-d', 'Ubuntu', '-u', 'me', '--exec', 'bash', '-i'],
                           family='wsl')
        widget.set_working_directory("E:/project's files")
        pty, _, spawn = self.spawn(widget)
        self.assertEqual(spawn.args[0][1:], ['-d', 'Ubuntu', '-u', 'me', '--cd',
            "/mnt/e/project's files", '--exec', 'bash', '-i'])
        self.assertIsNone(spawn.kwargs['cwd'])
        self.assertEqual(pty.writes, [])
        self.assertEqual(terminals.TerminalWidget._wsl_directory_args(
            ['-d', 'Debian', '--cd', '/old', 'bash'], '/new'),
            ['-d', 'Debian', '--cd', '/new', 'bash'])

    def test_live_cwd_change_never_types_into_foreground_program(self):
        widget = self.make()
        widget._pty = pty = FakePty()
        widget._running = True
        widget.set_working_directory("E:/O'Brien/[src]")
        self.assertEqual(widget._pending_cwd, "E:/O'Brien/[src]")
        self.assertEqual(pty.writes, [])

    def test_custom_ps_entry_is_preserved_and_none_environment_value_deletes(self):
        args = ['-NoExit', '-File', "C:/my scripts/init.ps1"]
        widget = self.make('Custom PS', 'pwsh.exe', args, family='powershell',
                           env={'REMOVE_ME': None})
        _, _, spawn = self.spawn(widget, {'PATH': 'fresh', 'REMOVE_ME': 'old'})
        self.assertEqual(spawn.args[0][1:], args)
        self.assertNotIn('REMOVE_ME', spawn.kwargs['env'])

    @unittest.skipUnless(os.name == 'nt', 'Windows backend selection')
    def test_windows_backend_is_selected_explicitly_and_override_wins(self):
        widget = self.make()
        with patch.object(terminals.sys, 'getwindowsversion', return_value=SimpleNamespace(build=26100)), \
             patch.dict(os.environ, {'PYWINPTY_BACKEND': '1'}):
            _, _, spawn = self.spawn(widget)
        self.assertEqual(spawn.kwargs['backend'], '0')
        # Model pywinpty's `backend or parent_environment`, then int(backend).
        self.assertEqual(int(spawn.kwargs['backend'] or '1'), 0)
        self.assertEqual(widget.get_terminal_metadata()['backend'], 'conpty')
        widget.stop()
        widget._accept_pty_start = True
        with patch.object(terminals.sys, 'getwindowsversion', return_value=SimpleNamespace(build=26100)):
            _, _, spawn = self.spawn(widget, {'PATH': 'fresh', 'PYWINPTY_BACKEND': '1'})
        self.assertEqual(spawn.kwargs['backend'], '1')
        self.assertEqual(widget.get_terminal_metadata()['backend'], 'winpty')

    def test_late_old_reader_does_not_render_complete_or_read_new_pty(self):
        widget = self.make()
        reading, release = threading.Event(), threading.Event()
        old = FakePty()
        def blocked_read(size):
            reading.set()
            release.wait(2)
            return 'PS E:/old> '
        old.read = blocked_read
        generation, stopped, credits = widget._begin_session()
        widget._pty, widget._running = old, True
        emitted, finished = [], []
        widget._session_output.connect(lambda *args: emitted.append(args),
                                       Qt.ConnectionType.DirectConnection)
        widget.direct_command_finished.connect(finished.append)
        worker = threading.Thread(target=widget._read_loop, args=(old, stopped, credits, generation))
        worker.start()
        try:
            self.assertTrue(reading.wait(1))
            widget.stop()
            widget._accept_pty_start = True
            _, _, new_credits = widget._begin_session()
            new = FakePty()
            widget._pty, widget._running = new, True
            release.set()
            worker.join(1)
            self.assertFalse(worker.is_alive())
            self.assertEqual(new.reads, 0)
            self.assertEqual(emitted, [])
            self.assertEqual(finished, [])
            self.assertIsNot(credits, new_credits)
            self.assertEqual(credits.pending, 0)
        finally:
            release.set()
            worker.join(2)

    def test_queued_output_and_ack_from_old_session_cannot_affect_new_session(self):
        widget = self.make()
        old_generation, _, old_credits = widget._begin_session()
        old_ticket = old_credits.reserve(3)
        widget.stop()
        widget._accept_pty_start = True
        new_generation, _, new_credits = widget._begin_session()
        widget._pty, widget._running = FakePty(), True
        new_ticket = new_credits.reserve(3)
        self.assertNotEqual(old_ticket, new_ticket)
        widget._is_collecting_output, widget._last_command = True, 'NEW_COMMAND'
        widget._render_session_output(old_generation, 'PS E:/old> ', old_ticket)
        widget._acknowledge_output(old_ticket)
        widget._bridge.renderData.emit.assert_not_called()
        self.assertEqual(widget._last_command, 'NEW_COMMAND')
        self.assertEqual(new_credits.pending, 3)
        widget._render_session_output(new_generation, 'new data', new_ticket)
        widget._bridge.renderData.emit.assert_called_once_with('new data', new_ticket)
        widget._acknowledge_output(new_ticket)
        self.assertEqual(new_credits.pending, 0)

    def test_reader_error_is_visible_and_live_pty_can_be_restarted(self):
        widget = self.make()
        generation, stopped, credits = widget._begin_session()
        pty = FakePty()
        widget._pty, widget._running = pty, True
        pty.read = Mock(side_effect=OSError('fake read failure'))
        widget._read_loop(pty, stopped, credits, generation)
        self.assertFalse(widget._running)
        self.assertTrue(stopped.is_set())
        self.assertIn('fake read failure', widget._bridge.writeData.emit.call_args.args[0])
        with patch.object(widget, '_init_pty') as initialize:
            widget.start()
        initialize.assert_called_once_with()

    def test_write_failure_returns_false_instead_of_success(self):
        widget = self.make()
        widget._pty = FakePty()
        widget._pty.write = Mock(side_effect=OSError('fake write failure'))
        self.assertFalse(widget.execute_command_directly('Write-Output OK'))
        self.assertFalse(widget._is_collecting_output)
        self.assertEqual(widget._last_command, '')

    def test_multiline_ps_uses_literal_path_without_reflection_and_cleans_script(self):
        widget = self.make()
        widget._pty = FakePty()
        with tempfile.TemporaryDirectory(prefix="worknode's session ") as root:
            original = tempfile.mkstemp
            with patch('tempfile.mkstemp', side_effect=lambda **kw: original(dir=root, **kw)):
                self.assertTrue(widget.execute_command_directly("Write-Output '中文'\nWrite-Output OK"))
            path = next(iter(widget._temporary_scripts))
            self.assertTrue(Path(path).read_bytes().startswith(b'\xef\xbb\xbf'))
            self.assertEqual(widget._pty.writes, ["& '" + path.replace("'", "''") + "'\r"])
            self.assertNotIn('GetReadLineOptions', widget._pty.writes[0])
            # Prompt-looking program output must not delete a running script.
            widget._render_session_output(widget._session_generation, 'PS E:/project> ', 0)
            self.assertTrue(Path(path).exists())
            widget.stop()
            self.assertFalse(Path(path).exists())

    def test_stop_does_not_remove_scripts_when_child_close_fails(self):
        widget = self.make()
        widget._pty = FakePty()
        widget._pty.close = Mock(side_effect=OSError('still running'))
        with patch.object(widget, '_cleanup_scripts') as cleanup:
            widget.stop()
        cleanup.assert_not_called()

    def test_multiline_wsl_script_uses_linux_path_and_posix_quoting(self):
        widget = self.make('Ubuntu', 'wsl.exe', family='wsl')
        widget._pty = FakePty()
        with tempfile.TemporaryDirectory(prefix="worknode's session ") as root:
            original = tempfile.mkstemp
            with patch('tempfile.mkstemp', side_effect=lambda **kw: original(dir=root, **kw)):
                self.assertTrue(widget.execute_command_directly('printf first\nprintf second'))
            path = next(iter(widget._temporary_scripts))
            self.assertEqual(shlex.split(widget._pty.writes[0].rstrip('\r')),
                             ['bash', widget._win_to_wsl_path(path)])
            widget.stop()

    def test_remote_stale_connect_callback_cannot_replace_new_session(self):
        widget = self.make_remote()
        callbacks = []
        def submit(fn, connected, failed):
            callbacks.append((connected, failed))
            return object()
        with patch.object(remote, 'run_cpu', side_effect=submit), \
             patch.object(terminals.threading, 'Thread'):
            widget._init_pty()
            widget.stop()
            widget.start()
            old = FakePty()
            callbacks[0][0](old)
            self.assertEqual(old.closed, 1)
            self.assertTrue(widget._connecting)
            callbacks[0][1]('stale failure')
            self.assertTrue(widget._connecting)
            current = FakePty()
            callbacks[1][0](current)
            self.assertIs(widget._pty, current)
            self.assertFalse(widget._connecting)
            self.assertEqual(current.sizes, [(24, 80)])
        self.assertEqual(widget.get_terminal_metadata()['buildNumber'], None)
        self.assertEqual(widget.get_terminal_metadata()['backend'], None)

    def test_remote_queue_rejects_whole_command_before_partial_write(self):
        pty = remote.AgentPty.__new__(remote.AgentPty)
        pty._input = queue.Queue(maxsize=2)
        pty._input_lock = threading.Lock()
        pty._closed = threading.Event()
        pty._input.put_nowait(b'existing')
        with self.assertRaises(BufferError):
            pty.write('x' * 8192)
        self.assertEqual(pty._input.qsize(), 1)
        self.assertEqual(pty._input.get_nowait(), b'existing')
        pty._closed.set()
        with self.assertRaises(EOFError):
            pty.write('ignored')

    def test_remote_raw_input_preserves_enter_escape_and_bracketed_paste(self):
        widget = self.make_remote()
        widget._pty = FakePty()
        values = ['\r', '\x1b[A', '\t', '\x1b[200~first\r\nsecond\x1b[201~']
        for value in values:
            widget._on_user_input(value)
        self.assertEqual(widget._pty.writes, values)

    def test_bridge_returns_serialized_metadata_without_a_webengine_page(self):
        widget = self.make()
        bridge = terminals._TerminalJsBridge(widget)
        self.assertEqual(json.loads(bridge.getOptions())['family'], 'powershell')


if __name__ == '__main__':
    unittest.main()
