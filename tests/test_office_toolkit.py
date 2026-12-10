"""Office 文档工具插件包（externals/mcp/office）的回归。

发现与接线走真实的扩展机制（manifests / tool_servers / HostTools / lazy 网关）；文档读写的夹具全部由库
现场生成，不依赖本机 Office。只有 ConvertTests 例外：本机装有 LibreOffice 或 Microsoft Office 才跑。
"""
import asyncio
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

PACKAGE = Path(__file__).resolve().parents[1] / 'externals' / 'mcp' / 'office'
if str(PACKAGE) not in sys.path:
    sys.path.insert(0, str(PACKAGE))

from core.ai_module.config import AIConfig  # noqa: E402
from core.ai_module.extensions import manifests, tool_servers  # noqa: E402
from core.ai_module.readonly import readonly_config  # noqa: E402
from docx import Document  # noqa: E402
from docx.oxml.ns import qn  # noqa: E402
from docx.shared import Cm  # noqa: E402
from lxml import etree  # noqa: E402
from pptx.enum.shapes import MSO_SHAPE_TYPE  # noqa: E402
from pptx.util import Emu  # noqa: E402
from worknode_office import convert, excel, pdf, powerpoint, textmatch as tm, word  # noqa: E402
from worknode_office.common import (BACKUP_KEEP, Budget, OfficeError, Workspace, check_package, column_index,  # noqa: E402
                                    column_letter, md_table, parse_span)
from worknode_office.markdown_doc import blocks, code_text, list_items, parse_markdown  # noqa: E402
from worknode_office.tools import OFFICE, READ_TOOLS, SPECS, WRITE_TOOLS, OfficeTools  # noqa: E402

W_NS = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
#: Excel 文本框在 drawing 部件里的写法（openpyxl 写出的部件用默认命名空间，标签不带前缀）
TEXT_BOX = (
    '<twoCellAnchor xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
    '<from><col>0</col><colOff>0</colOff><row>5</row><rowOff>0</rowOff></from>'
    '<to><col>3</col><colOff>0</colOff><row>8</row><rowOff>0</rowOff></to>'
    '<sp macro="" textlink=""><nvSpPr><cNvPr id="3" name="TextBox 1"/><cNvSpPr txBox="1"/></nvSpPr>'
    '<spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="100" cy="100"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom>'
    '</spPr><txBody><a:body/><a:p><a:r><a:rPr lang="zh-CN"/><a:t>说明</a:t></a:r></a:p></txBody></sp>'
    '<clientData/></twoCellAnchor>')


def config_for(root, **tool_settings):
    return AIConfig(cwd=str(root), permission_mode='acceptEdits', enable_hypium=False, enable_harmony_docs=False,
                    enable_actions=False, enable_ask_user=False, enable_user_tool=False, enable_history=False,
                    enable_code_analysis=False,
                    extensions={'office': {'enabled': True, 'tools': {'enabled': True, **tool_settings}}})


def tools_for(root, **tool_settings):
    config = config_for(root, **tool_settings)
    return OfficeTools(config, config.extensions['office'])


def call(service, name, **arguments):
    return asyncio.run(service.call(name, arguments))


def invoke(service, name, **arguments):
    return asyncio.run(service.invoke(name, arguments))


NOTE = re.compile(r'\n（未完：下一次带 offset=(\d+) 继续）$')


def paged(result):
    """``invoke`` 给模型看的文本：续读提示在末尾。返回 (去掉提示的正文, 下一次的 offset 或 None)。"""
    found = NOTE.search(result['text'])
    return (result['text'][:found.start()] if found else result['text']), (int(found.group(1)) if found else None)


def body(result) -> str:
    assert not result.get('is_error'), result['content'][0]['text']
    return result['content'][0]['text']


def error(result) -> str:
    assert result.get('is_error'), result
    return result['content'][0]['text']


def payload(result):
    return json.loads(body(result))


def picture(folder, name='shot.png', size=(240, 120)):
    from PIL import Image
    Image.new('RGB', size, (30, 120, 200)).save(Path(folder) / name)
    return name


def make_pdf(path, labels):
    """带文字的 PDF（Helvetica，只放 ASCII）：pypdf 自己不能写字，每页的内容流手工拼。"""
    from pypdf import PdfWriter
    from pypdf.generic import DictionaryObject, NameObject, StreamObject
    writer = PdfWriter()
    font = writer._add_object(DictionaryObject({NameObject('/Type'): NameObject('/Font'),
                                                NameObject('/Subtype'): NameObject('/Type1'),
                                                NameObject('/BaseFont'): NameObject('/Helvetica')}))
    for label in labels:
        page = writer.add_blank_page(width=595, height=842)
        stream = StreamObject()
        stream.set_data(b'BT /F1 18 Tf 72 720 Td (' + label.encode('ascii') + b') Tj ET')
        page[NameObject('/Resources')] = DictionaryObject({NameObject('/Font'): DictionaryObject({NameObject('/F1'): font})})
        page[NameObject('/Contents')] = writer._add_object(stream)
    with open(path, 'wb') as handle:
        writer.write(handle)


def make_form_pdf(path):
    """一页 PDF，带一个名为 name 的文本表单字段。"""
    from pypdf import PdfWriter
    from pypdf.generic import ArrayObject, DictionaryObject, NameObject, NumberObject, TextStringObject
    writer = PdfWriter()
    page = writer.add_blank_page(width=595, height=842)
    field = writer._add_object(DictionaryObject({
        NameObject('/Type'): NameObject('/Annot'), NameObject('/Subtype'): NameObject('/Widget'),
        NameObject('/FT'): NameObject('/Tx'), NameObject('/T'): TextStringObject('name'),
        NameObject('/V'): TextStringObject(''), NameObject('/DA'): TextStringObject('/Helv 12 Tf 0 g'),
        NameObject('/Rect'): ArrayObject([NumberObject(50), NumberObject(600), NumberObject(300), NumberObject(620)]),
        NameObject('/P'): page.indirect_reference}))
    page[NameObject('/Annots')] = ArrayObject([field])
    writer._root_object[NameObject('/AcroForm')] = DictionaryObject({
        NameObject('/Fields'): ArrayObject([field]), NameObject('/DA'): TextStringObject('/Helv 0 Tf 0 g')})
    with open(path, 'wb') as handle:
        writer.write(handle)


class ProjectCase(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory(prefix='wb-office-test-')
        self.addCleanup(self.folder.cleanup)
        self.root = Path(self.folder.name)
        self.service = tools_for(self.root)

    def make_word(self, name='doc.docx', markdown='# 文档\n\n正文 {{x}} 结束。\n'):
        return body(call(self.service, 'word_create', path=name, markdown=markdown))

    def create_book(self, sheets, name='book.xlsx'):
        return body(call(self.service, 'excel_create', path=name, sheets=sheets))


# ---------------------------------------------------------------- 发布


class PublicationTests(unittest.TestCase):
    def test_package_is_discovered_and_published_as_two_entry_points_only_when_enabled(self):
        from core.ai_module.host_tools import HostTools
        from core.ai_module.toolkit import tool_backend
        found = manifests()
        self.assertIn('office', found)
        self.assertEqual([item['key'] for item in found['office']['capabilities']], ['tools'],
                         '能力键必须是 tools：只读 run 靠它把扩展整体关掉')
        self.assertTrue(all(item['key'].startswith('tools.') for item in found['office']['settings']))
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            Document().save(root / 'doc.docx')
            config = config_for(root)
            config.mcp_prompts = {'office': '使用提示词'}
            with tool_backend('claude'):
                servers = tool_servers(config)
            self.assertEqual(list(servers), ['office'])
            self.assertEqual(servers[OFFICE]['type'], 'sdk')
            with tool_backend('host'):
                local = tool_servers(config)
            self.assertEqual([tool.name for tool in local[OFFICE]['instance'].tools], ['describe', 'call'],
                             '模型只看到 describe / call 两个入口，完整定义按需读取')

            async def check():
                async with HostTools(config, None, lambda *_: None) as host:
                    self.assertEqual(sorted(name for name in host.handlers if name.startswith('mcp__office__')),
                                     ['mcp__office__call', 'mcp__office__describe'])
                    listing = await host.call('mcp__office__describe', {})
                    self.assertEqual(json.loads(listing['content'][0]['text']), {'tools': [name for name, _, _ in SPECS]})
                    premature = await host.call('mcp__office__call', {'name': 'info', 'arguments': {'path': 'doc.docx'}})
                    self.assertTrue(premature['is_error'], '没读过定义就执行：不执行，把定义带回去')
                    definition = json.loads((await host.call('mcp__office__describe', {'name': 'word_read'}))['content'][0]['text'])
                    self.assertEqual((definition['name'], definition['inputSchema']['required']), ('word_read', ['path']))
                    self.assertEqual(definition['instructions'], '使用提示词', 'AI 配置里的提示词随定义一起到达模型')
                    result = await host.call('mcp__office__call', {'name': 'word_read',
                                                                    'arguments': {'path': 'doc.docx', 'part': 'properties'}})
                    self.assertFalse(result['is_error'], result)
                    invalid = await host.call('mcp__office__call', {'name': 'word_read', 'arguments': {'path': ''}})
                    self.assertIn('参数错误', invalid['content'][0]['text'])
                config.disallowed_tools = ['mcp__office']
                async with HostTools(config, None, lambda *_: None) as host:
                    self.assertFalse(any(name.startswith('mcp__office__') for name in host.handlers))
                config.disallowed_tools = []
                config.extensions['office']['enabled'] = False
                async with HostTools(config, None, lambda *_: None) as host:
                    self.assertFalse(any(name.startswith('mcp__office__') for name in host.handlers))
                with tool_backend('claude'):
                    self.assertEqual(tool_servers(config), {})
            asyncio.run(check())

    def test_readonly_runs_lose_the_toolkit_and_the_project_keeps_its_switch(self):
        with tempfile.TemporaryDirectory() as folder:
            config = config_for(folder)
            draft = readonly_config(config, '')
            self.assertIs(draft.extensions['office']['tools']['enabled'], False)
            self.assertIs(config.extensions['office']['tools']['enabled'], True)

    def test_tool_catalog_is_consistent(self):
        from core.ai_module.ai_config import load_mcp_prompt_defaults
        names = [name for name, _, _ in SPECS]
        self.assertEqual(len(names), len(set(names)))
        self.assertEqual(names[0], 'info')
        self.assertEqual(READ_TOOLS, frozenset(('info', 'word_read', 'excel_read', 'powerpoint_read', 'pdf_read')))
        self.assertEqual(WRITE_TOOLS, frozenset(names) - READ_TOOLS)
        definitions = {name: definition for name, _, definition in SPECS}
        for name, description, definition in SPECS:
            with self.subTest(tool=name):
                self.assertEqual(definition['type'], 'object')
                self.assertIs(definition['additionalProperties'], False)
                self.assertGreaterEqual(len(description), 60, '工具描述是模型唯一能看到的说明书')
                for parameter in definition['required']:
                    self.assertIn(parameter, definition['properties'])
        for name in ('word_edit', 'excel_edit', 'powerpoint_edit', 'pdf_edit'):
            self.assertEqual(definitions[name]['required'], ['path', 'ops'])
        for name in ('word_create', 'excel_create', 'powerpoint_create'):
            self.assertEqual(definitions[name]['required'], ['path'])
        self.assertEqual(definitions['convert']['required'], ['path', 'to', 'save_as'])
        self.assertIn('office', load_mcp_prompt_defaults())


class ExtensionPanelTests(unittest.TestCase):
    """「AI 配置 → 扩展工具」页上的 Office 面板：勾选 → 收集 → 发布工具，走真实的对话框（离屏）。"""

    @classmethod
    def setUpClass(cls):
        from PyQt6.QtCore import QCoreApplication, Qt
        from PyQt6.QtWidgets import QApplication
        if QApplication.instance() is None:
            QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
        cls.app = QApplication.instance() or QApplication(sys.argv)

    def test_switch_and_setting_reach_the_tool_service(self):
        from PyQt6.QtWidgets import QDialog
        from core.ai_module.toolkit import tool_backend
        from ui.ai_config_dialog import AIConfigDialog
        with tempfile.TemporaryDirectory() as folder, patch.object(AIConfigDialog, '_ping'), \
                patch.object(AIConfigDialog, '_refresh_archify_status'), \
                patch('ui.components.ai_model_catalog.run_cpu', return_value=object()):
            os.makedirs(os.path.join(folder, '.worknode'), exist_ok=True)
            dialog = AIConfigDialog(folder)
            self.addCleanup(lambda: dialog.done(QDialog.DialogCode.Rejected))
            self.addCleanup(dialog._changes.checkpoint)
            panel = dialog._extensions.panels['office']
            self.assertTrue(dialog._pages['扩展工具'].isAncestorOf(panel.group))
            self.assertIs(panel.enabled.isChecked(), False, '默认关闭')
            self.assertEqual(set(panel.controls), {'enabled', 'tools.enabled', 'tools.no_backup'},
                             '总开关、工具能力开关、「不保留修改前的备份」都由清单生成')
            config = config_for(folder)
            config.extensions = {}
            with tool_backend('host'):
                self.assertEqual(tool_servers(config), {}, '没开启就不发布')
            panel.enabled.setChecked(True)
            panel.controls['tools.enabled'].setChecked(True)
            panel.controls['tools.no_backup'].setChecked(True)
            collected = dialog._collect_all()
            self.assertIs(collected.extensions['office']['enabled'], True)
            self.assertEqual(collected.extensions['office']['tools'], {'enabled': True, 'no_backup': True})
            config.extensions = collected.extensions
            with tool_backend('host'):
                servers = tool_servers(config)
            self.assertEqual(list(servers), ['office'])
            self.assertEqual(OfficeTools(config, config.extensions['office']).settings.get('no_backup'), True)


# ---------------------------------------------------------------- 纯逻辑


class TextMatchTests(unittest.TestCase):
    def spans(self, inner):
        return tm.collect(etree.fromstring(('<w:body xmlns:w="%s">%s</w:body>' % (W_NS, inner)).encode('utf-8')),
                          word.W_P, word.W_T)

    def test_placeholder_split_across_runs_hyperlinks_and_text_boxes_is_replaced_in_place(self):
        spans = self.spans(
            '<w:p><w:r><w:rPr><w:b/></w:rPr><w:t>{{</w:t></w:r><w:r><w:t> project</w:t></w:r>'
            '<w:r><w:t> }}</w:t></w:r><w:r><w:t> and </w:t></w:r>'
            '<w:hyperlink><w:r><w:t>{{project}}</w:t></w:r></w:hyperlink>'
            '<w:r><w:drawing><w:txbxContent><w:p><w:r><w:t>inner {{project}}</w:t></w:r></w:p>'
            '</w:txbxContent></w:drawing></w:r></w:p>')
        self.assertEqual([span.text for span in spans], ['{{ project }} and {{project}}', 'inner {{project}}'])
        self.assertEqual(tm.replace_in(spans, tm.placeholder_pattern('project'), 'WorkNode'), (3, 2))
        self.assertEqual([span.text for span in spans], ['WorkNode and WorkNode', 'inner WorkNode'])
        first = spans[0].nodes[0]
        self.assertIsNotNone(first.getparent().find(qn('w:rPr')).find(qn('w:b')), '替换文字落在首节点，原来的加粗保留')
        self.assertEqual(spans[0].nodes[1].text, '')
        self.assertEqual(spans[0].nodes[4].getparent().getparent().tag, qn('w:hyperlink'), '超链接本身不动')

    def test_regex_limit_and_count(self):
        spans = self.spans('<w:p><w:r><w:t>版本 1.0，版本 2.0，版本 3.0</w:t></w:r></w:p>'
                           '<w:p><w:r><w:t>版本 4.0</w:t></w:r></w:p>')
        pattern = re.compile('版本 ' + r'(\d)' + r'\.0')
        self.assertEqual(tm.count_in(spans, pattern), 4)
        self.assertEqual(tm.replace_in(spans, pattern, 'v' + r'\1', regex=True, limit=3), (3, 1))
        self.assertEqual([span.text for span in spans], ['v1，v2，v3', '版本 4.0'])

    def test_placeholder_wrappers_and_bare_word(self):
        text = '{{a}} ${b} {c} <<d>> 【e】 [[f]] g、ag、中文g中文'
        found = [key for key in 'abcdefg' if tm.placeholder_pattern(key).search(text)]
        self.assertEqual(found, list('abcdefg'), '不带包裹的 g 命中；ag、中文g中文 不命中')
        self.assertIsNone(tm.placeholder_pattern('x').search('ax'))

    def test_leading_and_trailing_spaces_are_preserved(self):
        spans = self.spans('<w:p><w:r><w:t>a [x] b</w:t></w:r></w:p>')
        tm.replace_in(spans, tm.literal_pattern('[x]'), '  新  ')
        self.assertEqual(spans[0].nodes[0].text, 'a   新   b')
        self.assertEqual(spans[0].nodes[0].get(tm.XML_SPACE), 'preserve')


class LogicTests(unittest.TestCase):
    def test_workspace_accepts_quotes_and_file_urls_and_refuses_escapes(self):
        def same(left, right):
            return os.path.normcase(str(left)) == os.path.normcase(str(right))

        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            root = base / 'project'
            (root / 'docs').mkdir(parents=True)
            (base / 'kb').mkdir()
            space = Workspace(root, [base / 'kb', base / 'missing'])
            self.assertEqual(len(space.readonly), 1, '不存在的附加目录直接忽略')
            self.assertTrue(same(space.readonly[0], base / 'kb'))
            self.assertTrue(same(space.resolve('docs/a.docx'), root / 'docs' / 'a.docx'))
            self.assertTrue(same(space.resolve('"%s"' % (root / 'docs' / 'a.docx')), root / 'docs' / 'a.docx'))
            self.assertTrue(same(space.resolve((root / 'docs' / 'a.docx').as_uri()), root / 'docs' / 'a.docx'))
            self.assertTrue(same(space.resolve('../kb/x.docx'), base / 'kb' / 'x.docx'), '附加目录只读：读得到')
            self.assertEqual(space.display(root / 'docs' / 'a.docx'), 'docs/a.docx')
            self.assertEqual(space.display(base / 'kb' / 'x.docx'), str(base / 'kb' / 'x.docx'))
            for value, write in (('../kb/x.docx', True), ('../elsewhere/x.docx', False), ('   ', False)):
                with self.subTest(value=value, write=write), self.assertRaises(OfficeError):
                    space.resolve(value, write=write)
            self.assertTrue(same(space.target('docs/new.docx', {'.docx'}), root / 'docs' / 'new.docx'))
            with self.assertRaisesRegex(OfficeError, '扩展名应是'):
                space.target('docs/new.doc', {'.docx'})
            with self.assertRaisesRegex(OfficeError, '路径不在当前项目内'):
                space.target('../kb/new.docx', {'.docx'})

    def test_excel_spans_and_budget(self):
        self.assertEqual(parse_span('A1:C5'), (1, 1, 5, 3))
        self.assertEqual(parse_span('$B:$D', (10, 6)), (1, 2, 10, 4), '只写列 = 整列，不能只剩第一行')
        self.assertEqual(parse_span('A:C', (10, 6)), (1, 1, 10, 3))
        self.assertEqual(parse_span('2:4', (10, 6)), (2, 1, 4, 6))
        self.assertEqual(parse_span('C5:A2', (10, 6)), (2, 1, 5, 3))
        self.assertEqual(parse_span('B3', (10, 6)), (3, 2, 3, 2))
        self.assertEqual(parse_span('', (10, 6)), (1, 1, 10, 6))
        for bad in ('A1:B2:C3', '1A', 'A-1'):
            with self.subTest(value=bad), self.assertRaises(OfficeError):
                parse_span(bad, (10, 6))
        self.assertEqual((column_index('AA'), column_letter(27), column_letter(1)), (27, 'AA', 'A'))
        budget = Budget(500)
        self.assertEqual((budget.add('a' * 300), budget.add('b' * 199), budget.add('cc'), budget.add('')),
                         (True, True, False, False))
        self.assertEqual(budget.text, 'a' * 300 + '\n' + 'b' * 199)
        self.assertEqual(Budget(10).limit, 500, '预算下限 500，防止一次读取什么都没返回')

    def test_markdown_blocks(self):
        kinds = [kind for kind, _ in blocks(parse_markdown(
            '# 标题\n\n段落一\n\n- 甲\n    - 乙\n\n| a | b |\n|---|---|\n| 1 | 2 |\n\n```py\nx = 1\n```\n\n'
            '> 引用\n\n---\n\n[[toc]]\n\n[[pagebreak]]\n\n![图](a.png)\n'))]
        self.assertEqual(kinds, ['heading', 'paragraph', 'list', 'table', 'code', 'quote', 'rule', 'toc', 'pagebreak', 'paragraph'])
        listing = next(node for kind, node in blocks(parse_markdown('- 甲\n  - 乙\n    - 丙\n- 丁')) if kind == 'list')
        self.assertEqual([level for level, _ in list_items(listing)], [0, 1, 2, 0], '2 格缩进的嵌套也是嵌套')
        mixed = [(kind, node.tag) for kind, node in blocks(parse_markdown('## 标题\n- 项\n  - 子项\n1. 第一\n2. 第二\n'))
                 if kind in ('list', 'heading')]
        self.assertEqual([item[0] for item in mixed], ['heading', 'list', 'list'], '列表紧跟标题、有序无序相接都认得出')
        self.assertEqual([item[1] for item in mixed[1:]], ['ul', 'ol'])
        code, = [node for kind, node in blocks(parse_markdown('```text\n- 代码里的\n  - 缩进原样\n```\n')) if kind == 'code']
        self.assertEqual(code_text(code), '- 代码里的\n  - 缩进原样', '围栏代码块里的行不动')


class PackageGuardTests(unittest.TestCase):
    def test_rejects_dtd_encrypted_and_oversized_packages(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            Document().save(root / 'a.docx')
            facts = check_package(root / 'a.docx')
            self.assertGreater(facts['entries'], 5)
            self.assertEqual((facts['charts'], facts['macros']), (0, False))
            with zipfile.ZipFile(root / 'a.docx') as source, zipfile.ZipFile(root / 'doctype.docx', 'w') as target:
                for info in source.infolist():
                    data = source.read(info.filename)
                    if info.filename == 'word/document.xml':
                        data = b'<!DOCTYPE x [<!ENTITY a "b">]>' + data
                    target.writestr(info, data)
            with self.assertRaisesRegex(OfficeError, 'DTD'):
                check_package(root / 'doctype.docx')
            with zipfile.ZipFile(root / 'locked.docx', 'w') as target:
                target.writestr('word/document.xml', b'<x/>')
            raw = bytearray((root / 'locked.docx').read_bytes())
            raw[raw.index(b'PK\x03\x04') + 6] |= 1                 # 本地文件头的「已加密」标志位
            raw[raw.index(b'PK\x01\x02') + 8] |= 1                 # 中央目录里的同一个标志位
            (root / 'locked.docx').write_bytes(bytes(raw))
            with self.assertRaisesRegex(OfficeError, '打开密码'):
                check_package(root / 'locked.docx')
            with patch('worknode_office.common.MAX_EXPANDED_BYTES', 10), self.assertRaisesRegex(OfficeError, '解压后超过'):
                check_package(root / 'a.docx')
            (root / 'broken.docx').write_bytes(b'PK\x03\x04 broken')
            with self.assertRaisesRegex(OfficeError, '不是有效的 Office 文件'):
                check_package(root / 'broken.docx')


# ---------------------------------------------------------------- 工具层闸门


class GuardTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory(prefix='wb-office-guard-')
        self.addCleanup(self.folder.cleanup)
        self.root = Path(self.folder.name)
        (self.root / 'docs').mkdir()
        (self.root / 'outside').mkdir()
        self.service = tools_for(self.root)

    def make(self, name, markdown='# 文档\n\n正文 {{x}} 结束。\n'):
        return payload(call(self.service, 'word_create', path=name, markdown=markdown))['file']

    def test_paths_are_project_scoped_and_additional_directories_are_read_only(self):
        self.assertEqual(self.make('docs/a.docx'), 'docs/a.docx')
        self.assertIn('路径不在当前项目内', error(call(self.service, 'word_create', path='../escape.docx', markdown='x')))
        self.assertFalse((self.root.parent / 'escape.docx').exists())
        outside = self.root / 'outside' / 'b.docx'
        self.make(str(outside), '# 外部文档\n\n正文')
        config = config_for(self.root / 'docs')
        config.add_dirs = [str(self.root / 'outside')]
        scoped = OfficeTools(config, config.extensions['office'])
        self.assertIn('正文', body(call(scoped, 'word_read', path=str(outside))))
        self.assertIn('正文', body(call(scoped, 'word_read', path='../outside/b.docx')))
        for extra in ({}, {'save_as': '../outside/c.docx'}):
            with self.subTest(extra=extra):
                message = error(call(scoped, 'word_edit', path=str(outside), ops=[{'op': 'properties', 'title': 'x'}], **extra))
                self.assertIn('路径不在当前项目内', message)
        self.assertIn('路径不在当前项目内', error(call(scoped, 'word_create', path=str(outside / 'c.docx'))))
        self.assertEqual([path.name for path in (self.root / 'outside').iterdir()], ['b.docx'], '附加目录一个字节都不写')

    def test_missing_wrong_type_and_legacy_files_explain_the_next_step(self):
        self.assertIn('文件不存在', error(call(self.service, 'word_read', path='nope.docx')))
        self.assertIn('缺少文件路径', error(call(self.service, 'info', path='  ')))
        (self.root / 'note.txt').write_text('x', encoding='utf-8')
        self.assertIn('不支持的文件类型：.txt', error(call(self.service, 'word_read', path='note.txt')))
        (self.root / 'old.doc').write_bytes(b'not a real document')
        self.assertIn('先用 convert 转成 .docx', error(call(self.service, 'word_read', path='old.doc')))
        self.assertIn('先用 convert 转成 .docx', body(call(self.service, 'info', path='old.doc')))
        (self.root / 'broken.docx').write_bytes(b'PK\x03\x04 broken')
        self.assertIn('不是有效的 Office 文件', error(call(self.service, 'word_read', path='broken.docx')))

    def test_readonly_permission_modes_refuse_every_writing_tool(self):
        self.make('docs/a.docx')
        config = config_for(self.root)
        config.permission_mode = 'plan'
        service = OfficeTools(config, config.extensions['office'])
        self.assertIn('正文', body(call(service, 'word_read', path='docs/a.docx')))
        before = (self.root / 'docs' / 'a.docx').read_bytes()
        for name in sorted(WRITE_TOOLS):
            with self.subTest(tool=name):
                message = error(call(service, name, path='docs/a.docx', ops=[{'op': 'properties', 'title': 'x'}],
                                      to='pdf', save_as='x.pdf', markdown='x'))
                self.assertIn('只读', message)
        self.assertEqual((self.root / 'docs' / 'a.docx').read_bytes(), before)
        self.assertEqual(sorted(path.name for path in (self.root / 'docs').iterdir()), ['a.docx'])

    def test_in_place_edit_keeps_a_backup_and_new_files_are_not_overwritten(self):
        self.make('docs/a.docx')
        result = payload(call(self.service, 'word_edit', path='docs/a.docx', ops=[{'op': 'properties', 'title': '新标题'}]))
        self.assertTrue(result['backup'].startswith('.worknode/office_backups/a_'), result)
        self.assertGreater(result['size_kb'], 0)
        self.assertIn('正文 {{x}} 结束', body(call(self.service, 'word_read', path=result['backup'])))
        self.assertNotIn('标题:', body(call(self.service, 'word_read', path=result['backup'], part='properties')),
                         '备份是改动前的原件')
        self.assertIn('标题: 新标题', body(call(self.service, 'word_read', path='docs/a.docx', part='properties')))
        self.assertIn('文件已存在', error(call(self.service, 'word_create', path='docs/a.docx', markdown='x')))
        saved = payload(call(self.service, 'word_edit', path='docs/a.docx', save_as='docs/b.docx',
                             ops=[{'op': 'properties', 'title': '副本'}]))
        self.assertEqual((saved['file'], saved['ops']), ('docs/b.docx', [{'op': 'properties', 'title': '副本'}]))
        self.assertNotIn('backup', saved, '另存的新文件不需要备份')
        covered = payload(call(self.service, 'word_create', path='docs/b.docx', markdown='重写', overwrite=True))
        self.assertIn('backup', covered, '覆盖已有文件前先备份')

    def test_backup_rotation_and_opt_out(self):
        self.make('docs/a.docx')
        for number in range(BACKUP_KEEP + 2):
            call(self.service, 'word_edit', path='docs/a.docx', ops=[{'op': 'properties', 'title': '第 %d 版' % number}])
        self.assertEqual(len(list((self.root / '.worknode/office_backups').iterdir())), BACKUP_KEEP)
        quiet = tools_for(self.root, no_backup=True)
        result = payload(call(quiet, 'word_edit', path='docs/a.docx', ops=[{'op': 'properties', 'title': '不留备份'}]))
        self.assertNotIn('backup', result)
        self.assertEqual(len(list((self.root / '.worknode/office_backups').iterdir())), BACKUP_KEEP)

    def test_file_open_in_office_is_not_overwritten(self):
        self.make('docs/a.docx')
        self.make('docs/annual-report-v2.docx')
        (self.root / 'docs' / '~$other.docx').write_bytes(b'owner')
        body(call(self.service, 'word_edit', path='docs/a.docx', ops=[{'op': 'properties', 'title': '无关的锁文件不拦'}]))
        for name, lock in (('a.docx', '~$a.docx'), ('annual-report-v2.docx', '~$nual-report-v2.docx')):
            with self.subTest(lock=lock):
                before = (self.root / 'docs' / name).read_bytes()
                (self.root / 'docs' / lock).write_bytes(b'owner')
                message = error(call(self.service, 'word_edit', path='docs/' + name, ops=[{'op': 'properties', 'title': 'x'}]))
                self.assertIn('正被 Office 软件打开', message)
                self.assertIn(lock, message)
                self.assertEqual((self.root / 'docs' / name).read_bytes(), before)

    def test_without_pypdf_only_the_pdf_tools_are_unavailable(self):
        with patch('worknode_office.tools.pdf', None):
            self.assertIn('缺少 pypdf', error(call(self.service, 'pdf_read', path='x.pdf')))
            self.assertIn('缺少 pypdf', error(call(self.service, 'info', path='x.pdf')))
            self.assertEqual(self.make('docs/a.docx'), 'docs/a.docx', 'Word / Excel / PowerPoint 照常可用')

    def test_progress_lines_and_error_shape(self):
        lines = []
        config = config_for(self.root)
        service = OfficeTools(config, config.extensions['office'], lambda text, kind='': lines.append((text.strip(), kind)))
        body(call(service, 'word_create', path='docs/a.docx', markdown='x'))
        body(call(service, 'word_edit', path='docs/a.docx', ops=[{'op': 'properties', 'title': 'x'}]))
        self.assertEqual(lines, [('[Office] word_create 已生成 docs/a.docx', 'system:info'),
                                 ('[Office] word_edit 已写入 docs/a.docx', 'system:info')])
        broken = call(service, 'word_edit', path='docs/a.docx', ops=[{'op': 'set_paragraph', 'index': 5, 'text': 'x'}])
        self.assertIs(broken['is_error'], True)
        self.assertEqual([item['type'] for item in broken['content']], ['text'])
        self.assertIn('段落序号无效', broken['content'][0]['text'])
        with zipfile.ZipFile(self.root / 'docs' / 'hollow.docx', 'w') as package:
            package.writestr('word/document.xml', '<w:document/>')
        message = error(call(service, 'word_read', path='docs/hollow.docx'))
        self.assertIn('处理失败（', message)
        self.assertIn('先用 info 看文件是否完好', message, '库抛出来的异常也要带回原因，不能打断 run')


# ---------------------------------------------------------------- Word


class WordTests(ProjectCase):
    def test_markdown_becomes_a_document_with_styles_lists_tables_images_and_toc(self):
        picture(self.root)
        stats = payload(call(self.service, 'word_create', path='报告.docx', title='报告标题', markdown=(
            '# 交付件验收报告\n\n项目 **WorkNode** 的结论，见 [文档](https://example.com)。\n\n'
            '## 1. 范围\n\n- 一级项\n    - 二级项\n1. 步骤一\n2. 步骤二\n\n'
            '| 用例 | 结果 | 备注 |\n|---|:---:|---|\n| TC1 | 通过 | |\n\n```bash\nhdc list\n```\n\n'
            '> 引用\n\n![截图](shot.png)\n\n[[toc]]\n\n[[pagebreak]]\n\n## 2. 结论\n\n通过。')))
        self.assertEqual({key: stats[key] for key in ('file', 'headings', 'paragraphs', 'list_items', 'tables', 'images')},
                         {'file': '报告.docx', 'headings': 3, 'paragraphs': 5, 'list_items': 4, 'tables': 1, 'images': 1})
        lines = body(call(self.service, 'word_read', path='报告.docx', max_chars=60000)).split('\n')
        self.assertEqual(lines[0], '文件 报告.docx | 14 段 · 1 表 · 1 图 · 1 节 | 页面 21.0×29.7cm 纵向')
        self.assertEqual(lines[2:], [
            '[P0|heading 1] 交付件验收报告',
            '[P1] 项目 WorkNode 的结论，见 文档。',
            '[P2|heading 2] 1. 范围',
            '[P3|List Bullet] 一级项',
            '[P4|List Bullet 2] 二级项',
            '[P5|List Number] 步骤一',
            '[P6|List Number] 步骤二',
            '[T0] 2行×3列',
            '| 用例 | 结果 | 备注 |',
            '|---|---|---|',
            '| TC1 | 通过 |  |',
            '[P7|No Spacing] hdc list',
            '[P8|Intense Quote] 引用',
            '[P9] [IMG0]',
            '[P10] （目录：在 Word 中右键「更新域」后显示）',
            '[P11] [分页符]',
            '[P12|heading 2] 2. 结论',
            '[P13] 通过。'])
        document = word.load(self.root / '报告.docx')
        self.assertEqual((document.core_properties.title, document.core_properties.author), ('报告标题', ''))
        self.assertAlmostEqual(document.sections[0].page_width.cm, 21.0, places=1)
        self.assertIn('TOC', document.element.xml, '目录域')
        self.assertEqual(document.settings.element.find(qn('w:updateFields')).get(qn('w:val')), 'true')
        header = document.tables[0].rows[0]
        self.assertIs(header.cells[0].paragraphs[0].runs[0].bold, True, '表头加粗')
        self.assertIsNotNone(header._tr.trPr.find(qn('w:tblHeader')), '表头跨页重复')
        link, = document.element.body.findall('.//' + qn('w:hyperlink'))
        self.assertEqual(document.part.rels[link.get(qn('r:id'))].target_ref, 'https://example.com')
        self.assertEqual([item.text for item in (document.paragraphs[3], document.paragraphs[5], document.paragraphs[8])],
                         ['一级项', '步骤一', '引用'], '列表项、引用块里不夹多余的换行')

    def test_reading_is_paged_and_pages_join_up(self):
        self.make_word(markdown='\n\n'.join('第 %d 段：内容 %d' % (index, index) for index in range(60)))
        whole = body(call(self.service, 'word_read', path='doc.docx', max_chars=60000)).split('\n')[2:]
        pieces, offset, pages = [], None, 0
        while True:
            text, following = paged(invoke(self.service, 'word_read', path='doc.docx', max_chars=500,
                                           **({'offset': offset} if offset else {})))
            pieces += text.split('\n')[2:]
            pages += 1
            if following is None:
                break
            offset = following
            self.assertLess(pages, 20)
        self.assertGreater(pages, 2)
        self.assertEqual(len(pieces), 60)
        self.assertEqual(pieces, whole, '分页拼起来就是全文，不重不漏')
        limited = body(call(self.service, 'word_read', path='doc.docx', limit=5))
        self.assertTrue(limited.endswith('（未完：下一次带 offset=5 继续）'), limited)

    def test_big_table_is_read_in_row_pieces_without_getting_stuck(self):
        rows = [['编号', '用例', '预期结果', '备注']] + [[index, '用例说明第 %d 条' % index, '通过' * 10, '']
                                                    for index in range(1, 81)]
        table = '\n'.join('| ' + ' | '.join(str(cell) for cell in row) + ' |' for row in rows)
        table = table.replace('\n| 1 ', '\n|---|---|---|---|\n| 1 ', 1)
        self.make_word(markdown='# 大表\n\n' + table)
        full = body(call(self.service, 'word_read', path='doc.docx', max_chars=60000)).split('\n')
        self.assertIn('[T0] 81行×4列', full, '预算够时整张表一块给出')
        data = [line for line in full if re.match(r'\| \d+ \|', line)]
        self.assertEqual(len(data), 80)
        pieces, labels, headers, offset = [], [], 0, None
        while True:
            text, following = paged(invoke(self.service, 'word_read', path='doc.docx', max_chars=600,
                                           **({'offset': offset} if offset else {})))
            self.assertNotIn('没有显示', text, '按页切块后每一块都放得下，不需要截断')
            for line in text.split('\n'):
                if line.startswith('[T0] 81行×4列 · 第'):
                    labels.append(line)
                elif line.startswith('| 编号'):
                    headers += 1
                elif line.startswith('| '):
                    pieces.append(line)
            if following is None:
                break
            offset = following
            self.assertLess(len(labels), 100)
        self.assertEqual(pieces, data, '各块拼起来就是整张表的数据行，不重不漏')
        self.assertEqual(headers, len(labels), '每一块都带表头行')
        spans = [tuple(map(int, re.search(r'第 (\d+)–(\d+) 行', label).groups())) for label in labels]
        self.assertGreater(len(spans), 10)
        self.assertEqual((spans[0][0], spans[-1][1]), (1, 80))
        self.assertTrue(all(before[1] + 1 == after[0] for before, after in zip(spans, spans[1:])))

    def test_table_pieces_repeat_the_header_and_cover_every_row(self):
        small = [['a'], ['b']]
        self.assertEqual(word.table_pieces(small, 200), [(0, small)])
        rows = [['列']] + [['行 %d 内容内容' % index] for index in range(1, 41)]
        pieces = word.table_pieces(rows, 200)
        self.assertTrue(all(piece[0] == rows[0] for _, piece in pieces), '每块带表头')
        self.assertEqual([row for _, piece in pieces for row in piece[1:]], rows[1:])
        self.assertEqual([start for start, _ in pieces], [rows.index(piece[1]) for _, piece in pieces],
                         '起始行序号从 0 起，同 table_set 的 row')
        self.assertTrue(all(len(md_table(piece)) <= 200 for _, piece in pieces))
        wide = [['列']] + [['宽' * 150]] * 3
        self.assertEqual([(start, len(piece) - 1) for start, piece in word.table_pieces(wide, 200)],
                         [(1, 1), (2, 1), (3, 1)], '一行就超预算：一行一块')

    def test_block_longer_than_a_page_is_cut_with_a_note_instead_of_stalling(self):
        self.make_word(markdown='# 标题\n\n' + '长' * 3000 + '\n\n后面的一段。')
        pages, offset = [], None
        while True:
            text, following = paged(invoke(self.service, 'word_read', path='doc.docx', max_chars=600,
                                           **({'offset': offset} if offset else {})))
            pages.append(text)
            if following is None:
                break
            offset = following
            self.assertLess(len(pages), 5)
        self.assertEqual(len(pages), 3, '标题一页；超长段落自己一页（放得下多少给多少）；后面照常往下读')
        self.assertIn('后面的部分没有显示', pages[1])
        self.assertIn('后面的一段。', pages[2])

    def test_outline_headers_footers_and_properties(self):
        self.make_word(markdown='# 一\n\n正文\n\n## 1.1 小节\n\n- 步骤\n\n### 深层\n\n第一章 总则\n\n第二章 细则\n\n'
                                 '| a | b |\n|---|---|\n| 1 | 2 |')
        document = word.load(self.root / 'doc.docx')
        document.sections[0].header.paragraphs[0].text = '页眉：内部资料'
        document.save(self.root / 'doc.docx')
        outline = body(call(self.service, 'word_read', path='doc.docx', part='outline'))
        self.assertEqual(outline.split('\n')[1:], [
            '## 大纲（[P序号] 级别 标题）', '[P0] L1 一', '[P2] L2 1.1 小节', '[P4] L3 深层',
            '[P5] L? 第一章 总则', '[P6] L? 第二章 细则', '## 表格', '[T0] 2行×2列：a'])
        self.assertIn('节 1 header: 页眉：内部资料', body(call(self.service, 'word_read', path='doc.docx', part='header')))
        self.assertIn('（没有单独设置的页眉 / 页脚）', body(call(self.service, 'word_read', path='doc.docx', part='footer')))
        self.assertIn('修改时间', body(call(self.service, 'word_read', path='doc.docx', part='properties')))
        payload(call(self.service, 'word_edit', path='doc.docx', ops=[
            {'op': 'replace', 'find': '内部资料', 'replace': '公开资料', 'scope': 'headers_footers'},
            {'op': 'replace', 'find': '小节', 'replace': '章节', 'scope': 'body'}]))
        document = word.load(self.root / 'doc.docx')
        self.assertEqual(document.sections[0].header.paragraphs[0].text, '页眉：公开资料')
        self.assertEqual(document.paragraphs[2].text, '1.1 章节')
        self.assertIn('| 1 | 2 |', body(call(self.service, 'word_read', path='doc.docx')), '表格不受 scope=body 影响')

    def test_edit_keeps_formatting_and_runs_ops_in_order(self):
        picture(self.root, 'wide.png', size=(600, 100))
        picture(self.root, 'tall.png', size=(120, 240))
        document = Document()
        paragraph = document.add_paragraph()
        for text in ('{{', ' customer', ' }} 的验收', '：', '通过', '（不通过）'):
            paragraph.add_run(text).bold = text == '通过'
        document.add_paragraph('另一段')
        table = document.add_table(rows=2, cols=2)
        table.style = 'Table Grid'
        table.cell(0, 0).paragraphs[0].add_run('{{ customer }} 表头').bold = True
        document.add_picture(str(self.root / 'wide.png'), width=Cm(6))
        document.save(self.root / 'src.docx')
        result = payload(call(self.service, 'word_edit', path='src.docx', ops=[
            {'op': 'table_insert_rows', 'table': 0, 'rows': [['{{ customer }} 行', '2']]},
            {'op': 'fill', 'values': {'customer': '某客户'}},
            {'op': 'replace', 'find': '（不通过）', 'replace': ''},
            {'op': 'insert', 'after': 1, 'blocks': [
                {'text': '插入 **粗体** 文字'}, {'heading': 2, 'text': '插入的小节'},
                {'table': [['a', 'b'], ['1', '2']]}, {'image': 'tall.png', 'width_cm': 2}, {'page_break': True},
                {'text': '分页后的一段', 'style': 'Intense Quote'}]},
            {'op': 'set_paragraph', 'index': 0, 'text': '整段改写，**保留粗体**'},
            {'op': 'set_style', 'index': 3, 'style': 'Subtitle'},
            {'op': 'delete_paragraphs', 'from': 1, 'to': 1},
            {'op': 'replace_image', 'image': 1, 'path': 'tall.png'},
            {'op': 'update_fields_on_open'},
            {'op': 'properties', 'title': '标题', 'author': '作者'}]))
        self.assertEqual(result['ops'], [
            {'op': 'table_insert_rows', 'inserted': 1, 'after_row': 1},
            {'op': 'fill', 'replaced': {'customer': 3}, 'unresolved': [], 'leftover_placeholders': 0},
            {'op': 'replace', 'replaced': 1, 'paragraphs': 1},
            {'op': 'insert', 'inserted': 6, 'paragraph_indexes': [2, 3, 4, 5, 6]},
            {'op': 'set_paragraph', 'index': 0},
            {'op': 'set_style', 'index': 3, 'style': 'Subtitle'},
            {'op': 'delete_paragraphs', 'deleted': 1},
            {'op': 'replace_image', 'image': 1, 'size_cm': [6.0, 12.0]},
            {'op': 'update_fields_on_open', 'update_fields_on_open': True},
            {'op': 'properties', 'title': '标题', 'author': '作者'}])
        saved = word.load(self.root / 'src.docx')
        self.assertEqual([item.text.strip() for item in saved.paragraphs],
                         ['整段改写，保留粗体', '插入 粗体 文字', '插入的小节', '', '', '分页后的一段', ''])
        self.assertEqual([item.style.name for item in saved.paragraphs],
                         ['Normal', 'Normal', 'Subtitle', 'Normal', 'Normal', 'Intense Quote', 'Normal'])
        self.assertEqual([run.text for run in saved.paragraphs[0].runs], ['整段改写，', '保留粗体'])
        self.assertIs(saved.paragraphs[0].runs[1].bold, True, '行内 Markdown 的粗体生效')
        self.assertEqual([len(item.rows) for item in saved.tables], [2, 3], '插入的表在原表之前')
        original = saved.tables[1]
        self.assertEqual(original.cell(0, 0).text, '某客户 表头')
        self.assertIs(original.cell(0, 0).paragraphs[0].runs[0].bold, True, '替换后原来的加粗保留')
        self.assertEqual([original.cell(2, index).text for index in (0, 1)], ['某客户 行', '2'],
                         '先插入的行，后面执行的 fill 照样填上')
        self.assertEqual([(round(shape.width.cm, 1), round(shape.height.cm, 1)) for shape in saved.inline_shapes],
                         [(2.0, 4.0), (6.0, 12.0)], '插入的图在前，被换掉的是原来那张')
        self.assertEqual((saved.core_properties.title, saved.core_properties.author), ('标题', '作者'))
        text = body(call(self.service, 'word_read', path='src.docx', max_chars=60000))
        self.assertIn('分页后的一段', text)
        self.assertIn('[分页符]', text)

    def test_edit_reports_what_was_not_found_and_rejects_bad_ops_without_saving(self):
        self.make_word(markdown='# 文档\n\n正文 {{a}} 结束，还有 {{b}} 没给值。')
        result = payload(call(self.service, 'word_edit', path='doc.docx', ops=[{'op': 'fill', 'values': {'a': '甲', 'zzz': '乙'}}]))
        self.assertEqual({key: result['ops'][0][key] for key in ('op', 'replaced', 'unresolved', 'leftover_placeholders')},
                         {'op': 'fill', 'replaced': {'a': 1, 'zzz': 0}, 'unresolved': ['zzz'], 'leftover_placeholders': 1})
        self.assertIn('没有找到', result['ops'][0]['note'])
        self.assertIn('正文 甲 结束，还有 {{b}} 没给值。', body(call(self.service, 'word_read', path='doc.docx')))
        missed = payload(call(self.service, 'word_edit', path='doc.docx', ops=[{'op': 'replace', 'find': '不存在', 'replace': 'x'}]))
        self.assertEqual((missed['ops'][0]['replaced'], '没有找到' in missed['ops'][0]['note']), (0, True))
        before = (self.root / 'doc.docx').read_bytes()
        for ops in ([{'op': 'set_paragraph', 'index': 99, 'text': 'x'}],
                    [{'op': 'insert', 'after': 0, 'blocks': [{'text': 'x', 'style': '没有这个样式'}]}],
                    [{'op': 'insert', 'after': 0, 'blocks': [{'image': 'missing.png'}]}],
                    [{'op': 'table_write', 'table': 0, 'rows': [['x']]}],
                    [{'op': 'replace', 'find': '(', 'replace': 'x', 'regex': True}],
                    [{'op': 'fill', 'values': {}}], [{'op': 'nope'}], [], 'not a list'):
            with self.subTest(ops=ops):
                self.assertTrue(error(call(self.service, 'word_edit', path='doc.docx', ops=ops)))
                self.assertEqual((self.root / 'doc.docx').read_bytes(), before, '任一操作出错整份不写')

    def test_template_styles_headers_and_page_setup_are_reused_with_its_content_cleared(self):
        self.make_word('template.docx', markdown='# 旧内容\n\n要被清掉的正文。')
        document = word.load(self.root / 'template.docx')
        document.sections[0].header.paragraphs[0].text = '公司模板页眉'
        document.sections[0].left_margin = Cm(2.0)
        document.save(self.root / 'template.docx')
        before = (self.root / 'template.docx').read_bytes()
        body(call(self.service, 'word_create', path='new.docx', template='template.docx', markdown='# 新标题\n\n新正文。'))
        fresh = word.load(self.root / 'new.docx')
        self.assertEqual([item.text for item in fresh.paragraphs], ['新标题', '新正文。'])
        self.assertEqual(fresh.sections[0].header.paragraphs[0].text, '公司模板页眉')
        self.assertAlmostEqual(fresh.sections[0].left_margin.cm, 2.0, places=2)
        self.assertEqual((self.root / 'template.docx').read_bytes(), before, '模板本身不改')
        text = body(call(self.service, 'word_read', path='new.docx'))
        self.assertIn('新标题', text)
        self.assertNotIn('旧内容', text)
        empty = payload(call(self.service, 'word_create', path='blank.docx'))
        self.assertEqual({key: empty[key] for key in ('headings', 'paragraphs', 'tables', 'images')},
                         {'headings': 0, 'paragraphs': 0, 'tables': 0, 'images': 0})

    def test_replace_can_target_one_paragraph_or_one_cell(self):
        document = Document()
        document.add_heading('文档', 1)
        document.add_paragraph('（文档编号：____{{code}}____）')
        table = document.add_table(rows=3, cols=2)
        for row, values in enumerate((('字段', '内容'), ('标题', '待填'), ('描述', '待填 {{x}}'))):
            for col, value in enumerate(values):
                table.cell(row, col).text = value
        document.add_paragraph('2.1.1 【三方库】____________')
        document.add_paragraph('2.1.2 【三方库】____________')
        document.save(self.root / 'form.docx')
        result = payload(call(self.service, 'word_edit', path='form.docx', ops=[
            {'op': 'fill', 'values': {'code': 'V1.2'}, 'at': {'paragraph': 1}},
            {'op': 'replace', 'find': '____________', 'replace': 'ohos_webrtc', 'at': {'paragraph': 2}},
            {'op': 'replace', 'find': '待填', 'replace': '音视频通话', 'at': {'table': 0, 'row': 1, 'col': 1}},
            {'op': 'replace', 'find': '待填 {{x}}', 'replace': '第二项', 'at': {'table': 0, 'row': 2}},
            {'op': 'table_set', 'table': 0, 'row': 0, 'col': 1, 'text': '填写说明'}]))
        self.assertEqual([(item['op'], item.get('replaced'), item.get('paragraphs')) for item in result['ops']], [
            ('fill', {'code': 1}, None), ('replace', 1, 1), ('replace', 1, 1), ('replace', 1, 1), ('table_set', None, None)])
        text = body(call(self.service, 'word_read', path='form.docx', max_chars=60000))
        self.assertIn('[P1] （文档编号：____V1.2____）', text, 'at 之外的文字（包括同样的下划线）不动')
        self.assertIn('[P2] 2.1.1 【三方库】ohos_webrtc', text)
        self.assertIn('[P3] 2.1.2 【三方库】____________', text)
        self.assertIn('| 标题 | 音视频通话 |', text)
        self.assertIn('| 描述 | 第二项 |', text)
        self.assertIn('| 字段 | 填写说明 |', text)
        before = (self.root / 'form.docx').read_bytes()
        for at in ({'paragraph': 99}, {'table': 3}, {'table': 0, 'row': 9}, {'table': 0, 'col': 7}, {'note': 1}, 'P1', {}):
            with self.subTest(at=at):
                self.assertTrue(error(call(self.service, 'word_edit', path='form.docx', ops=[
                    {'op': 'replace', 'find': '____________', 'replace': 'x', 'at': at}])))
                self.assertEqual((self.root / 'form.docx').read_bytes(), before)


# ---------------------------------------------------------------- Excel


class ExcelTests(ProjectCase):
    def test_create_from_sheets_markdown_and_csv_then_read(self):
        made = payload(call(self.service, 'excel_create', path='book.xlsx', sheets=[
            {'name': '用例', 'rows': [['名称', '结果', '备注'], ['TC1', '通过', ''], ['TC2', '不通过', '见日志']]},
            {'name': '统计', 'rows': [['项', '数量'], ['总数', 3], ['通过', 2], ['通过率', {'formula': '=B3/B2'}],
                                      ['版本', "'0012"]]}]))
        self.assertEqual(made['sheets'], ['用例', '统计'])
        self.assertEqual(body(call(self.service, 'excel_read', path='book.xlsx')).split('\n')[1:], [
            '| 2 张工作表 | 图表 0 | 图片/媒体 0', '工作表（[序号] 名称 行×列 合并单元格数）：',
            '[0] 用例 3×3 合并 0', '[1] 统计 5×2 合并 0',
            '读取内容：excel_read(path, sheet=名称或序号)，可用 range / offset / limit 分页。'])
        self.assertEqual(body(call(self.service, 'excel_read', path='book.xlsx', sheet='用例')).split('\n')[1:], [
            '工作表「用例」 已用区域 A1:C3 | 合并单元格 0 处', '表头 名称 | 结果 | 备注',
            '2: TC1 | 通过 | ', '3: TC2 | 不通过 | 见日志'])
        self.assertEqual(body(call(self.service, 'excel_read', path='book.xlsx', sheet=1)).split('\n')[1:], [
            '工作表「统计」 已用区域 A1:B5 | 合并单元格 0 处', '表头 项 | 数量', '2: 总数 | 3', '3: 通过 | 2',
            '4: 通过率 | =B3/B2', '5: 版本 | 0012'], "没有计算结果的公式给出公式本身；以 ' 开头的是文本")
        made = payload(call(self.service, 'excel_create', path='from-md.xlsx', markdown=(
            '## 接口清单\n\n| 接口 | 方法 | 说明 |\n|---|---|---|\n| /login | POST | 登录 |\n\n'
            '## 错误码\n\n| 码 | 含义 |\n|---|---|\n| 401 | 未授权 |')))
        self.assertEqual(made['sheets'], ['Sheet', 'Sheet_2'], '每张表一个工作表，重名自动加序号')
        first = excel.load(self.root / 'from-md.xlsx')['Sheet']
        self.assertEqual([[cell.value for cell in row] for row in first.iter_rows(min_row=1, max_row=2, max_col=3)],
                         [['接口', '方法', '说明'], ['/login', 'POST', '登录']])
        self.assertIs(first['A1'].font.bold, True)
        self.assertTrue(first['A1'].fill.fgColor.rgb.endswith('4472C4'))
        self.assertEqual((first.freeze_panes, first.auto_filter.ref), ('A2', 'A1:C2'))
        self.assertEqual(first['B2'].border.left.style, 'thin')
        self.assertGreaterEqual(first.column_dimensions['A'].width, 8)
        made = payload(call(self.service, 'excel_create', path='from-csv.xlsx', csv='a,b\n1,2\n'))
        self.assertEqual(made['sheets'], ['Sheet'])
        self.assertEqual([[cell.value for cell in row] for row in excel.load(self.root / 'from-csv.xlsx').active.iter_rows()],
                         [['a', 'b'], ['1', '2']])

    def test_formulas_show_the_stored_result_and_the_formula_on_request(self):
        self.create_book([{'name': 'S', 'rows': [['项', '值'], ['甲', 3], ['乙', 5], ['合计', {'formula': '=SUM(B2:B3)'}]]}])
        path = self.root / 'book.xlsx'
        self.assertIn('4: 合计 | =SUM(B2:B3)', body(call(self.service, 'excel_read', path='book.xlsx', sheet='S')),
                      '文件里没有计算结果时给出公式本身')
        with zipfile.ZipFile(path) as package:
            members = [(info, package.read(info.filename)) for info in package.infolist()]
        with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as package:
            for info, data in members:
                if info.filename == 'xl/worksheets/sheet1.xml':
                    text, count = re.subn(r'(<c r="B4"[^>]*><f>[^<]*</f>)(?:<v\s*/>|<v></v>|<v>[^<]*</v>)?',
                                          r'\g<1><v>8</v>', data.decode('utf-8'))
                    self.assertEqual(count, 1, 'openpyxl 写出的公式单元格形态变了')
                    data = text.encode('utf-8')
                package.writestr(info, data)
        self.assertIn('4: 合计 | 8', body(call(self.service, 'excel_read', path='book.xlsx', sheet='S')))
        self.assertIn('4: 合计 | =SUM(B2:B3)',
                      body(call(self.service, 'excel_read', path='book.xlsx', sheet='S', formulas=True)))

    def test_edit_finds_writes_formats_and_shifts(self):
        self.create_book([{'name': '用例', 'rows': [['名称', '结果', '备注'], ['TC1', '通过', ''], ['TC2', '不通过', '见日志']]}])
        result = payload(call(self.service, 'excel_edit', path='book.xlsx', ops=[
            {'op': 'find', 'text': 'TC2'},
            {'op': 'insert_rows', 'at': 2, 'count': 1},
            {'op': 'delete_rows', 'from': 2, 'to': 2},
            {'op': 'write', 'rows': [['TC3', '通过', '新增'], ['TC4', '不通过', '']]},
            {'op': 'format', 'range': 'A1:C1', 'bold': True, 'fill': 'FFF2CC'},
            {'op': 'format', 'range': 'C2:C5', 'wrap': True},
            {'op': 'merge', 'range': 'A6:B6'},
            {'op': 'freeze', 'cell': 'B2'},
            {'op': 'set_widths', 'widths': {'A': 18}},
            {'op': 'autofilter', 'range': 'A1:C5'}]))
        self.assertEqual(result['ops'], [
            {'op': 'find', 'matches': [{'sheet': '用例', 'cell': 'A3', 'value': 'TC2'}]},
            {'op': 'insert_rows', 'sheet': '用例', 'at': 2, 'count': 1},
            {'op': 'delete_rows', 'sheet': '用例', 'at': 2, 'count': 1},
            {'op': 'write', 'rows': 2, 'start': 'A4'},
            {'op': 'format', 'sheet': '用例', 'range': 'A1:C1', 'cells': 3},
            {'op': 'format', 'sheet': '用例', 'range': 'C2:C5', 'cells': 4},
            {'op': 'merge', 'sheet': '用例', 'merged': 'A6:B6'},
            {'op': 'freeze', 'sheet': '用例', 'freeze': 'B2'},
            {'op': 'set_widths', 'sheet': '用例', 'set': 1},
            {'op': 'autofilter', 'sheet': '用例', 'autofilter': 'A1:C5'}])
        workbook = excel.load(self.root / 'book.xlsx')
        ws = workbook['用例']
        self.assertEqual([[cell.value for cell in row] for row in ws.iter_rows(min_row=1, max_row=5, max_col=3)],
                         [['名称', '结果', '备注'], ['TC1', '通过', None], ['TC2', '不通过', '见日志'],
                          ['TC3', '通过', '新增'], ['TC4', '不通过', None]])
        self.assertIs(ws['A1'].font.bold, True)
        self.assertTrue(ws['A1'].fill.fgColor.rgb.endswith('FFF2CC'))
        self.assertEqual(ws['A4'].alignment.vertical, 'top', '追加的行沿用最后一行的格式')
        self.assertEqual(ws['A4'].border.left.style, 'thin')
        self.assertIs(ws['C2'].alignment.wrap_text, True)
        self.assertEqual([str(item) for item in ws.merged_cells.ranges], ['A6:B6'])
        self.assertEqual((ws.freeze_panes, ws.auto_filter.ref, ws.column_dimensions['A'].width), ('B2', 'A1:C5', 18))
        self.assertIs(workbook.calculation.fullCalcOnLoad, True, '新写入的公式打开时先算一遍')
        text = body(call(self.service, 'excel_read', path='book.xlsx', sheet='用例'))
        self.assertIn('合并：A6:B6', text)
        self.assertIn('5: TC4 | 不通过', text)

    def test_sheets_can_be_added_renamed_copied_and_removed(self):
        self.create_book([{'name': 'Data', 'rows': [['a', 'b'], ['1', '2']]}])
        result = payload(call(self.service, 'excel_edit', path='book.xlsx', ops=[
            {'op': 'rename_sheet', 'sheet': 'Data', 'name': '明细'},
            {'op': 'insert_rows', 'sheet': '明细', 'at': 2, 'count': 1},
            {'op': 'write', 'sheet': '明细', 'cell': 'A2', 'rows': [['新行', '9']]},
            {'op': 'insert_cols', 'sheet': '明细', 'at': 3, 'count': 1},
            {'op': 'write', 'sheet': '明细', 'cell': 'D1', 'rows': [['d', 'e'], ['4', '5']]},
            {'op': 'delete_cols', 'sheet': '明细', 'at': 3, 'count': 1},
            {'op': 'add_sheet', 'name': '汇总', 'rows': [['x'], ['1']]},
            {'op': 'copy_sheet', 'sheet': '汇总', 'name': '汇总 副本'},
            {'op': 'delete_sheet', 'sheet': '汇总 副本'},
            {'op': 'clear', 'sheet': '明细', 'range': 'B1:B3'}]))
        self.assertEqual([item['op'] for item in result['ops']],
                         ['rename_sheet', 'insert_rows', 'write', 'insert_cols', 'write', 'delete_cols',
                          'add_sheet', 'copy_sheet', 'delete_sheet', 'clear'])
        self.assertEqual(result['ops'][6:8], [{'op': 'add_sheet', 'sheet': '汇总', 'index': 1},
                                               {'op': 'copy_sheet', 'copy': '汇总 副本'}])
        workbook = excel.load(self.root / 'book.xlsx')
        self.assertEqual(workbook.sheetnames, ['明细', '汇总'])
        self.assertEqual([[cell.value for cell in row] for row in workbook['明细'].iter_rows(min_row=1, max_row=3, max_col=3)],
                         [['a', None, 'd'], ['新行', None, '4'], ['1', None, None]])
        self.assertEqual(body(call(self.service, 'excel_read', path='book.xlsx')).split('\n')[3:5],
                         ['[0] 明细 3×4 合并 0', '[1] 汇总 2×1 合并 0'])

    def test_charts_survive_and_shapes_block_the_edit_unless_loss_is_accepted(self):
        import openpyxl
        from openpyxl.chart import BarChart, Reference
        workbook = openpyxl.Workbook()
        ws = workbook.active
        ws.title = '数据'
        for row in (('项', '值'), ('甲', 3), ('乙', 5)):
            ws.append(row)
        chart = BarChart()
        chart.add_data(Reference(ws, min_col=2, min_row=1, max_row=3), titles_from_data=True)
        ws.add_chart(chart, 'D2')
        workbook.save(self.root / 'chart.xlsx')
        self.assertIn('含 1 个图表', body(call(self.service, 'info', path='chart.xlsx')))
        self.assertIn('| 1 张工作表 | 图表 1 |', body(call(self.service, 'excel_read', path='chart.xlsx')))
        edit = {'path': 'chart.xlsx', 'ops': [{'op': 'write', 'cell': 'C1', 'rows': [['备注']]}]}
        result = payload(call(self.service, 'excel_edit', **edit))
        self.assertTrue(any('图表' in line and '保留' in line for line in result['warnings']), result)
        self.assertEqual(check_package(self.root / 'chart.xlsx')['charts'], 1, 'openpyxl 3.1 起图表原样保留')
        self.assertEqual(excel.load(self.root / 'chart.xlsx')['数据']['C1'].value, '备注')
        path = self.root / 'chart.xlsx'
        with zipfile.ZipFile(path) as package:
            members = [(info, package.read(info.filename)) for info in package.infolist()]
        with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as package:
            for info, data in members:
                if info.filename == 'xl/drawings/drawing1.xml':
                    self.assertIn(b'</wsDr>', data)
                    data = data.replace(b'</wsDr>', TEXT_BOX.encode('utf-8') + b'</wsDr>')
                package.writestr(info, data)
        self.assertIn('文本框', body(call(self.service, 'info', path='chart.xlsx')))
        before = path.read_bytes()
        message = error(call(self.service, 'excel_edit', **edit))
        self.assertIn('文本框', message)
        self.assertIn('save_as', message)
        self.assertEqual(path.read_bytes(), before, '没确认之前原文件不动')
        copied = payload(call(self.service, 'excel_edit', save_as='copy.xlsx', **edit))
        self.assertTrue(any('文本框' in line for line in copied['warnings']), '另存的新文件照常写，并说明丢了什么')
        self.assertEqual(excel.load(self.root / 'copy.xlsx')['数据']['C1'].value, '备注')
        result = payload(call(self.service, 'excel_edit', allow_loss=True, **edit))
        self.assertTrue(any('文本框' in line for line in result['warnings']))
        self.assertEqual(excel.load(path)['数据']['C1'].value, '备注')

    def test_reading_is_paged_and_ranged(self):
        self.create_book([{'name': 'S', 'rows': [['编号', '说明']] + [[index, '第 %d 行' % index] for index in range(1, 61)]}])

        def numbered(text):
            return [line for line in text.split('\n') if re.match(r'\d+: ', line)]

        whole = numbered(body(call(self.service, 'excel_read', path='book.xlsx', sheet='S', max_chars=60000)))
        pieces, offset, pages = [], 0, 0
        while True:
            text, following = paged(invoke(self.service, 'excel_read', path='book.xlsx', sheet='S', limit=17,
                                           **({'offset': offset} if offset else {})))
            pieces += numbered(text)
            pages += 1
            if following is None:
                break
            offset = following
            self.assertLess(pages, 10)
        self.assertEqual((pages, len(pieces)), (4, 60))
        self.assertEqual(pieces, whole)
        self.assertEqual(body(call(self.service, 'excel_read', path='book.xlsx', sheet='S', range='A2:A4', header_row=0)).split('\n')[1:],
                         ['工作表「S」 已用区域 A1:B61 | 合并单元格 0 处', '2: 1', '3: 2', '4: 3'])
        whole_column = body(call(self.service, 'excel_read', path='book.xlsx', sheet='S', range='A:A', max_chars=60000))
        self.assertEqual(len(numbered(whole_column)), 60, '只写列 = 整列')
        self.create_book([{'name': 'W', 'rows': [[str(index) for index in range(8)]]}], name='wide.xlsx')
        wide = body(call(self.service, 'excel_read', path='wide.xlsx', sheet='W', max_cols=5)).split('\n')[1:]
        self.assertEqual(wide, ['工作表「W」 已用区域 A1:H1 | 合并单元格 0 处',
                                '（列太多：只显示到第 E 列，后面的列用 range 再读）', '表头 0 | 1 | 2 | 3 | 4'],
                         '列太多时说明截到哪一列，不悄悄丢列')

    def test_bad_requests_explain_themselves_and_leave_the_file_alone(self):
        self.create_book([{'name': 'S', 'rows': [['a'], ['1']]}])
        before = (self.root / 'book.xlsx').read_bytes()
        for ops in ([{'op': 'write', 'rows': [['x'], 'not a row']}], [{'op': 'write', 'cell': 'A0', 'rows': [['x']]}],
                    [{'op': 'format', 'range': 'A1:C1', 'align': 'middle'}], [{'op': 'format', 'range': 'A1', 'fill': 'red'}],
                    [{'op': 'unmerge', 'range': 'A1:B2'}], [{'op': 'delete_sheet', 'sheet': 'S'}],
                    [{'op': 'delete_rows', 'from': 5, 'to': 9}], [{'op': 'nope'}]):
            with self.subTest(ops=ops):
                self.assertTrue(error(call(self.service, 'excel_edit', path='book.xlsx', ops=ops)))
                self.assertEqual((self.root / 'book.xlsx').read_bytes(), before)
        self.assertIn('没有名为「缺」的工作表', error(call(self.service, 'excel_read', path='book.xlsx', sheet='缺')))
        self.assertIn('工作表序号超出范围', error(call(self.service, 'excel_read', path='book.xlsx', sheet=3)))
        self.assertIn('没有表格', error(call(self.service, 'excel_create', path='empty.xlsx', markdown='只有文字')))


# ---------------------------------------------------------------- PowerPoint


class PowerPointTests(ProjectCase):
    def test_create_from_outline_then_read(self):
        picture(self.root, 'logo.png')
        made = payload(call(self.service, 'powerpoint_create', path='deck.pptx', title='演示', markdown=(
            '# 交付件验收报告\n\n## 范围\n\n- 一级要点\n  - 二级要点\n\n1. 第一步\n2. 第二步\n\n'
            '| 用例 | 结果 |\n|---|---|\n| TC1 | 通过 |\n\n![截图](logo.png)\n\n---\n\n# 结论\n\n通过。')))
        self.assertEqual((made['file'], made['slides']), ('deck.pptx', 2))
        lines = body(call(self.service, 'powerpoint_read', path='deck.pptx', max_chars=60000)).split('\n')
        self.assertEqual(lines[0], '文件 deck.pptx | 2 张幻灯片 | 页面 33.9×19.1cm | 版式 11 个 | 图表 0')
        self.assertEqual(lines[2:4], ['[0] Title Slide：title, subtitle', '[1] Title and Content：title, object'])
        start = lines.index('[幻灯片 1] 版式 Title and Content')
        self.assertEqual(lines[start + 1:start + 9], [
            '  [0] placeholder title Title 1', '      交付件验收报告',
            '  [1] placeholder object Content Placeholder 2',
            '      范围', '      一级要点', '        二级要点', '      第一步', '      第二步'])
        self.assertRegex(lines[start + 9], r'^  \[2\] table .+ 2行×2列 首行：用例 \| 结果$')
        self.assertRegex(lines[start + 10], r'^  \[3\] picture .+ 27\.1×13\.5cm @\(3\.4,2\.8\)$')
        second = lines.index('[幻灯片 2] 版式 Title and Content')
        self.assertEqual(lines[second + 1:second + 5], ['  [0] placeholder title Title 1', '      结论',
                                                        '  [1] placeholder object Content Placeholder 2', '      通过。'])
        deck = powerpoint.load(self.root / 'deck.pptx')
        self.assertEqual(deck.core_properties.title, '演示')
        first = deck.slides[0].shapes
        self.assertEqual(first.title.text_frame.text, '交付件验收报告')
        self.assertEqual([item.level for item in first[1].text_frame.paragraphs], [0, 0, 1, 0, 0])
        self.assertEqual([cell.text for cell in first[2].table.rows[1].cells], ['TC1', '通过'])
        self.assertIs(first[2].table.rows[0].cells[0].text_frame.paragraphs[0].runs[0].font.bold, True)
        self.assertIs(first[3].shape_type, MSO_SHAPE_TYPE.PICTURE)

    def test_cover_rule_template_and_paging(self):
        body(call(self.service, 'powerpoint_create', path='cover.pptx', markdown='# 封面标题\n\n---\n\n# 第二页\n\n- 要点'))
        text = body(call(self.service, 'powerpoint_read', path='cover.pptx'))
        self.assertIn('[幻灯片 1] 版式 Title Slide', text, '第一页只有标题：当封面')
        self.assertIn('[幻灯片 2] 版式 Title and Content', text)
        body(call(self.service, 'powerpoint_create', path='new.pptx', template='cover.pptx',
                  slides=[{'title': '沿用母版', 'bullets': ['x']}]))
        deck = powerpoint.load(self.root / 'new.pptx')
        self.assertEqual([slide.shapes.title.text_frame.text for slide in deck.slides], ['沿用母版'], '模板原有幻灯片清空')
        text, following = paged(invoke(self.service, 'powerpoint_read', path='cover.pptx', limit=1))
        self.assertEqual(following, 2, '读满了 limit、后面还有幻灯片时要给出续读位置')
        self.assertNotIn('[幻灯片 2]', text)
        self.assertIn('[幻灯片 2]', body(call(self.service, 'powerpoint_read', path='cover.pptx', offset=2)))
        self.assertIn('[幻灯片 1]', body(call(self.service, 'powerpoint_read', path='cover.pptx', slides='1')))
        self.assertNotIn('offset=', body(call(self.service, 'powerpoint_read', path='cover.pptx', slides='1')))

    def test_edit_replaces_split_text_and_restructures_slides(self):
        picture(self.root, 'a.png')
        picture(self.root, 'b.png', size=(100, 100))
        body(call(self.service, 'powerpoint_create', path='deck.pptx', slides=[
            {'title': '验收报告', 'bullets': ['第一点', '第二点'], 'notes': '备注里的旧名字'},
            {'title': '数据', 'table': [['项', '值'], ['旧名字', '1']]}]))
        deck = powerpoint.load(self.root / 'deck.pptx')
        deck.slides[0].shapes.add_picture(str(self.root / 'a.png'), Emu(0), Emu(0))
        title = deck.slides[0].shapes.title.text_frame.paragraphs[0]
        title.runs[0].text = '{{'
        title.add_run().text = ' customer'
        title.add_run().text = ' }} 的验收'
        deck.save(self.root / 'deck.pptx')
        result = payload(call(self.service, 'powerpoint_edit', path='deck.pptx', ops=[
            {'op': 'replace', 'find': '{{ customer }}', 'replace': '某客户'},
            {'op': 'replace', 'find': '旧名字', 'replace': '新名字'},
            {'op': 'set_text', 'slide': 1, 'shape': 1, 'text': '新的第一点\n  下一级\n新的第二点'},
            {'op': 'replace_picture', 'slide': 1, 'shape': 2, 'path': 'b.png'},
            {'op': 'add_picture', 'slide': 1, 'path': 'a.png', 'left_cm': 2, 'top_cm': 3, 'width_cm': 4},
            {'op': 'add_textbox', 'slide': 1, 'text': '说明', 'left_cm': 2, 'top_cm': 12, 'width_cm': 6, 'bold': True},
            {'op': 'add_slide', 'title': '新增页', 'bullets': ['要点A'], 'notes': '新增备注'},
            {'op': 'duplicate_slide', 'slide': 2, 'insert_at': 2},
            {'op': 'move_slide', 'slide': 4, 'to': 1},
            {'op': 'set_notes', 'slide': 2, 'text': '新备注'},
            {'op': 'delete_slide', 'slide': 3},
            {'op': 'properties', 'title': '标题'}]))
        self.assertEqual(result['ops'], [
            {'op': 'replace', 'replaced': 1, 'paragraphs': 1},
            {'op': 'replace', 'replaced': 2, 'paragraphs': 2},
            {'op': 'set_text', 'slide': 1, 'shape': 1},
            {'op': 'replace_picture', 'slide': 1, 'shape': 2, 'size_cm': ['8.5', '8.5']},
            {'op': 'add_picture', 'slide': 1, 'shape': 3, 'size_cm': ['4.0', '2.0']},
            {'op': 'add_textbox', 'slide': 1, 'shape': 4},
            {'op': 'add_slide', 'slide': 3, 'layout': 'Title and Content', 'title': True, 'bullets': 1, 'image': False, 'table': False},
            {'op': 'duplicate_slide', 'copy': 2, 'source': 2},
            {'op': 'move_slide', 'slide': 4, 'to': 1},
            {'op': 'set_notes', 'slide': 2},
            {'op': 'delete_slide', 'deleted': 3},
            {'op': 'properties', 'title': '标题'}])
        deck = powerpoint.load(self.root / 'deck.pptx')
        self.assertEqual([slide.shapes.title.text_frame.text for slide in deck.slides], ['新增页', '某客户 的验收', '数据'])
        shapes = deck.slides[1].shapes
        self.assertEqual([item.text for item in shapes[1].text_frame.paragraphs], ['新的第一点', '下一级', '新的第二点'])
        self.assertEqual([item.level for item in shapes[1].text_frame.paragraphs], [0, 1, 0])
        self.assertEqual([item.shape_type for item in list(shapes)[2:]],
                         [MSO_SHAPE_TYPE.PICTURE] * 2 + [MSO_SHAPE_TYPE.TEXT_BOX])
        self.assertEqual(shapes[2].image.blob, (self.root / 'b.png').read_bytes(), '图片换成了新文件')
        self.assertEqual(round(shapes[2].height / 360000, 1), 8.5, '换图后按新图的宽高比调整高度')
        self.assertEqual(round(shapes[3].width / 360000, 1), 4.0)
        self.assertIs(shapes[4].text_frame.paragraphs[0].font.bold, True)
        self.assertEqual(shapes[4].text_frame.text, '说明')
        self.assertEqual(deck.slides[1].notes_slide.notes_text_frame.text, '新备注')
        self.assertEqual(deck.slides[2].shapes[2].table.cell(1, 0).text, '新名字', '表格里的文字也换到')
        self.assertFalse(deck.slides[2].has_notes_slide)
        self.assertEqual(deck.core_properties.title, '标题')
        text = body(call(self.service, 'powerpoint_read', path='deck.pptx', slides='2'))
        self.assertIn('某客户 的验收', text)
        self.assertIn('备注: 新备注', text)

    def test_bad_requests_explain_themselves_and_leave_the_file_alone(self):
        body(call(self.service, 'powerpoint_create', path='one.pptx', slides=[{'title': '只有一页'}]))
        before = (self.root / 'one.pptx').read_bytes()
        for ops in ([{'op': 'set_text', 'slide': 2, 'shape': 0, 'text': 'x'}],
                    [{'op': 'set_text', 'slide': 1, 'shape': 7, 'text': 'x'}],
                    [{'op': 'delete_slide', 'slide': 1}],
                    [{'op': 'replace_picture', 'slide': 1, 'shape': 0, 'path': 'a.png'}],
                    [{'op': 'move_slide', 'slide': 1}], [{'op': 'nope'}]):
            with self.subTest(ops=ops):
                self.assertTrue(error(call(self.service, 'powerpoint_edit', path='one.pptx', ops=ops)))
                self.assertEqual((self.root / 'one.pptx').read_bytes(), before)
        self.assertIn('幻灯片序号超出范围', error(call(self.service, 'powerpoint_read', path='one.pptx', slides='7')))
        self.assertIn('需要 slides', error(call(self.service, 'powerpoint_create', path='empty.pptx')))

    def test_slides_are_whole_blocks_and_oversized_ones_do_not_stall(self):
        bullets = ['要点' * 12] * 60
        body(call(self.service, 'powerpoint_create', path='big.pptx', slides=[
            {'title': '第一页', 'bullets': bullets}, {'title': '第二页', 'bullets': ['次' * 12] * 60}, {'title': '第三页'}]))
        boxes = []
        for slide in (1, 2, 3, 3, 3, 3, 3):
            for number in range(2 if slide < 3 else 5):
                boxes.append({'op': 'add_textbox', 'slide': slide, 'text': '\n'.join(['大' * 20] * 60),
                              'left_cm': 1, 'top_cm': 3 + number, 'width_cm': 20})
        payload(call(self.service, 'powerpoint_edit', path='big.pptx', ops=boxes))
        first, following = paged(invoke(self.service, 'powerpoint_read', path='big.pptx'))
        self.assertEqual(first.split('\n').count('      ' + '要点' * 12), 60, '放得下的幻灯片整张给出')
        self.assertNotIn('第二页', first, '放不下的整张留给下一页，不读半张')
        self.assertEqual(following, 2)
        second, following = paged(invoke(self.service, 'powerpoint_read', path='big.pptx', offset=2))
        self.assertNotIn('版式（', second, '版式清单只在第一页列一次')
        self.assertIn('第二页', second)
        self.assertEqual(second.split('\n').count('      ' + '次' * 12), 60)
        self.assertEqual(following, 3)
        third, following = paged(invoke(self.service, 'powerpoint_read', path='big.pptx', offset=3))
        self.assertIn('第三页', third)
        self.assertIn('后面的部分没有显示', third, '一张就超过一页的幻灯片：截断后照常往下走')
        self.assertIsNone(following)


# ---------------------------------------------------------------- PDF


class PdfTests(ProjectCase):
    def test_read_lists_pages_form_fields_and_metadata(self):
        make_pdf(self.root / 'sample.pdf', ['Cover page', 'Second page', 'Third page'])
        self.assertIn('PDF | 3 页 | 页面 21.0×29.7cm | 表单字段 0 个', body(call(self.service, 'info', path='sample.pdf')))
        text = body(call(self.service, 'pdf_read', path='sample.pdf'))
        self.assertEqual(text.split('\n')[0], '文件 sample.pdf | 3 页 | 页面 21.0×29.7cm')
        self.assertEqual([line for line in text.split('\n') if line.startswith('[第')],
                         ['[第 1 页]', '[第 2 页]', '[第 3 页]'])
        self.assertIn('Cover page', text)
        chosen = body(call(self.service, 'pdf_read', path='sample.pdf', pages='3,1'))
        self.assertEqual([line for line in chosen.split('\n') if line.startswith('[第')], ['[第 3 页]', '[第 1 页]'])
        text, following = paged(invoke(self.service, 'pdf_read', path='sample.pdf', limit=1))
        self.assertEqual(following, 2)
        self.assertNotIn('Second page', text)
        text, following = paged(invoke(self.service, 'pdf_read', path='sample.pdf', limit=2, offset=2))
        self.assertIn('Third page', text)
        self.assertIsNone(following)
        make_form_pdf(self.root / 'form.pdf')
        self.assertIn('含表单', body(call(self.service, 'pdf_read', path='form.pdf')))
        self.assertIn('表单字段（名称 = 当前值）：name = ', body(call(self.service, 'pdf_read', path='form.pdf')))
        self.assertIn('表单字段 1 个', body(call(self.service, 'info', path='form.pdf')))

    def test_edit_reorganizes_pages_merges_and_sets_metadata(self):
        make_pdf(self.root / 'sample.pdf', ['Cover page', 'Second page', 'Third page'])
        make_pdf(self.root / 'extra.pdf', ['Extra page'])
        result = payload(call(self.service, 'pdf_edit', path='sample.pdf', ops=[
            {'op': 'rotate', 'pages': '2', 'degrees': 90},
            {'op': 'metadata', 'title': '新标题', 'author': '作者'},
            {'op': 'merge', 'paths': ['extra.pdf']},
            {'op': 'reorder', 'order': [4, 1, 2, 3]}]))
        self.assertEqual([(item['op'], item['pages']) for item in result['ops']],
                         [('rotate', 3), ('metadata', 3), ('merge', 4), ('reorder', 4)])
        self.assertTrue(result['backup'].startswith('.worknode/office_backups/sample_'))
        reader = pdf.open_pdf(self.root / 'sample.pdf')
        self.assertEqual([page.extract_text().strip() for page in reader.pages],
                         ['Extra page', 'Cover page', 'Second page', 'Third page'])
        self.assertEqual(reader.pages[2].rotation, 90)
        self.assertEqual((reader.metadata.title, reader.metadata.author), ('新标题', '作者'))
        kept = payload(call(self.service, 'pdf_edit', path='sample.pdf', save_as='kept.pdf', ops=[{'op': 'pages', 'keep': '2,4'}]))
        self.assertEqual(kept['ops'], [{'op': 'pages', 'pages': 2}])
        self.assertNotIn('backup', kept)
        reader = pdf.open_pdf(self.root / 'kept.pdf')
        self.assertEqual([page.extract_text().strip() for page in reader.pages], ['Cover page', 'Third page'])
        removed = payload(call(self.service, 'pdf_edit', path='sample.pdf', save_as='removed.pdf',
                               ops=[{'op': 'pages', 'remove': '1'}]))
        self.assertEqual(removed['ops'], [{'op': 'pages', 'pages': 3}])
        self.assertEqual(len(pdf.open_pdf(self.root / 'removed.pdf').pages), 3)
        payload(call(self.service, 'pdf_edit', path='sample.pdf', save_as='locked.pdf',
                     ops=[{'op': 'encrypt', 'user_password': 'secret'}]))
        self.assertIn('打开密码', error(call(self.service, 'pdf_read', path='locked.pdf')))
        self.assertIn('Cover page', body(call(self.service, 'pdf_read', path='locked.pdf', password='secret')))
        self.assertIn('打开密码', error(call(self.service, 'pdf_edit', path='locked.pdf', save_as='x.pdf',
                                                ops=[{'op': 'rotate', 'pages': '1', 'degrees': 90}])))

    def test_fill_form_and_bad_requests(self):
        make_form_pdf(self.root / 'form.pdf')
        make_pdf(self.root / 'sample.pdf', ['Cover page'])
        result = payload(call(self.service, 'pdf_edit', path='form.pdf', ops=[{'op': 'fill_form', 'fields': {'name': '张三'}}]))
        self.assertEqual(result['ops'], [{'op': 'fill_form', 'pages': 1}])
        self.assertIn('表单字段（名称 = 当前值）：name = 张三', body(call(self.service, 'pdf_read', path='form.pdf')))
        annotation = pdf.open_pdf(self.root / 'form.pdf').pages[0]['/Annots'][0].get_object()
        self.assertEqual(str(annotation['/DA']), '/STSong-Light 12 Tf 0 g', '填的是汉字：显示字体换成排得出汉字的')
        make_form_pdf(self.root / 'latin.pdf')
        payload(call(self.service, 'pdf_edit', path='latin.pdf', ops=[{'op': 'fill_form', 'fields': {'name': 'Zhang San'}}]))
        annotation = pdf.open_pdf(self.root / 'latin.pdf').pages[0]['/Annots'][0].get_object()
        self.assertNotIn('STSong', str(annotation['/DA']), '西文内容不动原来的字体')
        partial = payload(call(self.service, 'pdf_edit', path='form.pdf', save_as='partial.pdf',
                               ops=[{'op': 'fill_form', 'fields': {'name': '李四', 'missing': 'x'}}]))
        self.assertEqual(partial['ops'][0]['note'], '没有找到字段：missing')
        before = (self.root / 'sample.pdf').read_bytes()
        for ops in ([{'op': 'reorder', 'order': [2]}], [{'op': 'pages', 'keep': '9'}],
                    [{'op': 'pages', 'keep': '1', 'remove': '1'}], [{'op': 'rotate', 'pages': '1', 'degrees': 45}],
                    [{'op': 'fill_form', 'fields': {'x': 'y'}}], [{'op': 'metadata', 'page': 'x'}], [{'op': 'nope'}]):
            with self.subTest(ops=ops):
                self.assertTrue(error(call(self.service, 'pdf_edit', path='sample.pdf', ops=ops)))
                self.assertEqual((self.root / 'sample.pdf').read_bytes(), before)


class ConvertControlTests(ProjectCase):
    def test_cancel_and_timeout_end_the_converter_and_the_office_it_started(self):
        self.make_word('报告.docx')
        started, killed = threading.Event(), []

        class FakeConverter:
            pid = 4242

            def communicate(self, timeout=None):
                started.set()
                time.sleep(0.05)
                raise subprocess.TimeoutExpired('convert', timeout)

            def poll(self):
                return None

            def wait(self, timeout=None):
                return 1

        def run(action, timeout):
            with patch('worknode_office.tools.subprocess.Popen', lambda *_, **__: FakeConverter()), \
                    patch('worknode_office.tools.CONVERT_TIMEOUT', timeout), \
                    patch('worknode_office.tools.kill_conversion', lambda process, folder: killed.append(process.pid)):
                return asyncio.run(action())

        async def cancel():
            task = asyncio.create_task(self.service.invoke(
                'convert', {'path': '报告.docx', 'to': 'pdf', 'save_as': '报告.pdf'}))
            deadline = time.monotonic() + 5
            while not started.is_set():
                self.assertLess(time.monotonic(), deadline, '转换子进程一直没有启动')
                await asyncio.sleep(0.01)
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await task
            while not killed:                      # 线程取消不了：它看到取消后自己结束子进程
                self.assertLess(time.monotonic(), deadline + 5, '取消后没有结束转换子进程')
                await asyncio.sleep(0.01)

        run(cancel, 180)
        request = {'path': '报告.docx', 'to': 'pdf', 'save_as': '报告.pdf'}
        self.assertIn('转换超时', error(run(lambda: self.service.call('convert', request), -29)))
        self.assertEqual(killed, [4242, 4242], '取消、超时都要结束转换子进程（连同它拉起的 Office）')
        self.assertFalse((self.root / '报告.pdf').exists())


@unittest.skipUnless(convert.available(), '本机没有 LibreOffice / Microsoft Office')
class ConvertTests(ProjectCase):
    def test_convert_exports_pdf_and_refuses_wrong_directions(self):
        self.make_word('报告.docx', markdown='# 标题\n\n正文。\n')
        result = payload(call(self.service, 'convert', path='报告.docx', to='pdf', save_as='报告.pdf'))
        self.assertEqual((result['file'], result['from']), ('报告.pdf', '报告.docx'))
        self.assertGreater(result['size_kb'], 0)
        self.assertIn('PDF | 1 页', body(call(self.service, 'info', path='报告.pdf')))
        self.assertIn('[P1] 正文。', body(call(self.service, 'word_read', path='报告.docx')), '原文件不动')
        self.assertIn('文件已存在', error(call(self.service, 'convert', path='报告.docx', to='pdf', save_as='报告.pdf')))
        self.assertIn('不能转成', error(call(self.service, 'convert', path='报告.docx', to='xlsx', save_as='报告.xlsx')))
        self.assertFalse((self.root / '报告.xlsx').exists())


if __name__ == '__main__':
    unittest.main()
