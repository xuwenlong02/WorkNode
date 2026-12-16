"""Processed cards stay removed or locked when new cards trigger a replay."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import Mock

from core.ai_module import pending_questions as store
from ui.main_window import MainWindow
from ui.widgets.markdown_preview import MarkdownPreview
from ui.pending_questions_window import PendingQuestionsWindow


class PendingCardReplayTests(unittest.TestCase):
    def setUp(self):
        self.preview = MarkdownPreview.__new__(MarkdownPreview)
        self.preview._append_log = []
        self.preview._buffer = ''
        self.preview._active_run_id = ''
        self.preview._last_marker_run_id = ''
        self.preview._page_initialized = True
        self.preview._page_ready = True
        self.preview._needs_render = False
        self.preview._inject_dom = Mock()
        self.preview._markdown_to_html = lambda text: text
        self.page = Mock()
        self.preview.web = SimpleNamespace(page=lambda: self.page)

    def append_card(self, qid='old', **kwargs):
        self.preview.append_ask_user(qid, {'questions': [
            {'question': '确认 ' + qid, 'options': [], 'needs_ai_followup': True}
        ]}, pending=True, **kwargs)

    def test_hidden_card_does_not_return_with_new_cards_during_loading(self):
        self.append_card()
        self.preview._page_ready = False
        self.preview.remove_ask_card('old')
        self.append_card('new')
        replay = self.preview._replay_append_log()
        self.assertNotIn('id="ask-old"', replay)
        self.assertIn('id="ask-new"', replay)
        self.assertTrue(self.preview._needs_render)

    def test_latest_status_and_lock_survive_replay_alongside_new_cards(self):
        self.append_card(status='排队中', answered=True)
        self.preview.mark_ask_user_state('old', '正在处理', lock_process=True)
        self.preview.mark_ask_user_state('old', '已完成 <检查>', lock_process=True)
        self.preview._page_ready = False
        self.append_card('new')
        old = self.preview._append_log[0][1]
        self.assertIn('answered', old.split('>', 1)[0])
        self.assertIn('class="pending-btn pending-process disabled" disabled', old)
        self.assertEqual(old.count('ask-answered-note'), 1)
        self.assertIn('已完成 &lt;检查&gt;', old)
        self.assertNotIn('排队中', old)
        self.assertNotIn('正在处理', old)
        self.assertIn(old, self.preview._replay_append_log())

    def test_status_change_while_loading_is_retained_without_updating_old_dom(self):
        self.append_card()
        self.preview._page_ready = False
        self.page.reset_mock()
        self.preview.mark_ask_user_state('old', '已完成', lock_process=True)
        self.assertTrue(self.preview._needs_render)
        self.page.runJavaScript.assert_not_called()
        self.assertIn('已完成', self.preview._replay_append_log())

    def test_queue_can_be_unlocked_and_other_cards_are_untouched(self):
        self.append_card()
        self.append_card('old-other')
        other = self.preview._append_log[1]
        self.preview.mark_ask_user_state('old', '正在处理', lock_process=True)
        self.preview.mark_ask_user_state('old', '排队中')
        self.assertNotIn('pending-process disabled', self.preview._append_log[0][1])
        self.assertEqual(self.preview._append_log[1], other)
        self.preview.remove_ask_card('old')
        self.preview.remove_ask_card('old')
        self.assertEqual(self.preview._append_log, [other])

    def test_all_submitted_states_except_queued_lock_processing_in_history(self):
        for status in ('answered', 'processing', 'completed', 'consumed', 'ignored', 'failed', 'interrupted'):
            with self.subTest(status=status):
                mark = Mock()
                window = SimpleNamespace(_records=[('p', '/p', [{'id': 'q', 'status': 'pending'}])],
                    _update_counts=Mock(), hide_answered=lambda: False,
                    _preview=SimpleNamespace(mark_ask_user_state=mark))
                PendingQuestionsWindow._mark_status(window, 'q', status, status)
                mark.assert_called_once_with('q', status, lock_process=status != 'answered')

    def test_submitted_human_card_is_archived_and_not_sent_again_with_new_cards(self):
        with tempfile.TemporaryDirectory() as root:
            record = store.new_record('old', 'p', 'r', questions=[
                {'question': '人工确认', 'options': []}])
            store.add_pending(root, record)
            self.preview.append_ask_user('old', record, pending=True)
            window = SimpleNamespace(_records=[('p', root, [record])],
                _cards={'old': record}, _card_project={'old': root},
                _preview=self.preview, _update_counts=Mock(), hide_answered=lambda: True)
            window._hide_card = PendingQuestionsWindow._hide_card.__get__(window)
            window._mark_status = PendingQuestionsWindow._mark_status.__get__(window)
            enqueue = Mock()
            host = SimpleNamespace(_pending_qid_project={'old': root}, _pending_nonblocking={'old'},
                _pending_window=window, _refresh_pending_badge=Mock(),
                _panel_for_project_dir=lambda path: SimpleNamespace(handle_pending_answers=enqueue))
            self.preview._page_ready = False
            self.assertTrue(MainWindow._save_pending_answer(host, 'old',
                {'answered': True, 'responses': [{'question': '人工确认', 'answers': ['通过']}]}))
            self.append_card('new')
            self.assertNotIn('id="ask-old"', self.preview._replay_append_log())
            self.assertEqual(store.find_pending(root, 'old')['status'], 'completed')
            self.assertEqual(store.unconsumed_answers(root), [])
            self.assertFalse(MainWindow._save_pending_answer(host, 'old', {'answered': True}))
            enqueue.assert_not_called()


if __name__ == '__main__':
    unittest.main()
