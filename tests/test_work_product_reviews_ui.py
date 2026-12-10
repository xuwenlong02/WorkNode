"""Review persistence, file-menu targeting and AI dispatch without real AI calls."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication, QMenu, QMessageBox, QPushButton
from core.documents.reviews import DocumentReviewStore
from core.documents.markdown_files import read_markdown_file
from tests.test_work_products_files import FakePreview, FakeRunner, synchronous_document_scan
from ui.work_products.doc_page import DocPageWidget
from ui.editor.file_tree_widget import FileTreeWidget
from ui.components.local_path_menu import build_path_menu


class ProductReviewUITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.first, self.second = self.root / 'a.md', self.root / 'b.md'
        self.first.write_text('# First\n\nNeeds review.\n', encoding='utf-8')
        self.second.write_text('# Second\n', encoding='utf-8')
        for mocked in (patch('ui.work_products.doc_page.MarkdownPreview', FakePreview),
                       patch('ui.work_products.doc_page.run_cpu', return_value=None),
                       patch('ui.work_products.document_loader.run_cpu', synchronous_document_scan)):
            mocked.start()
            self.addCleanup(mocked.stop)
        self.runner = FakeRunner()
        self.page = DocPageWidget('requirements', ai_runner=self.runner)
        self.addCleanup(self.page.close)
        self.page.set_project(str(self.root), 'project')
        self.page._open_file(str(self.first))
        self.review = self.page.review

    def send(self, action='add', **fields):
        payload = dict(action=action, token=self.review.view.token, request='1', start=3, end=3, body='Clarify protocol.')
        payload.update(fields)
        self.review.handle_action(json.dumps(payload))

    def check(self, path):
        for row in range(self.page.file_list.count()):
            item = self.page.file_list.item(row)
            if item.data(Qt.ItemDataRole.UserRole) == str(path):
                item.setCheckState(Qt.CheckState.Checked)

    def test_add_delete_reopen_and_file_switch_keep_notes_bound_to_original_file(self):
        self.send()
        self.assertEqual(len(self.review.comments), 1)
        self.page._open_file(str(self.second))
        self.assertEqual(self.review.comments, [])
        self.page._open_file(str(self.first))
        note = self.review.comments[0]
        self.send('delete', id=note['id'])
        self.assertEqual(self.review.comments, [])
        self.assertEqual(self.first.read_text('utf-8'), '# First\n\nNeeds review.\n')

    def test_stale_page_and_external_edits_do_not_save_comment_at_wrong_position(self):
        token = self.review.view.token
        self.page._open_file(str(self.second))
        with patch.object(self.review.view, 'feedback') as reply:
            self.send(token=token)
            self.assertTrue(reply.call_args.args[1])
        self.page._open_file(str(self.first))
        self.first.write_text('Externally changed', encoding='utf-8')
        with patch.object(self.review.view, 'feedback') as reply:
            self.send()
            self.assertIn('外部修改', reply.call_args.args[1])
        self.assertEqual(DocumentReviewStore(str(self.root)).load(self.first).comments, ())

    def test_saved_review_can_be_relocated_without_adding_a_new_review(self):
        self.send()
        note = self.review.comments[0]
        self.send('move', id=note['id'], start=1, end=1)
        self.assertEqual(len(self.review.comments), 1)
        self.assertEqual(self.review.comments[0]['id'], note['id'])
        self.assertEqual(self.review.comments[0]['location'], (1, 1))
        self.assertEqual(self.review.comments[0]['body'], note['body'])

    def test_only_explicit_send_starts_ai_with_current_file_reviews_and_model_configuration(self):
        self.send()
        self.check(self.first)
        self.page.ai_assistant.request_execution = Mock()
        self.page.btn_generate.click()
        self.assertFalse(hasattr(self.runner, 'request'))
        callback = self.page.ai_assistant.request_execution.call_args.args[1]
        callback('Keep it brief', 'acceptEdits', {'provider': 'chatgpt', 'spec_review_enabled': False})
        sent = self.runner.request
        self.assertIn('Clarify protocol.', sent['prompt'])
        self.assertIn(json.dumps(str(self.first)), sent['prompt'])
        self.assertNotIn(str(self.second), sent['prompt'])
        self.assertEqual(sent['provider'], 'chatgpt')
        self.assertFalse(sent['spec_review_enabled'])
        self.assertEqual(sent['cwd'], str(self.root))
        self.first.write_text('# First\n\nProtocol clarified.\n', encoding='utf-8')
        sent['on_finished'](0, '')
        self.assertIn('Protocol clarified.', self.page.preview.text)
        self.assertEqual(len(self.review.comments), 1)
        self.assertIsNone(self.review.comments[0]['location'])

    def test_one_ai_entry_uses_the_same_dialog_with_or_without_reviews(self):
        self.assertEqual(self.page.btn_generate.text(), '✨ AI')
        self.assertFalse(any('AI' in b.text() for b in self.review.bar.findChildren(QPushButton)))
        with patch.object(self.page, '_on_generate') as generate:
            self.page.btn_generate.click()
            generate.assert_called_once()
            self.send()
            self.check(self.first)
            self.assertIn('1 条评审意见', self.page.btn_generate.toolTip())
            self.page.btn_generate.click()
            self.page._open_file(str(self.second))
            self.page.btn_generate.click()
            self.assertEqual(generate.call_count, 3)

    def test_ai_entry_accepts_queued_tasks_and_review_errors_do_not_block_it(self):
        self.send()
        self.runner.is_running = True
        self.page._on_runner_state(True)
        self.assertTrue(self.page.btn_generate.isEnabled())
        self.runner.is_running = False
        self.page._on_runner_state(False)
        self.assertTrue(self.page.btn_generate.isEnabled())
        self.review.error = 'broken record'
        self.review.sync_state()
        self.assertTrue(self.page.btn_generate.isEnabled())

    def test_preview_switch_while_ai_dialog_is_open_keeps_the_checked_target(self):
        self.send()
        self.check(self.first)
        self.page.ai_assistant.request_execution = Mock()
        self.page._on_ai()
        callback = self.page.ai_assistant.request_execution.call_args.args[1]
        self.page._open_file(str(self.second))
        callback('', 'acceptEdits', {})
        tail = self.runner.request['prompt'].split('## 勾选的文件', 1)[1].split('\n', 1)[1]
        self.assertEqual(json.JSONDecoder().raw_decode(tail)[0], [str(self.first)])
        self.assertIn('Clarify protocol.', self.runner.request['prompt'])

    def test_ai_completion_preserves_newer_file_selection_and_failed_run_preserves_reviews(self):
        self.send()
        self.check(self.first)
        self.page._on_generate_confirmed('', 'acceptEdits', {})
        finished = self.runner.request['on_finished']
        self.page._open_file(str(self.second))
        finished(1, 'failed')
        self.assertEqual(self.page._current_file, str(self.second))
        self.assertEqual(self.page.preview.text, read_markdown_file(str(self.second)))
        self.assertEqual(len(DocumentReviewStore(str(self.root)).load(self.first).comments), 1)

    def test_file_menu_is_shared_with_code_tree_and_targets_clicked_file(self):
        tree = FileTreeWidget()
        self.addCleanup(tree.close)
        tree.set_root_path(str(self.root))
        menu = build_path_menu(self.page.file_actions, str(self.second), parent=self.page,
                               reload=self.page.refresh_files, preview=self.page._open_file)
        original = tree.build_file_menu(str(self.second))
        self.assertEqual([a.text() for a in menu.actions()], [a.text() for a in original.actions()])
        next(a for a in menu.actions() if a.text() == ' 复制路径').trigger()
        self.assertEqual(QApplication.clipboard().text(), str(self.second))
        self.assertEqual(self.page._current_file, str(self.first))
        next(a for a in menu.actions() if '打开预览' in a.text()).trigger()
        self.assertEqual(self.page._current_file, str(self.second))
        with patch.object(QMenu, 'exec', return_value=None) as execute:
            self.page.file_list.customContextMenuRequested.emit(self.page.file_list.visualItemRect(self.page.file_list.item(0)).center())
            execute.assert_called_once()

    def test_copy_from_products_can_paste_in_code_tree_and_rename_keeps_review_notes(self):
        self.send()
        target = self.root / 'folder'
        target.mkdir()
        tree = FileTreeWidget()
        self.addCleanup(tree.close)
        tree.set_root_path(str(self.root))
        self.page.file_actions._copy_item(str(self.first))
        tree._paste_item(str(target))
        self.assertEqual((target / self.first.name).read_bytes(), self.first.read_bytes())
        with patch('ui.components.local_path_actions.QInputDialog.getText', return_value=('renamed.md', True)):
            self.page.file_actions._rename_item(str(self.first))
        self.assertEqual(self.page._current_file, str(self.root / 'renamed.md'))
        self.assertEqual(len(self.review.comments), 1)
        self.assertFalse(self.first.exists())

    def test_renaming_unselected_document_preserves_its_reviews_without_switching_current_file(self):
        store = DocumentReviewStore(str(self.root))
        store.add(self.second, read_markdown_file(str(self.second)), 1, 1, 'Second review')
        with patch('ui.components.local_path_actions.QInputDialog.getText', return_value=('changed.md', True)):
            self.page.file_actions._rename_item(str(self.second))
        self.assertEqual(self.page._current_file, str(self.first))
        self.assertEqual(len(store.load(self.root / 'changed.md').comments), 1)

    def test_delete_confirmation_and_filesystem_errors_leave_open_document_untouched(self):
        with patch('ui.components.local_path_actions.QMessageBox.question', return_value=QMessageBox.StandardButton.No):
            self.page.file_actions._delete_item(str(self.second))
        self.assertTrue(self.second.exists())
        self.assertEqual(self.page._current_file, str(self.first))
        with patch('ui.components.local_path_actions.QInputDialog.getText', return_value=('../escaped.md', True)), \
             patch('ui.components.local_path_actions.QMessageBox.critical') as error:
            self.page.file_actions._rename_item(str(self.second))
            error.assert_called_once()
        self.assertTrue(self.second.exists())


if __name__ == '__main__':
    unittest.main()
