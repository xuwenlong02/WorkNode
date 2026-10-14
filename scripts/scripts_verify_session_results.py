"""Session journals and real completion-to-main report delivery, without AI calls."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace
from unittest.mock import Mock, patch
from core.session_results import append_result, result_path
from core.ai_module import session_reports
from ui.main_window import MainWindow


class Tests(unittest.TestCase):
    def test_append_deduplicate_and_project_isolation(self):
        with tempfile.TemporaryDirectory() as root, tempfile.TemporaryDirectory() as other:
            for run, task, result in [('a', '分析任务', '分析结论'), ('b', '修复任务', '修复结论'), ('a', '重复', '重复')]:
                append_result(root, 'session', run, task=task, conclusion=result, status='处理结束')
            text = result_path(root, 'session').read_text(encoding='utf-8')
            self.assertLess(text.index('分析任务'), text.index('修复任务'))
            self.assertIn('分析结论', text)
            self.assertNotIn('重复', text)
            self.assertEqual(len(list((Path(root) / '.worknode/results').glob('*.md'))), 1)
            self.assertFalse(result_path(other, 'session').exists())

    def test_concurrent_runs_and_safe_filenames(self):
        with tempfile.TemporaryDirectory() as root:
            with ThreadPoolExecutor(4) as pool:
                list(pool.map(lambda i: append_result(root, '../../bad', str(i), task=f'TASK-{i}', conclusion=f'RESULT-{i}'), range(20)))
            path = result_path(root, '../../bad')
            self.assertEqual(path.parent, Path(root) / '.worknode/results')
            text = path.read_text(encoding='utf-8')
            self.assertEqual(text.count('### 任务'), 20)
            self.assertEqual(text.count('### 结论'), 20)

    def test_failed_write_preserves_previous_conclusions(self):
        with tempfile.TemporaryDirectory() as root:
            path = append_result(root, 'session', 'one', task='first', conclusion='kept')
            before = path.read_bytes()
            with patch.object(Path, 'replace', side_effect=OSError('disk error')):
                with self.assertRaises(OSError):
                    append_result(root, 'session', 'two', task='second', conclusion='new')
            self.assertEqual(path.read_bytes(), before)
            self.assertFalse(list(path.parent.glob('*.tmp')))

    def test_completion_records_task_and_reports_to_main(self):
        with tempfile.TemporaryDirectory() as root:
            for role, sid, run, code, error in [('child', 'flow', 'node1', 0, ''),
                    ('child', 'flow', 'node2', 1, '构建失败'), ('main', 'main', 'main-run', 0, ''),
                    ('', 'skill', 'skill-run', 0, ''), ('card', 'card', 'card-run', 0, ''),
                    ('child', '', 'early-error', 1, '初始化失败')]:
                rs = SimpleNamespace(report_root=root, result_root=root, report_session_id=sid,
                    session_id=sid, result_parts=['本轮结论'], error_text=error,
                    report_role=role, report_parent='main', report_ids=[], result_task='本轮任务',
                    label=run, session_title='', target=None, on_result=None, on_finished=None, file_backlog=[])
                host = Mock()
                host._take_run.return_value = rs
                host._pending_permission_meta = {}
                host._pending_ask_meta = {}
                ctx = Mock(key='project', ai_out_project_dir='')
                with patch('ui.main_window.threading.Thread'):
                    MainWindow._handle_ai_finished(host, ctx, run, code)
                host.append_log.assert_not_called()
                self.assertIn('本轮任务', result_path(root, sid or ('run-' + run)).read_text(encoding='utf-8'))
            text, ids = session_reports.collect(root, 'main', main=True)
            self.assertIn('任务：本轮任务', text)
            self.assertIn(str(result_path(root, 'flow')), text)
            self.assertIn('失败', text)
            self.assertIn('构建失败', text)
            self.assertIn('run:skill-run:result', ids)
            self.assertNotIn('run:main-run:result', ids)
            session_reports.acknowledge(root, 'main', ids)
            self.assertEqual(session_reports.collect(root, 'main', main=True), ('', []))
            self.assertTrue(session_reports.collect(root, 'new-main', main=True)[1])
            self.assertNotIn('run:node1:result', session_reports.collect(root, 'flow')[1])


if __name__ == '__main__':
    unittest.main()
