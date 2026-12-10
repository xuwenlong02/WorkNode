"""Office 评审中间副本全链（真 docx/xlsx，零 Qt/UI）。

链路（勿断链）：inspect_template 字段清单 → intermediate_markdown 副本 →
评审锚点落在副本行上（store.add）→ file_review_comments 对 Office 文档按副本
重定位 → build_office_review_prompt / parse_office_review 合并协议往返 →
write_template 生成「*-修订-*」副本（源文件不动）→ apply_feedback 回填。
"""
import json
import tempfile
import unittest
from pathlib import Path

from core.documents.review_intermediate import (
    EMPTY_PLACEHOLDER, anchor_field, build_intermediate, build_office_review_prompt,
    intermediate_markdown, parse_office_review, revision_destination)
from core.documents.reviews import DocumentReviewStore, file_review_comments, unresolved_comments
from core.documents.review_tasks import apply_feedback


def make_docx(path, paragraphs):
    from docx import Document
    document = Document()
    for text in paragraphs:
        document.add_paragraph(text)
    document.save(str(path))


def make_xlsx(path, rows):
    from openpyxl import Workbook
    workbook = Workbook()
    sheet = workbook.active
    for row in rows:
        sheet.append(row)
    workbook.save(str(path))


class ReviewIntermediateTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory(prefix='office review ')
        self.addCleanup(self.folder.cleanup)
        self.root = Path(self.folder.name)

    # ── 副本渲染与锚点回映射 ─────────────────────────────────────────
    def test_docx_intermediate_blocks_and_anchor_mapping(self):
        source = self.root / '报告.docx'
        make_docx(source, ['项目概述', '风险与依赖', ''])
        text, template = build_intermediate(source)
        self.assertIn('<!-- wb-field: body/p0 -->', text)
        self.assertIn('项目概述', text)
        self.assertIn(EMPTY_PLACEHOLDER, text)  # 空段落渲染为占位符
        # 锚点 = 字段值文本（make_anchor 的 exact 含行尾换行）
        anchor = dict(kind='line', exact='风险与依赖\n')
        self.assertEqual(anchor_field(anchor, template), 'body/p1')
        self.assertIsNone(anchor_field(dict(kind='line', exact='不存在的内容\n'), template), None)

    def test_intermediate_is_cached_until_file_changes(self):
        source = self.root / 'cache.docx'
        make_docx(source, ['唯一内容'])
        first = build_intermediate(source)
        second = build_intermediate(source)
        self.assertIs(first[1], second[1], '同 mtime 不重复解析')
        make_docx(source, ['变化后'])
        third = build_intermediate(source)
        self.assertIsNot(first[1], third[1])

    # ── 评审意见：落盘在源文件名下、按副本重定位 ────────────────────
    def test_office_review_notes_locate_against_intermediate(self):
        project = self.root / 'project'
        project.mkdir()
        source = project / '方案.docx'
        make_docx(source, ['第一章 标题', '第二章 计划'])
        text, _template = build_intermediate(source)
        store = DocumentReviewStore(str(project))
        start = text.count('\n', 0, text.index('第二章 计划')) + 1
        store.add(str(source), text, start, start, '计划需要补充里程碑')
        notes = file_review_comments(store, str(source))
        self.assertEqual(len(notes), 1)
        self.assertIsNotNone(notes[0]['location'], '锚点应在副本上重定位成功')
        self.assertEqual(unresolved_comments(notes)[0]['body'], '计划需要补充里程碑')

    def test_office_source_edited_keeps_note_with_stale_location(self):
        project = self.root / 'drift'
        project.mkdir()
        source = project / 'drift.docx'
        make_docx(source, ['旧内容段落'])
        text, _template = build_intermediate(source)
        store = DocumentReviewStore(str(project))
        store.add(str(source), text, 6, 6, '措辞要改')
        make_docx(source, ['完全不同的段落'])
        notes = file_review_comments(store, str(source))
        self.assertEqual(len(notes), 1, '源文件变化后意见保留')
        self.assertIsNone(notes[0]['location'], '定位不到时按既有语义显示需重新核对')

    # ── 合并协议：提示词 → 解析 → 写回 → 回填 ───────────────────────
    def _add_note(self, project, source, snippet, body):
        text, template = build_intermediate(source)
        store = DocumentReviewStore(str(project))
        start = text.count('\n', 0, text.index(snippet)) + 1
        note = store.add(str(source), text, start, start, body)
        notes = unresolved_comments(file_review_comments(store, str(source)))
        return store, template, notes, note

    def test_docx_prompt_parse_roundtrip_writes_revision_copy(self):
        project = self.root / 'round'
        project.mkdir()
        source = project / 'round.docx'
        make_docx(source, ['待修订段落', '保持原样段落'])
        store, template, notes, note = self._add_note(project, source, '待修订段落', '改成完成时态')
        prompt = build_office_review_prompt(str(source), template, notes, '注意语气')
        self.assertIn('replacements', prompt)
        self.assertIn('review_results', prompt)
        self.assertIn('待修订段落', prompt)
        self.assertIn(note['id'], prompt)
        # AI 答复：单 JSON 围栏、两键合一
        answer = '说明在围栏外。\n```json\n' + json.dumps({
            'replacements': [{'id': 'body/p0', 'value': '已修订段落'}],
            'review_results': [{'document': str(source), 'id': note['id'],
                                'status': 'ai_done', 'conclusion': '已按意见改写第一段'}],
        }, ensure_ascii=False) + '\n```'
        replacements, _feedback = parse_office_review(answer, template, str(source), notes)
        self.assertEqual(replacements, {'body/p0': '已修订段落'})
        from core.documents.file_templates import write_template
        destination = revision_destination(source, template.extension)
        write_template(template, replacements, str(destination))
        self.assertTrue(destination.exists())
        self.assertTrue(source.exists(), '源文件不被删除')
        # 修订副本内容生效
        from docx import Document
        revised = Document(str(destination))
        self.assertEqual([p.text for p in revised.paragraphs][:2],
                         ['已修订段落', '保持原样段落'])
        # 回填：ai_done + 结论
        applied, remaining = apply_feedback(str(project), {str(source): notes}, answer)
        self.assertEqual((applied, remaining), (1, 0))
        refreshed = file_review_comments(store, str(source))
        self.assertEqual(refreshed[0]['status'], 'ai_done')

    def test_empty_replacements_with_blocked_feedback_is_valid(self):
        project = self.root / 'blocked'
        project.mkdir()
        source = project / 'blocked.xlsx'
        make_xlsx(source, [['指标', '数值'], ['覆盖', 70]])
        store, template, notes, note = self._add_note(project, source, '覆盖', '口径待人工确认')
        answer = '```json\n' + json.dumps({
            'replacements': [],
            'review_results': [{'document': str(source), 'id': note['id'],
                                'status': 'blocked', 'conclusion': '需要人工确认统计口径'}],
        }, ensure_ascii=False) + '\n```'
        replacements, _feedback = parse_office_review(answer, template, str(source), notes)
        self.assertEqual(replacements, {})
        applied, remaining = apply_feedback(str(project), {str(source): notes}, answer)
        self.assertEqual((applied, remaining), (1, 0))

    def test_parse_rejects_unknown_field_or_missing_results(self):
        project = self.root / 'reject'
        project.mkdir()
        source = project / 'reject.docx'
        make_docx(source, ['原文'])
        _store, template, notes, note = self._add_note(project, source, '原文', '改一下')
        bad_field = '```json\n' + json.dumps({
            'replacements': [{'id': 'body/p9', 'value': 'x'}],
            'review_results': [{'document': str(source), 'id': note['id'],
                                'status': 'pending', 'conclusion': '未处理'}],
        }, ensure_ascii=False) + '\n```'
        with self.assertRaises(ValueError):
            parse_office_review(bad_field, template, str(source), notes)
        no_results = '```json\n{"replacements": []}\n```'
        with self.assertRaises(ValueError):
            parse_office_review(no_results, template, str(source), notes)

    def test_revision_destination_never_overlaps_existing(self):
        source = self.root / 'dest.docx'
        make_docx(source, ['x'])
        first = revision_destination(source, '.docx')
        first.write_bytes(b'x')
        second = revision_destination(source, '.docx')
        self.assertNotEqual(first, second)


if __name__ == '__main__':
    unittest.main(verbosity=2)
