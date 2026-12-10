"""Exercise real HWND icon binding, including recreation and queued deletion."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PyQt6.QtCore import Qt, QEvent
from PyQt6.QtWidgets import QApplication, QMainWindow, QWidget, QDialog
from main import _app_icon
from utils.windows_taskbar_icon import GCLP_HICON, GCLP_HICONSM, install_windows_taskbar_icon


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
        self.verify_class_icons(hwnd, dpi)

    def verify_class_icons(self, hwnd, dpi=None):
        """窗口类的图标也是我们的：任务栏问不到窗口图标（界面线程正忙）时退回用的就是它。"""
        dpi = dpi or self.binding.user32.GetDpiForWindow(hwnd) or 96
        for index, size in ((GCLP_HICON, 32), (GCLP_HICONSM, 16)):
            self.assertEqual(self.binding.user32.GetClassLongPtrW(hwnd, index), self.binding._icon(round(size * dpi / 96)))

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

    def test_class_icon_is_ours_before_any_window_shows(self):
        """安装时就把 Qt 顶层窗口类的图标换掉了：之后才建的窗口还没显示、还没轮到绑定，类图标已经是自己的。"""
        # 用来登记窗口类的探针窗口走的是 deleteLater，不会留下来
        self.app.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        self.app.processEvents()
        self.assertFalse(any(type(w) is QWidget and w.parent() is None and not w.isVisible()
                             for w in self.app.topLevelWidgets()))
        for kind in (QWidget, QMainWindow, QDialog):
            widget = kind()
            try:
                self.assertFalse(widget.isVisible())
                self.verify_class_icons(int(widget.winId()))
            finally:
                widget.deleteLater()
        self.app.sendPostedEvents(None, QEvent.Type.DeferredDelete)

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
