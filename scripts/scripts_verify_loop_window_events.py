"""Queued WebChannel delivery and native dialog icons, without Chromium."""
import tempfile
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ui.widgets.markdown_preview import _JsBridge  # WebEngine import must precede QApplication.
from scripts_verify_loop_plugin import app, QWidget, LoopController
from PyQt6.QtCore import Qt
from main import _app_icon


class WindowEventsTests(unittest.TestCase):
    def test_browser_signal_returns_before_dialog_creation(self):
        with tempfile.TemporaryDirectory() as directory:
            panel = QWidget()
            panel._project = SimpleNamespace(local_path=directory)
            panel.editor = SimpleNamespace()
            controller = LoopController(panel)
            bridge = _JsBridge()
            bridge.loop_action_requested.connect(controller.action, Qt.ConnectionType.QueuedConnection)
            with patch.object(controller, 'show_status') as show:
                bridge.onLoopAction('a'*24, 'status')
                show.assert_not_called()
                app.processEvents()
                show.assert_called_once_with(Path(directory).resolve(), 'a'*24)
            panel.close()

    def test_dialog_icon_without_global_native_handle_filter(self):
        with tempfile.TemporaryDirectory() as directory:
            icon = _app_icon()
            self.assertFalse(icon.isNull())
            panel = QWidget()
            panel.setWindowIcon(icon)
            panel.editor = SimpleNamespace()
            controller = LoopController(panel)
            controller.show_status(Path(directory), 'a'*24)
            dialog = controller.dialogs[-1]
            self.assertFalse(dialog.windowIcon().pixmap(32,32).isNull())
            dialog.hide();dialog.show();app.processEvents()
            self.assertFalse(dialog.windowIcon().pixmap(16,16).isNull())
            dialog.close();panel.close()


if __name__ == '__main__':
    unittest.main()
