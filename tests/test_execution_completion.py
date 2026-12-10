"""Required work defines acceptance; optional findings cannot extend its scope."""
import json
import unittest

from core.ai_module.execution_completion import (
    COMPLETION_SCOPE, ExecutionNotCompleted, completion_instruction, parse_execution_completion,
)
from core.md_plugins.loop_completion import parse_completion


class CompletionBoundaryTests(unittest.TestCase):
    def result(self, kind='pipeline_result', **overrides):
        data = dict(id='current', status='completed', summary='要求的检查和报告已完成', remaining=[],
                    checks=[dict(requirement='检查并报告', status='passed', evidence='报告记录了实际问题')])
        data.update(overrides)
        return f'```{kind}\n' + json.dumps(data, ensure_ascii=False) + '\n```'

    def test_legacy_required_checks_remain_compatible(self):
        data = parse_execution_completion(self.result(), 'pipeline_result', 'current')
        self.assertEqual(data['status'], 'completed')
        self.assertNotIn('required', data['checks'][0])

    def test_optional_failures_keep_real_evidence_and_allow_completion_in_both_runners(self):
        checks = [dict(requirement='当前任务', required=True, status='passed', evidence='已交付报告'),
                  dict(requirement='额外回归', required=False, status='failed', evidence='工具返回 1'),
                  dict(requirement='额外性能验证', required=False, status='unverified', evidence='未执行')]
        for kind in ('pipeline_result', 'loop_result'):
            text = self.result(kind, checks=checks)
            data = (parse_completion(text) if kind == 'loop_result'
                    else parse_execution_completion(text, kind, 'current'))
            self.assertEqual(data['checks'], checks)

    def test_unfinished_required_check_is_blocked_even_when_completed_is_claimed(self):
        for state in ('failed', 'unverified'):
            for flag in ({}, {'required': True}):
                check = dict(requirement='明确要求的验证', status=state, evidence='缺少设备', **flag)
                with self.subTest(state=state, flag=flag), self.assertRaises(ExecutionNotCompleted) as caught:
                    parse_execution_completion(self.result(checks=[check]), 'pipeline_result', 'current')
                self.assertEqual(caught.exception.status, 'blocked')
                self.assertIn('明确要求的验证（缺少设备）', str(caught.exception))

    def test_remaining_required_work_is_blocked(self):
        with self.assertRaises(ExecutionNotCompleted) as caught:
            parse_execution_completion(self.result(remaining=['要求创建的 TAG 未创建']), 'pipeline_result', 'current')
        self.assertEqual(caught.exception.status, 'blocked')
        self.assertIn('TAG 未创建', str(caught.exception))

    def test_explicit_blocked_is_never_overridden_by_passed_checks(self):
        with self.assertRaises(ExecutionNotCompleted) as caught:
            parse_execution_completion(self.result(status='blocked'), 'pipeline_result', 'current')
        self.assertEqual(caught.exception.status, 'blocked')

    def test_failed_remains_distinct_from_blocked(self):
        with self.assertRaises(ExecutionNotCompleted) as caught:
            parse_execution_completion(self.result(status='failed'), 'pipeline_result', 'current')
        self.assertEqual(caught.exception.status, 'failed')

    def test_failed_label_cannot_skip_unfinished_required_work(self):
        for overrides in (dict(remaining=['要求的构建失败']),
                          dict(checks=[dict(requirement='要求的构建', status='failed', evidence='编译报错')])):
            with self.subTest(overrides=overrides), self.assertRaises(ExecutionNotCompleted) as caught:
                parse_execution_completion(self.result(status='failed', **overrides), 'pipeline_result', 'current')
            self.assertEqual(caught.exception.status, 'blocked')

    def test_invalid_optional_flag_cannot_bypass_required_acceptance(self):
        for flag in ('false', 0, 1, None, [], {}):
            check = dict(requirement='当前任务', required=flag, status='failed', evidence='失败')
            with self.subTest(flag=flag), self.assertRaises(ValueError) as caught:
                parse_execution_completion(self.result(checks=[check]), 'pipeline_result', 'current')
            self.assertNotIsInstance(caught.exception, ExecutionNotCompleted)
        with self.assertRaisesRegex(ValueError, '缺少必需项'):
            parse_execution_completion(self.result(checks=[dict(requirement='可选检查', required=False,
                status='passed', evidence='已执行')]), 'pipeline_result', 'current')

    def test_optional_checks_still_require_honest_valid_evidence_and_current_receipt(self):
        for check in (dict(requirement='额外检查', required=False, status='skipped', evidence='未执行'),
                      dict(requirement='额外检查', required=False, status='failed', evidence='')):
            checks = [dict(requirement='当前任务', status='passed', evidence='已完成'), check]
            with self.assertRaises(ValueError):
                parse_execution_completion(self.result(checks=checks), 'pipeline_result', 'current')
        with self.assertRaisesRegex(ValueError, '不属于本次'):
            parse_execution_completion(self.result(id='previous'), 'pipeline_result', 'current')

    def test_scope_policy_is_shared_by_pipeline_loop_and_ordinary_tasks(self):
        from core.ai_module.task_completion import completion_request
        from core.ai_module.task_prompt import render_tasks_for_ai, tasks_for_ai
        source = '```tasklist\n- [ ] 生成检查报告\n```'
        _, instructions = completion_request(source, render_tasks_for_ai(tasks_for_ai(source)))
        for prompt in (completion_instruction('pipeline_result', 'current'),
                       completion_instruction('loop_result'), instructions):
            self.assertIn(COMPLETION_SCOPE, prompt)


if __name__ == '__main__':
    unittest.main()
