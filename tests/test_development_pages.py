"""Navigation and project lifecycle integration, with native widgets and fake services."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from types import SimpleNamespace
from contextlib import ExitStack
import unittest
from unittest.mock import Mock, patch

# Import the application module before QApplication, but never construct a WebEngine view.
from ui.main_window import MainWindow
from ui.components.nav_sidebar import PAGE_ORDER, NavSidebar
from PyQt6.QtGui import QCloseEvent
from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QApplication, QMainWindow, QWidget


class DevelopmentPageIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def shell(self):
        window = MainWindow.__new__(MainWindow)
        QMainWindow.__init__(window)
        self.addCleanup(window.deleteLater)
        window.device_manager_panel = Mock()
        window.development_assistants_panel = Mock()
        window.work_products_panel = Mock()
        window._workspaces = {}
        window._active_key = None
        return window

    def test_navigation_actions_match_sidebar_page_order(self):
        window = self.shell()
        window._page_actions = {}
        window.switch_page = Mock()
        MainWindow._build_page_actions(window)
        sidebar = NavSidebar()
        self.addCleanup(sidebar.deleteLater)
        keys = ['start', 'products', 'repos', 'skills', 'devices', 'assistants', 'skill_settings']
        self.assertEqual(len(keys), sidebar.menu_list.count())
        self.assertEqual(PAGE_ORDER[4:6], ['devices', 'assistants'])
        for index, key in enumerate(keys):
            window._page_actions[key].trigger()
            window.switch_page.assert_called_with(index)

    def test_real_host_builds_and_navigates_new_pages_without_constructing_webengine(self):
        class FakeExistingPage(QWidget):
            open_project_requested = pyqtSignal(str)
            log_signal = pyqtSignal(str)
            def __init__(self, *args, **kwargs):
                super().__init__()
            def show_help(self):
                pass
            def refresh(self):
                pass
        with ExitStack() as stack:
            for name in ('ProjectPickerPage', 'WorkProductsPanel', 'RepoManagerPanel', 'SkillManagerPanel', 'SettingsPanel'):
                stack.enter_context(patch('ui.main_window.' + name, FakeExistingPage))
            stack.enter_context(patch('ui.main_window.DesktopToast'))
            stack.enter_context(patch.object(MainWindow, '_load_layout'))
            window = MainWindow()
        self.addCleanup(window.deleteLater)
        self.addCleanup(window.device_manager_panel.shutdown)
        self.addCleanup(window.development_assistants_panel.shutdown)
        self.assertEqual(window.stacked_widget.count(), 7)
        self.assertIs(window.stacked_widget.widget(4), window.device_manager_panel)
        self.assertIs(window.stacked_widget.widget(5), window.development_assistants_panel)
        window.device_manager_panel.status_changed.emit('已连接：测试设备 · HDC 命令通道正常')
        self.assertIn('HDC 命令通道正常', window.device_status.toolTip())
        with patch.object(window.device_manager_panel, 'on_show') as show:
            window._page_actions['devices'].trigger()
            self.assertIs(window.stacked_widget.currentWidget(), window.device_manager_panel)
            show.assert_called_once()
        window._page_actions['assistants'].trigger()
        self.assertIs(window.stacked_widget.currentWidget(), window.development_assistants_panel)
        self.assertEqual(window.development_assistants_panel._widgets, {})
        self.assertIn('profiler', window.development_assistants_panel.cards)
        window._page_actions['devices'].trigger()
        with patch('ui.components.device_compare_page.DeviceComparePage.on_show'):
            comparison = window.device_manager_panel.open_comparison()
        comparison.router.enabled = True
        window._page_actions['assistants'].trigger()
        self.assertFalse(comparison.router.enabled)

    def test_activate_routes_actual_project_to_both_pages_without_starting_any_operation(self):
        window = self.shell()
        ctx = SimpleNamespace(key='project-key', lightweight=False, ai_output=QWidget(),
                              log_output=QWidget(), ai_out_project_dir='E:/project')
        window._workspaces = {ctx.key: ctx}
        window._ai_output_stack = Mock()
        window._log_stack = Mock()
        window._terminal_stack = Mock()
        window._ensure_terminal_tabs = Mock(return_value=object())
        window._ensure_editor = Mock()
        window._sync_code_dev_actions = Mock()
        MainWindow.activate_workspace(window, ctx.key)
        window.device_manager_panel.set_workspace.assert_called_once_with('E:/project')
        window.development_assistants_panel.set_workspace.assert_called_once_with('E:/project')
        window.work_products_panel.set_workspace.assert_called_once_with('E:/project')
        self.assertEqual(window.device_manager_panel.method_calls, [('set_workspace', ('E:/project',), {})])
        MainWindow.activate_workspace(window, 'missing')
        self.assertEqual(window.device_manager_panel.set_workspace.call_count, 1)

    def test_background_project_close_notifies_both_pages_of_original_owner(self):
        window = self.shell()
        ctx = SimpleNamespace(key='closing', ai_out_project_dir='E:/closed', log_output=Mock(),
            ai_output=Mock(), terminals={}, terminal_tabs=None, panel=None, tab_view=None, deleteLater=Mock())
        window._workspaces[ctx.key] = ctx
        window._active_key = 'other'
        window._ai_output_stack = Mock()
        window._log_stack = Mock()
        window._on_output_area_context_changed = Mock()
        window._sync_code_dev_actions = Mock()
        MainWindow._close_workspace(window, ctx)
        window.device_manager_panel.close_workspace.assert_called_once_with('E:/closed')
        window.development_assistants_panel.close_workspace.assert_called_once_with('E:/closed')
        window.work_products_panel.close_workspace.assert_called_once_with('E:/closed')
        self.assertNotIn('closing', window._workspaces)

    def test_quit_after_editor_veto_keeps_tools_and_accepted_quit_shuts_down_tools(self):
        window = self.shell()
        editor = Mock()
        editor.confirm_close.return_value = False
        ctx = SimpleNamespace(editor_panel=editor, log_output=None, terminals={})
        window._workspaces = {'one': ctx}
        window._save_startup_project = Mock()
        window._save_layout = Mock()
        event = QCloseEvent()
        MainWindow.closeEvent(window, event)
        self.assertFalse(event.isAccepted())
        window.device_manager_panel.shutdown.assert_not_called()
        editor.confirm_close.return_value = True
        with patch('ui.main_window.stop_claude'):
            MainWindow.closeEvent(window, QCloseEvent())
        window.device_manager_panel.shutdown.assert_called_once()
        window.development_assistants_panel.shutdown.assert_called_once()

    def test_quit_waits_for_mp4_finalization_before_saving_and_exiting(self):
        window = self.shell()
        window._save_startup_project = Mock()
        window._save_layout = Mock()
        window.device_manager_panel.shutdown.side_effect = [False, True]
        with patch('ui.main_window.QTimer.singleShot') as schedule, patch('ui.main_window.stop_claude'):
            event = QCloseEvent()
            MainWindow.closeEvent(window, event)
            self.assertFalse(event.isAccepted())
            window._save_startup_project.assert_not_called()
            schedule.assert_called_once_with(100, window.close)
            event = QCloseEvent()
            MainWindow.closeEvent(window, event)
            self.assertTrue(event.isAccepted())
            window._save_startup_project.assert_called_once()


if __name__ == '__main__':
    unittest.main()
