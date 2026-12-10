"""Card scope/lifecycle regressions; no real AI or WebEngine instances."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace

from core.ai_module import pending_questions as pq
from core.ai_module.pending_execution import CardRun, output_path
from ui.start_work import StartWorkPanel
from ui.pending_card_analysis import analysis_html
from ui.pending_questions_window import PendingQuestionsWindow
from ui.main_window import MainWindow


def submitted(root, qid='q', question='只修复卡片故障'):
    pq.add_pending(root, pq.new_record(qid, 'project', 'source-run', session_id='source',
                                    questions=[{'question': question, 'needs_ai_followup': True}]))
    pq.mark_answered(root, qid, {'answered': True, 'responses': [
        {'question': question, 'answers': ['确认修复']} ]})
    return pq.find_pending(root, qid)


class CardExecutionTests(unittest.TestCase):
    def test_launch_uses_only_selected_card_and_keeps_source(self):
        with tempfile.TemporaryDirectory() as root:
            submitted(root)
            submitted(root, 'other', '无关任务必须发布')
            calls = []
            def dispatch(*args, **kwargs):
                calls.append((args, kwargs))
                kwargs['session_sink']('child')
                kwargs['on_output']('修改卡片文件', 'assistant')
                return 'run'
            panel = SimpleNamespace(_project=SimpleNamespace(local_path=root),
                _dispatch_ai_run=dispatch, _on_pending_card_run_finished=lambda *a: None)
            StartWorkPanel._launch_pending_card(panel, ['q'], 'source')
            args, kwargs = calls[0]
            self.assertIn('只修复卡片故障', args[0])
            self.assertNotIn('无关任务必须发布', args[0])
            self.assertTrue(kwargs['card_scope'])
            self.assertEqual(kwargs['session_resume_id'], '')
            self.assertEqual(kwargs['skills_override'], [])
            self.assertEqual(pq.find_pending(root, 'q')['session_id'], 'source')
            self.assertEqual(pq.find_pending(root, 'other')['status'], 'answered')
            self.assertEqual(pq.find_pending(root, 'q')['status'], 'processing')
            kwargs['on_result']('**已修复并验证**')
            kwargs['on_finished'](0, '')
            self.assertEqual(pq.find_pending(root, 'q')['status'], 'completed')
            self.assertIn('修改卡片文件', output_path(root, 'q').read_text(encoding='utf-8'))

    def test_failure_cancel_and_success_are_distinct(self):
        with tempfile.TemporaryDirectory() as root:
            for qid, result, code, error, expected in [
                ('ok', '完成', 0, '', 'completed'), ('cancel', '', 0, '', 'interrupted'),
                ('error', '部分修改', 1, '工具失败', 'failed')]:
                run = CardRun(root, submitted(root, qid))
                self.assertTrue(run.start())
                self.assertFalse(run.start())
                run.result_received(result)
                run.finish(code, error)
                self.assertEqual(pq.find_pending(root, qid)['status'], expected)
            self.assertEqual(pq.unconsumed_answers(root), [])

    def test_restart_preserves_pending_and_recovers_only_orphan_run(self):
        with tempfile.TemporaryDirectory() as root:
            pq.add_pending(root, pq.new_record('untouched', 'p', 'r'))
            run = CardRun(root, submitted(root))
            run.start()
            self.assertEqual(pq.find_pending(root, 'q')['status'], 'processing')
            pq.update_pending(root, 'q', processing_owner='old-process')
            self.assertEqual(pq.find_pending(root, 'q')['status'], 'interrupted')
            self.assertEqual(pq.find_pending(root, 'untouched')['status'], 'pending')
            self.assertFalse(pq.unconsumed_answers(root))

    def test_launch_failure_does_not_leave_processing(self):
        with tempfile.TemporaryDirectory() as root:
            submitted(root)
            panel = SimpleNamespace(_project=SimpleNamespace(local_path=root),
                _dispatch_ai_run=lambda *a, **kw: None,
                _on_pending_card_run_finished=lambda *a: None)
            StartWorkPanel._launch_pending_card(panel, ['q'], 'source')
            self.assertEqual(pq.find_pending(root, 'q')['status'], 'failed')

    def test_store_concurrent_callbacks_do_not_lose_other_cards(self):
        with tempfile.TemporaryDirectory() as root:
            for i in range(12):
                submitted(root, str(i))
            with ThreadPoolExecutor(4) as pool:
                list(pool.map(lambda i: pq.update_pending(root, str(i), processing_session_id=str(i)), range(12)))
            self.assertTrue(all(r['processing_session_id'] == r['id'] for r in pq.read_pending(root)))

    def test_panel_reads_durable_result_and_escapes_executable_output(self):
        with tempfile.TemporaryDirectory() as root:
            run = CardRun(root, submitted(root))
            run.start()
            run.output('<script>alert(1)</script>\n\n[bad](javascript:alert(1))', 'assistant')
            run.result_received('## 结论\n\n**已验证**')
            run.finish(0)
            html = analysis_html(root, 'q')
            self.assertIn('<strong>已验证</strong>', html)
            self.assertNotIn('<script>', html)
            self.assertNotIn('href="javascript:', html)
            self.assertEqual(pq.card_project('q'), root)

    def test_queue_and_completed_filters(self):
        for index, expected in [(0, {'pending'}), (2, {'answered', 'processing'}),
                                (3, {'completed'}), (4, {'failed', 'interrupted'})]:
            panel = SimpleNamespace(_view_filter=SimpleNamespace(currentIndex=lambda: index),
                                    _search=SimpleNamespace(text=lambda: ''))
            for status in ['pending', 'answered', 'processing', 'completed', 'failed', 'interrupted', 'ignored']:
                self.assertEqual(PendingQuestionsWindow._visible(panel, {'status': status}), status in expected)

    def test_poll_updates_in_place_without_clearing_drafts(self):
        with tempfile.TemporaryDirectory() as root:
            record = submitted(root)
            changes = []
            panel = SimpleNamespace(isVisible=lambda: True,
                _update_counts=lambda: None,
                _records=[('p', root, [record])], _cards={'q': record},
                _visible=lambda r: r['status'] in ('answered', 'processing'),
                _hide_card=lambda q: changes.append(('hide', q)),
                _status_note=PendingQuestionsWindow._status_note,
                _preview=SimpleNamespace(mark_ask_user_state=lambda *a, **kw: changes.append((a, kw))))
            panel._scope_records = PendingQuestionsWindow._scope_records.__get__(panel)
            run = CardRun(root, record)
            run.start()
            PendingQuestionsWindow._poll_records(panel)
            self.assertEqual(changes[0][0], ('q', '正在处理'))
            self.assertTrue(changes[0][1]['lock_process'])
            run.result_received('完成')
            run.finish(0)
            PendingQuestionsWindow._poll_records(panel)
            self.assertEqual(changes[-1], ('hide', 'q'))

    def test_main_output_observer_is_scoped_and_works_without_visible_target(self):
        events = []
        rs = SimpleNamespace(output_observer=lambda *a: events.append(a))
        host = SimpleNamespace(_take_run=lambda ctx, key: rs if key == 'card-run' else None)
        ctx = SimpleNamespace(display_target=lambda key: None)
        MainWindow._handle_ai_output(host, ctx, 'other-run', 'unrelated', 'assistant')
        MainWindow._handle_ai_output(host, ctx, 'card-run', 'card activity', 'assistant')
        self.assertEqual(events, [('card activity', 'assistant')])


if __name__ == '__main__':
    unittest.main()
