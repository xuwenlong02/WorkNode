"""Window mode must be applied after saved Dock state, including fallback paths."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from pathlib import Path
import tempfile
import unittest

from ui.main_window import MainWindow  # WebEngine import precedes QApplication.
from PyQt6.QtCore import QSettings, Qt
from PyQt6.QtWidgets import QApplication, QMainWindow
from ui.window_placement import save_window_geometry, restore_window_geometry


class WindowPlacementTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.settings = QSettings(str(Path(temporary.name) / 'layout.ini'), QSettings.Format.IniFormat)
        self.window = QMainWindow()
        self.window.resize(900, 650)
        self.addCleanup(self.window.deleteLater)

    def test_maximization_never_precedes_restored_or_default_dock_layout(self):
        for has_saved_state in (False, True):
            with self.subTest(has_saved_state=has_saved_state):
                self.window.setWindowState(Qt.WindowState.WindowNoState)
                geometry = self.window.saveGeometry()
                self.settings.setValue('geometry', geometry)
                self.settings.setValue('layout_maximized', 'true')
                self.settings.setValue('state', b'dock-state' if has_saved_state else b'')
                self.window._layout_settings = lambda: self.settings
                calls = []
                def restore_docks(settings):
                    self.assertIs(settings, self.settings)
                    # This is the native first-show crash precondition.
                    self.assertFalse(self.window.isMaximized())
                    calls.append('docks')
                self.window._restore_dock_layout = restore_docks
                MainWindow._load_layout(self.window)
                self.assertEqual(calls, ['docks'])
                self.assertTrue(self.window.isMaximized())
                self.assertEqual(self.settings.value('geometry'), geometry)

    def test_rejected_maximized_geometry_still_applies_preference_after_docks(self):
        self.window.setWindowState(Qt.WindowState.WindowMaximized)
        geometry = self.window.saveGeometry()
        self.window.setWindowState(Qt.WindowState.WindowNoState)
        self.settings.setValue('geometry', geometry)
        self.settings.setValue('layout_maximized', 'false')
        self.window._layout_settings = lambda: self.settings
        calls = []
        def restore_docks(_):
            self.assertFalse(self.window.isMaximized())
            calls.append('docks')
        self.window._restore_dock_layout = restore_docks
        MainWindow._load_layout(self.window)
        self.assertEqual(calls, ['docks'])
        self.assertTrue(self.window.isMaximized())

    def test_false_string_keeps_normal_geometry_and_maximized_save_keeps_last_normal_blob(self):
        save_window_geometry(self.window, self.settings)
        normal = self.settings.value('geometry')
        self.window.setWindowState(Qt.WindowState.WindowMaximized)
        save_window_geometry(self.window, self.settings)
        self.assertEqual(self.settings.value('geometry'), normal)
        self.settings.setValue('layout_maximized', 'false')
        self.window.setWindowState(Qt.WindowState.WindowNoState)
        self.assertFalse(restore_window_geometry(self.window, self.settings))
        self.assertFalse(self.window.isMaximized())


if __name__ == '__main__':
    unittest.main()
