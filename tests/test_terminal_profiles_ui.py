"""Profile selection and persistence without starting WebEngine or a shell."""
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from PyQt6.QtCore import QCoreApplication, Qt
QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
from PyQt6.QtWidgets import QApplication, QMainWindow, QStackedWidget, QWidget

from config import terminal_profiles as storage
from core.execution.flow_control import OutputCredits
from core.terminal.profiles import TerminalProfile
from ui.components.terminal_profiles_dialog import TerminalProfilesDialog
from ui.components.terminal_tabs import TerminalTabs
from ui.main_window import MainWindow


class TerminalProfileUITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.program = self.root / "shell.exe"
        self.program.touch()

    def window(self):
        window = QMainWindow()
        window._workspaces = {}
        window._active_key = "one"
        window._terminal_stack = QStackedWidget(window)
        window._terminal_profiles = []
        window._terminal_discovered = False
        window._terminal_discovery_pending = False
        window._terminal_discovery_again = False
        for name in ("_ensure_terminal_tabs", "_terminal_types", "_update_terminal_menus",
                     "_refresh_terminal_profiles", "_create_terminal", "_on_terminal_create_requested",
                     "_on_terminal_close_requested", "_ws_alive", "_active_workspace"):
            setattr(window, name, getattr(MainWindow, name).__get__(window))
        window._configure_terminal_profiles = Mock()
        window._open_terminal_link = Mock()
        self.addCleanup(window.deleteLater)
        return window

    def context(self, window, key):
        ctx = SimpleNamespace(key=key, terminal_tabs=None, terminal_seq=0,
                              panel=SimpleNamespace(_project=SimpleNamespace(local_path=str(self.root))),
                              editor_panel=None, terminals={}, remote_client=None)
        window._workspaces[key] = ctx
        return ctx

    def test_discovery_is_background_and_does_not_create_shells(self):
        window = self.window()
        one, two = self.context(window, "one"), self.context(window, "two")
        jobs = []
        def run(fn, done, failed):
            jobs.append((fn, done, failed))
            return Mock()
        profile = TerminalProfile("pwsh", "PowerShell 7", str(self.program), family="powershell")
        with patch("ui.main_window.run_cpu", side_effect=run), patch("ui.main_window.load_terminal_profiles", return_value=[]), patch("ui.main_window.TerminalWidget") as widget:
            window._ensure_terminal_tabs(one)
            window._ensure_terminal_tabs(two)
            self.assertEqual(len(jobs), 1)
            widget.assert_not_called()
            self.assertTrue(one.terminal_tabs._discovering)
            window._workspaces.pop("one")
            jobs[0][1]([profile])
            self.assertEqual(two.terminal_tabs._available_types, [("pwsh", "PowerShell 7")])
            self.assertFalse(two.terminal_tabs._discovering)
            self.assertEqual(two.terminal_tabs.count(), 0)

    def test_refresh_preserves_remote_terminal_and_retries_latest_config(self):
        window = self.window()
        ctx = self.context(window, "one")
        ctx.remote_client = SimpleNamespace(closed=False, hello={"capabilities": ["pty"]})
        jobs = []
        with patch("ui.main_window.run_cpu", side_effect=lambda fn, done, failed: jobs.append(done)), patch("ui.main_window.load_terminal_profiles", return_value=[]):
            window._ensure_terminal_tabs(ctx)
            window._refresh_terminal_profiles()
            jobs[0]([TerminalProfile("cmd", "Command Prompt", str(self.program))])
            self.assertEqual(len(jobs), 2)
            jobs[1]([])
            self.assertEqual(ctx.terminal_tabs._available_types, [("remote", "远程终端")])

    def test_custom_profile_argv_env_and_directory_reach_generic_widget(self):
        window = self.window()
        ctx = self.context(window, "one")
        ctx.editor_panel = SimpleNamespace(file_tree=SimpleNamespace(_root_path=str(self.root / "nested")))
        profile = TerminalProfile("custom-shell", "My shell", str(self.program), ("--login",), "generic", {"REMOVE": None})
        window._terminal_profiles = [profile]
        window._terminal_discovered = True
        widget = QWidget()
        widget.link_activated = Mock()
        widget.set_working_directory = Mock()
        with patch("ui.main_window.TerminalWidget", return_value=widget) as factory:
            window._on_terminal_create_requested(ctx, profile.key)
        factory.assert_called_once_with("My shell", str(self.program), ["--login"], family="generic", env={"REMOVE": None})
        widget.set_working_directory.assert_called_once_with(str(self.root / "nested"))
        self.assertEqual(ctx.terminal_tabs.count(), 1)

    def test_menu_refresh_and_configuration_work_without_available_shells(self):
        tabs = TerminalTabs()
        self.addCleanup(tabs.deleteLater)
        refreshed, configured = [], []
        tabs.terminal_refresh_requested.connect(lambda: refreshed.append(True))
        tabs.terminal_profiles_requested.connect(lambda: configured.append(True))
        tabs._rebuild_plus_menu()
        actions = tabs._plus_btn.menu().actions()
        self.assertFalse(actions[0].isEnabled())
        actions[-2].trigger()
        actions[-1].trigger()
        self.assertEqual((refreshed, configured), ([True], [True]))

    def test_dialog_retains_multiple_profiles_and_environment_removal(self):
        dialog = TerminalProfilesDialog([])
        self.addCleanup(dialog.deleteLater)
        dialog._add()
        dialog.name.setText("First")
        dialog.path.setText(str(self.program))
        dialog.args.setPlainText("--title\nhello world")
        dialog.env.setPlainText('{"REMOVE": null, "UNICODE": "中文"}')
        dialog._add()
        dialog.name.setText("Second")
        dialog.path.setText(str(self.program))
        dialog.list.setCurrentRow(0)
        self.assertEqual(dialog.name.text(), "First")
        dialog._save()
        self.assertEqual(dialog.result(), dialog.DialogCode.Accepted)
        self.assertEqual([p["display_name"] for p in dialog.profiles], ["First", "Second"])
        self.assertEqual(dialog.profiles[0]["args"], ["--title", "hello world"])
        self.assertEqual(dialog.profiles[0]["env"], {"REMOVE": None, "UNICODE": "中文"})

    def test_profile_store_survives_failed_replace(self):
        with patch.object(storage, "PROFILES_FILE", self.root / "profiles.json"):
            storage.save_terminal_profiles([{"display_name": "中文", "program": str(self.program)}])
            with patch.object(storage.os, "replace", side_effect=PermissionError("locked")):
                with self.assertRaises(PermissionError):
                    storage.save_terminal_profiles([])
            self.assertEqual(storage.load_terminal_profiles()[0]["display_name"], "中文")
            self.assertFalse(list(self.root.glob(".terminal-*")))

    def test_saving_does_not_erase_environment_of_unvisited_profile(self):
        dialog = TerminalProfilesDialog([
            {"key": "one", "display_name": "One", "program": str(self.program)},
            {"key": "two", "display_name": "Two", "program": str(self.program), "env": {"KEEP": "value"}},
        ])
        self.addCleanup(dialog.deleteLater)
        dialog._save()
        self.assertEqual(dialog.profiles[1]["env"], {"KEEP": "value"})

    def test_old_session_ack_cannot_release_new_session_output(self):
        first = OutputCredits(8)
        old = first.reserve(8)
        first.close()
        second = OutputCredits(8)
        new = second.reserve(8)
        self.assertNotEqual(old, new)
        second.acknowledge(old)
        self.assertEqual(second.pending, 8)
        second.acknowledge(new)
        self.assertEqual(second.pending, 0)


if __name__ == "__main__":
    unittest.main()
