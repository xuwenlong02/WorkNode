"""Visible Qt interactions for save/discard/cancel across AI configuration exits."""
from copy import deepcopy
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PyQt6.QtCore import QCoreApplication, Qt, QTimer
from PyQt6.QtGui import QCloseEvent
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QDialog, QMessageBox, QWidget

from core.ai_module import ai_config
from tests.test_flowchart_editor_ui import FakeCanvas
from ui.ai_config_dialog import AIConfigDialog, close_ai_config_dialogs

BUTTONS = QMessageBox.StandardButton


class UnsavedConfigTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if QApplication.instance() is None:
            QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        for target in ('ui.ai_config_dialog.AIConfigDialog._ping',
                       'ui.ai_config_dialog.AIConfigDialog._refresh_archify_status',
                       'ui.components.ai_model_catalog.run_cpu'):
            manager = patch(target, return_value=object())
            manager.start()
            self.addCleanup(manager.stop)
        self.parent = QWidget()
        self.addCleanup(self.parent.deleteLater)
        self.dialog = AIConfigDialog(self.folder.name, parent=self.parent, workflow_canvas_factory=FakeCanvas)
        self.addCleanup(self.dismiss)
        self.dialog.show()
        self.app.processEvents()

    def dismiss(self):
        # Cleanup is not a user decision and must not open an interactive message box.
        with patch.object(self.dialog, '_confirm_config_changes', return_value=True):
            self.dialog.done(QDialog.DialogCode.Rejected)
        self.dialog.deleteLater()

    def edit(self, text='pending specification'):
        self.dialog.spec_text.setPlainText(text)

    def saved(self):
        return Path(ai_config.project_config_path(self.folder.name))

    def choose(self, button):
        return patch.object(self.dialog._changes, 'ask', return_value=button)

    def test_fullscreen_and_maximize_restore_the_window_without_closing_or_saving(self):
        dialog = self.dialog
        self.assertTrue(dialog.windowFlags() & Qt.WindowType.WindowMaximizeButtonHint)
        expected = self.parent.screen().availableSize() * 0.9
        normal = dialog.size()
        self.assertEqual(normal, expected.expandedTo(dialog.minimumSizeHint()))
        with patch.object(dialog._changes, 'ask') as ask:
            dialog.fullscreen_button.click()
            self.assertTrue(dialog.isFullScreen())
            self.assertEqual(dialog.fullscreen_button.accessibleName(), '退出全屏')
            self.edit()
            self.app.processEvents()
            self.assertTrue(dialog.isFullScreen())
            QTest.keyClick(dialog.nav, Qt.Key.Key_Escape)
            self.app.processEvents()
            self.assertFalse(dialog.isFullScreen())
            self.assertEqual(dialog.size(), normal)
            dialog.showMaximized()
            self.app.processEvents()
            QTest.keyClick(dialog.nav, Qt.Key.Key_F11)
            self.assertTrue(dialog.isFullScreen())
            QTest.keyClick(dialog.nav, Qt.Key.Key_F11)
            self.assertFalse(dialog.isFullScreen())
            self.assertTrue(dialog.isMaximized())
            dialog.showNormal()
            self.app.processEvents()
        ask.assert_not_called()
        self.assertTrue(dialog.isVisible())
        self.assertEqual(dialog.size(), normal)
        self.assertEqual(dialog.spec_text.toPlainText(), 'pending specification')
        self.assertFalse(self.saved().exists())

    def test_clean_open_navigation_service_switch_and_close_do_not_prompt(self):
        with patch.object(self.dialog._changes, 'ask') as ask:
            self.dialog.nav.setCurrentRow(self.dialog._nav_row('权限'))
            self.dialog._services.selector.setCurrentIndex(1)
            self.dialog.nav.setCurrentRow(self.dialog._nav_row('环境'))
            self.assertTrue(self.dialog.close())
        ask.assert_not_called()
        self.assertFalse(self.saved().exists())

    def test_focus_or_reverted_edits_are_not_unsaved_changes(self):
        self.edit()
        self.edit('')
        self.dialog._mark_dirty()  # editingFinished with an unchanged value.
        with patch.object(self.dialog._changes, 'ask') as ask:
            self.dialog.nav.setCurrentRow(self.dialog._nav_row('项目规格'))
        ask.assert_not_called()
        self.assertFalse(self.dialog._dirty)

    def test_selected_workflow_source_drafts_save_and_discard_through_ai_configuration(self):
        from core.md_plugins.flowchart_edit import new_flowchart_source
        source = new_flowchart_source('检查') + '\n\n' + new_flowchart_source('发布')
        self.dialog.predefined_text.setPlainText(source)
        self.assertTrue(self.dialog._save_changes())
        library = self.dialog.workflow_list
        library.set_source_mode(True)
        library.selected_source.setPlainText(library.selected_source.toPlainText().replace('检查问题原因', '修改分析要求'))
        library.list.setCurrentRow(1)
        self.assertNotIn('修改分析要求', library.selected_source.toPlainText())
        self.assertTrue(self.dialog._changes.refresh())
        self.assertTrue(self.dialog._save_changes())
        saved = ai_config.load_config(self.folder.name).predefined_tasks
        self.assertIn('修改分析要求', saved)
        self.assertIn('name: 发布', saved)
        library.selected_source.setPlainText('invalid unfinished source')
        self.assertTrue(self.dialog._changes.refresh())
        self.dialog._changes.discard()
        self.assertEqual(library.document_source(), saved)
        self.assertNotIn('invalid unfinished source', library.selected_source.toPlainText())

    def test_paste_between_projects_reserves_the_target_policy_and_only_saves_on_apply(self):
        from core.md_plugins.flowchart_edit import new_flowchart_source
        from core.project.predefined_tasks import definitions
        from core.project.workflow_policy import INITIAL_WORKFLOW

        original = new_flowchart_source('项目流程')
        self.dialog.predefined_text.setPlainText(original)
        self.assertTrue(self.dialog._save_changes())
        self.dialog.workflow_list.copy_button.click()
        self.assertFalse(self.dialog._changes.refresh())
        with tempfile.TemporaryDirectory() as folder:
            target = AIConfigDialog(folder, initial_page='预定义工作流', workflow_canvas_factory=FakeCanvas)
            try:
                target.project_panel.workflow.set_draft(INITIAL_WORKFLOW)
                target.workflow_list.paste_button.click()
                self.assertEqual(target.workflow_list.list.currentItem().text(), '项目流程副本')
                self.assertTrue(target._changes.refresh())
                self.assertFalse(Path(ai_config.project_config_path(folder)).exists())
                self.assertTrue(target._save_changes())
                saved = ai_config.load_config(folder)
                self.assertEqual(saved.project_context['workflow'], INITIAL_WORKFLOW)
                imported = definitions(saved.predefined_tasks)['flowchart', '项目流程副本']
                self.assertEqual(imported.splitlines()[1:], original.splitlines()[1:])
            finally:
                target._changes.ready = False
                target.reject()
                target.deleteLater()
        self.assertEqual(ai_config.load_config(self.folder.name).predefined_tasks, original)

    def test_loop_workflow_source_save_and_discard_follow_the_ai_config_transaction(self):
        from core.project.workflow_source import new_source
        from core.md_plugins.loop import find_loops
        source = new_source('flowchart', '检查') + '\n\n' + new_source('loop', '批量验证')
        self.dialog.predefined_text.setPlainText(source)
        self.assertTrue(self.dialog._save_changes())
        library = self.dialog.workflow_list
        library.list.setCurrentRow(1)
        library.set_source_mode(True)
        library.selected_source.setPlainText(library.selected_source.toPlainText().replace('- 待处理对象', '- repo-a\n- repo-b'))
        self.assertTrue(self.dialog._save_changes())
        saved = ai_config.load_config(self.folder.name).predefined_tasks
        self.assertEqual(find_loops(saved)[0].items, ('repo-a', 'repo-b'))
        invalid = saved.replace('concurrency: 1', 'concurrency: 0')
        config = self.dialog._collect_all()
        config.predefined_tasks = invalid
        self.assertIn('正整数', self.dialog._validate(config))
        library.selected_source.setPlainText('unfinished loop')
        self.dialog._changes.discard()
        self.assertEqual(library.document_source(), saved)
        self.assertNotIn('unfinished loop', library.selected_source.toPlainText())

    def test_save_page_switch_writes_configuration_and_clears_dirty_state(self):
        self.edit()
        with self.choose(BUTTONS.Save) as ask:
            row = self.dialog._nav_row('环境')
            self.dialog.nav.setCurrentRow(row)
        ask.assert_called_once()
        self.assertEqual(self.dialog.stack.currentIndex(), row)
        self.assertEqual(ai_config.load_config(self.folder.name).project_spec, 'pending specification')
        self.assertFalse(self.dialog._dirty)
        with patch.object(self.dialog._changes, 'ask') as again:
            self.dialog.reject()
        again.assert_not_called()

    def test_discard_page_switch_restores_all_saved_values_without_writing(self):
        baseline = deepcopy(self.dialog._baseline)
        self.edit()
        self.dialog._services.timeout.setValue(75)
        with self.choose(BUTTONS.Discard):
            row = self.dialog._nav_row('权限')
            self.dialog.nav.setCurrentRow(row)
        self.assertEqual(self.dialog.stack.currentIndex(), row)
        self.assertEqual(self.dialog.spec_text.toPlainText(), baseline['project_spec'])
        self.assertEqual(self.dialog._baseline, baseline)
        self.assertFalse(self.dialog._dirty)
        self.assertFalse(self.saved().exists())

    def test_cancel_page_switch_restores_selection_and_retains_draft(self):
        previous = self.dialog.stack.currentIndex()
        self.edit()
        with self.choose(BUTTONS.Cancel):
            self.dialog.nav.setCurrentRow(self.dialog._nav_row('环境'))
        self.assertEqual(self.dialog.nav.currentRow(), previous)
        self.assertEqual(self.dialog.stack.currentIndex(), previous)
        self.assertEqual(self.dialog.spec_text.toPlainText(), 'pending specification')
        self.assertTrue(self.dialog._dirty)

    def test_service_switch_cancel_stays_in_current_service(self):
        self.edit()
        with self.choose(BUTTONS.Cancel):
            self.dialog._services.selector.setCurrentIndex(1)
        self.assertEqual(self.dialog._services.provider, 'claude')
        self.assertEqual(self.dialog._services.selector.currentData(), 'claude')
        self.assertEqual(self.dialog.spec_text.toPlainText(), 'pending specification')

    def test_service_switch_save_or_discard_resolves_old_draft_before_new_service(self):
        for button in (BUTTONS.Save, BUTTONS.Discard):
            self.edit('keep' if button == BUTTONS.Save else 'discard')
            with self.choose(button):
                self.dialog._services.selector.setCurrentIndex(1)
            self.assertEqual(self.dialog._services.provider, 'chatgpt')
            self.assertEqual(self.dialog.spec_text.toPlainText(), 'keep')
            self.assertFalse(self.dialog._dirty)
            self.dialog._services.selector.setCurrentIndex(0)
        self.assertEqual(ai_config.load_config(self.folder.name).project_spec, 'keep')

    def test_save_failure_prevents_close_and_keeps_timer_and_draft(self):
        self.edit()
        with self.choose(BUTTONS.Save), patch('ui.ai_config_dialog.ai_config.save_config', side_effect=OSError('write failed')), \
             patch('ui.ai_config_dialog.QMessageBox.critical') as error:
            self.assertFalse(self.dialog.close())
        error.assert_called_once()
        self.assertTrue(self.dialog.isVisible())
        self.assertTrue(self.dialog._timer.isActive())
        self.assertFalse(self.dialog._ping_closed)
        self.assertTrue(self.dialog._dirty)

    def test_validation_or_json_error_does_not_navigate_or_save(self):
        self.dialog._services.selector.setCurrentIndex(self.dialog._services.selector.findData('opencode'))
        self.dialog._services.providers.setPlainText('{broken')
        previous = self.dialog.stack.currentIndex()
        with self.choose(BUTTONS.Save), patch('ui.ai_config_dialog.QMessageBox.warning') as warning:
            self.dialog.nav.setCurrentRow(self.dialog._nav_row('环境'))
        warning.assert_called_once()
        self.assertEqual(self.dialog.stack.currentIndex(), previous)
        self.assertEqual(self.dialog.nav.currentRow(), previous)
        self.assertFalse(self.saved().exists())
        with self.choose(BUTTONS.Discard):
            self.dialog.nav.setCurrentRow(self.dialog._nav_row('环境'))
        self.assertEqual(self.dialog._services.providers.toPlainText(), '{}')

    def test_close_and_escape_cancel_remain_visible_then_discard_exits(self):
        self.edit()
        with self.choose(BUTTONS.Cancel):
            self.assertFalse(self.dialog.close())
            QTest.keyClick(self.dialog, Qt.Key.Key_Escape)
        self.assertTrue(self.dialog.isVisible())
        with self.choose(BUTTONS.Discard):
            self.assertTrue(self.dialog.close())
        self.assertFalse(self.dialog.isVisible())
        self.assertFalse(self.saved().exists())

    def test_accept_and_restart_are_guarded_before_restart_side_effects(self):
        restarted = Mock()
        self.dialog.restart_session_requested.connect(restarted)
        self.edit()
        with self.choose(BUTTONS.Cancel):
            self.dialog.accept()
            self.dialog._on_restart_session()
        self.assertTrue(self.dialog.isVisible())
        restarted.assert_not_called()
        with self.choose(BUTTONS.Save):
            self.dialog._on_restart_session()
        restarted.assert_called_once()
        self.assertEqual(self.dialog.result(), QDialog.DialogCode.Accepted)
        self.assertTrue(self.saved().exists())

    def test_preset_draft_does_not_replace_saved_baseline(self):
        previous = deepcopy(self.dialog._baseline)
        draft = ai_config.from_dict({**previous, 'model': 'preset-model', 'project_spec': 'preset spec'})
        self.dialog._reload_config(draft)
        self.assertEqual(self.dialog._baseline, previous)
        with self.choose(BUTTONS.Discard):
            self.dialog.nav.setCurrentRow(self.dialog._nav_row('环境'))
        self.assertEqual(self.dialog.model_edit.text(), previous['model'])
        self.assertEqual(self.dialog.spec_text.toPlainText(), previous['project_spec'])

    def test_predefined_canvas_edits_participate_in_ai_config_save_and_discard(self):
        from tests.test_flowchart_editor_ui import FakeCanvas, SOURCE
        from ui.components.flowchart_editor import FlowchartEditorDialog
        self.dialog.predefined_text.setPlainText(SOURCE)
        class Editor(FlowchartEditorDialog):
            def __init__(self, parent, **kwargs):
                super().__init__(parent, canvas_factory=FakeCanvas, **kwargs)
            def exec(self):
                self.canvas.document['nodes'][0]['data']['body'] = '来自预定义工作流画布'
                self.save()
                return self.result()
        self.dialog.workflow_list._editor_factory = Editor
        with patch('ui.components.flowchart_view_state.FlowchartViewState.save'):
            self.dialog.workflow_list.edit()
        self.assertIn('来自预定义工作流画布', self.dialog.predefined_text.toPlainText())
        self.assertIn('来自预定义工作流画布', self.dialog._collect_all().predefined_tasks)
        self.assertTrue(self.dialog._dirty)
        self.assertFalse(self.saved().exists())
        with self.choose(BUTTONS.Save):
            self.dialog.nav.setCurrentRow(self.dialog._nav_row('权限'))
        self.assertIn('来自预定义工作流画布', ai_config.load_config(self.folder.name).predefined_tasks)
        self.dialog.predefined_text.setPlainText(SOURCE)
        with self.choose(BUTTONS.Discard):
            self.dialog.reject()
        self.assertIn('来自预定义工作流画布', ai_config.load_config(self.folder.name).predefined_tasks)

    def test_application_close_guard_honors_cancel_then_save(self):
        self.edit()
        with self.choose(BUTTONS.Cancel):
            self.assertFalse(close_ai_config_dialogs(self.parent))
        self.assertTrue(self.dialog.isVisible())
        with self.choose(BUTTONS.Save):
            self.assertTrue(close_ai_config_dialogs(self.parent))
        self.assertEqual(ai_config.load_config(self.folder.name).project_spec, 'pending specification')

    def test_main_window_stops_shutdown_before_any_cleanup_when_config_cancelled(self):
        from ui.main_window import MainWindow
        self.edit()
        event = QCloseEvent()
        with self.choose(BUTTONS.Cancel):
            MainWindow.closeEvent(self.parent, event)
        self.assertFalse(event.isAccepted())
        self.assertTrue(self.dialog.isVisible())

    def test_actual_prompt_has_save_discard_cancel_and_safe_escape(self):
        captured = []
        def inspect():
            box = QApplication.activeModalWidget()
            captured.extend(box.button(button).text() for button in (BUTTONS.Save, BUTTONS.Discard, BUTTONS.Cancel))
            self.assertEqual(box.defaultButton(), box.button(BUTTONS.Save))
            QTest.keyClick(box, Qt.Key.Key_Escape)
        self.edit()
        QTimer.singleShot(0, inspect)
        self.dialog.reject()
        self.assertEqual(captured, ['保存', '放弃更改', '取消'])
        self.assertTrue(self.dialog.isVisible())
