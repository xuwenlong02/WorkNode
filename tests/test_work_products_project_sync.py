"""Start-work tabs own the preferred project; manual browsing remains available."""
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from ui.main_window import MainWindow
from ui.workbench_plugins import PluginPage
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication, QMainWindow, QTabWidget, QWidget

from tests.test_work_products_files import FakePreview, synchronous_document_scan
from ui.work_products.panel import WorkProductsPanel


class WorkProductsProjectSyncTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.workspace = self.root / 'workspace'
        self.projects = {}
        for name in ('alpha', 'beta', 'manual'):
            project = self.workspace / name
            project.mkdir(parents=True)
            (project / 'README.md').write_text('# ' + name, encoding='utf-8')
            self.projects[name] = str(project)
        self.settings = SimpleNamespace(workspace_dir=str(self.workspace))
        for name, replacement in (
            ('ui.work_products.doc_page.MarkdownPreview', FakePreview),
            ('ui.work_products.artifacts_page.MarkdownPreview', FakePreview),
            ('ui.pr_review_panel.MarkdownPreview', FakePreview),
            ('ui.work_products.doc_page.run_cpu', lambda *a: None),
            ('ui.work_products.pr_loader.PrLoader.start', lambda *a: None),
            ('ui.work_products.document_loader.run_cpu', synchronous_document_scan),
        ):
            mocked = patch(name, replacement)
            mocked.start()
            self.addCleanup(mocked.stop)
        for mocked in (
            patch('ui.work_products.panel.load_settings', return_value=self.settings),
            patch('ui.work_products.panel.project_entries', return_value=list(self.projects)),
        ):
            mocked.start()
            self.addCleanup(mocked.stop)
        self.panel = WorkProductsPanel()
        self.addCleanup(self.panel.close)

    def choose(self, name):
        self.panel.project_combo.setCurrentIndex(self.panel.project_combo.findData(self.projects[name]))

    def shell(self):
        window = MainWindow.__new__(MainWindow)
        QMainWindow.__init__(window)
        self.addCleanup(window.deleteLater)
        # Exercise the shared panel's workspace callbacks independently of the
        # per-tab products entry, which has its own integration test.
        host = PluginPage(None, SimpleNamespace(name='工作产出'), window)
        self.addCleanup(host.deleteLater)
        host.page = self.panel
        self.panel.on_workspace_deactivated = lambda: self.panel.set_workspace('')
        window._plugin_pages = {'test-panel': host}
        window.file_browser = Mock()
        window._workspaces = {}
        window._active_key = None
        window._ai_output_stack = Mock()
        window._log_stack = Mock()
        window._terminal_stack = Mock()
        window._ensure_terminal_tabs = Mock(return_value=QWidget(window))
        window._ensure_editor = Mock()
        window._sync_code_dev_actions = Mock()
        window.project_tabs = QTabWidget(window)
        window.project_tabs.addTab(QWidget(), '首页')
        window.project_tabs.currentChanged.connect(window._on_tab_changed)
        return window

    def add_tab(self, window, path):
        widget = QWidget()
        widget._workspace = SimpleNamespace(key=path, lightweight=False, ai_out_project_dir=path,
                                             ai_output=QWidget(), log_output=QWidget())
        window._workspaces[path] = widget._workspace
        return window.project_tabs.addTab(widget, Path(path).name)

    def assert_project(self, path):
        self.assertEqual(self.panel.project_combo.currentData(), path)
        self.assertEqual(self.panel._current_project_dir, path)
        for page in self.panel._pages.values():
            document = getattr(page, 'doc_page', page)
            self.assertEqual(document._project_dir, path)
            self.assertEqual(document.directory_picker.refresh(), (path,))
            entries = {document.file_list.item(row).data(Qt.ItemDataRole.UserRole)
                       for row in range(document.file_list.count())}
            self.assertEqual(entries, {str(Path(path) / 'README.md')})

    def test_real_tab_changes_follow_current_project_and_home_returns_to_manual_choice(self):
        window = self.shell()
        alpha = self.add_tab(window, self.projects['alpha'])
        beta = self.add_tab(window, self.projects['beta'])
        self.panel.on_show()
        self.choose('manual')
        for kind in ('requirements', 'design', 'artifacts'):
            self.panel._enter_page(kind)
        window.project_tabs.setCurrentIndex(alpha)
        self.assert_project(self.projects['alpha'])
        window.project_tabs.setCurrentIndex(beta)
        self.assert_project(self.projects['beta'])
        self.panel.on_show()
        self.assert_project(self.projects['beta'])
        window.project_tabs.setCurrentIndex(0)
        self.assert_project(self.projects['manual'])
        # The home tab deliberately keeps the old Dock workspace, so using
        # MainWindow._active_key as the preferred project would be incorrect.
        self.assertEqual(window._active_key, self.projects['beta'])

    def test_on_show_and_refresh_prioritize_start_work_but_manual_browsing_does_not_change_tabs(self):
        window = self.shell()
        beta = self.add_tab(window, self.projects['beta'])
        window.project_tabs.setCurrentIndex(beta)
        self.choose('manual')
        self.assert_project(self.projects['manual'])
        self.assertEqual(window.project_tabs.currentIndex(), beta)
        self.assertEqual(window._active_key, self.projects['beta'])
        self.panel.on_show()
        self.assert_project(self.projects['beta'])
        self.choose('manual')
        self.panel._load_projects()
        self.assert_project(self.projects['beta'])
        self.panel.set_workspace('')
        self.assert_project(self.projects['manual'])

    def test_opened_unregistered_same_named_project_is_available_without_registry_writes(self):
        external = self.root / 'external/beta'
        external.mkdir(parents=True)
        (external / 'README.md').write_text('# External', encoding='utf-8')
        with patch('core.project.project_registry.register_project_dir') as register:
            self.panel.set_workspace(str(external))
            self.panel._enter_page('requirements')
            self.assert_project(str(external))
            self.assertEqual(self.panel.project_combo.count(), 4)
            self.assertIn(str(external), self.panel.project_combo.currentText())
            local = self.panel.project_combo.findData(self.projects['beta'])
            self.assertIn(self.projects['beta'], self.panel.project_combo.itemText(local))
            register.assert_not_called()

    def test_open_project_is_usable_without_workspace_configuration_or_registry_entries(self):
        self.settings.workspace_dir = ''
        with patch('ui.work_products.panel.project_entries', return_value=[]):
            self.panel.set_workspace(self.projects['beta'])
            self.panel._enter_page('requirements')
            self.assert_project(self.projects['beta'])
            self.assertEqual(self.panel.status_label.text(), '需求概要设计：1 篇文档')
            self.panel.on_show()
            self.assertEqual(self.panel.status_label.text(), '共 1 个项目')

    def test_no_current_project_keeps_manual_choice_on_show_and_automatic_selection_is_not_manual(self):
        self.panel.on_show()
        self.assertEqual(self.panel._user_project_dir, '')
        self.choose('manual')
        self.panel.on_show()
        self.assert_project(self.projects['manual'])
        self.panel.set_workspace(self.projects['alpha'])
        self.assertEqual(self.panel._user_project_dir, self.projects['manual'])
        self.panel.set_workspace('')
        self.assert_project(self.projects['manual'])

    def test_choosing_already_selected_project_still_records_manual_preference(self):
        self.panel.set_workspace(self.projects['alpha'])
        self.panel.project_combo.activated.emit(self.panel.project_combo.currentIndex())
        self.panel.set_workspace(self.projects['beta'])
        self.panel.set_workspace('')
        self.assert_project(self.projects['alpha'])

    def test_both_document_pages_open_configuration_for_their_selected_project(self):
        window = self.shell()
        self.panel._main_window = window
        pages = [self.panel._ensure_page(kind) for kind in ('requirements', 'design')]
        for page in pages:
            self.assertFalse(page.btn_ai_config.isEnabled())
        self.panel.set_workspace(self.projects['alpha'])
        with patch.object(window, 'open_project_ai_config') as open_config:
            for name in ('alpha', 'manual', 'beta'):
                self.choose(name)
                for page in pages:
                    self.assertTrue(page.btn_ai_config.isEnabled())
                    with patch.object(page, '_sync_ai_choices') as sync:
                        page.btn_ai_config.click()
                        open_config.assert_called_with(self.projects[name], parent=page)
                        sync.assert_called_once()
        with patch('ui.work_products.panel.project_entries', return_value=[]):
            self.panel._workspace_dir = self.panel._user_project_dir = ''
            self.panel._load_projects()
        for page in pages:
            self.assertFalse(page.btn_ai_config.isEnabled())

    def test_configuration_routes_to_matching_workspace_or_selected_unopened_project(self):
        window = self.shell()
        active = Mock()
        selected = Mock()
        window._workspaces = {
            os.path.normcase(self.projects['alpha']): SimpleNamespace(panel=active),
            os.path.normcase(self.projects['beta']): SimpleNamespace(panel=selected),
        }
        window._active_key = os.path.normcase(self.projects['alpha'])
        for options in ({}, {'initial_page': '项目配置'}):
            with self.subTest(options=options), \
                    patch('ui.ai_config_dialog.AIConfigDialog') as dialog_type, \
                    patch('core.ai_module.main_sessions.clear_main_sessions') as clear:
                selected.reset_mock()
                initial_page = options.get('initial_page', '')
                window.open_project_ai_config(self.projects['beta'], parent=self.panel, **options)
                selected.open_ai_config.assert_called_once_with(initial_page=initial_page)
                active.open_ai_config.assert_not_called()
                dialog_type.assert_not_called()
                window.open_project_ai_config(self.projects['manual'], parent=self.panel, **options)
                dialog_type.assert_called_once_with(self.projects['manual'], parent=self.panel, initial_page=initial_page)
                dialog_type.return_value.exec.assert_called_once()
                dialog_type.return_value.deleteLater.assert_called_once()
                restart = dialog_type.return_value.restart_session_requested.connect.call_args.args[0]
                restart()
                clear.assert_called_once_with(self.projects['manual'])
        self.assertEqual(window._active_key, os.path.normcase(self.projects['alpha']))

    def test_background_close_does_not_clear_new_project_and_last_tab_close_uses_manual_fallback(self):
        window = self.shell()
        alpha = self.add_tab(window, self.projects['alpha'])
        beta = self.add_tab(window, self.projects['beta'])
        self.panel.on_show()
        self.choose('manual')
        window.project_tabs.setCurrentIndex(beta)
        window.project_tabs.removeTab(beta)
        self.panel.close_workspace(self.projects['beta'])
        self.assert_project(self.projects['alpha'])
        window.project_tabs.removeTab(alpha)
        self.panel.close_workspace(self.projects['alpha'])
        self.assert_project(self.projects['manual'])

    def test_late_scan_from_previous_tab_cannot_overwrite_the_new_current_project(self):
        window = self.shell()
        alpha = self.add_tab(window, self.projects['alpha'])
        beta = self.add_tab(window, self.projects['beta'])
        self.panel._enter_page('requirements')
        page = self.panel._pages['requirements']
        pending = []
        with patch('ui.work_products.document_loader.run_cpu',
                   side_effect=lambda fn, ready, failed: pending.append((fn, ready, failed)) or object()):
            window.project_tabs.setCurrentIndex(alpha)
            window.project_tabs.setCurrentIndex(beta)
            pending[1][1](pending[1][0]())
            page.file_list.setCurrentRow(0)
            pending[0][1](pending[0][0]())
            pending[0][2]('old failure')
        self.assert_project(self.projects['beta'])
        self.assertEqual(page.preview.text, '# beta')


if __name__ == '__main__':
    unittest.main()
