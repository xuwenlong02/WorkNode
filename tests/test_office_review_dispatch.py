"""run_file_edit 的 Office 评审分区与修订回写（fake page/runner，零 AI/Qt 控件）。

断言（勿回退）：
- 混合批次（文本 + Office）拆成两条请求：Office 走「评审修订」独立请求
  （readonly + prepare_request），文本路径的提示词不再包含 Office 文档；
- 仅 Office 评审时只入队 Office 请求；
- 手动驱动 Office 请求的 on_result/on_finished：生成「*-修订-*」副本、源文件
  不动、意见回填 ai_done；写回失败（AI 引用未知字段）时意见保持原状态。
"""
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from ui.work_products import ai_requests
from core.documents.reviews import DocumentReviewStore, file_review_comments, unresolved_comments


def make_docx(path, paragraphs):
    from docx import Document
    document = Document()
    for text in paragraphs:
        document.add_paragraph(text)
    document.save(str(path))


class DispatchTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory(prefix='office dispatch ')
        self.addCleanup(self.folder.cleanup)
        self.root = Path(self.folder.name)
        self.project = self.root / 'proj'
        self.project.mkdir()
        self.page = SimpleNamespace(_project_dir=str(self.project), _reports=[],
                                    _ai_runner=SimpleNamespace(cancelled=False))
        self.page._report_ai_status = self.page._reports.append

    def _add_office_note(self, name, paragraph, body):
        from core.documents.review_intermediate import build_intermediate
        source = self.project / name
        make_docx(source, [paragraph])
        text, _template = build_intermediate(source)
        store = DocumentReviewStore(str(self.project))
        start = text.count('\n', 0, text.index(paragraph)) + 1
        store.add(str(source), text, start, start, body)
        return source

    def _add_text_note(self, name, body):
        source = self.project / name
        source.write_text('# 标题\n\n正文段落。\n', encoding='utf-8')
        store = DocumentReviewStore(str(self.project))
        store.add(str(source), source.read_text(encoding='utf-8'), 3, 3, body)
        return source

    def _run(self, review_batch, files=(), instruction='请处理'):
        calls = []
        def fake_run_document_ai(page, prompt, label, permission, options, finished, **kwargs):
            calls.append(dict(prompt=prompt, label=label, finished=finished, kwargs=kwargs))
            return True
        with mock.patch.object(ai_requests, 'run_document_ai', fake_run_document_ai):
            started = ai_requests.run_file_edit(self.page, instruction, 'acceptEdits', {},
                                                files=files, review_batch=review_batch)
        return started, calls

    def test_mixed_batch_splits_office_and_text_requests(self):
        office = self._add_office_note('手册.docx', '安装步骤段落', '步骤要编号')
        text = self._add_text_note('说明.md', '措辞要改')
        batch = {str(office): unresolved_comments(file_review_comments(
                     DocumentReviewStore(str(self.project)), str(office))),
                 str(text): unresolved_comments(file_review_comments(
                     DocumentReviewStore(str(self.project)), str(text)))}
        started, calls = self._run(batch)
        self.assertTrue(started)
        self.assertEqual(len(calls), 2)
        office_calls = [call for call in calls if call['label'].startswith('评审修订')]
        text_calls = [call for call in calls if not call['label'].startswith('评审修订')]
        self.assertEqual(len(office_calls), 1)
        self.assertTrue(office_calls[0]['label'].endswith('手册.docx'))
        self.assertTrue(office_calls[0]['kwargs'].get('readonly_task'))
        self.assertIsNotNone(office_calls[0]['kwargs'].get('prepare_request'))
        self.assertEqual(office_calls[0]['kwargs'].get('max_turns'), 30, 'Office 评审修订必须有轮数上限')
        self.assertEqual(len(text_calls), 1)
        self.assertNotIn('手册.docx', text_calls[0]['prompt'], '文本路径不得再包含 Office 文档')
        self.assertIn('说明.md', text_calls[0]['prompt'])
        # 同一操作拆出的内部批次：逐条「已排队」提示被抑制，改报一次汇总
        for call in calls:
            self.assertIs(call['kwargs'].get('report_queue'), False)
        self.assertTrue(any('已提交 2 个顺序任务' in note and '逐个执行' in note
                            for note in self.page._reports),
                        f'reports={self.page._reports}')

    def test_run_document_ai_queue_note_can_be_suppressed(self):
        from ui.work_products.ai_requests import run_document_ai
        page = SimpleNamespace(_project_dir=str(self.project), _reports=[],
                               _ensure_ai_output=lambda: object(),
                               tabs=SimpleNamespace(setCurrentWidget=lambda _w: None),
                               _ai_runner=SimpleNamespace(is_running=True, run=lambda **_kw: True))
        page._report_ai_status = page._reports.append
        run_document_ai(page, 'p', '标签', 'acceptEdits', {}, lambda *_a: None)
        self.assertTrue(any('任务已排队' in note for note in page._reports), '默认仍提示排队')
        page._reports.clear()
        run_document_ai(page, 'p', '标签', 'acceptEdits', {}, lambda *_a: None, report_queue=False)
        self.assertFalse(page._reports, '内部批次的排队提示应被抑制')

    def test_office_only_batch_queues_single_office_request(self):
        office = self._add_office_note('仅Office.docx', '唯一段落', '要改')
        batch = {str(office): unresolved_comments(file_review_comments(
                     DocumentReviewStore(str(self.project)), str(office)))}
        started, calls = self._run(batch)
        self.assertTrue(started)
        self.assertEqual(len(calls), 1)
        self.assertTrue(calls[0]['label'].startswith('评审修订'))

    def test_files_path_office_reviews_are_partitioned(self):
        office = self._add_office_note('清单.docx', '验收标准段落', '口径不清')
        _started, calls = self._run(None, files=(str(office),), instruction='按评审修改')
        office_calls = [call for call in calls if call['label'].startswith('评审修订')]
        self.assertEqual(len(office_calls), 1, 'files 路径发现的 Office 评审也要走独立请求')
        text_calls = [call for call in calls if not call['label'].startswith('评审修订')]
        if text_calls:
            # docx 仍在勾选文件清单（合法）；其评审意见不得再进文本路径（那会诱导 AI 直改二进制）
            self.assertNotIn('口径不清', text_calls[0]['prompt'])

    def test_office_request_callback_writes_revision_and_feedback(self):
        office = self._add_office_note('回写.docx', '待改段落', '改成完成时态')
        store = DocumentReviewStore(str(self.project))
        notes = unresolved_comments(file_review_comments(store, str(office)))
        _started, calls = self._run({str(office): notes})
        call = calls[0]
        prepared = call['kwargs']['prepare_request']()
        self.assertIn('待改段落', prepared['prompt'])
        note_id = notes[0]['id']
        answer = '```json\n' + json.dumps({
            'replacements': [{'id': 'body/p0', 'value': '已改段落'}],
            'review_results': [{'document': str(office), 'id': note_id,
                                'status': 'ai_done', 'conclusion': '已按意见改写'}],
        }, ensure_ascii=False) + '\n```'
        call['kwargs']['on_result'](answer)
        call['finished'](0, '')
        revised = list(self.project.glob('回写-修订-*.docx'))
        self.assertEqual(len(revised), 1, '生成修订副本：' + str(list(self.project.glob('*'))))
        refreshed = file_review_comments(store, str(office))
        self.assertEqual(refreshed[0]['status'], 'ai_done')
        self.assertTrue(any('已生成修订副本' in text for text in self.page._reports))

    def test_write_failure_keeps_review_state(self):
        office = self._add_office_note('失败.docx', '原文段落', '要改')
        store = DocumentReviewStore(str(self.project))
        notes = unresolved_comments(file_review_comments(store, str(office)))
        _started, calls = self._run({str(office): notes})
        call = calls[0]
        call['kwargs']['prepare_request']()
        note_id = notes[0]['id']
        answer = '```json\n' + json.dumps({
            'replacements': [{'id': 'body/p0', 'value': 'x'}],   # id 合法，值也合法 → 会尝试写回
            'review_results': [{'document': str(office), 'id': note_id,
                                'status': 'ai_done', 'conclusion': '声称已改'}],
        }, ensure_ascii=False) + '\n```'
        # 让写回失败：目标源文件在解析后被外部改动（digest 失配 → write_template 拒绝）
        make_docx(Path(str(office)), ['被外部改动了'])
        from core.documents.review_intermediate import forget_intermediate
        forget_intermediate(office)
        call['kwargs']['on_result'](answer)
        call['finished'](0, '')
        self.assertFalse(list(self.project.glob('失败-修订-*.docx')))
        refreshed = file_review_comments(store, str(office))
        self.assertEqual(refreshed[0]['status'], 'pending', '写回失败不得回填 ai_done')
        self.assertTrue(any('写入失败' in text for text in self.page._reports))


if __name__ == '__main__':
    unittest.main(verbosity=2)
