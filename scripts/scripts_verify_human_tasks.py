"""Human workbench regressions; fake WebEngine, no AI/external applications."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import json
import tempfile
import unittest
from unittest.mock import patch
from core.ai_module.mcp.user_tool import make_confirm_payload
from core.ai_module import pending_questions as store
from core.ai_module.human_tasks import normalize_items
from core.ai_module.pending_execution import card_prompt
from ui import human_task_dialog as dialogs
from PyQt6.QtWidgets import QApplication, QWidget

app = QApplication.instance() or QApplication(sys.argv)


class Preview(QWidget):
    def set_project_path(self, path):
        self._project_path = path

    def set_markdown(self, text, **kwargs):
        self.text = text


def item():
    return dict(id='test', title='检查测试结果', human_reason='需要人工设备验收',
                ai_checked='自动编译成功，设备操作已执行', instructions='检查截图并填写结果',
                needs_ai_followup=True, follow_up='将人工结论写入 tests.xlsx 的测试表 D4，再读取核验',
                resources=[dict(label='测试表', kind='excel', location='tests.xlsx', sheet='测试表', cell='D4')])


class Tests(unittest.TestCase):
    def test_human_only_submission_completes_without_queue(self):
        with tempfile.TemporaryDirectory() as root:
            manual = item()
            manual.pop('needs_ai_followup')
            manual.pop('follow_up')
            payload = make_confirm_payload(dict(statement='人工检查', work_items=[manual]))
            store.add_pending(root, store.new_record('q', 'p', 'r', questions=payload['questions']))
            self.assertTrue(store.mark_answered(root, 'q', dict(answered=True,
                human_results={'0:test': dict(decision='通过', content='')})))
            record = store.find_pending(root, 'q')
            self.assertEqual(record['status'], 'completed')
            self.assertFalse(record['queue_requested'])
            self.assertEqual(store.unconsumed_answers(root), [])

    def test_plain_confirmation_defaults_to_no_ai(self):
        with tempfile.TemporaryDirectory() as root:
            payload = make_confirm_payload(dict(statement='请检查链接'))
            store.add_pending(root, store.new_record('q', 'p', 'r', questions=payload['questions']))
            self.assertTrue(store.mark_answered(root, 'q', dict(answered=True, responses=['通过'])))
            self.assertEqual(store.find_pending(root, 'q')['completion_source'], 'human')

    def test_mixed_card_only_sends_items_requiring_ai(self):
        with tempfile.TemporaryDirectory() as root:
            manual = dict(item(), id='manual', title='人工已完成事项', needs_ai_followup=False,
                          follow_up='这段不能发送给AI')
            payload = make_confirm_payload(dict(statement='复合卡片', work_items=[manual, item()]))
            store.add_pending(root, store.new_record('q', 'p', 'r', questions=payload['questions']))
            self.assertTrue(store.mark_answered(root, 'q', dict(answered=True, human_results={
                '0:manual': dict(decision='通过', content='人工私有记录'),
                '0:test': dict(decision='不通过', content='请填写FAIL')})))
            record = store.find_pending(root, 'q')
            self.assertTrue(store.answer_ready(record))
            prompt = card_prompt(record)
            self.assertIn('请填写FAIL', prompt)
            self.assertNotIn('这段不能发送给AI', prompt)
            self.assertNotIn('人工私有记录', prompt)

    def record(self, root):
        payload = make_confirm_payload(dict(statement='填写测试结论', work_items=[item()]))
        rec = store.new_record('q', 'p', 'r', questions=payload['questions'])
        store.add_pending(root, rec)
        return rec

    def test_invalid_schema_rejected(self):
        for value in [[], [{}], [item(), item()]]:
            with self.assertRaises(ValueError):
                normalize_items(value)

    def test_generic_submit_cannot_bypass_required_human_results(self):
        with tempfile.TemporaryDirectory() as root:
            self.record(root)
            self.assertFalse(store.mark_answered(root, 'q', dict(answered=True, responses=['PASS'])))
            self.assertEqual(store.find_pending(root, 'q')['status'], 'pending')

    def test_native_form_draft_resume_submit_and_scoped_writeback(self):
        with tempfile.TemporaryDirectory() as root, patch.object(dialogs, 'MarkdownPreview', Preview):
            self.record(root)
            submit = lambda qid, text: store.mark_answered(root, qid, json.loads(text))
            dialog = dialogs.HumanTaskDialog(root, 'q', submit)
            self.assertEqual(dialog.decision.currentIndex(), 0)
            dialog.decision.setCurrentText('不通过')
            dialog.content.setPlainText('视频黑屏，填写 FAIL')
            dialog.reject()
            self.assertEqual(store.find_pending(root, 'q')['status'], 'pending')
            self.assertFalse(store.unconsumed_answers(root))
            reopened = dialogs.HumanTaskDialog(root, 'q', submit)
            self.assertEqual(reopened.content.toPlainText(), '视频黑屏，填写 FAIL')
            reopened._submit()
            record = store.find_pending(root, 'q')
            self.assertEqual(record['status'], 'answered')
            prompt = card_prompt(record)
            for text in ('tests.xlsx', 'D4', '视频黑屏', 'follow_up'):
                self.assertIn(text, prompt)
            history = dialogs.HumanTaskDialog(root, 'q', submit)
            self.assertTrue(history.content.isReadOnly())
            for window in (dialog, reopened, history):
                window.deleteLater()

    def test_failed_or_uncertain_needs_reason(self):
        with tempfile.TemporaryDirectory() as root:
            self.record(root)
            answer = dict(answered=True, human_results={'0:test': dict(decision='无法确认', content='')})
            self.assertFalse(store.mark_answered(root, 'q', answer))
            answer['human_results']['0:test']['content'] = '设备不在现场'
            self.assertTrue(store.mark_answered(root, 'q', answer))

    def test_resource_validation(self):
        with tempfile.TemporaryDirectory() as root:
            Path(root, 'test.md').write_text('# 测试', encoding='utf-8')
            url = dialogs.resource_url(root, dict(kind='markdown', location='test.md'))
            self.assertTrue(url.isLocalFile())
            for resource in [dict(kind='url', location='javascript:alert(1)'),
                             dict(kind='file', location='missing.xlsx')]:
                with self.assertRaises(ValueError):
                    dialogs.resource_url(root, resource)

    def test_analysis_uses_markdown_preview(self):
        with tempfile.TemporaryDirectory() as root, patch.object(dialogs, 'MarkdownPreview', Preview):
            self.record(root)
            store.update_pending(root, 'q', processing_result='## 已写入\n\nD4 = PASS')
            dialog = dialogs.CardAnalysisDialog(root, 'q')
            self.assertIn('D4 = PASS', dialog.preview.text)
            dialog.deleteLater()


if __name__ == '__main__':
    unittest.main()
