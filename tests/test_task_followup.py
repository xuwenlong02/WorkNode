"""任务「💬 追问」链路（纯逻辑 + 假面板，零 AI/Qt 控件）。

覆盖：
- ``followup_request``：ai_done 任务（标准协议会剔除的）也能拿到回执；回执块
  格式与标准版同构（AI 只需照抄 id）。
- 卡片渲染：AI 任务挂 💬 按钮（data-task-title），已完成/本地执行不挂。
- ``_on_task_followup_requested``：对话框取问题 → 置进行中 → 以追问回执发起
  run；AI 回执走既有写回链（结论替换 + 状态 ai_done）。
"""
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from core.md_plugins.task_list import parse_tasklist_content, STATUS_AI_DONE, STATUS_DONE
from core.ai_module.task_completion import followup_request, parse_completion_result
from core.md_plugins.builtins import build_tasklist_html, build_task_followup_button


def make_entries(content: str):
    return parse_tasklist_content(content)[1]


class FollowupReceiptTests(unittest.TestCase):
    def test_followup_receipt_for_done_task(self):
        # ai_done 任务正是追问主对象——标准 completion_request 会剔除它
        tasks = make_entries('- [🤖] 适配补全: 完成\n  正文说明\n')
        self.assertEqual(tasks[0].status, STATUS_AI_DONE)
        receipts, instructions = followup_request(tasks[0])
        self.assertEqual(len(receipts), 1)
        self.assertIn('追问', instructions)
        key = next(iter(receipts))
        self.assertIn(key, instructions, '回执 id 必须原样出现在指令里')
        self.assertIn(tasks[0].title, instructions)
        # AI 照抄回执 → 解析出 completed（写回链的输入）
        answer = ('处理完成。\n<!-- WB_TASK_RESULT\n'
                  + json.dumps(dict(id=key, status='ai_done', conclusion='追问已解决：新结论'),
                               ensure_ascii=False)
                  + '\n-->')
        report = parse_completion_result(answer, receipts)
        self.assertEqual(len(report.completed), 1)
        task, conclusion = report.completed[0]
        self.assertEqual((task.title, conclusion), ('适配补全: 完成', '追问已解决：新结论'))
        self.assertEqual(report.notices, [])

    def test_followup_blocked_receipt_reports_notice(self):
        tasks = make_entries('- [ ] 调研选型: 待办\n')
        receipts, _ = followup_request(tasks[0])
        key = next(iter(receipts))
        answer = ('<!-- WB_TASK_RESULT\n'
                  + json.dumps(dict(id=key, status='blocked', conclusion='需要用户提供账号'),
                               ensure_ascii=False)
                  + '\n-->')
        report = parse_completion_result(answer, receipts)
        self.assertFalse(report.completed)
        self.assertTrue(any('blocked' in n or '阻塞' in n for n in report.notices), report.notices)


class CardButtonTests(unittest.TestCase):
    def test_ai_task_gets_followup_button_done_task_does_not(self):
        button = build_task_followup_button('适配补全')
        self.assertIn('task-followup-btn', button)
        self.assertIn('data-task-title="适配补全"', button)
        self.assertIn('onTaskFollowupClick', button)
        html = build_tasklist_html(make_entries(
            '- [ ] 普通任务: 说明\n- [🤖] 已回复任务: 说明\n- [✓] 完成任务: 说明\n- ( ) 本地任务: 说明\n'))
        self.assertEqual(html.count('task-followup-btn'), 2,
                         '未解决/AI完成 挂；已完成/本地执行不挂')
        # 已完成任务不挂追问按钮
        done_block_start = html.find('data-title="完成任务"')
        done_block = html[done_block_start:html.find('</div>', done_block_start)]
        self.assertNotIn('task-followup-btn', done_block, '已完成任务不挂追问')

    def test_local_task_has_no_followup_button(self):
        html = build_tasklist_html(make_entries('- ( ) 本地任务: 说明\n'))
        self.assertNotIn('task-followup-btn', html)


class PanelFollowupTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory(prefix='followup ')
        self.addCleanup(self.folder.cleanup)
        self.root = Path(self.folder.name)

    def _panel(self, source: str):
        import ui.start_work as sw
        panel = sw.StartWorkPanel.__new__(sw.StartWorkPanel)
        panel.__dict__.update(
            _project=SimpleNamespace(local_path=str(self.root)),
            _any_run_alive=lambda: False,
            ai_output_signal=SimpleNamespace(emit=lambda text: events.append(text)),
            editor=SimpleNamespace(
                editor_text=source,
                set_task_status=lambda title, status, **kw: True,
            ),
        )
        return panel

    def test_followup_dispatch_uses_followup_receipts(self):
        global events
        events = []
        source = '```tasklist { name: "T" }\n- [🤖] 适配补全: 首轮说明\n```'
        panel = self._panel(source)
        with mock.patch('PyQt6.QtWidgets.QInputDialog.getMultiLineText',
                        return_value=('继续验证兼容性', True)), \
             mock.patch.object(panel, '_run_ai_with_prompt') as run:
            from ui.start_work import StartWorkPanel
            StartWorkPanel._on_task_followup_requested(panel, '适配补全: 首轮说明')
        run.assert_called_once()
        args, kwargs = run.call_args
        prompt = args[0]
        self.assertIn('💬 追问任务「适配补全: 首轮说明」', prompt)
        self.assertIn('继续验证兼容性', prompt)
        receipts, instructions = kwargs['followup_receipts']
        self.assertEqual(len(receipts), 1)
        self.assertTrue(kwargs['no_step_required'])
        self.assertIn('追问', instructions)

    def test_followup_busy_refuses(self):
        global events
        events = []
        panel = self._panel('- [ ] 任务: x\n')
        panel.__dict__['_any_run_alive'] = lambda: True
        with mock.patch.object(panel, '_run_ai_with_prompt') as run:
            from ui.start_work import StartWorkPanel
            StartWorkPanel._on_task_followup_requested(panel, '任务: x')
        run.assert_not_called()
        self.assertTrue(any('正在运行' in text for text in events))

    def test_local_task_followup_refused(self):
        global events
        events = []
        source = '```tasklist { name: "T" }\n- ( ) 本地任务: x\n```'
        panel = self._panel(source)
        with mock.patch.object(panel, '_run_ai_with_prompt') as run:
            from ui.start_work import StartWorkPanel
            StartWorkPanel._on_task_followup_requested(panel, '本地任务: x')
        run.assert_not_called()
        self.assertTrue(any('本地执行' in text for text in events), events)


if __name__ == '__main__':
    unittest.main(verbosity=2)
