"""Round-trip real template formats, preservation, AI validation and safe output."""
import json
import tempfile
import unittest
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

from core.documents.file_templates import (
    inspect_template,
    parse_replacements,
    write_template,
)


class FileTemplateTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.root = Path(self.folder.name)

    def test_word_runs_table_header_and_image_survive_generation(self):
        from docx import Document
        from PIL import Image
        document = Document()
        paragraph = document.add_paragraph()
        paragraph.add_run('公司：').bold = True
        paragraph.add_run('{{ company }}').italic = True
        table = document.add_table(rows=1,cols=2)
        table.cell(0,0).text = '说明'
        table.cell(0,1).text = '示例内容'
        document.sections[0].header.paragraphs[0].text = '旧页眉'
        picture = BytesIO()
        Image.new('RGB',(8,8),'red').save(picture,format='PNG')
        picture.seek(0)
        document.add_picture(picture)
        source = self.root/'template.docx'
        document.save(source)
        original = source.read_bytes()
        template = inspect_template(source)
        changes = {field['id']: {'公司：{{ company }}':'公司：新公司','示例内容':'新的报告','旧页眉':'新页眉'}[field['value']]
                   for field in template.fields if field['value'] in ('公司：{{ company }}','示例内容','旧页眉')}
        changes.update({field['id']:'图示说明' for field in template.fields if field['value']==''})
        output = self.root/'generated.docx'
        write_template(template,changes,output)
        result = Document(output)
        self.assertEqual(result.paragraphs[0].text,'公司：新公司')
        self.assertTrue(result.paragraphs[0].runs[0].bold)
        self.assertTrue(result.paragraphs[0].runs[1].italic)
        self.assertEqual(result.tables[0].cell(0,1).text,'新的报告')
        self.assertEqual(result.sections[0].header.paragraphs[0].text,'新页眉')
        self.assertEqual(len(result.inline_shapes),1)
        self.assertEqual(source.read_bytes(),original)

    def test_ppt_text_tables_and_layout_are_preserved(self):
        from pptx import Presentation
        from pptx.util import Inches
        document = Presentation()
        slide = document.slides.add_slide(document.slide_layouts[6])
        shape = slide.shapes.add_textbox(Inches(1),Inches(1),Inches(5),Inches(1))
        run = shape.text_frame.paragraphs[0].add_run()
        run.text,run.font.bold = '旧标题',True
        slide.shapes.add_table(1,1,Inches(1),Inches(3),Inches(5),Inches(1)).table.cell(0,0).text = '旧表格'
        source = self.root/'template.pptx'
        document.save(source)
        template = inspect_template(source)
        output = self.root/'generated.pptx'
        write_template(template,{field['id']:'新内容' for field in template.fields},output)
        result = Presentation(output)
        self.assertEqual(result.slide_width,document.slide_width)
        self.assertEqual(len(result.slides),1)
        self.assertEqual(len(result.slides[0].shapes),2)
        self.assertEqual(result.slides[0].shapes[0].text,'新内容')
        self.assertTrue(result.slides[0].shapes[0].text_frame.paragraphs[0].runs[0].font.bold)
        self.assertEqual(result.slides[0].shapes[1].table.cell(0,0).text,'新内容')

    def test_excel_formula_styles_merged_cells_numbers_and_empty_slots(self):
        from openpyxl import Workbook, load_workbook
        from openpyxl.styles import Font
        document = Workbook()
        sheet = document.active
        sheet.title = '汇总'
        sheet['A1'],sheet['B1'],sheet['C1'] = '金额',12,'=B1*2'
        sheet['A1'].font = Font(bold=True)
        sheet.merge_cells('A2:B2')
        source = self.root/'template.xlsx'
        document.save(source)
        template = inspect_template(source)
        ids = {field['id'] for field in template.fields}
        self.assertNotIn('汇总!C1',ids)
        self.assertNotIn('汇总!B2',ids)
        output = self.root/'generated.xlsx'
        write_template(template,{'汇总!A1':'总额','汇总!B1':45,'汇总!A2':'备注'},output)
        result = load_workbook(output)
        self.addCleanup(result.close)
        self.assertEqual(result.active['B1'].value,45)
        self.assertEqual(result.active['C1'].value,'=B1*2')
        self.assertTrue(result.active['A1'].font.bold)
        self.assertIn('A2:B2',str(result.active.merged_cells))

    def test_csv_encoding_quoting_and_literal_formula_like_strings(self):
        import csv
        source = self.root/'template.csv'
        source.write_bytes('\ufeff名称,备注\r\n示例,"一,二"\r\n'.encode('utf-8'))
        template = inspect_template(source)
        output = self.root/'generated.csv'
        write_template(template,{'r2/c1':'新名称','r2/c2':'+危险公式'},output)
        self.assertTrue(output.read_bytes().startswith(b'\xef\xbb\xbf'))
        with output.open(encoding='utf-8-sig',newline='') as stream:
            self.assertEqual(list(csv.reader(stream)),[['名称','备注'],['新名称',"'+危险公式"]])
        output = self.root/'numeric.csv'
        write_template(template,{'r2/c1':-10},output)
        self.assertIn('-10,',output.read_text(encoding='utf-8-sig'))
        self.assertNotIn("'-10",output.read_text(encoding='utf-8-sig'))

    def test_gb18030_csv_is_not_misidentified_as_utf16(self):
        source = self.root/'legacy.csv'
        source.write_bytes('标题,内容\r\n名称,中文\r\n'.encode('gb18030'))
        template = inspect_template(source)
        self.assertEqual(template.fields[0]['value'],'标题')
        output = self.root/'generated.csv'
        write_template(template,{'r2/c2':'新中文'},output)
        self.assertIn('新中文',output.read_bytes().decode('gb18030'))

    def test_markdown_and_protection_against_overwrite_or_stale_input(self):
        source = self.root/'template.md'
        source.write_text('# 模板\n\n旧内容',encoding='utf-8')
        template = inspect_template(source)
        output = self.root/'generated.md'
        write_template(template,{'document':'# 新文件\n\n新内容'},output)
        self.assertEqual(output.read_text(encoding='utf-8'),'# 新文件\n\n新内容')
        for path in (source,output):
            with self.assertRaises(ValueError):
                write_template(template,{'document':'覆盖'},path)
        source.write_text('changed',encoding='utf-8')
        with self.assertRaisesRegex(ValueError,'变化'):
            write_template(template,{'document':'替换'},self.root/'other.md')
        self.assertFalse((self.root/'other.md').exists())

    def test_ai_payload_is_data_only_known_fields_and_finite_scalars(self):
        source = self.root/'template.md'
        source.write_text('# test',encoding='utf-8')
        template = inspect_template(source)
        self.assertEqual(parse_replacements('```json\n{"replacements":[{"id":"document","value":"new"}]}\n```',template),{'document':'new'})
        for rows in ([{'id':'unknown','value':'x'}],[{'id':'document','value':{}}],
                     [{'id':'document','value':float('nan')}],[{'id':'document','value':'a'}]*2):
            with self.assertRaises(ValueError):
                parse_replacements(json.dumps({'replacements':rows}),template)

    def test_prose_around_json_still_parses(self):
        # 真机事故（2026-11-19）：opus 在 JSON 前写了核实总结，156 条合法替换
        # 因前导散文整体作废（「未生成文件：AI 未返回有效 JSON」）。
        source = self.root/'prose.md'
        source.write_text('# t',encoding='utf-8')
        template = inspect_template(source)
        payload = json.dumps({'replacements':[{'id':'document','value':'v'}]},ensure_ascii=False)
        self.assertEqual(parse_replacements('已核实实现全貌（正文总结）。\n'+payload,template),{'document':'v'})
        self.assertEqual(parse_replacements('```json\n'+payload+'\n```\n补充说明在后面。',template),{'document':'v'})
        self.assertEqual(parse_replacements('总结前文 {"replacements": [{"id":"document","value":"嵌在中间"}]} 收尾文字',
                          template),{'document':'嵌在中间'})
        with self.assertRaises(ValueError):
            parse_replacements('通篇没有任何 JSON。',template)

    def test_legacy_ppt_conversion_uses_shared_office_adapter(self):
        from pptx import Presentation
        source = self.root/'old.ppt'
        source.write_bytes(b'legacy')
        document = Presentation()
        document.slides.add_slide(document.slide_layouts[0]).shapes.title.text = '旧标题'
        data = BytesIO()
        document.save(data)
        with patch('core.documents.office.convert_office',return_value=data.getvalue()) as convert:
            template = inspect_template(source)
        convert.assert_called_once_with(source,'.pptx'[1:])
        self.assertEqual(template.extension,'.pptx')
        self.assertTrue(template.warnings)

    def test_embedded_ole_object_warns_viewer_blank(self):
        # 真机事故：模板自带 OLE 图标嵌入 → 生成文档在内置 OnlyOffice 视图正文空白
        from docx import Document
        from docx.oxml.ns import qn
        from docx.oxml import OxmlElement
        source = self.root/'ole.docx'
        document = Document()
        paragraph = document.add_paragraph('含嵌入对象的段落')
        paragraph._p.append(OxmlElement('w:object'))
        document.save(str(source))
        template = inspect_template(source)
        self.assertTrue(any('嵌入 OLE 对象' in note and '渲染空白' in note for note in template.warnings),
                        f'warnings={template.warnings}')
        clean = inspect_template(str(self._plain_docx()))
        self.assertFalse(any('OLE' in note for note in clean.warnings))

    def _plain_docx(self):
        from docx import Document
        source = self.root/'plain.docx'
        document = Document()
        document.add_paragraph('普通段落')
        document.save(str(source))
        return source


if __name__=='__main__':
    unittest.main()
