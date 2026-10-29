"""A zero-code interrupted run must not be presented as a completed task."""
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from core.ai_module.run_outcome import run_outcome
from core.ai_module.task_completion import completion_request, parse_completion_result
from core.ai_module.task_prompt import render_tasks_for_ai, tasks_for_ai
from core.session_results import result_path


class RunOutcomeTests(unittest.TestCase):
    def test_zero_without_a_final_answer_is_not_success(self):
        outcome = run_outcome(0, '', '')
        self.assertFalse(outcome.succeeded)
        self.assertEqual(outcome.status, '中断')
        self.assertEqual(outcome.group_state, 'halted')
        self.assertIn('未收到最终答复', outcome.message)
        self.assertNotIn('调用完成', outcome.message)

    def test_success_requires_a_final_answer_and_no_error(self):
        self.assertTrue(run_outcome(0, '', '最终结论').succeeded)
        for code, error, result in ((0, '', ' \n'), (0, '调用失败', '部分结论'), (1, '', '部分结论')):
            with self.subTest(code=code, error=error):
                self.assertFalse(run_outcome(code, error, result).succeeded)
                self.assertEqual(run_outcome(code, error, result).group_state, 'halted')

    def test_empty_answer_has_a_specific_backfill_diagnostic(self):
        source = '```tasklist\n- [] F01-007 渐显验证\n```\n'
        receipts, _ = completion_request(source, render_tasks_for_ai(tasks_for_ai(source)))
        empty = parse_completion_result('', receipts)
        self.assertFalse(empty.completed)
        self.assertIn('未生成最终答复', empty.notices[0])
        self.assertIn('保持原状态', empty.notices[0])
        partial = parse_completion_result('代码已改，文档尚待同步。', receipts)
        self.assertIn('未收到有效任务回执', partial.notices[0])

    def test_real_finish_handler_keeps_journal_banner_and_group_state_consistent(self):
        from ui.main_window import MainWindow
        with tempfile.TemporaryDirectory(prefix='worknode-run-outcome-') as root:
            for code, error, parts, expected in (
                (0, '', [], '中断'),
                (0, '', ['最终结论'], '处理结束'),
                (0, '请求失败', ['部分结论'], '失败'),
            ):
                with self.subTest(expected=expected):
                    callbacks = []
                    run_id = expected
                    state = SimpleNamespace(session_id='fixture', result_root=root,
                        result_parts=parts, error_text=error, label='F01-007', session_title='',
                        target=None, on_result=lambda text: callbacks.append(('result', text)),
                        on_finished=lambda code, text: callbacks.append(('finished', code, text)), file_backlog=[])
                    host = Mock()
                    host._take_run.return_value = state
                    host._pending_permission_meta = {}
                    host._pending_ask_meta = {}
                    context = Mock(key='fixture', ai_out_project_dir='')
                    with patch('ui.main_window.threading.Thread'):
                        MainWindow._handle_ai_finished(host, context, run_id, code)
                    outcome = run_outcome(code, error, ''.join(parts))
                    self.assertEqual(host._end_run_group.call_args.args[-1], outcome.group_state)
                    self.assertTrue(any(outcome.message in call.args[1] for call in host._display_ai.call_args_list))
                    saved = result_path(root, 'fixture').read_text(encoding='utf-8')
                    self.assertIn('状态：' + expected, saved)
                    self.assertEqual(callbacks, [('result', ''.join(parts)), ('finished', code, error)])
                    context.finish_run.assert_called_once_with(run_id)


if __name__ == '__main__':
    unittest.main()
