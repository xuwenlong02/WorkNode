"""Shared dialog routing and transactional loop configuration/canvas editing."""
from copy import deepcopy
import os
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QApplication, QDialog, QMenu, QWidget
from core.md_plugins import loop_edit
from core.md_plugins.flowchart_edit import canvas_document
from ui.components.loop_editor import LoopEditorDialog
from tests.test_loop_edit import source, spec


class FakeCanvas(QWidget):
    changed = pyqtSignal(dict)
    error = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.loads = 0

    def set_source(self, raw, readonly=False):
        self.document, self.readonly = canvas_document(raw), readonly
        self.loads += 1

    def request_snapshot(self, callback):
        callback(deepcopy(self.document))


class LoopEditorUITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def dialog(self, **kwargs):
        dialog = LoopEditorDialog(raw=source(), canvas_factory=FakeCanvas, **kwargs)
        self.addCleanup(dialog.close)
        return dialog

    def test_latest_canvas_and_configuration_are_saved_in_one_callback(self):
        saved = []
        dialog = self.dialog(save_callback=saved.append)
        dialog.name.setText('新循环')
        dialog.items.setPlainText('repo-c\nrepo-d\nrepo-e')
        self.assertTrue(dialog.items.bulk.isChecked())
        dialog.items.bulk.click()
        dialog.items._move(2, 1)
        dialog.concurrency.setText('2')
        dialog.prompt.setPlainText('验证 {{item}}')
        dialog.canvas.document['nodes'][0]['data']['body'] = '最后一次输入'
        dialog.canvas.document['edges'] = [dict(sourceNodeID='node-1', targetNodeID='node-0')]
        with patch('ui.components.flowchart_view_state.FlowchartViewState.save') as cache:
            dialog.save()
        self.assertEqual(dialog.result(), QDialog.DialogCode.Accepted)
        self.assertEqual(len(saved), 1)
        self.assertEqual(spec(saved[0]).name, '新循环')
        self.assertEqual(spec(saved[0]).items, ('repo-c', 'repo-e', 'repo-d'))
        self.assertEqual(spec(saved[0]).concurrency, 2)
        self.assertIn('B --> A', spec(saved[0]).execution)
        self.assertIn('最后一次输入', spec(saved[0]).execution)
        self.assertTrue(cache.call_args.args[0].startswith('````flowchart'))

    def test_canvas_is_visible_after_reparenting_into_loop_splitter(self):
        dialog = self.dialog()
        dialog.show()
        self.app.processEvents()
        self.assertTrue(dialog.canvas.isVisible())
        self.assertGreater(dialog.canvas.width(), 400)
        self.assertGreater(dialog.canvas.height(), 300)

    def test_noop_source_switch_preserves_history_positions_and_exact_loop(self):
        dialog = self.dialog()
        dialog.canvas.document['nodes'][0]['meta']['position'] = dict(x=444, y=222)
        dialog.tabs.setCurrentIndex(1)
        self.assertEqual(dialog.source.toPlainText(), source())
        dialog.tabs.setCurrentIndex(0)
        self.assertEqual(dialog.canvas.loads, 1)
        with patch('ui.components.flowchart_view_state.FlowchartViewState.save'):
            dialog.save()
        self.assertEqual(dialog.result_fence()[0], source())

    def test_source_edits_refresh_loop_form_and_graph_together(self):
        dialog = self.dialog()
        dialog.tabs.setCurrentIndex(1)
        replacement = loop_edit.update_configuration(source(), {**loop_edit.configuration(source()), 'name': '源码新名'})
        replacement = replacement.replace('[] A: 分析', '[] A: 新的分析')
        dialog.source.setPlainText(replacement)
        dialog.tabs.setCurrentIndex(0)
        self.assertEqual(dialog.name.text(), '源码新名')
        self.assertIn('新的分析', dialog.canvas.document['nodes'][0]['data']['body'])

    def test_invalid_config_or_host_conflict_keeps_both_drafts(self):
        save = Mock(side_effect=ValueError('源文件已变化'))
        dialog = self.dialog(save_callback=save)
        dialog.concurrency.setText('0')
        dialog.canvas.document['nodes'][0]['data']['body'] = '保留输入'
        dialog.save()
        save.assert_not_called()
        self.assertIn('正整数', dialog.message.text())
        dialog.concurrency.setText('2')
        dialog.save()
        self.assertIn('源文件已变化', dialog.message.text())
        self.assertEqual(dialog.result(), QDialog.DialogCode.Rejected)
        self.assertEqual(dialog.canvas.document['nodes'][0]['data']['body'], '保留输入')
        self.assertEqual(dialog.concurrency.text(), '2')

    def test_running_loop_is_readonly_and_cancel_never_updates_host(self):
        parent = QWidget()
        self.addCleanup(parent.close)
        parent._loops = SimpleNamespace(runs={'run': dict(runner=SimpleNamespace(active=True, spec=spec(source())))})
        save = Mock()
        dialog = self.dialog(parent=parent, save_callback=save)
        self.assertTrue(dialog.canvas.readonly)
        self.assertTrue(dialog.source.isReadOnly())
        self.assertFalse(dialog.items.isEnabled())
        self.assertIn('正在执行', dialog.message.text())
        dialog.save()
        save.assert_not_called()
        normal = self.dialog(save_callback=save)
        normal.name.setText('取消的草稿')
        normal.reject()
        save.assert_not_called()

    def test_factories_route_insert_and_edit_but_preserve_settings_dialog(self):
        from ui.components.plugin_dialogs import create_plugin_edit_dialog, create_plugin_insert_dialog
        with patch('ui.components.loop_editor.LoopEditorDialog') as factory:
            create_plugin_insert_dialog(plugin_name='loop')
            factory.assert_called_once()
            factory.reset_mock()
            create_plugin_edit_dialog(source(), Mock(), edit_content=True)
            self.assertEqual(factory.call_args.kwargs['raw'], source())
            factory.reset_mock()
            settings = create_plugin_edit_dialog(source(), Mock())
            self.addCleanup(settings.close)
            factory.assert_not_called()
            self.assertEqual(settings.plugin_name, 'loop')

    def test_predefined_page_preview_is_lazy_and_never_changes_draft(self):
        from ui.components.predefined_workflows import PredefinedWorkflowsList
        first = loop_edit.canvas_source(source())
        second = first.replace('name: "检查"', 'name: "另一流程"')
        value = [first + '\n\n' + second]
        update = Mock()
        manager = PredefinedWorkflowsList(lambda: value[0], update, canvas_factory=FakeCanvas)
        self.addCleanup(manager.close)
        manager.refresh()
        self.assertIsNone(manager.preview)
        manager.resize(1000, 650)
        manager.show()
        self.app.processEvents()
        self.assertTrue(manager.preview.readonly)
        self.assertEqual(manager.preview.document['name'], '检查')
        manager.list.setCurrentRow(1)
        self.assertEqual(manager.preview.document['name'], '另一流程')
        update.assert_not_called()
        value[0] = ''
        manager.refresh()
        self.assertFalse(manager.preview.isVisible())
        self.assertTrue(manager.empty.isVisible())
        self.assertEqual(manager.empty_title.text(), '创建第一个工作流')

    def test_loop_context_can_insert_canvas_dialog_result_without_generic_chooser(self):
        from ui.widgets.markdown_preview import MarkdownPreview
        raw = source('检查 {{item}}')
        child = loop_edit.canvas_source(source())
        entry = dict(kind='plugin', raw=raw)
        view = QWidget()
        self.addCleanup(view.close)
        view._inline_edit = True
        view._last_render_token = 1
        view.editable_source = lambda _: entry
        commits = []
        view.edit_block_committed = SimpleNamespace(emit=lambda *args: commits.append(args))
        # Specialized canvas dialogs intentionally have no template_list widget.
        dialog = SimpleNamespace(exec=lambda: QDialog.DialogCode.Accepted, result_fence=lambda: (child, ''))
        def choose(menu, *_):
            submenu = next(action.menu() for action in menu.actions() if action.menu())
            return next(action for action in submenu.actions() if action.data() == 'flowchart')
        with patch.object(QMenu, 'exec', choose), patch('ui.components.plugin_dialogs.create_plugin_insert_dialog', return_value=dialog) as factory:
            MarkdownPreview._on_plugin_context(view, '0', raw, -1, '120', 0)
        self.assertEqual(len(commits), 1)
        self.assertIn(child, commits[0][1])
        self.assertIn('flowchart', factory.call_args.kwargs['allowed_plugins'])
        self.assertNotIn('loop', factory.call_args.kwargs['allowed_plugins'])


if __name__ == '__main__':
    unittest.main()
