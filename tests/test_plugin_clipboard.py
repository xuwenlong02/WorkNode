"""Clipboard source integrity, nested placement and native preview-menu behavior."""
import os

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import unittest
import json
from types import SimpleNamespace
from unittest.mock import patch

from PyQt6.QtWidgets import QApplication, QMenu, QWidget

from core.md_plugins.clipboard import append_plugins, clipboard_plugins, insert_plugins, paste_plugins
from core.md_plugins.nesting import inside_loop
from core.md_plugins.templates import template_for
from ui.widgets.markdown_preview import MarkdownPreview

COMMAND = '```powershell\nWrite-Output 中文\n```'
CHILD = '```gitbash { title: "粘贴内容" }\necho copied\n```'


class PluginClipboardSourceTests(unittest.TestCase):
    def test_only_complete_registered_plugin_fences_are_pasteable(self):
        self.assertEqual(clipboard_plugins(' \n' + COMMAND + '\n\n' + CHILD + '\n'), [COMMAND, CHILD])
        self.assertEqual(clipboard_plugins('```bash\necho alias\n```'), ['```bash\necho alias\n```'])
        for text in ('', 'ordinary text', COMMAND + '\nstray text', 'before\n' + COMMAND,
                     '```powershell\nunclosed', '```python\nprint(1)\n```'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                clipboard_plugins(text)

    def test_before_after_and_blank_area_preserve_source_and_destination_newlines(self):
        original = COMMAND.replace('\n', '\r\n')
        child = CHILD.replace('\n', '\r\n')
        self.assertEqual(paste_plugins(original, original, CHILD, 'before'), child + '\r\n\r\n' + original)
        self.assertEqual(paste_plugins(original, original, CHILD), original + '\r\n\r\n' + child)
        self.assertEqual(append_plugins('# 文档\r\n', CHILD), '# 文档\r\n\r\n' + child)
        self.assertEqual(append_plugins('', CHILD), CHILD)

    def test_caret_insert_preserves_both_sides_unicode_and_crlf(self):
        before, after = COMMAND + '\r\n\r\n中文🙂', '后文\r\n\r\n' + COMMAND
        child = CHILD.replace('\n', '\r\n')
        result = insert_plugins(before + after, CHILD, len(before))
        self.assertEqual(result, before + '\r\n\r\n' + child + '\r\n\r\n' + after)
        source = COMMAND + '\n\n' + COMMAND
        self.assertEqual(insert_plugins(source, CHILD, len(COMMAND)), COMMAND + '\n\n' + CHILD + '\n\n' + COMMAND)
        for offset in (-1, len(source) + 1, True):
            with self.subTest(offset=offset), self.assertRaises(ValueError):
                insert_plugins(source, CHILD, offset)

    def test_nested_duplicate_targets_second_occurrence_and_widens_only_ancestors(self):
        raw = '````tasklist { custom: "保留" }\r\n- [] First\r\n' + COMMAND.replace('\n', '\r\n')
        raw += '\r\n\r\n- [] Second\r\n' + COMMAND.replace('\n', '\r\n') + '\r\n````'
        inserted = '````tasklist\n- [] Nested\n' + CHILD + '\n````'
        updated = paste_plugins(raw, COMMAND.replace('\n', '\r\n'), inserted, occurrence=1)
        self.assertTrue(updated.startswith('`````tasklist { custom: "保留" }\r\n'))
        self.assertIn('- [] First\r\n' + COMMAND.replace('\n', '\r\n') + '\r\n\r\n- [] Second', updated)
        self.assertEqual(updated.count('Nested'), 1)
        self.assertGreater(updated.index('Nested'), updated.index('- [] Second'))
        self.assertNotIn('\n', updated.replace('\r\n', ''))

    def test_inside_uses_the_selected_task_and_accepts_multiple_alias_fences(self):
        raw = '````tasklist\n- [] First\ntext\n- [] Second\nkeep\n````'
        content = '```bash\necho alias\n```\n\n' + CHILD
        updated = paste_plugins(raw, raw, content, 'inside', row=0)
        self.assertLess(updated.index('echo alias'), updated.index('- [] Second'))
        self.assertLess(updated.index('echo copied'), updated.index('- [] Second'))
        self.assertIn('- [] Second\nkeep', updated)

    def test_loop_restrictions_follow_actual_duplicate_occurrence_not_text_substring(self):
        loop = template_for('loop').fence
        loop = paste_plugins(loop, loop, COMMAND, 'inside')
        raw = '``````tasklist\n- [] Looped\n' + loop + '\n- [] Outside\n' + COMMAND + '\n``````'
        self.assertTrue(inside_loop(raw, COMMAND, 0))
        self.assertFalse(inside_loop(raw, COMMAND, 1))
        leaf = '```output { path: output.log }\n```'
        with self.assertRaises(ValueError):
            paste_plugins(raw, COMMAND, leaf, occurrence=0)
        self.assertIn(leaf, paste_plugins(raw, COMMAND, leaf, occurrence=1))
        self.assertIn(leaf, paste_plugins(loop, loop, leaf, 'after'))

    def test_legacy_reference_remains_unchanged_when_pasting_next_to_it(self):
        source, original = '```lesson { name: example }\n```', '@LESSON example'
        self.assertEqual(paste_plugins(source, source, CHILD, original=original), original + '\n\n' + CHILD)
        self.assertEqual(paste_plugins(source, source, CHILD, 'before', original=original), CHILD + '\n\n' + original)


class PluginClipboardMenuTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.view = QWidget()
        self.addCleanup(self.view.close)
        self.view._inline_edit, self.view._last_render_token = True, 1
        self.entry = {'kind': 'plugin', 'raw': COMMAND, 'nth': 0}
        self.view.editable_source = lambda _: self.entry
        self.commits = []
        self.view.edit_block_committed = SimpleNamespace(emit=lambda *args: self.commits.append(args))
        QApplication.clipboard().setText(CHILD)

    def open_menu(self, label, *, during=None):
        def choose(menu, *_):
            if during:
                during(menu)
            return next(action for action in menu.actions() if action.text() == label)
        with patch.object(QMenu, 'exec', choose):
            MarkdownPreview._on_plugin_context(self.view, '0', COMMAND, -1, '120')

    def test_paste_after_commits_once_with_scroll_and_keeps_original(self):
        self.open_menu('在此插件后粘贴')
        self.assertEqual(self.commits, [('0', COMMAND + '\n\n' + CHILD, '120')])
        self.assertEqual(QApplication.clipboard().text(), CHILD)

    def test_readonly_preview_offers_copy_without_mutation_actions(self):
        self.view._inline_edit = False
        def check(menu):
            self.assertEqual([action.text() for action in menu.actions()], ['复制插件源码','复制内容'])
        self.open_menu('复制插件源码', during=check)
        self.assertEqual(QApplication.clipboard().text(), COMMAND)
        self.assertFalse(self.commits)

    def test_readonly_menu_copies_content_without_the_fence_header(self):
        self.view._inline_edit = False
        self.open_menu('复制内容')
        self.assertEqual(QApplication.clipboard().text(),'Write-Output 中文')
        self.assertFalse(self.commits)

    def test_invalid_clipboard_disables_paste_and_stale_menu_cannot_write(self):
        QApplication.clipboard().setText('not a fence')
        def check(menu):
            self.assertFalse(next(action for action in menu.actions() if action.text() == '在此插件后粘贴').isEnabled())
        self.open_menu('复制插件源码', during=check)
        QApplication.clipboard().setText(CHILD)
        with patch('ui.widgets.markdown_preview.QMessageBox.information') as notice:
            self.open_menu('在此插件后粘贴', during=lambda _: setattr(self.view, '_last_render_token', 2))
        self.assertTrue(notice.called)
        self.assertFalse(self.commits)

    def test_blank_document_paste_and_save_failure_use_the_existing_commit_handler(self):
        self.entry = {'kind': 'document', 'raw': ''}
        with patch.object(QMenu, 'exec', lambda menu, *_: next(a for a in menu.actions() if a.text() == '粘贴插件')):
            MarkdownPreview._on_document_context(self.view, '0', self.entry, '100')
        self.assertEqual(self.commits, [('0', CHILD, '100')])
        self.entry = {'kind': 'plugin', 'raw': COMMAND}
        self.commits.clear()
        self.view._edit_commit_handler = lambda *_: False
        with patch('ui.widgets.markdown_preview.QMessageBox.information') as notice:
            self.open_menu('在此插件后粘贴')
        self.assertTrue(notice.called)
        self.assertFalse(self.commits)

    def test_gap_and_prose_menus_share_the_captured_caret_for_create_and_paste(self):
        for create in (False, True):
            with self.subTest(create=create):
                self.commits.clear()
                self.entry = dict(kind='prose', raw='旧正文', nth=0)
                scroll = json.dumps({'y': 100, 'insertion': {'before': '新🙂', 'after': '正文', 'editing': True}})
                dialog = SimpleNamespace(exec=lambda: 1, result_fence=lambda: (CHILD, ''))
                def choose(menu, *_):
                    if create:
                        return menu.actions()[0].menu().actions()[0]
                    return next(a for a in menu.actions() if a.text() == '粘贴插件')
                with patch.object(QMenu, 'exec', choose), \
                        patch('ui.components.plugin_dialogs.create_plugin_insert_dialog', return_value=dialog):
                    MarkdownPreview._on_document_context(self.view, '0', self.entry, scroll)
                self.assertEqual(self.commits, [('0', '新🙂\n\n' + CHILD + '\n\n正文', scroll)])

    def test_insertion_menu_rejects_stale_sources_and_reports_save_failure(self):
        self.entry = dict(kind='prose-gap', raw='\n\n')
        choose = lambda menu, *_: next(a for a in menu.actions() if a.text() == '粘贴插件')
        def stale(menu, *_):
            self.view._last_render_token += 1
            return choose(menu)
        with patch.object(QMenu, 'exec', stale), patch('ui.components.preview_insertion_menu.QMessageBox.information') as notice:
            MarkdownPreview._on_document_context(self.view, '0', self.entry, '0')
        self.assertTrue(notice.called)
        self.assertFalse(self.commits)
        self.view._edit_commit_handler = lambda *_: False
        with patch.object(QMenu, 'exec', choose), patch('ui.components.preview_insertion_menu.QMessageBox.information') as notice:
            MarkdownPreview._on_document_context(self.view, '0', self.entry, '0')
        self.assertTrue(notice.called)
        self.assertFalse(self.commits)


if __name__ == '__main__':
    unittest.main()
