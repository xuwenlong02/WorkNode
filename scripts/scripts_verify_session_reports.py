"""Local report delivery, isolation, recovery and main-run prompt wiring."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace
from unittest.mock import patch
from core.ai_module import session_reports as reports, pending_questions as cards
from ui.main_window import MainWindow


class Tests(unittest.TestCase):
    def test_receipts_retry_and_new_session_replay(self):
        with tempfile.TemporaryDirectory() as root:
            reports.publish(root, 'one', parent='main1', source='child', content='用户要求保留数据', status='完成')
            reports.publish(root, 'one', content='重复')
            text, batch = reports.collect(root, 'main1', main=True)
            self.assertIn('用户要求保留数据', text)
            self.assertEqual(batch, ['one'])
            self.assertEqual(reports.collect(root, 'main1', main=True)[1], batch)
            reports.acknowledge(root, 'main1', batch)
            self.assertEqual(reports.collect(root, 'main1', main=True), ('', []))
            self.assertEqual(reports.collect(root, 'main2', main=True)[1], batch)

    def test_parent_and_project_isolation(self):
        with tempfile.TemporaryDirectory() as root, tempfile.TemporaryDirectory() as other:
            reports.bind(root, 'child', parent='flow')
            reports.publish(root, 'a', parent='flow', source='child', content='修复结果')
            self.assertEqual(reports.collect(root, 'flow')[1], ['a'])
            self.assertEqual(reports.collect(root, 'unrelated'), ('', []))
            self.assertEqual(reports.collect(other, 'main', main=True), ('', []))

    def test_human_only_card_publishes_without_queuing_ai(self):
        with tempfile.TemporaryDirectory() as root:
            cards.add_pending(root, cards.new_record('q', 'p', 'run', session_id='flow',
                                                   questions=[{'question': '确认现象'}]))
            cards.mark_answered(root, 'q', {'answered': True, 'responses': [{'question': '确认现象', 'answers': ['黑屏']} ]})
            self.assertFalse(cards.unconsumed_answers(root))
            text, batch = reports.collect(root, 'main1', main=True)
            self.assertIn('黑屏', text)
            self.assertEqual(batch, ['card:q:answer'])
            reports.acknowledge(root, 'main', batch)
            self.assertIn('1 / 1', reports.card_sync_status(root, 'q'))

    def test_recover_result_after_crash_and_bounded_batches(self):
        with tempfile.TemporaryDirectory() as root:
            cards.add_pending(root, cards.new_record('q', 'p', 'r', questions=[]))
            cards.update_pending(root, 'q', answered_at='now', answer={'answered': True},
                status='interrupted', processing_started_at='now', processing_error='运行被中断')
            text, batch = reports.collect(root, 'main', main=True)
            self.assertIn('运行被中断', text)
            self.assertIn('card:q:result', batch)
            for i in range(10):
                reports.publish(root, str(i), content='长输出' * 20000)
            text, batch = reports.collect(root, 'main', main=True)
            self.assertLess(len(text), 7700)
            self.assertIn('未同步', text)

    def test_concurrent_publication_does_not_drop_events(self):
        with tempfile.TemporaryDirectory() as root:
            with ThreadPoolExecutor(4) as pool:
                list(pool.map(lambda i: reports.publish(root, str(i), content=str(i)), range(20)))
            self.assertEqual(len(reports.collect(root, 'main', main=True)[1]), 20)

    def test_main_run_receives_reports_but_card_run_does_not(self):
        with tempfile.TemporaryDirectory() as root:
            reports.publish(root, 'report', content='child-result-marker')
            for role, expected in [('main', True), ('card', False)]:
                rs = SimpleNamespace(run_id='test')
                ctx = SimpleNamespace(key='workspace', begin_run=lambda **kw: rs)
                host = SimpleNamespace(_workspaces={'workspace': ctx},
                    _project_dir_of=lambda ctx: root, _begin_run_group=lambda *a: None)
                with patch('ui.main_window.run_claude') as dispatch:
                    MainWindow.run_ai(host, 'current-user-task', workspace_key='workspace', report_role=role)
                self.assertEqual('child-result-marker' in dispatch.call_args.kwargs['user_prompt'], expected)


if __name__ == '__main__':
    unittest.main()
