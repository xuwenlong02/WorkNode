"""Settings must preserve source, target one occurrence, and reach execution."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import json
from pathlib import Path
import shutil
import subprocess
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

import ui.markdown_preview as preview_module
from PyQt6.QtWidgets import QApplication, QDialog, QMenu, QWidget

from core.md_plugins import PluginContext, render_markdown
from core.md_plugins.editing import plugin_body, plugin_source, update_plugin
from core.md_plugins.nesting import replace_nested
from core.md_plugins.params import parse_info_rest
from core.md_plugins.templates import TEMPLATES
from ui.components.plugin_edit_dialog import PluginEditDialog


class PluginSettingsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def dialog(self, raw, callback=lambda _: None, **kwargs):
        dialog = PluginEditDialog(raw, callback, **kwargs)
        self.addCleanup(dialog.close)
        return dialog

    def test_every_template_prefills_and_saves_without_rewriting_source(self):
        for template in TEMPLATES:
            with self.subTest(plugin=template.name):
                dialog = self.dialog(template.fence)
                self.assertEqual(dialog.updated_source(), template.fence)
                self.assertEqual(dialog.tabs.currentIndex(), 0)

    def test_lesson_project_setting_reaches_rendered_executable_command(self):
        raw = '```lesson { name: flutter_test, param: "E:/old" }\n```'
        dialog = self.dialog(raw)
        self.assertEqual(dialog.inputs['name'].text(), 'flutter_test')
        self.assertEqual(dialog.inputs['param'].text(), 'E:/old')
        path = 'E:/项目/My App, "demo"'
        dialog.inputs['param'].setText(path)
        updated = dialog.updated_source()
        self.assertEqual(parse_info_rest(plugin_source(updated)['args'])[0]['param'], path)
        with tempfile.TemporaryDirectory() as root:
            Path(root, 'flutter_test.md').write_text('```powershell\nWrite-Output "{{project}}"\n```', encoding='utf-8')
            context = PluginContext(lesson_path=root)
            render_markdown(updated, context)
        self.assertEqual(len(context.code_blocks), 1)
        self.assertIn(path, context.code_blocks[0]['code'])

    def test_clear_optional_parameter_restores_project_default(self):
        dialog = self.dialog('```lesson { name: example, param: "E:/old" }\n```')
        dialog.inputs['param'].clear()
        self.assertEqual(dialog.updated_source(), '```lesson { name: example }\n```')

    def test_missing_required_parameter_does_not_close_or_commit(self):
        commits = []
        dialog = self.dialog('```lesson { name: example }\n```', commits.append)
        dialog.inputs['name'].clear()
        dialog.save()
        self.assertFalse(commits)
        self.assertEqual(dialog.result(), QDialog.DialogCode.Rejected)
        self.assertIn('请填写经验名称', dialog.error.text())

    def test_settings_preserve_crlf_task_states_conclusions_and_nested_contents(self):
        raw = ('  ````tasklist { name: "Old", custom: ["a", "b"] }\r\n'
               '- [✓] Finished\r\n  Body  \r\n```gitbash\r\necho keep\r\n```\r\n'
               '<!-- wb-ai-conclusion:start -->\r\n> Conclusion\r\n'
               '<!-- wb-ai-conclusion:end -->\r\n\r\n  ````  ')
        dialog = self.dialog(raw)
        self.assertEqual(dialog.updated_source(), raw)
        dialog.inputs['name'].setText('New')
        updated = dialog.updated_source()
        self.assertEqual(plugin_source(updated)['body'], plugin_source(raw)['body'])
        self.assertTrue(updated.startswith('  ````tasklist'))
        self.assertTrue(updated.endswith('  ````  '))
        self.assertEqual(parse_info_rest(plugin_source(updated)['args'])[0]['custom'], ['a', 'b'])

    def test_settings_preserve_boolean_and_list_parameter_types(self):
        dialog = self.dialog('```powershell { output: ["a.log", "b.log"], enabled: false }\necho hi\n```')
        self.assertIs(dialog.inputs['enabled'].currentData(), False)
        dialog.inputs['output'].setPlainText('a.log\nE:/new path/b.log')
        updated = dialog.updated_source()
        params = parse_info_rest(plugin_source(updated)['args'])[0]
        self.assertEqual(params['output'], ['a.log', 'E:/new path/b.log'])
        self.assertIs(params['enabled'], False)

    def test_show_title_setting_is_a_boolean(self):
        dialog = self.dialog('```output { path: report.md }\n```')
        widget = dialog.inputs['show_title']
        widget.setCurrentIndex(widget.findData(False))
        self.assertEqual(parse_info_rest(plugin_source(dialog.updated_source())['args'])[0]['show_title'], False)

    def test_aliases_expose_settings_without_changing_the_plugin_name(self):
        for name in ('ps', 'pwsh', 'bash', 'git_bash', 'flowchart_ai'):
            with self.subTest(alias=name):
                raw = f'```{name}\ncontents\n```'
                dialog = self.dialog(raw)
                key = 'direction' if name == 'flowchart_ai' else 'output'
                self.assertIn(key, dialog.inputs)
                self.assertEqual(dialog.updated_source(), raw)

    def test_body_edit_preserves_parameters_and_widens_fence(self):
        raw = '```action { custom: false }\r\nSummary\r\n```'
        dialog = self.dialog(raw, edit_content=True)
        self.assertEqual(dialog.tabs.currentIndex(), 1)
        dialog.body_edit.setPlainText('Summary\n```powershell\necho hi\n```')
        updated = dialog.updated_source()
        self.assertTrue(updated.startswith('````action { custom: false }\r\n'))
        self.assertTrue(updated.endswith('\r\n````'))
        self.assertEqual(plugin_body(updated), dialog.body_edit.toPlainText())

    def test_replacing_second_nested_plugin_preserves_all_other_source_bytes(self):
        child = '```lesson { name: example }\r\n```'
        raw = ('`````loop { name: outer }\r\n## 执行\r\n'
               '````tasklist\r\n- [✓] First\r\n' + child + '\r\n\r\n'
               '- [ ] Second\r\n' + child + '\r\nKeep  \r\n````\r\n`````')
        updated = update_plugin(child, {'name': 'example', 'param': 'E:/changed'})
        result = replace_nested(raw, child, updated, 1)
        at = raw.rfind(child)
        self.assertEqual(result, raw[:at] + updated + raw[at + len(child):])

    def test_loop_rejects_invalid_concurrency_without_losing_input(self):
        raw = TEMPLATES[0].fence
        dialog = self.dialog(raw)
        dialog.inputs['concurrency'].setText('0')
        dialog.save()
        self.assertIn('concurrency 必须为正整数', dialog.error.text())
        self.assertEqual(dialog.inputs['concurrency'].text(), '0')

    def test_flowchart_direction_setting_updates_effective_direction(self):
        from core.md_plugins.flowchart_ai import parse_flowchart_fences
        raw = ('````flowchart { name: test, direction: LR }\n'
               'graph TD\n[✓] build: Build\n```powershell\ngraph BT\n```\n````')
        dialog = self.dialog(raw)
        self.assertEqual(dialog.inputs['direction'].currentData(), 'TD')
        self.assertEqual(dialog.updated_source(), raw)
        dialog.inputs['direction'].setCurrentIndex(dialog.inputs['direction'].findData('RL'))
        updated = dialog.updated_source()
        self.assertEqual(parse_flowchart_fences(updated)[0].direction, 'RL')
        self.assertIn('[✓] build: Build\n```powershell\ngraph BT\n```', updated)
        dialog.inputs['direction'].setCurrentIndex(0)
        updated = dialog.updated_source()
        self.assertNotIn('direction:', updated)
        self.assertEqual(parse_flowchart_fences(updated)[0].direction, 'TD')


class PluginSettingsMenuTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def open_menu(self, raw, choice, interact, *, target=None, occurrence=0, row=-1, during_menu=None):
        view = QWidget()
        self.addCleanup(view.close)
        entry = dict(kind='plugin', raw=raw, nth=0)
        commits = []
        view._inline_edit = True
        view._last_render_token = 1
        view.editable_source = lambda _: entry
        view.edit_block_committed = SimpleNamespace(emit=lambda *args: commits.append(args))
        view._on_task_edit = lambda *args: commits.append(('task_edit', *args))
        dialogs = []
        def choose(menu, *_):
            labels = [action.text() for action in menu.actions()]
            for label in ('插件设置', '修改插件内容', '删除当前插件'):
                self.assertIn(label, labels)
            if during_menu:
                during_menu(view, entry)
            return next(action for action in menu.actions() if action.text() == choice)
        def edit(dialog):
            dialogs.append(dialog)
            interact(dialog, view, entry)
            return dialog.result()
        with patch.object(QMenu, 'exec', choose), patch.object(PluginEditDialog, 'exec', edit), \
             patch.object(preview_module.QMessageBox, 'information') as notice:
            preview_module.MarkdownPreview._on_task_context(view, '0', row, '120', target, occurrence)
        return commits, dialogs, notice

    def test_settings_menu_saves_only_selected_occurrence(self):
        child = '```lesson { name: example }\n```'
        raw = '````tasklist\n- [ ] First\n' + child + '\n- [✓] Second\n' + child + '\n````'
        def edit(dialog, *_):
            dialog.inputs['param'].setText('E:/new project')
            dialog.save()
        commits, dialogs, notice = self.open_menu(raw, '插件设置', edit, target=child, occurrence=1)
        expected = child.replace('name: example', 'name: example, param: "E:/new project"')
        at = raw.rfind(child)
        self.assertEqual(commits, [('0', raw[:at] + expected + raw[at + len(child):], '120')])
        self.assertEqual(dialogs[0].result(), QDialog.DialogCode.Accepted)
        notice.assert_not_called()

    def test_modify_content_opens_body_tab_and_commits(self):
        def edit(dialog, *_):
            self.assertEqual(dialog.tabs.currentIndex(), 1)
            dialog.body_edit.setPlainText('echo changed')
            dialog.save()
        commits, _, _ = self.open_menu('```gitbash\necho old\n```', '修改插件内容', edit)
        self.assertEqual(commits, [('0', '```gitbash\necho changed\n```', '120')])

    def test_cancel_and_unchanged_save_do_not_commit(self):
        for interact in (lambda dialog, *_: dialog.reject(), lambda dialog, *_: dialog.save()):
            with self.subTest(interact=interact):
                commits, _, _ = self.open_menu('```gitbash\necho old\n```', '插件设置', interact)
                self.assertFalse(commits)

    def test_stale_dialog_rejects_save_and_keeps_edited_parameters(self):
        for change in (lambda view, _: setattr(view, '_last_render_token', 2),
                       lambda _, entry: entry.update(raw='changed')):
            def edit(dialog, view, entry):
                dialog.inputs['param'].setText('E:/draft')
                change(view, entry)
                dialog.save()
                self.assertIn('插件已在编辑期间变化', dialog.error.text())
                self.assertEqual(dialog.inputs['param'].text(), 'E:/draft')
            commits, dialogs, _ = self.open_menu('```lesson { name: example }\n```', '插件设置', edit)
            self.assertFalse(commits)
            self.assertEqual(dialogs[0].result(), QDialog.DialogCode.Rejected)

    def test_stale_menu_never_opens_the_settings_dialog(self):
        commits, dialogs, notice = self.open_menu('```gitbash\necho hi\n```', '插件设置', lambda *_: None,
            during_menu=lambda view, _: setattr(view, '_last_render_token', 2))
        self.assertFalse(commits)
        self.assertFalse(dialogs)
        notice.assert_called_once()

    def test_missing_nested_target_is_rejected_before_editing(self):
        commits, dialogs, notice = self.open_menu('```lesson { name: example }\n```', '插件设置', lambda *_: None,
            target='```gitbash\necho hi\n```')
        self.assertFalse(commits)
        self.assertFalse(dialogs)
        notice.assert_called_once()

    def test_task_row_has_an_edit_action_using_the_existing_task_editor(self):
        raw = '```tasklist\n- [ ] First\nBody\n```'
        commits, dialogs, _ = self.open_menu(raw, '修改此任务', lambda *_: None, row=0)
        self.assertEqual(commits, [('task_edit', '0', raw, 0, '120', 0)])
        self.assertFalse(dialogs)


class PluginSourceOwnerTests(unittest.TestCase):
    def test_javascript_context_menu_targets_real_source_and_counts_only_stored_plugins(self):
        node = shutil.which('node')
        if not node:
            self.skipTest('Node.js is required for the context-menu event test')
        source = Path(preview_module.__file__).read_text(encoding='utf-8')
        handler = source[source.index('        function wbPluginSourceOwner('):
                         source.index('        function onTaskStatusChange(')]
        script = r'''
const assert = require('node:assert/strict');
let callback, received;
const bridge = {onPluginContext: (...args) => received = args};
const document = {addEventListener: (_, fn) => callback = fn, querySelector: () => null};
function wbScrollAnchor() { return '120'; }
class Element {
  constructor(parent, raw, container, editable = false) {
    this.parentElement = parent; this.children = []; this.dataset = {};
    if (parent) parent.children.push(this);
    if (raw) this.dataset.wbPluginSource = Buffer.from(raw).toString('base64');
    if (container !== undefined) this.dataset.wbPluginContainer = String(container);
    if (editable) this.dataset.wbEdit = '0';
  }
  closest(selector) {
    for (let el = this; el; el = el.parentElement) {
      if (selector === '[data-wb-edit]' && el.dataset.wbEdit !== undefined) return el;
      if (selector === '[data-wb-plugin-source]' && el.dataset.wbPluginSource) return el;
    }
    return null;
  }
  querySelector() { return null; }
  querySelectorAll() { return this.children.flatMap(el => [el, ...el.querySelectorAll()]); }
}
function click(target) {
  received = null;
  callback({target, preventDefault() {}, stopPropagation() {}});
  return received;
}
'''
        script += handler
        script += r'''
const outer = new Element(null, 'outer tasklist', true, true);
const lesson = new Element(outer, 'lesson reference', false);
const generated = new Element(lesson, 'same command', false);
const first = new Element(outer, 'same command', false);
const second = new Element(outer, 'same command', false);
assert.equal(click(generated)[1], 'lesson reference');
assert.equal(click(first)[1], 'same command');
assert.equal(click(first)[4], 0);
assert.equal(click(second)[4], 1);
assert.equal(click(outer)[1], 'outer tasklist');
const readonly = new Element(null, 'readonly lesson', false);
const readonlyCommand = new Element(readonly, 'readonly command', false);
assert.equal(click(readonlyCommand), null);
assert.equal(click(new Element(null)), null);
console.log(JSON.stringify({cases: 7}));
'''
        result = subprocess.run([node, '-e', script], capture_output=True, text=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)['cases'], 7)


if __name__ == '__main__':
    unittest.main()
