"""Selected-session maintenance through the actual Qt dialog and async callbacks."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from PyQt6.QtCore import QCoreApplication, Qt
from PyQt6.QtWidgets import QApplication, QMessageBox
if QApplication.instance() is None:
    QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)

from core.ai_module.local_transcripts import append_message, messages
from core.ai_module.session_providers import record_session_provider
from tests.document_preview_stub import NativeDocumentPreview
from ui.components.session_manager_dialog import SessionManagerDialog


class Preview(NativeDocumentPreview):
    def set_project_path(self, path):
        self._project_path = path


class SessionManagerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='worknode-session-ui-')
        self.addCleanup(temp.cleanup)
        self.project = temp.name
        self.sid = 'ses_selected'
        self.other = 'ses_other'
        for sid in (self.sid, self.other):
            record_session_provider(self.project, sid, 'opencode')
            append_message(self.project, sid, 'user', 'History ' + sid, 'opencode')
        self.jobs = []
        self.changes = []
        for target, value in (
            ('ui.components.session_manager_dialog.MarkdownPreview', Preview),
            ('ui.components.session_manager_dialog.SessionManagerDialog._read_native', lambda *args: None),
            ('utils.async_worker.run_cpu', self.defer),
        ):
            patcher = patch(target, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.native = AsyncMock()
        patcher = patch('core.ai_module.opencode_protocol.maintenance.delete_history', self.native)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.question = self.enter(patch.object(QMessageBox, 'question', return_value=QMessageBox.StandardButton.Yes))
        self.warning = self.enter(patch.object(QMessageBox, 'warning'))
        self.dialog = self.open_dialog()
        self.dialog.session_modified.connect(lambda *args: self.changes.append(args))
        self.select(self.sid)

    def enter(self, patcher):
        value = patcher.start()
        self.addCleanup(patcher.stop)
        return value

    def defer(self, fn, ready, failed):
        job = (fn, ready, failed)
        self.jobs.append(job)
        return job

    def complete(self):
        fn, ready, failed = self.jobs.pop(0)
        try:
            result = fn()
        except Exception as error:
            failed(str(error))
        else:
            ready(result)

    def open_dialog(self):
        dialog = SessionManagerDialog(self.project, self.sid, provider='opencode')
        self.addCleanup(dialog.deleteLater)
        return dialog

    def select(self, sid, dialog=None):
        dialog = dialog or self.dialog
        for index in range(dialog.session_list.count()):
            if dialog.session_list.item(index).data(Qt.ItemDataRole.UserRole) == sid:
                dialog.session_list.setCurrentRow(index)
                return
        self.fail('Session not present: ' + sid)

    def test_shared_session_preview_includes_other_services_latest_messages(self):
        from core.ai_module.config import AIConfig
        from core.ai_module.shared_conversations import prepare_conversation
        _, _, conversation = prepare_conversation('Continue in ChatGPT', AIConfig(
            cwd=self.project, provider='chatgpt', session_id=self.sid, resume=True))
        conversation.bind('codex-shared')
        conversation.append('assistant', 'Latest shared result from ChatGPT')
        self.dialog._load_session_messages(self.sid)
        text = self.dialog.messages_preview._buffer
        self.assertIn('History '+self.sid, text)
        self.assertIn('Latest shared result from ChatGPT', text)

    def test_clear_preserves_empty_row_across_reload_and_native_refresh(self):
        old_generation = self.dialog._native_generation
        self.dialog.clear_btn.click()
        self.assertTrue(self.dialog._mutation_busy)
        self.assertFalse(self.dialog.session_list.isEnabled())
        self.assertGreater(self.dialog._native_generation, old_generation)
        self.complete()
        self.assertFalse(self.dialog._mutation_busy)
        self.assertEqual(self.changes, [(self.sid, 'clear')])
        self.assertEqual(self.dialog._selected_session_id, self.sid)
        self.assertIn('已清空', self.dialog.messages_preview._buffer)
        self.assertTrue(messages(self.project, self.other, 'opencode'))
        # Simulate the native service returning no sessions after deletion.
        self.dialog._native_sessions_loaded([])
        self.assertEqual(self.dialog.session_list.count(), 1)
        self.assertEqual(self.dialog._selected_session_id, self.sid)
        self.assertIn('已清空', self.dialog.messages_preview._buffer)
        reopened = self.open_dialog()
        self.select(self.sid, reopened)
        self.assertIn('已清空', reopened.messages_preview._buffer)

    def test_clear_last_session_retains_a_selectable_empty_row(self):
        from core.ai_module.local_transcripts import transcript_path
        transcript_path(self.project, self.other, 'opencode').unlink()
        self.dialog.clear_btn.click()
        self.complete()
        reopened = self.open_dialog()
        self.assertEqual(reopened.session_list.count(), 1)
        self.select(self.sid, reopened)
        self.assertTrue(reopened.clear_btn.isEnabled())

    def test_delete_current_unbinds_and_late_native_result_cannot_restore_it(self):
        pointer = Path(self.project) / '.worknode/session_id.txt'
        pointer.write_text(self.sid, encoding='utf-8')
        self.dialog.delete_btn.click()
        self.complete()
        self.assertEqual(self.changes, [(self.sid, 'delete')])
        self.assertEqual(self.dialog.current_session_id, '')
        self.assertEqual(pointer.read_text(encoding='utf-8'), '')
        stale = SimpleNamespace(session_id=self.sid, summary='Stale', last_modified=1)
        self.dialog._native_sessions_loaded([stale])
        self.assertEqual(self.dialog.session_list.count(), 1)
        self.assertIsNone(self.dialog.session_list.item(0).data(Qt.ItemDataRole.UserRole))
        self.assertFalse(self.dialog.delete_btn.isEnabled())
        self.assertTrue(messages(self.project, self.other, 'opencode'))

    def test_cancel_confirmation_does_not_start_a_job(self):
        self.question.return_value = QMessageBox.StandardButton.No
        self.dialog.delete_btn.click()
        self.assertFalse(self.jobs)
        self.native.assert_not_awaited()
        self.assertTrue(messages(self.project, self.sid, 'opencode'))

    def test_failure_keeps_selection_and_history_and_shows_error(self):
        self.native.side_effect = RuntimeError('backend refused')
        self.dialog.clear_btn.click()
        self.complete()
        self.warning.assert_called_once()
        self.assertEqual(self.changes, [])
        self.assertEqual(self.dialog._selected_session_id, self.sid)
        self.assertTrue(self.dialog.delete_btn.isEnabled())
        self.assertIn('History ' + self.sid, self.dialog.messages_preview._buffer)

    def test_running_session_is_reported_without_calling_backend(self):
        from core.ai_module.session_maintenance import begin_run, finish_run
        token, _ = begin_run(self.project, 'opencode', self.sid)
        try:
            self.dialog.delete_btn.click()
            self.complete()
        finally:
            finish_run(token)
        self.native.assert_not_awaited()
        self.assertIn('正在运行', self.warning.call_args.args[2])
        self.assertTrue(messages(self.project, self.sid, 'opencode'))

    def test_config_failure_is_displayed_before_any_mutation(self):
        with patch.object(self.dialog, '_native_config', side_effect=ValueError('bad config')):
            self.dialog.delete_btn.click()
        self.warning.assert_called_once()
        self.assertFalse(self.dialog._mutation_busy)
        self.assertFalse(self.jobs)

    def test_start_work_updates_current_binding_and_respects_a_later_selection(self):
        from ui.start_work import StartWorkPanel
        for operation, selection in (('clear', None), ('delete', None), ('delete', 'ses_other')):
            with self.subTest(operation=operation, selection=selection):
                dialog = Mock()
                panel = SimpleNamespace(_project=SimpleNamespace(local_path=self.project, session_id=self.sid),
                    ai_assistant=SimpleNamespace(get_run_options=lambda: {'provider': 'opencode'}),
                    _ai_session_started=True, _force_new_session=False, _fork_source_session_id=self.sid,
                    ai_output_signal=Mock(), set_fork_source=Mock(), _on_inherit_context_ready=Mock())
                def execute():
                    dialog.session_modified.connect.call_args.args[0](self.sid, operation)
                    if selection:
                        dialog.session_selected.connect.call_args.args[0](selection)
                dialog.exec.side_effect = execute
                with patch('ui.components.session_manager_dialog.SessionManagerDialog', return_value=dialog):
                    StartWorkPanel._on_session_manage_requested(panel)
                self.assertEqual(panel._project.session_id, selection or (self.sid if operation == 'clear' else ''))
                self.assertEqual(panel._force_new_session, operation == 'delete' and not selection)
                self.assertIsNone(panel._fork_source_session_id)


if __name__ == '__main__':
    unittest.main()
