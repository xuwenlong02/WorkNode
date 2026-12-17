"""Workflow library tasks use the AI draft and keep navigation free of writes."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from PyQt6.QtCore import QCoreApplication, Qt, pyqtSignal
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QDialog, QMenu, QPlainTextEdit, QWidget
from core.md_plugins.flowchart_edit import canvas_document, new_flowchart_source
from core.project.predefined_tasks import definitions
from core.project.workflow_source import identity, new_source
from core.md_plugins.loop import find_loops
from core.md_plugins.workflow_library import append_library
from ui.components.predefined_workflows import PredefinedWorkflowsList


class FakeCanvas(QWidget):
    changed = pyqtSignal(dict)
    error = pyqtSignal(str)
    def __init__(self, parent=None):
        super().__init__(parent)
        self.loads = 0
    def set_source(self, raw, readonly=False):
        self.document, self.readonly = canvas_document(raw), readonly
        self.loads += 1


class PredefinedWorkflowsUITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if QApplication.instance() is None:
            QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.source = QPlainTextEdit()
        self.source.setPlainText('# 项目流程\n\n' + new_flowchart_source('检查流程') + '\n\n' + new_flowchart_source('发布流程'))
        self.manager = PredefinedWorkflowsList(self.source.toPlainText, self.source.setPlainText,
                                             source_editor=self.source, canvas_factory=FakeCanvas)
        self.source.textChanged.connect(self.manager.refresh)
        self.manager.refresh()
        self.addCleanup(self.manager.close)

    def show(self, width=740):
        self.manager.resize(width, 440)
        self.manager.show()
        self.app.processEvents()

    def test_navigation_search_and_source_switch_do_not_mutate_configuration(self):
        original = self.source.toPlainText()
        self.assertIsNone(self.manager.preview)
        self.show()
        self.manager.search.setText('发布')
        self.assertEqual(self.manager.preview.document['name'], '发布流程')
        self.assertTrue(self.manager.list.item(0).isHidden())
        loads = self.manager.preview.loads
        QTest.mouseClick(self.manager.mode_buttons[1], Qt.MouseButton.LeftButton)
        self.assertIs(self.manager.views.currentWidget(), self.manager.browser)
        self.assertTrue(self.manager.list.isVisible())
        self.assertIs(self.manager.content_views.currentWidget(), self.manager.selected_source)
        self.assertEqual(canvas_document(self.manager.selected_source.toPlainText())['name'], '发布流程')
        QTest.mouseClick(self.manager.mode_buttons[0], Qt.MouseButton.LeftButton)
        self.assertEqual(self.manager.preview.loads, loads)
        self.assertEqual(self.source.toPlainText(), original)
        self.manager.search.setText('找不到的流程')
        self.assertFalse(self.manager._selected())
        self.assertFalse(self.manager.selection_header.isVisible())
        self.assertTrue(self.manager.placeholder.isVisible())
        self.manager.search.clear()
        self.assertTrue(self.manager.selection_header.isVisible())
        self.manager.set_source_mode(True)
        self.manager.search.setText('找不到的流程')
        self.assertEqual(self.manager.selected_source.toPlainText(), '')
        self.assertTrue(self.manager.selected_source.isReadOnly())
        self.manager.search.clear()
        self.assertFalse(self.manager.selected_source.isReadOnly())
        self.assertEqual(self.manager.selected_source.toPlainText(), self.manager._selected())

    def test_duplicate_is_one_action_and_selects_a_unique_new_draft(self):
        original = self.source.toPlainText()
        self.manager.duplicate()
        self.assertTrue(self.source.toPlainText().startswith(original))
        self.assertEqual(self.manager.list.currentItem().text(), '检查流程副本')
        self.manager.duplicate()
        self.assertEqual(len(definitions(self.source.toPlainText())), 4)
        self.assertEqual(self.manager.list.currentItem().text(), '检查流程副本副本')

    def test_copy_and_paste_buttons_transfer_nested_loop_into_empty_library(self):
        loop = new_source('loop', '批量检查', execution=new_flowchart_source('检查'))
        loop = loop.replace('- 待处理对象', '- repo-a\n- repo-b').replace('concurrency: 1', 'concurrency: 2')
        self.source.setPlainText(loop)
        self.show()
        self.manager.copy_button.click()
        self.assertEqual(QApplication.clipboard().text(), loop)
        self.assertEqual(self.source.toPlainText(), loop)
        self.source.clear()
        self.assertFalse(self.manager.copy_button.isEnabled())
        self.assertTrue(self.manager.paste_button.isVisible())
        self.manager.paste_button.click()
        self.assertEqual(self.source.toPlainText(), loop)
        self.assertEqual(self.manager.list.currentItem().text(), '批量检查')
        self.assertTrue(self.manager.loop_summary.isVisible())

    def test_shortcuts_copy_the_selected_draft_and_paste_without_overwriting_names(self):
        self.show()
        self.manager.set_source_mode(True)
        original = self.source.toPlainText()
        edited = self.manager._selected().replace('检查问题原因', '核对工作流输入')
        self.manager.selected_source.setPlainText(edited)
        self.manager.list.setFocus()
        QTest.keyClick(self.manager.list, Qt.Key.Key_C, Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(QApplication.clipboard().text(), edited)
        self.assertEqual(self.source.toPlainText(), original)
        self.manager.search.setText('发布')
        for name in ('检查流程副本', '检查流程副本2'):
            QTest.keyClick(self.manager.list, Qt.Key.Key_V, Qt.KeyboardModifier.ControlModifier)
            self.assertEqual(self.manager.list.currentItem().text(), name)
        saved = definitions(self.source.toPlainText())
        self.assertEqual(len(saved), 4)
        self.assertEqual(saved['flowchart', '检查流程'], edited)
        self.assertIn('核对工作流输入', saved['flowchart', '检查流程副本2'])

    def test_text_fields_keep_normal_copy_and_paste_shortcuts(self):
        self.show()
        original = self.source.toPlainText()
        self.manager.set_source_mode(True)
        edit = self.manager.selected_source
        edit.setFocus()
        edit.selectAll()
        QApplication.clipboard().setText('源码草稿')
        QTest.keyClick(edit, Qt.Key.Key_V, Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(edit.toPlainText(), '源码草稿')
        self.assertEqual(self.source.toPlainText(), original)
        self.manager.search.setFocus()
        self.manager.search.setText('检查')
        self.manager.search.selectAll()
        QTest.keyClick(self.manager.search, Qt.Key.Key_C, Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(QApplication.clipboard().text(), '检查')

    def test_invalid_clipboard_or_destination_never_discards_source_drafts(self):
        before = self.source.toPlainText()
        self.manager.set_source_mode(True)
        edited = self.manager._selected().replace('检查问题原因', '检查所有输入')
        self.manager.selected_source.setPlainText(edited)
        for raw in ('', 'text', '```flowref { name: 检查 }\n```', edited[:-3], edited + '\n\n' + edited):
            QApplication.clipboard().setText(raw)
            self.manager.paste()
            self.assertTrue(self.manager.notice.property('error'))
            self.assertEqual(self.source.toPlainText(), before)
            self.assertEqual(self.manager.selected_source.toPlainText(), edited)
        self.manager.selected_source.setPlainText('未完成的草稿')
        QApplication.clipboard().setText(edited)
        self.manager.paste()
        self.manager.copy()
        self.assertEqual(self.manager.selected_source.toPlainText(), '未完成的草稿')
        self.assertEqual(self.source.toPlainText(), before)
        self.assertEqual(QApplication.clipboard().text(), edited)

    def test_copy_call_is_ready_to_paste_and_never_changes_definition(self):
        original = self.source.toPlainText()
        self.manager.copy_reference()
        self.assertEqual(QApplication.clipboard().text(), '```flowref { name: 检查流程 }\n```')
        self.assertEqual(self.source.toPlainText(), original)

    def test_delete_has_one_click_undo_and_preserves_other_workflows(self):
        original = self.source.toPlainText()
        self.manager.remove()
        self.assertEqual(list(definitions(self.source.toPlainText())), [('flowchart', '发布流程')])
        self.assertFalse(self.manager.undo_button.isHidden())
        self.manager.undo_remove()
        self.assertEqual(self.source.toPlainText(), original)
        self.assertTrue(self.manager.undo_button.isHidden())

    def test_undo_after_another_change_preserves_that_change(self):
        self.manager.remove()
        self.source.setPlainText(self.source.toPlainText() + '\n\n' + new_flowchart_source('另一个流程'))
        self.manager.undo_remove()
        self.assertEqual({name for _, name in definitions(self.source.toPlainText())}, {'检查流程', '发布流程', '另一个流程'})

    def test_empty_and_invalid_sources_have_clear_recoverable_states(self):
        self.show()
        self.source.clear()
        self.assertIs(self.manager.views.currentWidget(), self.manager.empty)
        self.assertEqual(self.manager.empty_action.text(), '新建工作流')
        self.assertFalse(self.manager.add_button.isVisible())
        invalid = '```tasklist\n- [] 保留草稿\n```'
        self.source.setPlainText(invalid)
        self.assertEqual(self.manager.empty_action.text(), '查看源码')
        self.assertIn('仅支持 flowchart', self.manager.notice.text())
        QTest.mouseClick(self.manager.empty_action, Qt.MouseButton.LeftButton)
        self.assertIs(self.manager.views.currentWidget(), self.source)
        self.assertEqual(self.source.toPlainText(), invalid)

    def test_new_workflow_gets_unique_name_and_cancel_keeps_source(self):
        self.source.setPlainText(self.source.toPlainText() + '\n\n' + new_flowchart_source('新工作流'))
        original = self.source.toPlainText()
        seen = []
        class Editor:
            def __init__(self, parent, **kwargs):
                seen.append(kwargs)
            def exec(self):
                return QDialog.DialogCode.Rejected
        self.manager._editor_factory = Editor
        self.manager.add()
        self.assertEqual(canvas_document(seen[0]['initial_source'])['name'], '新工作流2')
        self.assertEqual(seen[0]['raw'], '')
        self.assertEqual(self.source.toPlainText(), original)

    def test_compact_layout_keeps_search_and_primary_actions_in_bounds(self):
        self.show(width=620)
        for widget in (self.manager.add_button, self.manager.search, self.manager.edit_button,
                       self.manager.copy_button, self.manager.paste_button, self.manager.reference_button):
            self.assertTrue(widget.isVisible())
            point = widget.mapTo(self.manager, widget.rect().bottomRight())
            self.assertLessEqual(point.x(), self.manager.width())
            self.assertLessEqual(point.y(), self.manager.height())
        self.assertEqual(self.manager.list.horizontalScrollBarPolicy(), Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

    def test_long_name_is_elided_and_keeps_full_accessible_title(self):
        name = '构建发布与自动验证工作流' * 8
        self.source.setPlainText(new_flowchart_source(name))
        self.show(width=620)
        title = self.manager.selected_title
        self.assertTrue(title.text().endswith('…'), title.text())
        self.assertEqual(title.toolTip(), name)
        self.assertEqual(title.accessibleName(), name)
        self.assertEqual(canvas_document(self.source.toPlainText())['name'], name)

    def test_reentrant_canvas_initialization_creates_only_one_view_and_uses_latest_selection(self):
        calls = []
        def factory(parent):
            calls.append(parent)
            self.manager.list.setCurrentRow(1)
            self.manager.refresh()
            return FakeCanvas(parent)
        self.manager._canvas_factory = factory
        self.show()
        self.assertEqual(len(calls), 1)
        self.assertEqual(len(self.manager.findChildren(FakeCanvas)), 1)
        self.assertEqual(self.manager.preview.document['name'], '发布流程')
        self.assertIs(self.manager.preview.parent(), self.manager.preview_host)
        for row in (0, 1, 0):
            self.manager.list.setCurrentRow(row)
            self.assertEqual(self.manager.preview.document['name'], self.manager.list.currentItem().text())
        self.assertEqual(len(calls), 1)

    def test_each_selected_workflow_keeps_its_own_source_draft_and_publishes_atomically(self):
        original = self.source.toPlainText()
        self.show()
        self.manager.set_source_mode(True)
        first = self.manager.selected_source.toPlainText().replace('检查问题原因', '补充分析要求')
        self.manager.selected_source.setPlainText(first)
        self.manager.list.setCurrentRow(1)
        self.assertNotIn('补充分析要求', self.manager.selected_source.toPlainText())
        second = self.manager.selected_source.toPlainText()
        self.manager.selected_source.setPlainText('```flowchart { name: broken }')
        self.manager.list.setCurrentRow(0)
        self.assertEqual(self.manager.selected_source.toPlainText(), first)
        self.assertFalse(self.manager.apply_source())
        self.assertEqual(self.source.toPlainText(), original)
        self.manager.list.setCurrentRow(1)
        self.assertIn('broken', self.manager.selected_source.toPlainText())
        self.manager.selected_source.setPlainText(second.replace('发布流程', '新发布流程'))
        merged = self.manager.document_source()
        self.assertIn('补充分析要求', merged)
        self.assertIn('新发布流程', merged)
        self.assertEqual(self.source.toPlainText(), original, 'Collecting a draft cannot mutate the backing editor')
        self.assertTrue(self.manager.apply_source())
        self.assertEqual(self.source.toPlainText(), merged)
        self.assertEqual(self.manager.list.currentItem().text(), '新发布流程')
        self.manager.set_source_mode(False)
        self.assertEqual(self.manager.preview.document['name'], '新发布流程')

    def test_clear_source_drafts_restores_the_current_saved_definition(self):
        self.manager.set_source_mode(True)
        raw = self.manager.selected_source.toPlainText()
        self.manager.selected_source.setPlainText('unfinished draft')
        self.manager.clear_source_drafts()
        self.manager.refresh()
        self.assertEqual(self.manager.selected_source.toPlainText(), raw)
        self.assertEqual(self.manager.document_source(), self.source.toPlainText())

    def test_mixed_catalogue_uses_one_canvas_and_selected_loop_source_and_configuration(self):
        loop = new_source('loop', '批量验证')
        self.source.setPlainText(self.source.toPlainText() + '\n\n' + loop)
        original = self.source.toPlainText()
        self.show()
        canvas = self.manager.preview
        self.manager.list.setCurrentRow(2)
        self.assertIs(self.manager.preview, canvas)
        self.assertIn('循环', self.manager.details.text())
        self.assertTrue(self.manager.loop_summary.isVisible())
        self.assertIn('待处理对象', self.manager.loop_summary.text())
        self.assertIn('循环', self.manager.list.currentItem().data(Qt.ItemDataRole.UserRole + 1))
        self.assertFalse(self.manager.create_loop_action.isEnabled())
        self.assertEqual(self.manager.reference_button.text(), '复制调用')
        self.manager.set_source_mode(True)
        self.assertEqual(self.manager.selected_source.toPlainText(), loop)
        self.manager.set_source_mode(False)
        self.manager.list.setCurrentRow(1)
        self.assertEqual(canvas.document['name'], '发布流程')
        self.assertFalse(self.manager.loop_summary.isVisible())
        self.assertTrue(self.manager.create_loop_action.isEnabled())
        self.assertEqual(self.source.toPlainText(), original)

    def test_loop_creation_and_deriving_from_existing_workflow_keep_original_on_cancel(self):
        seen = []
        class Editor:
            def __init__(self, parent, **kwargs):
                seen.append(kwargs)
            def exec(self):
                return QDialog.DialogCode.Rejected
        self.manager._editor_factory = Editor
        original = self.source.toPlainText()
        self.manager.new_menu.actions()[1].trigger()
        self.assertEqual(identity(seen[-1]['initial_source']), ('loop', '新循环工作流'))
        self.manager.create_loop_action.trigger()
        derived = seen[-1]['initial_source']
        self.assertEqual(identity(derived), ('loop', '检查流程循环'))
        self.assertIn('检查问题原因', derived)
        self.assertEqual(seen[-1]['raw'], '')
        self.assertEqual(self.source.toPlainText(), original)

    def test_loop_editor_saves_configuration_and_graph_in_the_same_ai_draft(self):
        from ui.components.loop_editor import LoopEditorDialog
        from tests.test_loop_editor_ui import FakeCanvas as EditableCanvas
        loop = new_source('loop', '批量验证')
        self.source.setPlainText(loop)
        def edit(dialog):
            self.assertIsInstance(dialog, LoopEditorDialog)
            dialog.items.setPlainText('repo-a\nrepo-b')
            dialog.concurrency.setText('2')
            dialog.canvas.document['nodes'][0]['data']['body'] = '补充每项的验收标准'
            dialog.save()
            return dialog.result()
        with patch('ui.components.flowchart_editor.FlowchartCanvas', EditableCanvas), \
             patch.object(LoopEditorDialog, 'exec', edit), \
             patch('ui.components.flowchart_view_state.FlowchartViewState.save'):
            self.manager.edit()
        saved = find_loops(self.source.toPlainText())[0]
        self.assertEqual(saved.items, ('repo-a', 'repo-b'))
        self.assertEqual(saved.concurrency, 2)
        self.assertIn('补充每项的验收标准', saved.execution)
        self.assertEqual(self.manager.list.currentItem().text(), '批量验证')

    def test_loop_copy_call_copy_and_delete_undo_preserve_other_templates(self):
        loop = new_source('loop', '批量验证')
        self.source.setPlainText(self.source.toPlainText() + '\n\n' + loop)
        self.manager.list.setCurrentRow(2)
        original = self.source.toPlainText()
        self.manager.copy_reference()
        copied = find_loops(append_library(QApplication.clipboard().text(), [loop]))[0]
        self.assertNotEqual(copied.key, find_loops(loop)[0].key)
        self.assertEqual(copied.execution, find_loops(loop)[0].execution)
        self.assertEqual(self.source.toPlainText(), original)
        self.manager.duplicate()
        self.assertEqual(self.manager.list.currentItem().text(), '批量验证副本')
        self.assertEqual(len(definitions(self.source.toPlainText())), 4)
        before = self.source.toPlainText()
        self.manager.remove()
        self.manager.undo_remove()
        self.assertEqual(self.source.toPlainText(), before)

    def test_loop_summary_and_actions_fit_the_compact_layout(self):
        self.source.setPlainText(new_source('loop', '批量验证'))
        self.show(width=620)
        for widget in (self.manager.loop_summary, self.manager.reference_button, self.manager.edit_button):
            self.assertTrue(widget.isVisible())
            point = widget.mapTo(self.manager, widget.rect().bottomRight())
            self.assertLessEqual(point.x(), self.manager.width())
            self.assertLessEqual(point.y(), self.manager.height())

    def test_task_menu_inserts_both_kinds_and_repeated_loops_get_independent_names(self):
        from ui.start_work import StartWorkPanel
        loop = new_source('loop', '批量验证')
        catalog = {('flowchart', '检查'): new_source('flowchart', '检查'), ('loop', '批量验证'): loop}
        document = ['# 当前任务\n']
        panel = SimpleNamespace(
            _project=SimpleNamespace(local_path='project'), _open_ai_config=Mock(),
            ai_output_signal=SimpleNamespace(emit=Mock()),
            editor=SimpleNamespace(document_text=lambda: document[0],
                                   insert_plugin_template=lambda raw: document.__setitem__(0, document[0] + '\n\n' + raw)))
        panel._insert_predefined_workflow = lambda name, kind: StartWorkPanel._insert_predefined_workflow(panel, name, kind)
        menu = QMenu(self.manager)
        with patch('core.project.predefined_tasks.project_definitions', return_value=catalog):
            StartWorkPanel._fill_predefined_menu(panel, menu)
            menu.actions()[0].trigger()
            menu.actions()[1].trigger()
            menu.actions()[1].trigger()
        self.assertIn('```flowref { name: 检查 }', document[0])
        loops = find_loops(append_library(document[0], [loop]))
        self.assertEqual([s.name for s in loops], ['批量验证', '批量验证'])
        self.assertEqual(len({s.key for s in loops}), 2)
        self.assertEqual(document[0].count('```loopref'), 2)
        self.assertNotIn('## 容器', document[0])
        panel.ai_output_signal.emit.assert_not_called()


if __name__ == '__main__':
    unittest.main()
