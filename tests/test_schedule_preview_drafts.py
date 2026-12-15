"""A preview draft belongs to its source block, not to a recycled DOM index."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock
from unittest.mock import patch
import json

import ui.widgets.markdown_preview as preview_module
from PyQt6.QtWidgets import QApplication, QDialog, QMenu, QTextEdit, QWidget
from models.data_models import WorkStep
from ui.components.schedule_editor import ScheduleEditor
from ui.components.plugin_edit_dialog import PluginEditDialog


LESSON = '```lesson { name: example }\n```'
UPDATED = '```lesson { name: example, param: example_auto }\n```'


class SchedulePreviewDraftTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name, 'schedule.md')
        self.source = '# Build [未开始]\n\n'
        self.path.write_text(self.source, encoding='utf-8')
        self.editor = ScheduleEditor.__new__(ScheduleEditor)
        QWidget.__init__(self.editor)
        self.addCleanup(self.editor.close)
        self.editor._current_step = WorkStep(title='root', level=0)
        self.editor._schedule_path = str(self.path)
        self.editor._saved_editor_text = self.source
        self.editor._pending_preview_edit = None
        self.editor.detail_edit = QTextEdit(self.editor)
        self.editor.detail_edit.setPlainText(self.source)
        self.preview = QWidget(self.editor)
        self.editor.detail_preview = self.preview
        self.preview.editable_source = lambda _: self.entry
        self.preview.inline_edit_commit_failed, self.preview.set_markdown = Mock(), Mock()
        self.preview.decode_scroll_restore = float
        self.preview._edit_commit_handler = self.editor._on_preview_edit_committed

    def settings(self):
        self.entry = dict(kind='plugin', raw=LESSON, nth=0)
        dialog = PluginEditDialog(LESSON, lambda value:
            preview_module.MarkdownPreview._commit_source_edit(self.preview, '0', value, '0'))
        self.addCleanup(dialog.close)
        dialog.inputs['param'].setText('example_auto')
        dialog.save()
        return dialog

    def gap(self):
        return dict(kind='prose-gap', raw='\n', offset=len(self.source) - 1,
                    end=len(self.source), document=self.source)

    def test_merely_focusing_blank_input_never_creates_a_pending_edit(self):
        self.entry = self.gap()
        self.assertTrue(self.editor._on_preview_edit_drafted('0', '', '0'))
        self.assertIsNone(self.editor._pending_preview_edit)

    def test_plugin_paste_between_identical_fences_saves_at_gap_and_keeps_live_text(self):
        source = self.source + LESSON + '\n\n' + LESSON + '\n'
        start = len(self.source) + len(LESSON)
        self.path.write_text(source, encoding='utf-8')
        self.editor.detail_edit.setPlainText(source)
        self.editor._saved_editor_text = source
        self.preview._last_render_token = 1
        self.preview.decode_scroll_restore = lambda value: value
        self.entry = dict(kind='prose-gap', raw='\n\n', offset=start, end=start + 2, document=source)
        self.editor._on_preview_edit_drafted('0', '尚未保存的正文', '0')
        child = '```powershell\necho keep\n```'
        QApplication.clipboard().setText(child)
        scroll = json.dumps({'y': 100, 'insertion': {'before': '尚未保存', 'after': '的正文', 'editing': True}})
        with patch.object(QMenu, 'exec', lambda menu, *_: next(a for a in menu.actions() if a.text() == '粘贴插件')):
            preview_module.MarkdownPreview._on_document_context(self.preview, '0', self.entry, scroll)
        expected = self.source + LESSON + '\n\n尚未保存\n\n' + child + '\n\n的正文\n\n' + LESSON + '\n'
        self.assertEqual(self.path.read_text(encoding='utf-8'), expected)
        self.assertIsNone(self.editor._pending_preview_edit)

    def test_reverted_draft_is_retired_even_after_its_source_document_changes(self):
        self.entry = self.gap()
        self.editor._on_preview_edit_drafted('0', 'temporary text', '0')
        self.editor._on_preview_edit_drafted('0', '', '0')
        self.assertIsNotNone(self.editor._pending_preview_edit)
        inserted = self.source[:-1] + LESSON + '\n'
        self.editor.detail_edit.setPlainText(inserted)
        dialog = self.settings()
        self.assertEqual(dialog.result(), QDialog.DialogCode.Accepted, dialog.error.text())
        self.assertEqual(self.path.read_text(encoding='utf-8'), inserted.replace(LESSON, UPDATED))
        self.assertIsNone(self.editor._pending_preview_edit)

    def test_appending_lesson_does_not_duplicate_it_when_old_empty_input_was_open(self):
        self.entry = self.gap()
        self.editor._on_preview_edit_drafted('0', 'temporary text', '0')
        self.editor._on_preview_edit_drafted('0', '', '0')
        self.editor.detail_edit.setPlainText(self.source + LESSON + '\n')
        dialog = self.settings()
        self.assertEqual(dialog.result(), QDialog.DialogCode.Accepted, dialog.error.text())
        self.assertEqual(self.path.read_text(encoding='utf-8'), self.source + UPDATED + '\n')

    def test_recycled_index_materializes_the_previous_real_draft_before_new_settings(self):
        source = self.source + 'old prose\n\n' + LESSON + '\n'
        self.path.write_text(source, encoding='utf-8')
        self.editor.detail_edit.setPlainText(source)
        self.editor._saved_editor_text = source
        self.entry = dict(kind='prose', raw='old prose', nth=0)
        self.editor._on_preview_edit_drafted('0', 'unsaved prose', '0')
        dialog = self.settings()
        self.assertEqual(dialog.result(), QDialog.DialogCode.Accepted, dialog.error.text())
        self.assertEqual(self.path.read_text(encoding='utf-8'),
                         source.replace('old prose', 'unsaved prose').replace(LESSON, UPDATED))

    def test_conflicting_real_draft_is_preserved_and_new_settings_do_not_overwrite_it(self):
        source = self.source + 'old prose\n\n' + LESSON + '\n'
        self.path.write_text(source, encoding='utf-8')
        self.editor.detail_edit.setPlainText(source)
        self.editor._saved_editor_text = source
        self.entry = dict(kind='prose', raw='old prose', nth=0)
        self.editor._on_preview_edit_drafted('0', 'unsaved prose', '0')
        changed = source.replace('old prose', 'changed outside draft')
        self.editor.detail_edit.setPlainText(changed)
        dialog = self.settings()
        self.assertEqual(dialog.result(), QDialog.DialogCode.Rejected)
        self.assertEqual(self.editor._pending_preview_edit['value'], 'unsaved prose')
        self.assertEqual(dialog.inputs['param'].text(), 'example_auto')
        self.assertEqual(self.editor.detail_edit.toPlainText(), changed)
        self.assertEqual(self.path.read_text(encoding='utf-8'), source)


if __name__ == '__main__':
    unittest.main()
