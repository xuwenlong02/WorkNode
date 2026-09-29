"""Exercise real HWND icon binding, including recreation and queued deletion."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PyQt6.QtCore import Qt, QEvent
from PyQt6.QtWidgets import QApplication, QWidget, QDialog
from main import _app_icon
from utils.windows_taskbar_icon import install_windows_taskbar_icon


@unittest.skipUnless(sys.platform == 'win32', 'Native Windows test')
class TaskbarIconTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setWindowIcon(_app_icon())
        cls.binding = install_windows_taskbar_icon(
            cls.app, Path(__file__).resolve().parents[1] / 'assets/icon.ico')

    def verify_native_icons(self, widget):
        self.app.processEvents()
        hwnd = int(widget.effectiveWinId())
        dpi = self.binding.user32.GetDpiForWindow(hwnd) or 96
        for kind, size in ((0, 16), (1, 32)):
            actual = self.binding.user32.SendMessageW(hwnd, 0x7F, kind, 0)
            self.assertEqual(actual, self.binding._icon(round(size * dpi / 96)))

    def test_show_minimize_restore_recreate(self):
        window = QWidget()
        self.binding.watch(window)
        window.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        window.move(-10000, -10000)
        try:
            window.show()
            self.verify_native_icons(window)
            window.showMinimized()
            self.verify_native_icons(window)
            window.showNormal()
            self.verify_native_icons(window)
            window.hide()
            window.destroy()
            window.show()
            self.verify_native_icons(window)
        finally:
            window.close()

    def test_independent_dialog_and_deleted_pending_window(self):
        dialog = QDialog()
        self.binding.watch(dialog)
        dialog.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        dialog.move(-10000, -10000)
        dialog.show()
        self.verify_native_icons(dialog)
        dialog.close()
        disposable = QWidget()
        disposable.show()
        disposable.deleteLater()
        self.app.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        self.app.processEvents()


if __name__ == '__main__':
    unittest.main(verbosity=2)
