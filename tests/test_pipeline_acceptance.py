"""A completed model call must never substitute for a completed pipeline node."""
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from core.ai_module.execution_completion import completion_instruction, parse_execution_completion
from core.md_plugins.flowchart_ai import parse_flowchart_content
from core.md_plugins.task_list import STATUS_AI_DONE
from tests.pipeline_completion_stub import accepted_pipeline_result
from ui.pipeline_runner import PipelineRunner, HALTED, DONE, WAITING

OBSERVED_BLOCKED_RESULT = ('本节点尚未完成，未修改文件。已确认缺少 01-test-points.json、'
    '02-test-cases.md，规定的交付目录也不存在。已发起确认，需收到明确选择后继续，下一节点暂不应开始。')


class AcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.pending, self.calls, self.writes, self.accepted, self.finished = [], [], [], [], []
        self.addCleanup(patch.stopall)
        patch('ui.pipeline_runner.QTimer.singleShot', side_effect=lambda _, cb: self.pending.append(cb)).start()
        self.chart = parse_flowchart_content('graph TD\n[] A: 适配补全\n[] B: 提交修复\nA --> B')

    def runner(self, **kwargs):
        runner = PipelineRunner(self.chart, compose=lambda plan: '只处理 ' + plan.id,
            launch=lambda plan, prompt, done: self.calls.append((plan.id, prompt, done)),
            write_back=lambda node, status: self.writes.append((node, status)) or True,
            read_fingerprint=lambda: 'same', finished=lambda *args: self.finished.append(args),
            node_completed=lambda *args: self.accepted.append(args), **kwargs)
        runner.start(); self.pump()
        return runner

    def pump(self):
        while self.pending:
            self.pending.pop(0)()

    def test_observed_zero_exit_blocked_answer_is_reported_without_marking_success(self):
        runner = self.runner()
        self.calls[0][2](0, '', OBSERVED_BLOCKED_RESULT)
        self.pump()
        self.assertEqual(runner.phase, WAITING)
        self.assertEqual(len(self.calls), 2)
        self.assertFalse(self.accepted)
        self.assertNotIn(('A', STATUS_AI_DONE), self.writes)
        self.assertEqual(runner.failures[0][0], 'A')
        self.calls[1][2](0, '', accepted_pipeline_result(self.calls[1][1]))
        self.pump()
        self.assertEqual(runner.phase, HALTED)
        self.assertTrue(runner.completed_all)
        self.assertFalse(self.finished[0][1])

    def test_bad_acceptance_is_not_success_and_does_not_stop_independent_later_work(self):
        cases = [None, {'status': 'blocked', 'summary': '等待用户确认'},
                 {'status': 'failed', 'summary': '测试失败'}, {'remaining': ['缺少必需资产']},
                 {'checks': [{'requirement': '测试', 'status': 'unverified', 'evidence': '尚未执行'}]}]
        for values in cases:
            with self.subTest(values=values):
                self.pending.clear(); self.calls.clear(); self.writes.clear(); self.finished.clear()
                runner = self.runner()
                result = '' if values is None else accepted_pipeline_result(self.calls[0][1], **values)
                self.calls[0][2](0, '', result); self.pump()
                self.assertEqual(runner.phase, WAITING)
                self.assertEqual(len(self.calls), 2)
                self.assertNotIn(('A', STATUS_AI_DONE), self.writes)
                self.assertEqual(runner.failures[0][0], 'A')

    def test_rules_changed_in_flight_cannot_accept_an_old_completion(self):
        runner = self.runner()
        runner._read_fingerprint = lambda: 'updated-rules'
        first = self.calls[0]
        first[2](0, '', accepted_pipeline_result(first[1]))
        self.pump()
        self.assertEqual(runner.phase, HALTED)
        self.assertEqual(len(self.calls), 1)
        self.assertFalse(self.accepted)
        self.assertNotIn(('A', STATUS_AI_DONE), self.writes)
        self.assertIn('技能规则已变更', self.finished[0][0])

    def test_only_accepted_results_are_persisted_and_passed_to_next_node(self):
        runner = self.runner()
        first = self.calls[0]
        first[2](0, '', accepted_pipeline_result(first[1], '适配完成；测试通过'))
        self.pump()
        self.assertEqual(len(self.calls), 2)
        self.assertEqual(self.accepted, [('A', '适配完成；测试通过')])
        second = self.calls[1]
        second[2](0, '', accepted_pipeline_result(second[1], '提交已核对'))
        self.pump()
        self.assertEqual(runner.phase, DONE)
        self.assertTrue(self.finished[0][1])
        self.assertEqual(len(self.accepted), 2)
        self.assertTrue(all('pipeline_result' not in value for _, value in self.accepted))

    def test_error_text_with_zero_exit_and_valid_receipt_is_reported_as_failure(self):
        runner = self.runner()
        self.calls[0][2](0, '执行失败', accepted_pipeline_result(self.calls[0][1]))
        self.pump()
        self.assertEqual(runner.phase, WAITING)
        self.assertFalse(self.accepted)
        self.assertEqual(len(self.calls), 2)
        self.assertEqual(runner.failures[0][0], 'A')

    def test_foreign_receipt_and_late_callbacks_cannot_complete_current_node(self):
        runner = self.runner()
        first = self.calls[0]
        result = accepted_pipeline_result(first[1])
        first[2](0, '', result); self.pump()
        first[2](0, '', result); self.pump()
        self.assertEqual(len(self.calls), 2)
        self.calls[1][2](0, '', result); self.pump()
        self.assertEqual(runner.phase, HALTED)
        self.assertEqual(len(self.accepted), 1)
        self.assertNotIn(('B', STATUS_AI_DONE), self.writes)

    def test_stop_before_completion_cannot_commit_even_valid_receipt(self):
        runner = self.runner()
        runner.notify_stop()
        self.calls[0][2](0, '', accepted_pipeline_result(self.calls[0][1])); self.pump()
        self.assertEqual(runner.phase, HALTED)
        self.assertFalse(self.accepted)

    def test_loop_parser_shares_strict_json_and_ignores_quoted_or_nested_examples(self):
        prompt = completion_instruction('pipeline_result', 'current')
        result = accepted_pipeline_result(prompt)
        for text in ('````text\n' + result + '\n````',
                     '\n'.join('> ' + line for line in result.splitlines()),
                     result + '\n' + result,
                     result.replace('"status": "completed"', '"status":"failed","status":"completed"')):
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_execution_completion(text, 'pipeline_result', 'current')
        with self.assertRaises(ValueError):
            parse_execution_completion(prompt, 'pipeline_result', 'current')  # unfilled sample

    def test_host_stages_result_until_runner_acceptance(self):
        from ui.start_work import StartWorkPanel
        dispatch = Mock()
        panel = SimpleNamespace(_pipeline_log=lambda *args: None, _dispatch_ai_run=dispatch,
                                _pipeline_session_started=lambda *args: None)
        pipeline = SimpleNamespace(system_prompt='', permission_mode='plan', run_options={},
            chart_name='flow', analysis_owner='owner', session_id='', session_title='test')
        done = Mock()
        StartWorkPanel._pipeline_launch(panel, pipeline, SimpleNamespace(id='A'), 'prompt', done)
        callbacks = dispatch.call_args.kwargs
        callbacks['on_result'](OBSERVED_BLOCKED_RESULT)
        done.assert_not_called()
        callbacks['on_finished'](0, '')
        done.assert_called_once_with(0, '', OBSERVED_BLOCKED_RESULT)


if __name__ == '__main__':
    unittest.main()
