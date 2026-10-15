"""Rendered prose stays editable around plugins without changing other blocks."""
import ast
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import shutil
import subprocess
from types import SimpleNamespace
import unittest
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import ui.markdown_preview as preview_module
from ui.components.schedule_editor import ScheduleEditor
from core.markdown.prose import prose_spans
from test_plugin_common_menu import HtmlTree


class VisibleMarkup(HTMLParser):
    """Compare normal rendering while ignoring editing wrappers and whitespace."""
    def __init__(self, html):
        super().__init__()
        self.events, self.stack = [], []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        transparent = 'data-wb-prose' in attrs
        if tag not in ('br', 'hr', 'img', 'input', 'meta', 'link'):
            self.stack.append((tag, transparent))
        if not transparent:
            attrs.pop('data-wb-edit', None)
            self.events.append(('open', tag, sorted(attrs.items())))

    def handle_endtag(self, tag):
        transparent = False
        if self.stack and self.stack[-1][0] == tag:
            _, transparent = self.stack.pop()
        if not transparent:
            self.events.append(('close', tag))

    def handle_data(self, text):
        if text.strip():
            self.events.append(('text', text))


class ProseInlineEditTests(unittest.TestCase):
    def render(self, source, editable=True):
        view = preview_module.MarkdownPreview.__new__(preview_module.MarkdownPreview)
        view._inline_edit = editable
        view._edit_sources = []
        view._code_blocks = []
        view._lesson_cache = {}
        view._lesson_counter = 0
        view._action_placeholders = {}
        view._project_path = ''
        with patch.object(preview_module, 'load_settings', return_value=SimpleNamespace(lesson_path='')):
            html = view._markdown_to_html(source)
        return view, html

    def test_prose_before_between_and_after_plugins_has_its_own_edit_source(self):
        command = '```powershell\nWrite-Output keep\n```'
        source = '# Title\n\n第一段 **加粗**。\n\n' + command + '\n\n第二段 `内联代码` 和 ```长反引号```。\n\n' + command + '\n\n收尾段落。\n'
        view, html = self.render(source)
        prose = [(index, entry) for index, entry in enumerate(view._edit_sources) if entry['kind'] == 'prose']
        self.assertEqual([entry['raw'] for _, entry in prose], ['第一段 **加粗**。', '第二段 `内联代码` 和 ```长反引号```。', '收尾段落。'])
        for index, entry in prose:
            self.assertIn(f'data-wb-edit="{index}" data-wb-prose', html)
            self.assertNotIn('```powershell', entry['raw'])
        self.assertEqual(sum(entry['kind'] == 'plugin' for entry in view._edit_sources), 2)
        self.assertNotIn('WBPROSE_OPEN', html)

    def test_source_mapping_preserves_crlf_indentation_and_multiline_markdown(self):
        raw = '第一行 `代码`。\r\n第二行含两个尾随空格。  \r\n\r\n> 引用正文\r\n> 第二行'
        source = '# Title\r\n\r\n' + raw + '\r\n\r\n```action\r\nSummary\r\n```'
        view, _ = self.render(source)
        self.assertEqual(next(entry['raw'] for entry in view._edit_sources if entry['kind'] == 'prose'), raw)

    def test_duplicate_text_in_heading_and_code_cannot_claim_the_paragraph(self):
        source = '# 重复文字\n\n```text\n重复文字\n```\n\n重复文字\n\n```action\nSummary\n```\n\n重复文字'
        view, _ = self.render(source)
        prose = [entry for entry in view._edit_sources if entry['kind'] == 'prose']
        self.assertEqual([entry['nth'] for entry in prose], [2, 3])
        entry = prose[-1]
        at = ScheduleEditor._find_nth(source, entry['raw'], entry['nth'])
        result = source[:at] + '只改最后一段' + source[at + len(entry['raw']):]
        self.assertTrue(result.endswith('只改最后一段'))
        self.assertEqual(result.count('重复文字'), 3)

    def test_fences_task_sections_and_hidden_markers_are_not_prose(self):
        source = ('开头正文\n\n````tasklist\n- [] Task\n```powershell\necho hi\n```\n````\n\n'
                  '#### Tasks\n- [] One\nBody\n<!-- /tasks -->\n\n结尾正文\n\n```python\nunclosed')
        view, _ = self.render(source)
        self.assertEqual([entry['raw'] for entry in view._edit_sources if entry['kind'] == 'prose'], ['开头正文', '结尾正文'])
        self.assertEqual(list(prose_spans('<!-- hidden -->\n\n```text\nnot prose')), [])

    def test_edit_markers_do_not_change_markdown_rendering(self):
        examples = [
            '# Title\n\n段落 **加粗** `代码`\n换行。\n\n```powershell\necho hi\n```\n\n收尾',
            '# Title\n\n- one\n\n- two\n  continued\n\n> 引用\n> 第二行\n\n```action\nSummary\n```',
            '## Heading\n正文\n\n| A | B |\n|---|---|\n| 一 | 二 |\n\n```python\nprint(1)\n```',
            'See [文档][ref] and https://example.test/\n\n[ref]: https://example.test/doc\n\n```action\nSummary\n```',
            '<section>\n<p>HTML 正文</p>\n</section>\n\n```action\nSummary\n```\n\n正文',
        ]
        for source in examples:
            with self.subTest(source=source):
                _, editable = self.render(source)
                _, readonly = self.render(source, editable=False)
                self.assertEqual(VisibleMarkup(editable).events, VisibleMarkup(readonly).events)

    def test_readonly_preview_does_not_offer_prose_edits(self):
        view, html = self.render('普通文字\n\n```action\nSummary\n```\n\n尾文', editable=False)
        self.assertNotIn('data-wb-edit', html)
        self.assertFalse(view._edit_sources)

    def test_python_edit_entry_injects_only_the_selected_prose(self):
        view, _ = self.render('前文\n\n```action\nSummary\n```\n\n尾文')
        index = next(i for i, entry in enumerate(view._edit_sources) if entry['raw'] == '尾文')
        calls = []
        view.web = SimpleNamespace(page=lambda: SimpleNamespace(runJavaScript=calls.append))
        view._on_edit_block(str(index))
        self.assertEqual(calls, [f'wbBeginEdit({index}, "尾文")'])

    def test_real_double_click_listener_selects_prose_independently_of_document_wrapper(self):
        node = shutil.which('node')
        if not node:
            self.skipTest('Node.js required for event dispatch check')
        source = '前文 **加粗**\n\n```powershell\necho keep\n```\n\n尾文'
        view, html = self.render(source)
        tree = HtmlTree(html)
        module_source = Path(preview_module.__file__).read_text(encoding='utf-8')
        template = next(item.value for item in ast.walk(ast.parse(module_source))
                        if isinstance(item, ast.Constant) and isinstance(item.value, str)
                        and item.value.startswith('<!DOCTYPE html>') and 'wbBeginEdit' in item.value)
        start = template.index("        document.addEventListener('dblclick'")
        handler = template[start:template.index("        window.addEventListener('blur'", start)]
        script = r'''
const assert = require('node:assert/strict');
const fs = require('node:fs');
let callback, edited;
const bridge = {onEditBlock: idx => edited = String(idx)};
const document = {addEventListener: (_, fn) => callback = fn};
class Element {
  constructor(node, parent = null) {
    this.tag = node.tag; this.attrs = node.attrs; this.parentElement = parent;
    this.children = node.children.map(child => new Element(child, this));
  }
  matches(selector) {
    return selector.split(',').some(part => {
      const sel = part.trim();
      if (sel.startsWith('.')) return (this.attrs.class || '').split(' ').includes(sel.slice(1));
      if (sel.startsWith('[')) return sel.slice(1, -1) in this.attrs;
      return sel === this.tag;
    });
  }
  closest(selector) {
    for (let el = this; el; el = el.parentElement) if (el.matches(selector)) return el;
    return null;
  }
  getAttribute(key) { return this.attrs[key]; }
  all() { return this.children.flatMap(el => [el, ...el.all()]); }
}
'''
        script += handler
        script += r'''
const fixture = JSON.parse(fs.readFileSync(0, 'utf8'));
const root = new Element(fixture.tree);
const prose = root.all().filter(el => 'data-wb-prose' in el.attrs);
assert.equal(prose.length, 2);
for (const region of prose) {
  for (const target of [region, ...region.all()]) {
    edited = null;
    callback({target, preventDefault() {}});
    assert.equal(edited, region.attrs['data-wb-edit']);
    assert.equal(fixture.entries[edited].kind, 'prose');
    assert.ok(!fixture.entries[edited].raw.includes('```'));
  }
}
edited = null;
callback({target: root, preventDefault() {}});
assert.equal(edited, null);
console.log('PASS');
'''
        result = subprocess.run([node, '-e', script], input=json.dumps({'tree': tree.root, 'entries': view._edit_sources}),
                                capture_output=True, text=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), 'PASS')


if __name__ == '__main__':
    unittest.main()
