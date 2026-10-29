"""Task completion regression tests; no model, application or project history writes."""
import json
from types import SimpleNamespace
import unittest

from core.ai_module.task_completion import (
    completion_request, completed_tasks, parse_completion_result,
)
from core.ai_module.task_prompt import render_tasks_for_ai, tasks_for_ai
from core.md_plugins.tasklist_edit import task_change_reason, write_task_ai_result
from core.md_plugins.task_list import parse_tasklist_fences


class TaskCompletionTests(unittest.TestCase):
    def setUp(self):
        self.source = '```tasklist\n- [ ] 标题和结果显示\n保留其他要求\n- [ ] 清理连接和候选\n```\n'
        self.receipts, self.instructions = completion_request(
            self.source, render_tasks_for_ai(tasks_for_ai(self.source)))
        self.first, self.second = self.receipts

    @staticmethod
    def receipt(key, status='ai_done', conclusion='已修改并验证。'):
        return '<!-- WB_TASK_RESULT\n' + json.dumps(
            dict(id=key, status=status, conclusion=conclusion), ensure_ascii=False) + '\n-->'

    @staticmethod
    def legacy(key, conclusion):
        return f'<!-- WB_TASK_CONCLUSION:{key}\n{conclusion}\n-->'

    def test_observed_missing_second_done_marker_still_writes_both_results(self):
        # Same response shape as the flutter_webrtc incident: both conclusions,
        # but only the first task has a redundant standalone completion marker.
        result = (f'两项任务完成。\n<!-- {self.first} -->\n'
                  + self.legacy(self.first, '已调整标题和结果显示。') + '\n'
                  + self.legacy(self.second, '已清空候选列表、计数与选中候选对。'))
        report = parse_completion_result(result, self.receipts)
        self.assertEqual(len(report.completed), 2)
        self.assertFalse(report.notices)
        updated = self.source
        for task, conclusion in report.completed:
            updated = write_task_ai_result(updated, task, conclusion)
        tasks = parse_tasklist_fences(updated)
        self.assertEqual([task.status for task in tasks], ['ai_done', 'ai_done'])
        self.assertIn('已调整标题和结果显示。', tasks[0].body)
        self.assertIn('已清空候选列表、计数与选中候选对。', tasks[1].body)
        self.assertFalse(tasks_for_ai(updated))  # Completed tasks are no longer sent.

    def test_new_prompt_requests_one_self_contained_receipt_per_task(self):
        self.assertEqual(self.instructions.count('<!-- WB_TASK_RESULT\n'), 2)
        self.assertNotIn('<!-- WB_TASK_CONCLUSION:', self.instructions)
        self.assertNotIn(f'<!-- {self.first} -->', self.instructions)
        # Echoing an unfilled prompt template must never mark tasks complete.
        self.assertFalse(completed_tasks(self.instructions, self.receipts))
        result = self.receipt(self.first) + '\n' + self.receipt(self.second)
        self.assertEqual(len(completed_tasks(result, self.receipts)), 2)

    def test_partial_and_blocked_receipts_keep_their_original_status(self):
        for status in ('pending', 'in_progress', 'blocked'):
            with self.subTest(status=status):
                result = self.receipt(self.first) + '\n' + self.receipt(
                    self.second, status, '仍需补齐验证。')
                report = parse_completion_result(result, self.receipts)
                self.assertEqual([task.title for task, _ in report.completed], ['标题和结果显示'])
                self.assertTrue(any('清理连接和候选' in notice and '保持原状态' in notice
                                    for notice in report.notices))

    def test_foreign_run_ids_cannot_complete_current_tasks(self):
        foreign = self.first.replace(self.first.split(':')[1], 'f' * 32)
        report = parse_completion_result(self.receipt(foreign), self.receipts)
        self.assertFalse(report.completed)
        self.assertTrue(any('不属于本次任务' in notice for notice in report.notices))
        self.assertTrue(any('标题和结果显示' in notice for notice in report.notices))

    def test_identical_duplicates_are_idempotent_but_conflicts_are_rejected(self):
        receipt = self.receipt(self.first)
        self.assertEqual(len(completed_tasks(receipt + '\n' + receipt, self.receipts)), 1)
        for conflict in (self.receipt(self.first, 'blocked', '验证阻塞。'),
                         self.receipt(self.first, conclusion='另一份不一致的结论。'),
                         self.legacy(self.first, '另一份旧格式结论。')):
            with self.subTest(conflict=conflict):
                report = parse_completion_result(receipt + '\n' + conflict, self.receipts)
                self.assertFalse(report.completed)
                self.assertTrue(any('冲突' in notice for notice in report.notices))

    def test_invalid_receipts_do_not_prevent_other_tasks_from_completing(self):
        malformed = [
            '<!-- WB_TASK_RESULT\n{broken JSON}\n-->',
            '<!-- WB_TASK_RESULT\n{"id": []}\n-->',
            '<!-- WB_TASK_RESULT\n{"id":',  # unclosed first block
            self.receipt(self.first, conclusion=''),
            self.receipt(self.first, status='done'),
            self.receipt(self.first, conclusion='填写本任务的实际结论或未完成原因'),
            '<!-- WB_TASK_RESULT\n{"id":' + json.dumps(self.first)
            + ',"status":"blocked","status":"ai_done","conclusion":"x"}\n-->',
        ]
        for bad in malformed:
            with self.subTest(bad=bad):
                report = parse_completion_result(bad + '\n' + self.receipt(self.second), self.receipts)
                self.assertEqual([task.title for task, _ in report.completed], ['清理连接和候选'])
                self.assertTrue(report.notices)

    def test_invalid_new_receipt_is_not_overridden_by_legacy_success(self):
        result = self.receipt(self.first, status='done') + '\n' + self.legacy(self.first, '旧结论。')
        report = parse_completion_result(result, self.receipts)
        self.assertFalse(report.completed)
        self.assertTrue(any('状态无效' in notice for notice in report.notices))

    def test_code_examples_quotes_and_plain_completion_claims_do_not_write_tasks(self):
        receipt = self.receipt(self.first)
        for result in ('两项任务完成。', '```text\n' + receipt + '\n```',
                       '````text\n```\n' + receipt + '\n```\n````',
                       '\n'.join('> ' + line for line in receipt.splitlines())):
            with self.subTest(result=result):
                self.assertFalse(completed_tasks(result, self.receipts))
        self.assertFalse(parse_completion_result(receipt, {}).notices)

    def test_marker_without_conclusion_and_missing_receipts_are_explained(self):
        report = parse_completion_result(f'<!-- {self.first} -->', self.receipts)
        self.assertFalse(report.completed)
        self.assertTrue(any('只有完成标记，缺少结论' in notice for notice in report.notices))
        self.assertTrue(any('清理连接和候选' in notice and '未收到' in notice for notice in report.notices))

    def test_crlf_and_single_line_json_receipts_are_supported(self):
        result = self.receipt(self.first).replace('\n', '\r\n') + '\r\n'
        result += '<!-- WB_TASK_RESULT ' + json.dumps(
            dict(id=self.second, status='ai_done', conclusion='完成第二项。')) + ' -->'
        self.assertEqual(len(completed_tasks(result, self.receipts)), 2)

    def test_modified_deleted_or_duplicate_tasks_are_preserved_with_reasons(self):
        expected = self.receipts[self.first]
        for changed, reason in (
            (self.source.replace('保留其他要求', '新增要求'), '内容'),
            (self.source.replace('[ ] 标题和结果显示', '[✓] 标题和结果显示'), '状态'),
            (self.source.replace('标题和结果显示', '已改名'), '改名'),
            (self.source.replace('清理连接和候选', '标题和结果显示'), '同名'),
        ):
            with self.subTest(reason=reason):
                self.assertIn(reason, task_change_reason(changed, expected))
                self.assertEqual(write_task_ai_result(changed, expected, '旧结论'), changed)

    def test_real_editor_reports_conflict_and_save_failure(self):
        from ui.components.schedule_editor import ScheduleEditor
        expected = self.receipts[self.first]
        for changed_body, saved, reason in ((True, True, '内容'), (False, False, '保存失败')):
            state = dict(text=self.source.replace('保留其他要求', '已修改') if changed_body else self.source)
            notices, previews = [], []
            def transform(update, step_title=''):
                previous = state['text']
                state['text'] = update(previous)
                return state['text'] != previous, state['text']
            editor = SimpleNamespace(
                _write_document_transform=transform,
                detail_preview=SimpleNamespace(update_task_ai_result=lambda *args: previews.append(args)),
                save=lambda: saved,
            )
            result = ScheduleEditor.set_task_ai_result(
                editor, expected.title, '已完成。', expected_task=expected, on_rejected=notices.append)
            self.assertFalse(result)
            self.assertTrue(any(reason in notice for notice in notices))
            self.assertFalse(previews)


if __name__ == '__main__':
    unittest.main()
