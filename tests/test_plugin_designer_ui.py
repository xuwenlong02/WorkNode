"""Native-widget round trip: author, debug, install, navigate, disable and uninstall."""
import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from ui.main_window import MainWindow
from ui.components.project_work_tab import ProjectWorkTab, VIEW_TASK, VIEW_CODE
from ui.workbench_plugins import PluginRuntime, ProjectPluginBar
from ui.components.ai_extensions import AIExtensions
from core.workbench_plugins import PluginRegistry
from core.workbench_plugins.authoring import template, write_bundle
from core.ai_module.ai_config import AIProjectConfig
from PyQt6.QtCore import QCoreApplication, QEvent, Qt, pyqtSignal
from PyQt6.QtWidgets import QApplication, QHBoxLayout, QLabel, QPushButton, QScrollBar, QVBoxLayout, QWidget


class NativePage(QWidget):
    open_project_requested = pyqtSignal(str)
    def __init__(self, *args, **kwargs):
        super().__init__()
    def refresh(self):
        pass


class PluginDesignerUITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if QApplication.instance() is None:
            QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
        cls.app = QApplication.instance() or QApplication(['plugin-designer-test'])

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)
        self.registry = PluginRegistry(self.folder / 'plugins', self.folder / 'mcp', self.folder / 'lessons')
        self.runtime = PluginRuntime(registry=self.registry)
        with patch('ui.main_window.PluginRuntime', return_value=self.runtime), \
                patch('ui.main_window.ProjectPickerPage', NativePage), \
                patch('ui.main_window.SettingsPanel', NativePage), \
                patch('ui.main_window.DesktopToast'), patch.object(MainWindow, '_load_layout'):
            self.window = MainWindow()
        self.designer = self.window.plugin_designer
        self.state_patch = patch('ui.plugin_designer.state_dir', return_value=self.folder / 'state')
        self.state_patch.start()
        self.addCleanup(self.state_patch.stop)

    def tearDown(self):
        self.runtime.poll.stop()
        self.runtime.timer.stop()
        self.window.deleteLater()
        self.runtime.deleteLater()
        # Flush only native-widget deletion before temporary package roots disappear.
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)

    def keys(self):
        return [self.window.menu_list.item(i).text() for i in range(self.window.menu_list.count())]

    def test_navigation_plugin_round_trip_uses_same_interactive_factory_and_preserves_page_keys(self):
        self.assertEqual(self.keys(), ['工作台', '文件浏览', '插件设计', '设置'])
        self.designer._set_bundle(template('navigation', 'my-page', '我的页面'))
        self.designer.debug()
        self.assertIsNotNone(self.designer.preview, self.designer.status.text())
        button = self.designer.preview.findChild(QPushButton)
        button.click()
        self.assertIn('运行完成', self.designer.preview.findChild(QLabel).text())
        self.designer.install_draft()
        self.assertEqual(self.keys(), ['工作台', '文件浏览', '插件设计', '我的页面', '设置'])
        self.window.switch_page_key('my-page')
        page = self.window._plugin_pages['my-page']
        self.assertIsNotNone(page.page)
        page.page.findChild(QPushButton).click()
        self.assertIn('运行完成', page.page.findChild(QLabel).text())
        self.window._page_actions['settings'].trigger()
        self.assertIs(self.window.stacked_widget.currentWidget(), self.window.settings_panel)
        self.registry.enable('my-page', False)
        self.runtime.reload()
        self.assertEqual(self.keys(), ['工作台', '文件浏览', '插件设计', '设置'])
        self.window._page_actions['settings'].trigger()
        self.assertIs(self.window.stacked_widget.currentWidget(), self.window.settings_panel)
        archive = self.registry.remove('my-page')
        self.runtime.reload()
        self.assertTrue((archive / 'plugin.py').is_file())

    def test_action_bar_keeps_running_unrelated_widgets_when_another_plugin_changes(self):
        folder, _ = write_bundle(json.dumps(template('project_action', 'my-button')), self.folder / 'drafts')
        self.registry.install(folder)
        self.runtime.reload()
        panel = QWidget()
        panel._main_window = self.window
        panel._project = SimpleNamespace(local_path=str(self.folder))
        bar = ProjectPluginBar(panel)
        self.addCleanup(panel.deleteLater)
        self.assertEqual(len(bar.widgets), 1)
        original = bar.widgets[0]
        self.registry.install(write_bundle(json.dumps(template('navigation', 'other')), self.folder / 'drafts')[0])
        self.runtime.reload()
        self.assertIs(bar.widgets[0], original)
        self.registry.enable('my-button', False)
        self.runtime.reload()
        self.assertEqual(bar.widgets, [])

    def test_project_title_yields_to_inline_actions_when_space_is_tight(self):
        from ui.start_work import StartWorkPanel
        source = Path(__file__).resolve().parents[1] / 'externals/plugins/workbench'
        for name in ('device-mirror', 'products'):
            self.registry.install(source / name)
        self.runtime.reload()
        # Exercise the real header without constructing a WebEngine editor.
        panel = StartWorkPanel.__new__(StartWorkPanel)
        QWidget.__init__(panel)
        panel._main_window = self.window
        panel._project = SimpleNamespace(local_path=str(self.folder))
        panel._bound_project_name = '跨平台应用开发项目' * 8
        panel.project_header = panel._build_project_header()
        tab = ProjectWorkTab(panel, self.window)
        tab.setWindowFlag(Qt.WindowType.Window)
        tab.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
        tab.show()
        bar = panel.project_plugins
        mirror = bar.row.itemAt(0).widget()
        label = panel.project_label
        self.assertFalse(bar.findChildren(QScrollBar))
        self.assertEqual(label.toolTip(), '📁 ' + panel._bound_project_name)
        caption = 'Screen mirroring'
        narrow = panel.project_header.minimumSizeHint().width() + mirror.fontMetrics().horizontalAdvance(caption)
        tab.resize(narrow, 160)
        left = panel.update_repo_btn.x()
        self.assertIn('…', label.text())
        mirror.setText(caption)
        # Flush the nested layouts without running timers from other project pages.
        bar.row.activate()
        panel.project_header.layout().activate()
        self.assertLess(panel.update_repo_btn.x(), left)
        self.assertGreaterEqual(mirror.width(), mirror.sizeHint().width())
        self.assertTrue(bar.rect().contains(mirror.geometry()))
        self.assertLess(bar.geometry().right(), tab._switch_btn.x())
        tab.resize(narrow + label.fontMetrics().horizontalAdvance(label.toolTip()), 160)
        self.assertEqual(label.text(), label.toolTip())

    def test_products_is_a_lazy_project_view_after_files_and_follows_its_own_tab(self):
        from ui.work_products import WorkProductsPanel
        from ui.work_products.panel import PAGE_DEFS
        source = Path(__file__).resolve().parents[1] / 'externals/plugins/workbench/products'
        self.registry.install(source)
        self.runtime.reload()
        self.assertNotIn('工作产出', self.keys())
        self.enterContext(patch('ui.work_products.panel.project_entries', return_value=[]))

        def project(name):
            path = self.folder / name
            path.mkdir()
            panel = QWidget()
            panel._main_window = self.window
            panel._project = SimpleNamespace(local_path=str(path))
            panel.project_header = QWidget(panel)
            header = QHBoxLayout(panel.project_header)
            panel.project_plugins = ProjectPluginBar(panel)
            header.addWidget(panel.project_plugins)
            tab = ProjectWorkTab(panel)
            self.addCleanup(tab.deleteLater)
            button = header.itemAt(header.indexOf(tab._switch_btn) + 1).widget()
            self.assertIn('文件', tab._switch_btn.text())
            self.assertIn('工作产出', button.text())
            self.assertEqual(button.property('worknodePluginId'), 'products')
            self.assertFalse(tab.findChildren(WorkProductsPanel))
            button.click()
            page = tab.findChild(WorkProductsPanel)
            self.assertIsNotNone(page)
            self.assertTrue(button.isChecked())
            self.assertEqual(page._current_project_dir, str(path))
            self.assertEqual(len(page.cards), len(PAGE_DEFS))
            self.assertNotIn('excel', page._pages)
            return tab, button, page

        first, first_button, a = project('first')
        second, second_button, b = project('second')
        self.assertIsNot(a, b)
        first_button.click()
        self.assertEqual(first.view(), VIEW_TASK)
        first.set_editor(QWidget())
        first._switch_btn.click()
        self.assertEqual(first.view(), VIEW_CODE)
        first_button.click()
        self.assertIs(first.findChild(WorkProductsPanel), a)
        self.assertEqual(first.view(), 'plugin:products')
        first_button.click()
        self.assertEqual(first.view(), VIEW_CODE)
        self.assertTrue(second_button.isChecked())
        ctx = SimpleNamespace(panel=first.task_widget(), ai_out_project_dir=str(self.folder / 'first'))
        with patch.object(a.output_sync, 'note_run') as notify, patch.object(b.output_sync, 'note_run') as other:
            self.window._note_output_sync(ctx, SimpleNamespace(changed_files=['example.py'], label='任务'))
            notify.assert_called_once_with(ctx.ai_out_project_dir, ['example.py'])
            other.assert_not_called()
        self.registry.enable('products', False)
        self.runtime.reload()
        self.assertEqual(second.view(), VIEW_TASK)
        self.assertEqual(first.view(), VIEW_CODE)
        self.assertEqual(second.task_widget().project_plugins.widgets, [])
        self.registry.enable('products', True)
        self.runtime.reload()
        self.assertEqual(len(second.task_widget().project_plugins.widgets), 1)

    def test_ai_configuration_widget_loads_and_collects_through_the_same_contract(self):
        self.registry.install(write_bundle(json.dumps(template('ai_tool', 'my-tools')), self.folder / 'drafts')[0])
        dialog = QWidget()
        dialog._project_dir = str(self.folder)
        dialog._hook_dirty = Mock()
        self.addCleanup(dialog.deleteLater)
        layout = QVBoxLayout(dialog)
        with patch('core.workbench_plugins.PluginRegistry', return_value=self.registry), \
                patch('ui.components.ai_extensions.manifests', return_value={}):
            extensions = AIExtensions(dialog, layout)
        config = AIProjectConfig()
        extensions.load(config)
        extensions.panels['my-tools'].page.enabled.setChecked(True)
        extensions.collect(config)
        self.assertTrue(config.extensions['my-tools']['enabled'])
        self.assertTrue(extensions.shutdown())

    def test_ai_run_is_readonly_and_does_not_overwrite_source_changed_during_generation(self):
        self.designer.request.goal.setPlainText('把 profiler 接进来')
        self.designer.ai_output = QWidget()
        self.window.run_ai = Mock(return_value='run-test')
        self.designer.request.generate.click()
        options = self.window.run_ai.call_args.kwargs
        self.assertIs(self.designer.tabs.currentWidget(), self.designer.ai_page)
        self.assertTrue(options['readonly_task'])
        self.assertFalse(any(s['name'] == 'rea' for s in options.get('mcp_servers') or []))
        self.assertFalse(self.designer.new_button.isEnabled())
        self.assertTrue(self.designer.ai_stop.isEnabled())
        options['on_result'](json.dumps(template('project_action', 'generated')))
        self.designer.code.setPlainText('user changed the draft')
        options['on_finished'](0, '')
        self.assertEqual(self.designer.code.toPlainText(), 'user changed the draft')
        self.assertEqual(len(list((self.folder / 'state/plugin-drafts').glob('ai-result-*.txt'))), 1)

    def test_lesson_preview_uses_the_real_lesson_fence_and_a_local_draft_library(self):
        preview = QWidget()
        preview.set_project_path = Mock()
        preview.set_lesson_library = Mock()
        preview.set_markdown = Mock()
        self.designer._set_bundle(template('lesson', 'my-lesson'))
        with patch('ui.widgets.markdown_preview.MarkdownPreview', return_value=preview):
            self.designer.debug()
        preview.set_markdown.assert_called_once_with('```lesson { name: my-lesson }\n```\n')
        folder = Path(preview.set_project_path.call_args.args[0])
        library = Path(preview.set_lesson_library.call_args.args[0])
        self.assertEqual(folder, library / 'my-lesson')
        self.assertTrue((folder / 'my-lesson.md').is_file())

    def test_file_editor_edits_the_bundle_used_by_debugging_and_keeps_incomplete_manifest_text(self):
        self.designer._set_bundle(template('navigation', 'source-test'))
        self.assertEqual(self.designer.source_page.files.currentText(), 'plugin.py')
        self.designer.source_page.editor.setPlainText('def create(context):\n return None\n')
        bundle = json.loads(self.designer.code.toPlainText())
        self.assertEqual(bundle['files']['plugin.py'], self.designer.source_page.editor.toPlainText())
        self.designer.source_page.files.setCurrentText('plugin.json')
        self.designer.source_page.editor.setPlainText('{incomplete')
        self.designer.validate()
        self.assertIn('操作未完成', self.designer.status.text())
        self.assertEqual(self.designer.source_page.editor.toPlainText(), '{incomplete')

    def test_invalid_bundle_stays_in_json_and_incomplete_drafts_can_be_saved(self):
        self.designer._set_bundle(template('navigation', 'incomplete'))
        self.designer.source_page.mode.setChecked(True)
        raw = '{unfinished'
        self.designer.code.setPlainText(raw)
        self.assertFalse(self.designer.source_page.mode.isEnabled())
        self.assertTrue(self.designer.source_page.mode.isChecked())
        path = self.designer.save_draft() / 'bundle.json'
        self.assertEqual(path.read_text(encoding='utf-8'), raw)
        with patch('ui.plugin_designer.QFileDialog.getOpenFileName', return_value=(str(path), '')):
            self.designer.open_draft()
        self.assertEqual(self.designer.code.toPlainText(), raw)
        self.designer.code.setPlainText(json.dumps(template('navigation', 'repaired')))
        self.assertTrue(self.designer.source_page.mode.isEnabled())
        self.designer.source_page.mode.setChecked(False)
        self.assertIn('plugin.py', [self.designer.source_page.files.itemText(i)
                                    for i in range(self.designer.source_page.files.count())])

    def test_stopped_request_cannot_import_a_late_success_result(self):
        self.designer.request.goal.setPlainText('整理资料')
        self.designer.ai_output = QWidget()
        self.window.run_ai = Mock(return_value='running')
        self.designer.request.generate.click()
        callbacks = self.window.run_ai.call_args.kwargs
        with patch('utils.async_worker.run_cpu') as worker:
            self.designer.ai_stop.click()
            self.designer.stop()
            worker.assert_called_once()
        self.assertFalse(self.designer.ai_stop.isEnabled())
        callbacks['on_result'](json.dumps(template('project_action', 'late')))
        callbacks['on_finished'](0, '')
        self.assertEqual(self.designer.code.toPlainText(), '')
        self.assertIn('已停止', self.designer.status.text())

    def test_first_use_prioritizes_request_and_exposes_stop_only_during_generation(self):
        self.assertIs(self.designer.tabs.currentWidget(), self.designer.request_page)
        self.assertFalse(self.designer.request.generate.isEnabled())
        self.assertTrue(self.designer.request.stop.isHidden())
        self.assertFalse(self.designer.install_button.isEnabled())
        self.designer.request.goal.setPlainText('整理资料并保留摘要')
        self.assertTrue(self.designer.request.generate.isEnabled())
        self.assertEqual(self.designer.request.generate.property('widgetRole'), 'primary')
        self.designer._set_running(True)
        self.assertFalse(self.designer.request.generate.isEnabled())
        self.assertFalse(self.designer.request.stop.isHidden())
        self.designer._set_running(False)
        self.assertTrue(self.designer.request.generate.isEnabled())
        self.assertTrue(self.designer.request.stop.isHidden())

    def test_library_search_and_position_filter_preserve_the_current_draft(self):
        for kind, name in [('navigation', 'pages'), ('lesson', 'notes')]:
            self.registry.install(write_bundle(json.dumps(template(kind, name)), self.folder / 'drafts')[0])
        self.runtime.reload()
        self.designer._set_bundle(template('project_action', 'working-draft'))
        before = self.designer.code.toPlainText()
        library = self.designer.library
        library.search.setText('notes')
        self.assertEqual(library.selected().id, 'lesson:notes')
        self.assertFalse(library.insert_button.isHidden())
        library.kind_filter.setCurrentIndex(library.kind_filter.findData('navigation'))
        self.assertIsNone(library.selected())
        self.assertFalse(library.empty.isHidden())
        self.assertFalse(library.edit_button.isEnabled())
        library.search.clear()
        self.assertEqual(library.selected().id, 'pages')
        self.assertTrue(library.insert_button.isHidden())
        self.assertEqual(self.designer.code.toPlainText(), before)

    def test_preview_promotes_install_and_source_changes_clear_that_readiness(self):
        self.designer._set_bundle(template('navigation', 'ready-test'))
        self.designer.request.goal.setPlainText('改进当前插件')
        self.designer.debug()
        self.assertEqual(self.designer.install_button.property('widgetRole'), 'primary')
        self.assertNotEqual(self.designer.request.generate.property('widgetRole'), 'primary')
        self.designer.source_page.editor.appendPlainText('# further edit')
        self.assertNotEqual(self.designer.install_button.property('widgetRole'), 'primary')
        self.assertEqual(self.designer.preview_button.property('widgetRole'), 'primary')
        self.assertIn('重新运行', self.designer.preview_note.text())
        self.assertIn('未保存', self.designer.draft_state.text())
        self.designer._preview_log('connected')
        self.assertFalse(self.designer.preview_console.isHidden())
        self.assertIn('connected', self.designer.preview_console.toPlainText())

    def test_library_context_buttons_and_template_menu_invoke_their_visible_actions(self):
        self.registry.install(write_bundle(json.dumps(template('navigation', 'context-test')), self.folder / 'drafts')[0])
        self.runtime.reload()
        self.designer.library.toggle_action.trigger()
        self.assertFalse(self.registry.find('context-test').enabled)
        self.assertEqual(self.designer.library.toggle_action.text(), '启用插件')
        from ui.widgets.qt import QMessageBox
        with patch.object(QMessageBox, 'question', return_value=QMessageBox.StandardButton.Yes):
            self.designer.library.remove_action.trigger()
        self.assertIsNone(self.registry.find('context-test'))
        self.designer.new_button.menu().actions()[-1].trigger()
        self.assertEqual(json.loads(self.designer.code.toPlainText())['manifest']['kind'], 'lesson')
        self.assertTrue(self.designer.source_page.files.currentText().endswith('.md'))


if __name__ == '__main__':
    unittest.main()
