"""Code-page inline edits use real Markdown block registration and file saves."""
import codecs
import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PyQt6.QtCore import QUrl, pyqtSignal, QEvent, Qt
from PyQt6.QtGui import QKeyEvent
from PyQt6.QtWidgets import QApplication, QWidget
import ui.markdown_preview as preview_module
from core.markdown.prose import add_prose_gaps
from tests.test_developer_ui import FakeMonaco
from ui.editor.editor_panel import EditorPanel


class RenderedPreview(QWidget):
    edit_block_committed = pyqtSignal(str,str,str)
    link_activated = pyqtSignal(QUrl)

    def __init__(self):
        super().__init__()
        self.inline = False
        self.failures = []
        self._buffer = ''

    def enable_inline_edit(self):
        self.inline = True

    def set_project_path(self, path):
        self.project_path = path

    def set_document_path(self, path):
        self.document_path = path

    def set_markdown(self, text, restore_scroll=None):
        view = preview_module.MarkdownPreview.__new__(preview_module.MarkdownPreview)
        view._inline_edit = self.inline
        view._edit_sources,view._code_blocks = [],[]
        view._lesson_cache,view._lesson_counter = {},0
        view._action_placeholders,view._project_path = {},self.project_path
        with patch.object(preview_module,'load_settings',return_value=SimpleNamespace(lesson_path='')):
            self.html = view._markdown_to_html(text)
        view._buffer = text
        self.html = add_prose_gaps(self.html,text,view._edit_sources,view._register_prose_gap)
        view._register_edit_source('document',text,text,0)
        self.sources = view._edit_sources
        self._buffer,self.scroll = text,restore_scroll

    def editable_source(self, index):
        return self.sources[index] if 0 <= index < len(self.sources) else None

    def inline_edit_commit_failed(self, index):
        self.failures.append(index)

    def decode_scroll_restore(self, scroll):
        return preview_module.MarkdownPreview.decode_scroll_restore(scroll)


class EditorMarkdownTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.path = self.root/'note.md'
        self.source = '# Title\n\nBody\n\n```text\nkeep\n```\n\nTail\n'
        self.path.write_bytes(self.source.encode('utf-8'))
        mock_monaco = patch('ui.editor.editor_widget.Monaco',FakeMonaco)
        mock_monaco.start()
        self.addCleanup(mock_monaco.stop)
        warnings = patch('ui.editor.markdown_editing.QApplication.beep')
        self.warning = warnings.start()
        self.addCleanup(warnings.stop)
        self.panel = EditorPanel()
        self.panel._disk_timer.stop()
        self.panel._preview_factory = RenderedPreview
        self.panel.set_project_path(str(self.root))
        self.addCleanup(self.panel.deleteLater)
        self.saved = []
        self.panel.file_saved.connect(lambda *args:self.saved.append(args))

    def open(self):
        self.panel.file_tree.preview_requested.emit(str(self.path))
        return self.panel._preview_tabs[str(self.path)]

    def index(self, preview, raw=None, kind=None, nth=None):
        return str(next(i for i,item in enumerate(preview.sources)
                        if (raw is None or item['raw'] == raw) and
                           (kind is None or item['kind'] == kind) and
                           (nth is None or item.get('nth',0) == nth)))

    def test_tree_preview_enables_real_rendered_editing_and_saves_with_scroll(self):
        preview = self.open()
        self.assertTrue(preview.inline)
        self.assertIn('data-wb-prose',preview.html)
        self.assertEqual(preview.document_path,str(self.path))
        self.assertNotIn(str(self.path),self.panel._open_files)
        scroll = json.dumps({'idx':'0','top':120,'proseCommit':{'idx':0,'value':'中文🙂'}})
        preview.edit_block_committed.emit(self.index(preview,'Body'),'中文🙂',scroll)
        expected = self.source.replace('Body','中文🙂')
        self.assertEqual(self.path.read_text(encoding='utf-8'),expected)
        self.assertEqual(preview._buffer,expected)
        self.assertEqual(preview.scroll,json.loads(scroll))
        self.assertEqual(self.saved,[(str(self.path),expected)])
        self.warning.assert_not_called()

    def test_native_ctrl_s_reaches_the_active_inline_editor_before_host_save(self):
        preview = preview_module.MarkdownPreview.__new__(preview_module.MarkdownPreview)
        QWidget.__init__(preview)
        self.addCleanup(preview.deleteLater)
        preview._inline_edit = True
        preview.web = QWidget(preview)
        page = Mock()
        preview.web.page = lambda:page
        saves = []
        preview.save_requested.connect(lambda:saves.append(True))
        event = QKeyEvent(QEvent.Type.KeyPress,Qt.Key.Key_S,Qt.KeyboardModifier.ControlModifier,'s')
        self.assertTrue(preview.eventFilter(preview.web,event))
        script,callback = page.runJavaScript.call_args.args
        self.assertIn('wbSaveCurrentEdit()',script)
        callback(True)
        self.assertEqual(saves,[])
        callback(False)
        self.assertEqual(saves,[True])
        preview._inline_edit = False
        page.runJavaScript.reset_mock()
        self.assertTrue(preview.eventFilter(preview.web,event))
        page.runJavaScript.assert_not_called()
        self.assertEqual(saves,[True,True])

    def test_heading_code_and_whole_document_use_the_same_commit_handler(self):
        preview = self.open()
        for raw,value in (('# Title','# 新标题'),('```text\nkeep\n```\n','```text\nchanged\n```\n')):
            self.assertTrue(preview._edit_commit_handler(self.index(preview,raw),value,'90'))
        self.assertTrue(preview._edit_commit_handler(self.index(preview,kind='document'),'# Whole\n','0'))
        self.assertEqual(self.path.read_text(encoding='utf-8'),'# Whole\n')

    def test_blank_document_accepts_new_prose_and_second_duplicate_code_edit_stays_local(self):
        self.path.write_text('',encoding='utf-8')
        preview = self.open()
        self.assertTrue(preview._edit_commit_handler(self.index(preview,kind='prose-gap'),'New prose','0'))
        self.assertIn('New prose',self.path.read_text(encoding='utf-8'))
        code = '```text\nkeep\n```'
        self.path.write_text(code+'\n\n'+code,encoding='utf-8')
        preview.set_markdown(code+'\n\n'+code)
        self.assertTrue(preview._edit_commit_handler(self.index(preview,code,nth=1),'```text\nsecond\n```','0'))
        self.assertEqual(self.path.read_text(encoding='utf-8'),code+'\n\n```text\nsecond\n```')

    def test_source_drafts_are_visible_in_preview_and_retained_when_preview_saves(self):
        self.panel.open_file(str(self.path))
        editor = self.panel._open_files[str(self.path)]
        editor._monaco.set_text(self.source.replace('Body','Unsaved body'))
        preview = self.open()
        self.assertIn('Unsaved body',preview._buffer)
        # A source change after rendering is also retained if outside the block.
        editor._monaco.set_text(editor.get_content().replace('Tail','Unsaved tail'))
        self.assertTrue(preview._edit_commit_handler(self.index(preview,'# Title'),'# Preview edit','80'))
        expected = self.source.replace('Body','Unsaved body').replace('Tail','Unsaved tail').replace('# Title','# Preview edit')
        self.assertEqual(self.path.read_text(encoding='utf-8'),expected)
        self.assertEqual(editor.get_content(),expected)
        self.assertEqual(preview._buffer,expected)
        self.assertFalse(self.panel.documents[str(self.path)].dirty)
        self.assertEqual(self.panel.tab_widget.tabText(self.panel._get_tab_index(str(self.path))),'note.md')

    def test_stale_source_block_and_external_disk_changes_do_not_overwrite_edits(self):
        self.panel.open_file(str(self.path))
        editor = self.panel._open_files[str(self.path)]
        preview = self.open()
        index = self.index(preview,'Body')
        editor._monaco.set_text(self.source.replace('Body','Source draft'))
        self.assertFalse(preview._edit_commit_handler(index,'Preview draft','0'))
        self.assertEqual(self.path.read_text(encoding='utf-8'),self.source)
        self.assertIn('Source draft',editor.get_content())
        self.path.write_text(self.source.replace('Tail','External tail'),encoding='utf-8')
        index = self.index(preview,'# Title')
        self.assertFalse(preview._edit_commit_handler(index,'# New title','0'))
        self.assertIn('External tail',self.path.read_text(encoding='utf-8'))
        self.assertTrue(self.panel.documents[str(self.path)].conflicted)
        self.assertEqual(len(preview.failures),2)

    def test_preview_only_merges_external_unrelated_text_but_rejects_changed_block(self):
        preview = self.open()
        self.path.write_text(self.source.replace('Tail','External tail'),encoding='utf-8')
        self.assertTrue(preview._edit_commit_handler(self.index(preview,'Body'),'New body','0'))
        self.assertIn('External tail',self.path.read_text(encoding='utf-8'))
        self.path.write_text(preview._buffer.replace('New body','External body'),encoding='utf-8')
        self.assertFalse(preview._edit_commit_handler(self.index(preview,'New body'),'Do not overwrite','0'))
        self.assertIn('External body',self.path.read_text(encoding='utf-8'))

    def test_io_failure_keeps_original_file_and_source_buffer_and_allows_retry(self):
        self.panel.open_file(str(self.path))
        editor = self.panel._open_files[str(self.path)]
        preview = self.open()
        index = self.index(preview,'Body')
        with patch('core.documents.working_copy.atomic_write',side_effect=PermissionError('denied')):
            self.assertFalse(preview._edit_commit_handler(index,'Retry draft','0'))
        self.assertEqual(self.path.read_text(encoding='utf-8'),self.source)
        self.assertEqual(editor.get_content(),self.source)
        self.assertIn('预览修改未保存',self.panel.file_label.text())
        self.assertIn('denied',self.panel.file_label.toolTip())
        self.assertEqual(preview.failures,[index])
        self.assertTrue(preview._edit_commit_handler(index,'Retry draft','0'))
        self.assertIn('Retry draft',self.path.read_text(encoding='utf-8'))
        self.assertEqual(self.panel.file_label.text(),str(self.path))
        self.assertEqual(self.panel.file_label.toolTip(),'')

    def test_bom_crlf_duplicate_tabs_closed_callbacks_and_disk_polling(self):
        self.path.write_bytes(codecs.BOM_UTF8+self.source.replace('\n','\r\n').encode('utf-8'))
        preview = self.open()
        self.panel.open_preview(str(self.root/'.'/'note.md'))
        self.assertEqual(self.panel.tab_widget.count(),1)
        self.assertTrue(preview._edit_commit_handler(self.index(preview,'Body'),'中文\nSecond line','0'))
        data = self.path.read_bytes()
        self.assertTrue(data.startswith(codecs.BOM_UTF8))
        self.assertNotIn(b'\n',data.replace(b'\r\n',b''))
        self.panel.open_file(str(self.path))
        self.path.write_bytes(data+b'External')
        before = preview._buffer
        self.panel.check_external_changes()
        self.assertEqual(preview._buffer,before)
        self.assertTrue(self.panel.documents[str(self.path)].conflicted)
        self.panel._on_tab_close(self.panel._tab_index_of(preview))
        self.assertFalse(preview._edit_commit_handler('0','Closed tab','0'))
        self.assertEqual(self.path.read_bytes(),data+b'External')


if __name__ == '__main__':
    unittest.main()
