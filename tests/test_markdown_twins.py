"""非 Markdown 产物的 Markdown 孪生文件（core.documents.markdown_twins）。

夹具全部由库现场生成（python-docx / python-pptx / openpyxl / pypdf），不依赖本机 Office。
旧版 .doc 的真转换要 LibreOffice、符号链接要系统特权：本机不具备条件时只验证失败分支或跳过。
"""
import base64
import datetime
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from docx import Document
from docx.shared import Inches
from openpyxl import Workbook
from pptx import Presentation
from pptx.util import Inches as SlideInches
from pypdf import PdfWriter
from pypdf.generic import DictionaryObject, NameObject, StreamObject

from core.documents import markdown_twins, working_copy
from core.documents.markdown_twins import (
    MAX_SHEET_COLUMNS, MAX_SHEET_ROWS, MAX_SOURCE_BYTES, SHEET_TRUNCATED, TwinsResult,
    create_twins, document_to_markdown, is_twin_source, missing_twins, twin_path,
)
from core.documents.working_copy import SaveConflict

#: 1×1 像素的 PNG（python-docx / python-pptx 自己读图片头，不需要 Pillow）
PNG = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jxZkAAAAASUVORK5CYII=')
PROVENANCE = '> 本文由 `{}` 转换而来，之后以本文件为准维护；原文件不再更新。'
IMAGE_HINT = '> 转换提示：图片已保留；图片内文字、流程图及扫描内容未做 OCR，请核对。'


def make_docx(path, *, image=None, last_cell='待验证'):
    """标题 + 段落 + 项目符号列表 + 2×2 表格；``image`` 给了就在表格后面放一张图。"""
    document = Document()
    document.add_heading('背景', level=1)
    document.add_paragraph('共享连接对所有项目可见。')
    document.add_paragraph('全局可见', style='List Bullet')
    document.add_paragraph('按项目启用', style='List Bullet')
    table = document.add_table(rows=2, cols=2)
    table.cell(0, 0).text = '接口'
    table.cell(0, 1).text = '状态'
    table.cell(1, 0).text = '/login'
    table.cell(1, 1).text = last_cell
    if image:
        document.add_picture(str(image), width=Inches(0.3))
    document.save(path)
    return path


def make_pptx(path, *, image=None):
    """第 1 页：标题 + 两级项目符号 + 备注；第 2 页：小表格；第 3 页：无标题，自由文本框 + 图片。"""
    presentation = Presentation()
    slide = presentation.slides.add_slide(presentation.slide_layouts[1])
    slide.shapes.title.text = '整体方案'
    frame = slide.placeholders[1].text_frame
    frame.text = '第一点'
    frame.add_paragraph().text = '第二点'
    detail = frame.add_paragraph()
    detail.text, detail.level = '第二点的细节', 1
    slide.notes_slide.notes_text_frame.text = '讲稿第一行\n讲稿第二行'
    table_slide = presentation.slides.add_slide(presentation.slide_layouts[5])
    table_slide.shapes.title.text = '对比表'
    table = table_slide.shapes.add_table(3, 2, SlideInches(1), SlideInches(2), SlideInches(6), SlideInches(2)).table
    for row, values in enumerate((('方案', '结论'), ('A | 备选', '可行'), ('B', '多行\n单元格'))):
        for column, value in enumerate(values):
            table.cell(row, column).text = value
    blank = presentation.slides.add_slide(presentation.slide_layouts[6])
    blank.shapes.add_textbox(SlideInches(1), SlideInches(1), SlideInches(4), SlideInches(1)).text_frame.text = '自由文本框'
    if image:
        blank.shapes.add_picture(str(image), SlideInches(1), SlideInches(3))
    presentation.save(path)
    return path


def make_xlsx(path):
    """「汇总」表：表头 + 文本 / 数字 / 日期单元格 + 竖线；另加一张空表。"""
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = '汇总'
    sheet.append(['名称', '数量', '日期', '备注'])
    sheet.append(['甲 | 乙', 3, datetime.datetime(2026, 12, 8, 9, 30), '带时间'])
    sheet.append(['丙', 3, datetime.date(2026, 1, 2), True])
    sheet.append(['丁', 0.5, datetime.time(8, 5), '多行\n单元格'])
    sheet.append(['时长', datetime.timedelta(hours=25, minutes=5), None, 3.0])
    workbook.create_sheet('空表')
    workbook.save(path)
    return path


def make_pdf(path, labels):
    """每项一页：字符串 = 带这行 ASCII 文字的页，None = 空白页（pypdf 自己不能写字，内容流手工拼）。"""
    writer = PdfWriter()
    font = writer._add_object(DictionaryObject({NameObject('/Type'): NameObject('/Font'),
                                                NameObject('/Subtype'): NameObject('/Type1'),
                                                NameObject('/BaseFont'): NameObject('/Helvetica')}))
    for label in labels:
        page = writer.add_blank_page(width=595, height=842)
        if label is None:
            continue
        stream = StreamObject()
        stream.set_data(b'BT /F1 18 Tf 72 720 Td (' + label.encode('ascii') + b') Tj ET')
        page[NameObject('/Resources')] = DictionaryObject({NameObject('/Font'): DictionaryObject({NameObject('/F1'): font})})
        page[NameObject('/Contents')] = writer._add_object(stream)
    with open(path, 'wb') as handle:
        writer.write(handle)
    return path


class FolderCase(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory(prefix='wb-twins-')
        self.addCleanup(self.folder.cleanup)
        self.root = Path(self.folder.name)

    def write(self, name, data=b''):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path


class SourceTests(unittest.TestCase):
    def test_suffix_detection_is_case_insensitive_and_the_twin_keeps_the_stem(self):
        for name in ('报告.docx', '报告.DOCX', '旧.doc', '幻灯.Pptx', '表.xlsx', '文件.pdf'):
            self.assertTrue(is_twin_source(name), name)
        for name in ('报告.md', '报告.markdown', '说明.txt', '图.png', '报告.docx.bak', '报告'):
            self.assertFalse(is_twin_source(name), name)
        self.assertEqual(twin_path(Path('out') / '报告.docx'), Path('out') / '报告.md')
        self.assertEqual(twin_path('out/需求 v2.PDF'), Path('out/需求 v2.md'))
        self.assertEqual(twin_path('out/b.tar.gz'), Path('out/b.tar.md'))


class MissingTwinsTests(FolderCase):
    def test_only_documents_without_a_twin_are_listed_sorted_by_name(self):
        self.write('b.pptx')
        self.write('a.docx')
        self.write('c.pdf')
        self.write('a.md', b'# hand written')
        self.write('说明.txt')
        self.write('图.png')
        self.write('草稿.markdown')
        self.write('sub/nested.xlsx')
        self.write('~$b.pptx', b'lock')
        self.assertEqual(missing_twins(self.root), [self.root / 'b.pptx', self.root / 'c.pdf'])
        self.assertEqual(missing_twins(str(self.root)), [self.root / 'b.pptx', self.root / 'c.pdf'],
                         '子文件夹里的文档、其它后缀、Markdown 文件和 Office 锁文件都不算')

    def test_an_existing_twin_counts_whatever_its_letter_case(self):
        self.write('甲.DOCX')
        self.write('甲.md', b'# twin')
        self.write('乙.docx')
        self.assertEqual(missing_twins(self.root), [self.root / '乙.docx'])

    def test_missing_or_empty_folder_means_nothing_to_do(self):
        self.assertEqual(missing_twins(self.root), [])
        self.assertEqual(missing_twins(self.root / '不存在'), [])
        self.assertEqual(missing_twins(''), [])

    def test_symlinked_documents_are_skipped(self):
        target = self.write('真正.docx', b'x')
        try:
            os.symlink(target, self.root / '链接.docx')
        except (OSError, NotImplementedError) as exc:
            self.skipTest(f'本机不能建符号链接：{exc}')
        self.assertEqual(missing_twins(self.root), [target])


class WordTests(FolderCase):
    def test_docx_keeps_heading_bullets_and_table_under_the_file_header(self):
        path = make_docx(self.root / '需求说明.docx')
        original = path.read_bytes()
        markdown, assets = document_to_markdown(path)
        self.assertEqual(markdown.splitlines()[:5],
                         ['# 需求说明', '', PROVENANCE.format('需求说明.docx'), '', '# 背景'])
        for line in ('共享连接对所有项目可见。', '- 全局可见', '- 按项目启用',
                     '| 接口 | 状态 |', '| --- | --- |', '| /login | 待验证 |'):
            self.assertIn(line, markdown.splitlines())
        self.assertEqual(assets, {})
        self.assertEqual(path.read_bytes(), original, '原文件只读')

    def test_images_move_next_to_the_twin_and_a_pipe_stays_inside_its_cell(self):
        image = self.write('dot.png', PNG)
        path = make_docx(self.root / '需求说明.docx', image=image, last_cell='待验证 | 含竖线')
        markdown, assets = document_to_markdown(path)
        self.assertEqual(assets, {'image-1.png': PNG})
        self.assertIn('![](需求说明.assets/image-1.png)', markdown.splitlines())
        self.assertIn('| /login | 待验证 \\| 含竖线 |', markdown.splitlines(), '多出来的竖线并回原来的格，行不错位')
        self.assertTrue(markdown.endswith(IMAGE_HINT + '\n'), '读者要核对的提示放在最后')
        self.assertNotIn('Unrecognised', markdown, '样式没认出只影响排版，不写进孪生文件')

    def test_a_stem_with_spaces_keeps_a_working_image_link(self):
        image = self.write('dot.png', PNG)
        path = make_docx(self.root / '开发 (v2).docx', image=image)
        markdown, _ = document_to_markdown(path)
        self.assertEqual(markdown.splitlines()[0], '# 开发 (v2)')
        self.assertIn('![](开发%20%28v2%29.assets/image-1.png)', markdown.splitlines())

    def test_create_twins_writes_the_assets_folder_and_the_twin_next_to_the_document(self):
        image = self.write('dot.png', PNG)
        make_docx(self.root / '需求说明.docx', image=image)
        self.assertEqual(create_twins(self.root), TwinsResult((self.root / '需求说明.md',), ()))
        self.assertEqual((self.root / '需求说明.assets' / 'image-1.png').read_bytes(), PNG)
        data = (self.root / '需求说明.md').read_bytes()
        self.assertFalse(data.startswith(b'\xef\xbb\xbf'), 'UTF-8 不带 BOM')
        self.assertNotIn(b'\r', data, '换行一律 \\n')
        self.assertIn('![](需求说明.assets/image-1.png)'.encode('utf-8'), data)


class PowerPointTests(FolderCase):
    def test_slides_become_sections_with_bullets_tables_and_notes(self):
        image = self.write('dot.png', PNG)
        path = make_pptx(self.root / '方案汇报.pptx', image=image)
        markdown, assets = document_to_markdown(path)
        lines = markdown.splitlines()
        self.assertEqual(lines[:4], ['# 方案汇报', '', PROVENANCE.format('方案汇报.pptx'), ''])
        self.assertEqual(lines.count('## 第 1 页 · 整体方案'), 1)
        first = lines.index('## 第 1 页 · 整体方案')
        self.assertEqual(lines[first + 1:first + 9], ['', '- 第一点', '- 第二点', '  - 第二点的细节',
                                                     '', '> 备注：讲稿第一行', '> 讲稿第二行', ''])
        second = lines.index('## 第 2 页 · 对比表')
        self.assertEqual(lines[second + 1:second + 7], ['', '| 方案 | 结论 |', '| --- | --- |',
                                                        '| A \\| 备选 | 可行 |', '| B | 多行<br>单元格 |', ''])
        third = lines.index('## 第 3 页')
        self.assertEqual(lines[third + 1:third + 5], ['', '- 自由文本框', '', '> 图片「Picture 2」未转换，见原文件'])
        self.assertFalse([line for line in lines if line.startswith('## 第 3 页 ·')], '没有标题的页只有页码')
        self.assertEqual(markdown.count('\n## 第 '), 3)
        self.assertEqual(assets, {})


class ExcelTests(FolderCase):
    def test_sheets_become_pipe_tables_with_plain_dates_and_escaped_pipes(self):
        path = make_xlsx(self.root / '数据.xlsx')
        markdown, assets = document_to_markdown(path)
        lines = markdown.splitlines()
        self.assertEqual(lines[:4], ['# 数据', '', PROVENANCE.format('数据.xlsx'), ''])
        self.assertIn('## 汇总', lines)
        self.assertNotIn('## 空表', lines, '空表不出现')
        start = lines.index('| 名称 | 数量 | 日期 | 备注 |')
        self.assertEqual(lines[start + 1:start + 6], [
            '| --- | --- | --- | --- |',
            '| 甲 \\| 乙 | 3 | 2026-12-08 09:30:00 | 带时间 |',
            '| 丙 | 3 | 2026-01-02 | TRUE |',
            '| 丁 | 0.5 | 08:05:00 | 多行<br>单元格 |',
            '| 时长 | 25:05:00 |  | 3 |'])
        self.assertNotIn(SHEET_TRUNCATED, lines)
        self.assertEqual(assets, {})

    def test_long_and_wide_sheets_are_cut_and_say_so(self):
        workbook = Workbook()
        long = workbook.active
        long.title = '长表'
        for row in range(1, MAX_SHEET_ROWS + 2):
            long.append([f'r{row}'])
        wide = workbook.create_sheet('宽表')
        wide.append([f'c{column}' for column in range(1, MAX_SHEET_COLUMNS + 2)])
        edge = workbook.create_sheet('恰好')
        for row in range(MAX_SHEET_ROWS):
            edge.append([f'e{row}'])
        path = self.root / '大表.xlsx'
        workbook.save(path)
        markdown, _ = document_to_markdown(path)
        self.assertEqual(markdown.count(SHEET_TRUNCATED), 2, '长表、宽表各一条')
        long_section = markdown.split('## 长表')[1].split('## 宽表')[0]
        self.assertEqual(sum(line.startswith('| r') for line in long_section.splitlines()), MAX_SHEET_ROWS)
        self.assertIn(f'| c{MAX_SHEET_COLUMNS} |', markdown)
        self.assertNotIn(f'c{MAX_SHEET_COLUMNS + 1}', markdown)
        self.assertNotIn(SHEET_TRUNCATED, markdown.split('## 恰好')[1], '正好到上限的不算截断')


class PdfTests(FolderCase):
    def test_pages_become_fenced_text_and_blank_pages_are_marked(self):
        path = make_pdf(self.root / 'manual.pdf', ['Hello twin', None])
        markdown, assets = document_to_markdown(path)
        self.assertEqual(markdown, '# manual\n\n' + PROVENANCE.format('manual.pdf')
                         + '\n\n## 第 1 页\n\n```text\nHello twin\n```\n\n## 第 2 页\n\n（本页没有可提取的文字）\n')
        self.assertEqual(assets, {})

    def test_the_fence_grows_past_backticks_in_the_page_text(self):
        # pypdf 自己造不出带反引号的 PDF（标准字体把 ` 编码成弯引号），围栏长度用假页面单测
        class Page:
            def __init__(self, text):
                self.text = text

            def extract_text(self):
                return self.text

        self.assertEqual(markdown_twins._page_section(3, Page('a ``` b\n``')),
                         '## 第 3 页\n\n````text\na ``` b\n``\n````')
        self.assertEqual(markdown_twins._page_section(4, Page('  ')), '## 第 4 页\n\n（本页没有可提取的文字）')

    def test_a_password_protected_pdf_is_reported_with_a_readable_reason(self):
        writer = PdfWriter()
        writer.add_blank_page(width=595, height=842)
        writer.encrypt('secret')
        with open(self.root / 'locked.pdf', 'wb') as handle:
            writer.write(handle)
        result = create_twins(self.root)
        self.assertEqual(result.created, ())
        self.assertEqual(len(result.failed), 1)
        self.assertIn('加密', result.failed[0][1])


class CreateTwinsTests(FolderCase):
    #: (原文件, 孪生文件)，按原文件名排序——create_twins 按这个顺序处理
    SOURCES = (('manual.pdf', 'manual.md'), ('数据.xlsx', '数据.md'),
               ('方案汇报.pptx', '方案汇报.md'), ('需求说明.docx', '需求说明.md'))

    def populate(self):
        image = self.write('dot.png', PNG)
        make_docx(self.root / '需求说明.docx', image=image)
        make_pptx(self.root / '方案汇报.pptx')
        make_xlsx(self.root / '数据.xlsx')
        make_pdf(self.root / 'manual.pdf', ['Hello twin'])

    def test_every_missing_twin_is_created_once_with_a_header_and_never_overwritten(self):
        self.populate()
        hand = self.write('手写.md', '# 手写\n\n人工维护的内容。'.encode('utf-8'))
        hand_before = hand.read_bytes()
        result = create_twins(self.root)
        self.assertEqual(result.created, tuple(self.root / twin for _, twin in self.SOURCES))
        self.assertEqual(result.failed, ())
        for source_name, twin_name in self.SOURCES:
            lines = (self.root / twin_name).read_text(encoding='utf-8').splitlines()
            self.assertEqual(lines[:4], [f'# {Path(twin_name).stem}', '', PROVENANCE.format(source_name), ''])
        self.assertEqual(hand.read_bytes(), hand_before, '已有的 Markdown 一个字不动')
        twin = self.root / '数据.md'
        edited = '# 数据\n\n人工改过的内容。\n'
        twin.write_bytes(edited.encode('utf-8'))
        before = twin.read_bytes()
        self.assertEqual(create_twins(self.root), TwinsResult((), ()))
        self.assertEqual(twin.read_bytes(), before, '孪生文件归人工 / AI 维护，第二次不碰它')
        self.assertEqual(missing_twins(self.root), [])
        self.assertEqual([path.name for path in self.root.iterdir() if path.name.startswith('.worknode-save-')], [],
                         '不留临时文件')

    def test_a_corrupt_file_is_reported_and_its_neighbours_are_still_converted(self):
        corrupt = self.write('坏.docx', bytes(range(256)) * 16)
        make_pdf(self.root / '好.pdf', ['Fine'])
        result = create_twins(self.root)
        self.assertEqual(result.created, (self.root / '好.md',))
        self.assertEqual([source for source, _ in result.failed], [corrupt])
        self.assertIn('损坏', result.failed[0][1])
        self.assertFalse((self.root / '坏.md').exists())

    def test_an_oversized_file_is_reported_without_being_read(self):
        oversized = self.write('大文件.docx')
        with open(oversized, 'r+b') as handle:
            handle.truncate(MAX_SOURCE_BYTES + 1)
        make_pdf(self.root / '好.pdf', ['Fine'])
        with patch.object(markdown_twins, 'read_import', side_effect=AssertionError('超过上限就不该去读')):
            result = create_twins(self.root)
        self.assertEqual(result.created, (self.root / '好.md',))
        self.assertEqual(result.failed, ((oversized, '超过 30 MB'),))

    def test_documents_with_the_same_stem_share_one_twin(self):
        make_docx(self.root / '报告.docx')
        make_pdf(self.root / '报告.pdf', ['x'])
        result = create_twins(self.root)
        self.assertEqual(result.created, (self.root / '报告.md',))
        self.assertEqual([source for source, _ in result.failed], [self.root / '报告.pdf'])
        self.assertIn('「报告.docx」', result.failed[0][1])

    def test_a_legacy_doc_without_a_converter_is_a_failure_with_the_actionable_message(self):
        legacy = self.write('旧.doc', b'fixture')
        with patch('core.documents.office.shutil.which', return_value=None), \
                patch.object(Path, 'is_file', return_value=False):
            result = create_twins(self.root)
        self.assertEqual(result.created, ())
        self.assertEqual(result.failed, ((legacy, '此格式需要 LibreOffice 转换，请安装 LibreOffice，或先另存为 .docx。'),))

    def test_a_document_without_any_text_still_gets_a_twin_that_says_so(self):
        Presentation().save(self.root / '空.pptx')
        self.assertEqual(create_twins(self.root), TwinsResult((self.root / '空.md',), ()))
        self.assertEqual((self.root / '空.md').read_text(encoding='utf-8'),
                         '# 空\n\n' + PROVENANCE.format('空.pptx') + '\n\n' + markdown_twins.EMPTY_BODY + '\n')

    def test_twins_are_written_by_temp_file_plus_replace_inside_the_folder(self):
        make_pdf(self.root / 'manual.pdf', ['x'])
        seen = []
        real_replace = os.replace

        def spy(source, target):
            seen.append((Path(source), Path(target)))
            return real_replace(source, target)

        with patch.object(working_copy.os, 'replace', spy):
            create_twins(self.root)
        self.assertEqual(len(seen), 1)
        source, target = seen[0]
        real_root = os.path.normcase(os.path.realpath(str(self.root)))
        self.assertEqual(os.path.normcase(os.path.realpath(str(target))), os.path.join(real_root, 'manual.md'))
        self.assertEqual(os.path.normcase(os.path.realpath(str(source.parent))), real_root, '临时文件与目标同目录')
        self.assertTrue(source.name.startswith('.worknode-save-'))
        with self.assertRaises(SaveConflict):
            markdown_twins._write_twin(self.root / 'manual.md', '# something else\n')
        self.assertEqual((self.root / 'manual.md').read_text(encoding='utf-8').splitlines()[0], '# manual')

    def test_unsupported_suffixes_are_rejected_by_the_single_document_entry(self):
        note = self.write('说明.txt', b'x')
        with self.assertRaises(ValueError):
            document_to_markdown(note)


if __name__ == '__main__':
    unittest.main()
