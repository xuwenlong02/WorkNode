"""Active-chain estimates and reviewable handoffs, without AI/network calls."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from core.ai_module.session_handoff import session_estimate, build_handoff_draft, read_active_session
from core.context_mirror.snapshot import build_context_snapshot
from ui.start_work import StartWorkPanel


class HandoffTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.project = self.tmp.name
        self.path = Path(self.project) / '.worknode/sessions/project/test.jsonl'
        self.path.parent.mkdir(parents=True)

    def write(self, rows):
        self.path.write_text('\n'.join(json.dumps(r) for r in rows), encoding='utf-8')

    def row(self, uuid, parent, role, text):
        return dict(uuid=uuid, parentUuid=parent, type=role, message={'content': text})

    def test_metadata_duplicate_and_branch(self):
        first = self.row('1', None, 'user', 'Keep tests and constraints')
        last = self.row('3', '2', 'assistant', 'Implemented; test still pending')
        last['message']['usage'] = {'input_tokens': 100, 'cache_read_input_tokens': 900}
        self.write([first, self.row('orphan', '1', 'assistant', 'wrong branch'*1000),
                    dict(uuid='2', parentUuid='1', type='attachment', payload='metadata'*10000), last, last])
        result = session_estimate(self.project, 'test')
        self.assertEqual(result['messages'], 2)
        self.assertFalse(result['partial'])
        self.assertLess(result['tokens'], 100)
        self.assertEqual(result['last_request_tokens'], 1000)
        draft = build_handoff_draft(self.project, 'test')
        self.assertIn('Keep tests and constraints', draft)
        self.assertIn('test still pending', draft)
        self.assertNotIn('wrong branch', draft)
        self.assertIn('来源消息：3', draft)

    def test_compact_boundary_and_missing(self):
        self.write([self.row('1', None, 'user', 'old'*1000),
                    dict(uuid='2', parentUuid='1', type='system', subtype='compact_boundary'),
                    self.row('3', '2', 'user', 'summary')])
        self.assertLess(session_estimate(self.project, 'test')['tokens'], 100)
        self.assertTrue(session_estimate(self.project, 'absent')['partial'])
        self.assertEqual(read_active_session(self.project, '../escape')[0], [])

    def test_reference_not_double_counted(self):
        row = self.row('1', None, 'assistant', 'hello')
        row['message']['usage'] = {'input_tokens': 50000}
        self.write([row])
        snap = build_context_snapshot(self.project, base_user_prompt='new', system_prompt='',
                                      config_fields={}, session={'resume': True, 'session_id': 'test'})
        rows = snap.context_breakdown()
        reference = next(r for r in rows if r['key'] == 'sess:request')
        self.assertFalse(reference['included'])
        self.assertEqual(reference['tokens'], 50000)
        before = snap.token_counts()['session_continue']
        snap.session_full_text = 'display' * 100000
        self.assertEqual(snap.token_counts()['session_continue'], before)
        snap.resume = False
        self.assertEqual(snap.token_counts()['session_continue'], 0)

    def test_review_budget_and_no_save_on_cancel(self):
        from PyQt6.QtWidgets import QApplication
        from ui.components.session_handoff_dialog import SessionHandoffDialog
        app = QApplication.instance() or QApplication([])
        def immediate(fn, ready, failed, args):
            ready('# 任务交接\n[请填写]')
        with patch('ui.components.session_handoff_dialog.run_cpu', immediate):
            dialog = SessionHandoffDialog(self.project, 'test')
        self.assertTrue(dialog.confirm.isEnabled())
        dialog.confirm.click()
        self.assertEqual(dialog.result(), 0)
        self.assertTrue(dialog.count.text())
        dialog.editor.setPlainText('目标：修复连接\n约束：保持兼容\n待处理：回归验证')
        self.assertTrue(dialog.confirm.isEnabled())
        dialog.editor.setPlainText('超出预算' * 10000)
        self.assertTrue(dialog.confirm.isEnabled())
        dialog.confirm.click()
        self.assertEqual(dialog.result(), 0)
        self.assertTrue(dialog.count.text())
        dialog.editor.setPlainText('已核对：修复连接；待处理：回归验证')
        dialog.confirm.click()
        self.assertEqual(dialog.result(), 1)
        dialog.reject()
        self.assertFalse((Path(self.project) / '.worknode/inherited_context.md').exists())

    def test_ranges_and_unknown_upper_bound(self):
        from PyQt6.QtWidgets import QApplication
        from ui.components.context_usage_widget import ContextUsageView
        app = QApplication.instance() or QApplication([])
        self.write([self.row('1', 'missing', 'assistant', 'history text' * 100)])
        snap = build_context_snapshot(self.project, base_user_prompt='new request', system_prompt='',
                                      config_fields={}, session={'resume': True, 'session_id': 'test'})
        rows = snap.context_breakdown()
        history = next(r for r in rows if r['key'] == 'sess:full')
        self.assertIsNone(history['range_max'])
        prompt = next(r for r in rows if r['key'].startswith('usr:'))
        self.assertLessEqual(prompt['range_min'], prompt['tokens'])
        self.assertGreaterEqual(prompt['range_max'], prompt['tokens'])
        rows.append(dict(key='sess:request', label='上次请求', tokens=900000, included=False))
        view = ContextUsageView()
        view.set_breakdown(rows, 200000)
        self.assertIn('上限未知', view._total_label.text())
        self.assertNotIn('900', view._total_label.text())
        self.assertIn('上次实测', view._table.item(len(rows)-1, 1).text())
        self.assertFalse(any(r.get('key') == 'sess:request' for r in view._bar._rows))
        view.set_breakdown(rows, 200000, source='sent')
        self.assertIn('非下次请求预测', view._total_label.text())

    def test_confirm_handoff_prepares_new_session_only_after_save(self):
        fake = SimpleNamespace(_project=SimpleNamespace(local_path=self.project),
                               _any_run_alive=lambda: False, _mirror_dialog=None,
                               _force_new_session=False, _fork_source_session_id='old',
                               ai_output_signal=SimpleNamespace(emit=lambda text: None))
        fake._on_inherit_context_ready = lambda sid: StartWorkPanel._on_inherit_context_ready(fake, sid)
        with patch('core.ai_module.session_context.write_inherited_context', return_value=False), \
                patch('ui.start_work.QMessageBox.warning'):
            StartWorkPanel._on_context_handoff(fake, self.project, 'test', 'reviewed handoff')
        self.assertFalse(fake._force_new_session)
        StartWorkPanel._on_context_handoff(fake, self.project, 'test', 'reviewed handoff')
        self.assertTrue(fake._force_new_session)
        self.assertIsNone(fake._fork_source_session_id)
        self.assertEqual((Path(self.project) / '.worknode/inherited_context.md').read_text(), 'reviewed handoff')

    def test_assistant_usage_display_and_running_guard(self):
        from PyQt6.QtWidgets import QApplication
        from ui.components.ai_assistant import AIAssistant
        app = QApplication.instance() or QApplication([])
        assistant = AIAssistant()
        assistant._toggle_ai_window()
        received = []
        assistant.session_compress_requested.connect(lambda: received.append(True))
        assistant.set_session_usage('会话历史约 10K token', '估算', True)
        self.assertIn('10K', assistant._ai_window.session_tokens_label.text())
        assistant._ai_window.compress_session_btn.click()
        self.assertEqual(received, [True])
        assistant.add_run('run')
        self.assertFalse(assistant._ai_window.compress_session_btn.isEnabled())
        assistant.set_session_usage('运行中', can_compress=True)
        self.assertFalse(assistant._ai_window.compress_session_btn.isEnabled())
        assistant._ai_window.close()
        assistant.deleteLater()

    def test_assistant_history_and_pending_summary(self):
        from core.ai_module.session_context import write_inherited_context
        self.write([self.row('1', None, 'user', 'current task')])
        output = []
        fake = SimpleNamespace(_project=SimpleNamespace(local_path=self.project, session_id='test'),
                               _fork_source_session_id=None, _force_new_session=False,
                               _any_run_alive=lambda: False,
                               ai_assistant=SimpleNamespace(set_session_usage=lambda *args: output.append(args)))
        fake._assistant_session_key = lambda: StartWorkPanel._assistant_session_key(fake)
        def immediate(fn, ready, failed):
            ready(fn())
        with patch('utils.async_worker.run_cpu', immediate):
            StartWorkPanel._refresh_assistant_session_usage(fake)
            self.assertIn('会话历史约', output[-1][0])
            self.assertTrue(output[-1][2])
            write_inherited_context(self.project, '目标与约束；待完成验证')
            fake._force_new_session = True
            StartWorkPanel._refresh_assistant_session_usage(fake)
            self.assertIn('下次发送开启新会话', output[-1][0])
            self.assertFalse(output[-1][2])


if __name__ == '__main__':
    unittest.main()
