"""Exercise shared menus through real rendered plugin markup and bridge payloads."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import base64
from html.parser import HTMLParser
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import ui.widgets.markdown_preview as preview_module
from PyQt6.QtWidgets import QApplication, QMenu, QWidget
from core.md_plugins.editing import plugin_body, plugin_source
from core.md_plugins.params import parse_info_rest
from core.md_plugins.references import legacy_plugin_sources
from core.md_plugins.templates import TEMPLATES
from ui.components.plugin_edit_dialog import PluginEditDialog


class HtmlTree(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.root = {'tag': 'main', 'attrs': {}, 'children': []}
        self.stack = [self.root]
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        node = {'tag': tag, 'attrs': dict(attrs), 'children': []}
        self.stack[-1]['children'].append(node)
        if tag not in ('area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'param', 'source', 'track', 'wbr'):
            self.stack.append(node)

    def handle_endtag(self, tag):
        for index in range(len(self.stack) - 1, 0, -1):
            if self.stack[index]['tag'] == tag:
                del self.stack[index:]
                break

    def nodes(self, node=None):
        node = node or self.root
        yield node
        for child in node['children']:
            yield from self.nodes(child)


class CommonPluginMenuTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def render(self, document):
        preview = preview_module.MarkdownPreview.__new__(preview_module.MarkdownPreview)
        preview._inline_edit = True
        preview._edit_sources = []
        preview._code_blocks = []
        preview._lesson_cache = {}
        preview._lesson_counter = 0
        preview._action_placeholders = {}
        preview._project_path = 'E:/default'
        with tempfile.TemporaryDirectory() as root:
            for name in ('经验名', 'example'):
                Path(root, name + '.md').write_text('```powershell\n{{project}}\n{{extra}}\n```', encoding='utf-8')
            with patch.object(preview_module, 'load_settings', return_value=SimpleNamespace(lesson_path=root)):
                html = preview._markdown_to_html(document)
        return preview, HtmlTree(html)

    @staticmethod
    def sources(tree):
        return [node for node in tree.nodes() if 'data-wb-edit' in node['attrs'] and 'data-wb-plugin-source' in node['attrs']]

    def menu(self, entry, target, label, interact=None):
        view = QWidget()
        self.addCleanup(view.close)
        view._inline_edit = True
        view._last_render_token = 1
        view.editable_source = lambda _: entry
        commits = []
        view.edit_block_committed = SimpleNamespace(emit=lambda *args: commits.append(args))
        def choose(menu, *_):
            labels = [action.text() for action in menu.actions()]
            self.assertEqual(labels[:4], ['复制插件源码', '复制内容', '在此插件前粘贴', '在此插件后粘贴'])
            from core.md_plugins.editing import plugin_source
            info = plugin_source(target)['info']
            edit_label = ('可视化编辑流程' if info in ('flowchart', 'flowchart_ai') else
                          '可视化编排循环' if info == 'loop' else '修改插件内容')
            self.assertTrue({'删除当前插件', '插件设置', edit_label}.issubset(labels))
            return next(action for action in menu.actions() if action.text() == label)
        def edit(dialog):
            if interact:
                interact(dialog)
            return dialog.result()
        with patch.object(QMenu, 'exec', choose), patch.object(PluginEditDialog, 'exec', edit):
            preview_module.MarkdownPreview._on_plugin_context(view, '0', target, -1, '120', 0)
        return commits

    def all_fences(self):
        for template in TEMPLATES:
            yield template.name, template.fence
            for alias in template.aliases:
                yield alias, template.fence.replace(template.name, alias, 1)

    def test_all_rendered_plugins_and_aliases_open_the_same_common_actions_and_delete(self):
        for name, raw in self.all_fences():
            with self.subTest(plugin=name):
                preview, tree = self.render(raw)
                sources = self.sources(tree)
                self.assertEqual(len(sources), 1)
                attrs = sources[0]['attrs']
                target = base64.b64decode(attrs['data-wb-plugin-source']).decode()
                entry = preview.editable_source(int(attrs['data-wb-edit']))
                self.assertEqual(entry['raw'], raw)
                self.assertEqual(target, raw)
                self.assertEqual(self.menu(entry, target, '删除当前插件'), [('0', '', '120')])

    def test_common_copy_works_for_a_non_tasklist_plugin(self):
        raw = '```powershell\nWrite-Output hi\n```'
        preview, _ = self.render(raw)
        commits = self.menu(preview.editable_source(0), raw, '复制插件源码')
        self.assertEqual(QApplication.clipboard().text(), raw)
        self.assertFalse(commits)

    def test_all_plugins_and_aliases_have_one_copy_icon_per_source_and_copy_body_only(self):
        bridge = preview_module._JsBridge()
        for name, raw in self.all_fences():
            with self.subTest(plugin=name):
                preview, tree = self.render(raw)
                wrappers = [node for node in tree.nodes() if 'data-wb-plugin-source' in node['attrs']]
                for wrapper in wrappers:
                    buttons = [child for child in wrapper['children'] if child['attrs'].get('class') == 'wb-plugin-copy']
                    self.assertEqual(len(buttons),1)
                    self.assertEqual(buttons[0]['attrs']['aria-label'],'复制内容')
                    self.assertEqual(buttons[0]['attrs']['type'],'button')
                self.assertTrue(bridge.onPluginCopyContent(raw))
                self.assertEqual(QApplication.clipboard().text(),plugin_body(raw))
                self.assertFalse(self.menu(preview.editable_source(0),raw,'复制内容'))
                self.assertEqual(QApplication.clipboard().text(),plugin_body(raw))

    def test_copy_preserves_nested_code_unicode_blank_lines_and_current_source(self):
        body = '\n  中文🙂 <tag> & "quote"\n```python\nprint(`example`)\n```\n\n'
        raw = '````action { custom: "metadata" }\r\n' + body.replace('\n','\r\n') + '\r\n````'
        bridge = preview_module._JsBridge()
        self.assertTrue(bridge.onPluginCopyContent(raw))
        self.assertEqual(QApplication.clipboard().text(),body)
        self.assertTrue(bridge.onPluginCopyContent(raw.replace('中文','更新')))
        self.assertEqual(QApplication.clipboard().text(),body.replace('中文','更新'))
        self.assertFalse(bridge.onPluginCopyContent('not a plugin fence'))
        self.assertEqual(QApplication.clipboard().text(),body.replace('中文','更新'))

    def test_generated_instance_has_a_copy_target_outside_disabled_controls(self):
        from core.md_plugins.execution import compile_document, render_plan
        from core.md_plugins.plugin import PluginContext
        raw = '```powershell\nWrite-Output {{item}}\n```'
        ctx = PluginContext(document=raw,variables={'item':'中文🙂'})
        tree = HtmlTree(render_plan(compile_document(raw,ctx),ctx))
        wrapper = next(node for node in tree.nodes() if 'data-wb-plugin-source' in node['attrs'])
        source = base64.b64decode(wrapper['attrs']['data-wb-plugin-source']).decode()
        self.assertEqual(plugin_body(source),'Write-Output 中文🙂')
        self.assertTrue(any(child['attrs'].get('class') == 'wb-plugin-copy' for child in wrapper['children']))

    def test_legacy_references_receive_common_actions_without_rewriting_on_render(self):
        for raw in ('@LESSON example(project=E:/old,extra=custom)', '@OUTPUT out.log', '<!-- @OUTPUT_SHOW out.log -->'):
            with self.subTest(reference=raw):
                preview, tree = self.render(raw)
                source = self.sources(tree)[0]['attrs']
                entry = preview.editable_source(int(source['data-wb-edit']))
                target = base64.b64decode(source['data-wb-plugin-source']).decode()
                self.assertEqual(entry['raw'], raw)
                self.assertEqual(entry['plugin_source'], target)
                self.assertEqual(self.menu(entry, target, '删除当前插件'), [('0', '', '120')])
                self.assertFalse(self.menu(entry, target, '插件设置', lambda dialog: dialog.save()))
        self.assertEqual(preview._project_path, 'E:/default')

    def test_legacy_lesson_settings_save_as_a_fence_and_preserve_custom_variables(self):
        raw = '@LESSON example(project=E:/old,extra=custom)'
        preview, _ = self.render(raw)
        entry = preview.editable_source(0)
        self.assertIn('E:/old', preview._code_blocks[0]['code'])
        self.assertIn('custom', preview._code_blocks[0]['code'])
        def change(dialog):
            self.assertEqual(dialog.inputs['param'].text(), 'E:/old')
            dialog.inputs['param'].setText('E:/new project')
            dialog.save()
        commits = self.menu(entry, entry['plugin_source'], '插件设置', change)
        params = parse_info_rest(plugin_source(commits[0][1])['args'])[0]
        self.assertEqual(params, {'name': 'example', 'extra': 'custom', 'param': 'E:/new project'})

    def test_prompt_menu_updates_only_the_selected_nested_loop_without_opening_canvas(self):
        from tests.test_loop_edit import source, spec
        loop = source()
        mark = '`' * 7
        raw = mark + 'tasklist\n- [] First\n' + loop + '\n- [] Second\n' + loop + '\n' + mark
        entry = dict(kind='plugin', raw=raw)
        view = QWidget()
        self.addCleanup(view.close)
        view._inline_edit = True
        view._last_render_token = 1
        view.editable_source = lambda _: entry
        commits = []
        view.edit_block_committed = SimpleNamespace(emit=lambda *args: commits.append(args))
        def choose(menu, *_):
            return next(action for action in menu.actions() if action.text() == '设置提示词')
        def interact(dialog):
            self.assertEqual(dialog.tabs.currentIndex(), 0)
            self.assertIn('设置提示词', dialog.windowTitle())
            dialog.content_settings.inputs['prompt'].setPlainText('仅此任务的目标')
            dialog.save()
            return dialog.result()
        with patch.object(QMenu, 'exec', choose), patch.object(PluginEditDialog, 'exec', interact), \
             patch('ui.components.loop_editor.LoopEditorDialog') as canvas:
            preview_module.MarkdownPreview._on_plugin_context(view, '0', loop, -1, '120', 1)
        canvas.assert_not_called()
        self.assertEqual(len(commits), 1)
        updated = commits[0][1]
        from core.md_plugins.fences import iter_plugin_fences
        first, second = [block[0] for block in iter_plugin_fences(plugin_source(updated)['body'])]
        self.assertEqual(first, loop)
        self.assertEqual(spec(second).prompt, '仅此任务的目标')
        self.assertEqual(spec(second).execution, spec(loop).execution)

    def test_visual_plugins_also_offer_generic_content_editing(self):
        from tests.test_loop_edit import source
        loop = source()
        def interact(dialog):
            self.assertEqual(dialog.tabs.currentIndex(), 1)
            dialog.body_edit.setPlainText(dialog.body_edit.toPlainText().replace('保持 {{item}} 兼容性', '新的每项目标'))
            dialog.save()
        commits = self.menu(dict(kind='plugin', raw=loop), loop, '修改插件内容', interact)
        self.assertEqual(len(commits), 1)
        self.assertIn('新的每项目标', commits[0][1])

    def test_reference_scanner_skips_literal_fences_and_tracks_the_real_duplicate(self):
        raw = '@LESSON example(project=E:/old)'
        document = '```text\r\n' + raw + '\r\n```\r\n\r\n' + raw + '\r\n\r\n' + raw
        references = list(legacy_plugin_sources(document))
        self.assertEqual(len(references), 2)
        self.assertEqual(references[0][0], document.index(raw, document.index('```\r\n') + 3))
        preview, tree = self.render(document)
        self.assertEqual(len(self.sources(tree)), 2)
        entries = [entry for entry in preview._edit_sources if entry['kind'] == 'plugin']
        self.assertEqual([entry['nth'] for entry in entries], [1, 2])

    def test_real_rendered_headers_and_contents_dispatch_the_plugin_bridge_for_every_plugin(self):
        node = shutil.which('node')
        if not node:
            self.skipTest('Node.js required for the DOM event check')
        fixtures = []
        documents = list(self.all_fences()) + [('legacy_lesson', '@LESSON example(project=E:/old)')]
        for name, raw in documents:
            _, tree = self.render(raw)
            attrs = self.sources(tree)[0]['attrs']
            fixtures.append({'name': name, 'tree': tree.root, 'idx': attrs['data-wb-edit'],
                             'raw': base64.b64decode(attrs['data-wb-plugin-source']).decode()})
        handler = preview_module._read_asset('preview_context_menu.js')
        script = r'''
const assert = require('node:assert/strict');
const fs = require('node:fs');
let callback, received;
let selection = {isCollapsed: true, toString: () => ''};
const window = {getSelection: () => selection};
const bridge = {onPluginContext: (...args) => received = args};
let root;
const document = {
  addEventListener: (_, fn, capture) => { assert.equal(capture, true); callback = fn; },
  querySelector: selector => root.querySelector(selector)
};
function wbScrollAnchor() { return '120'; }
class Element {
  constructor(node, parent = null) {
    this.tag = node.tag; this.attrs = node.attrs; this.parentElement = parent;
    this.dataset = {};
    for (const [key, value] of Object.entries(node.attrs)) {
      if (key.startsWith('data-')) this.dataset[key.slice(5).replace(/-([a-z])/g, (_, c) => c.toUpperCase())] = value || '';
    }
    this.classList = {contains: name => (this.attrs.class || '').split(' ').includes(name)};
    this.children = node.children.map(child => new Element(child, this));
  }
  matches(selector) {
    return selector.split(',').some(part => {
      const sel = part.trim();
      if (sel.startsWith('.')) return this.classList.contains(sel.slice(1));
      if (sel.startsWith('[')) {
        const match = sel.match(/^\[([^=\]]+)(?:="([^"]*)")?\]$/);
        return match && match[1] in this.attrs && (match[2] === undefined || this.attrs[match[1]] === match[2]);
      }
      return this.tag === sel;
    });
  }
  closest(selector) {
    for (let el = this; el; el = el.parentElement) if (el.matches(selector)) return el;
    return null;
  }
  all() { return this.children.flatMap(el => [el, ...el.all()]); }
  querySelectorAll(selector) { return this.all().filter(el => el.matches(selector)); }
  querySelector(selector) { return this.querySelectorAll(selector)[0] || null; }
}
'''
        script += preview_module._read_asset('prose_selection.js').split('function wbProseSelectionInside',1)[0]
        script += preview_module._read_asset('plugin_actions.js')
        script += handler
        script += r'''
let checked = 0;
for (const fixture of JSON.parse(fs.readFileSync(0, 'utf8'))) {
  root = new Element(fixture.tree);
  const plugin = root.querySelector('[data-wb-plugin-source]');
  for (const target of [plugin, ...plugin.all()]) {
    if (target.closest('textarea, input, select, [contenteditable="true"]')) continue;
    received = null;
    callback({target, preventDefault() {}, stopPropagation() {}});
    assert.ok(received, fixture.name + ': ' + target.tag);
    assert.equal(received[0], fixture.idx, fixture.name);
    assert.equal(received[1], fixture.raw, fixture.name + ': ' + target.tag);
    assert.equal(received[4], 0, fixture.name);
    checked++;
  }
  selection = {isCollapsed: false, toString: () => 'selected prose'};
  received = null;
  callback({target: plugin, preventDefault() { throw new Error('selected prose needs the native Copy menu'); }, stopPropagation() {}});
  assert.equal(received, null);
  selection = {isCollapsed: true, toString: () => ''};
}
console.log(checked);
'''
        result = subprocess.run([node, '-e', script], input=json.dumps(fixtures), capture_output=True, text=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertGreater(int(result.stdout), len(documents) * 3)


if __name__ == '__main__':
    unittest.main()
