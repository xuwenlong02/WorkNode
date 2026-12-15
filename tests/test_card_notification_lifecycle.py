"""Desktop popup copies follow answers, expiry and notification batch boundaries."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from ui.components.card_notification import CardNotificationWindow
from ui.main_window import MainWindow
from ui.widgets.markdown_preview import MarkdownPreview


class DesktopNotificationTests(unittest.TestCase):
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
        self.preview.clear = Mock(side_effect=self.preview._append_log.clear)
        self.window = SimpleNamespace(_preview=self.preview, _title_label=Mock(), _show=Mock(), hide=Mock())
        for name in ('show_ask_user', 'show_permission', 'mark_resolved', 'clear'):
            setattr(self.window, name, getattr(CardNotificationWindow, name).__get__(self.window))
        self.host = SimpleNamespace(_card_notif=self.window, _notif_pending={}, _notify_card=Mock(),
            _pending_ask_meta={}, _pending_permission_meta={}, _save_pending_answer=Mock(return_value=False),
            _ws_alive=lambda ctx: False)
        self.host._pop_notif_pending = MainWindow._pop_notif_pending.__get__(self.host)

    def show(self, kind, card_id):
        payload = ({'questions': [{'question': '请选择 ' + card_id, 'options': [{'label': '继续'}]}]}
                   if kind == 'ask' else {'tool_name': 'Bash', 'input': {'command': 'echo ' + card_id}})
        MainWindow._show_card_notif(self.host, kind, card_id, payload, '确认')
        self.host._notify_card.assert_not_called()

    def card_html(self, card_id):
        return next(html for _, html in self.preview._append_log if f'-{card_id}"' in html)

    def test_processed_popup_copy_is_locked_while_another_request_waits(self):
        for kind in ('ask', 'perm'):
            with self.subTest(kind=kind):
                self.setUp()
                self.show(kind, 'first')
                self.show('ask', 'waiting')
                self.host._pop_notif_pending('first')
                first = self.card_html('first')
                self.assertIn('answered', first.split('>', 1)[0])
                self.assertIn(' disabled>', first)
                self.assertNotIn('answered', self.card_html('waiting').split('>', 1)[0])
                self.assertEqual(self.host._notif_pending, {'waiting': 'ask'})
                self.window.hide.assert_not_called()
                self.preview._page_ready = False
                self.show('perm', 'new')
                self.assertIn(first, self.preview._replay_append_log())

    def test_new_batch_drops_resolved_cards_after_all_requests_finish(self):
        self.show('ask', 'old-question')
        self.show('perm', 'old-permission')
        self.host._pop_notif_pending('old-question')
        self.host._pop_notif_pending('old-permission')
        self.window.hide.assert_called_once()
        self.show('ask', 'new')
        replay = self.preview._replay_append_log()
        self.assertNotIn('old-question', replay)
        self.assertNotIn('old-permission', replay)
        self.assertIn('ask-new', replay)
        self.assertEqual(self.host._notif_pending, {'new': 'ask'})

    def test_answers_from_main_output_also_resolve_desktop_copies(self):
        for kind in ('ask', 'perm'):
            with self.subTest(kind=kind):
                self.setUp()
                self.show(kind, 'answered-elsewhere')
                self.show('ask', 'waiting')
                target = Mock()
                if kind == 'ask':
                    self.host._pending_ask_meta['answered-elsewhere'] = (None, 'run', target)
                    with patch('core.bridge.ask_user.resolve_any', return_value=True):
                        MainWindow._on_ask_user_answered(self.host, 'answered-elsewhere', '{"answered":true}')
                    target.mark_ask_user_state.assert_called_once()
                else:
                    self.host._pending_permission_meta['answered-elsewhere'] = (None, 'run', target, 'Bash')
                    with patch('core.bridge.permission.resolve_any', return_value=True):
                        MainWindow._on_permission_answered(self.host, 'answered-elsewhere', '{"allow":true}')
                    target.mark_permission_state.assert_called_once()
                self.assertIn('answered', self.card_html('answered-elsewhere').split('>', 1)[0])
                self.assertEqual(self.host._notif_pending, {'waiting': 'ask'})

    def test_hiding_popup_does_not_discard_unanswered_requests(self):
        self.show('ask', 'unanswered')
        self.window.hide()
        self.show('perm', 'new')
        self.assertIn('ask-unanswered', self.preview._replay_append_log())
        self.assertEqual(self.preview.clear.call_count, 1)

    def test_expired_request_keeps_its_reason_and_other_requests_alive(self):
        self.show('perm', 'expired')
        self.show('ask', 'waiting')
        self.host._pop_notif_pending('expired', '未响应（运行已结束）')
        self.assertIn('未响应（运行已结束）', self.card_html('expired'))
        self.assertEqual(self.host._notif_pending, {'waiting': 'ask'})
        self.window.hide.assert_not_called()

    def test_unknown_resolution_does_not_touch_notification(self):
        self.show('ask', 'waiting')
        before = list(self.preview._append_log)
        self.host._pop_notif_pending('unknown')
        self.assertEqual(self.preview._append_log, before)
        self.window.hide.assert_not_called()

    def test_permission_state_during_loading_is_kept_for_replay(self):
        self.show('perm', 'permission')
        self.preview._page_ready = False
        self.page.reset_mock()
        self.preview.mark_permission_state('permission', '已允许')
        self.preview.mark_permission_state('permission', '已结束 <检查>')
        self.assertTrue(self.preview._needs_render)
        self.page.runJavaScript.assert_not_called()
        html = self.preview._replay_append_log()
        self.assertIn('answered', html.split('>', 1)[0])
        self.assertEqual(html.count('class="perm-note"'), 1)
        self.assertIn('已结束 &lt;检查&gt;', html)


if __name__ == '__main__':
    unittest.main()
