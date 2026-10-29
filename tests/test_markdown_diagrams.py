"""Gallery selection, offline icons and source-bound diagram insertion."""
import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')

import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication,QDialog,QMenu

from core.markdown.diagram_examples import EXAMPLES,examples_document
from core.markdown.insertion import insert_markdown_block
from core.md_plugins.clipboard import insert_plugins
from ui.components.diagram_examples_dialog import DiagramExamplesDialog
from ui.components.preview_insertion_menu import show_insertion_menu
from tests.test_specification_workflow_ui import Preview


class DiagramTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication(['diagram-gallery-tests'])

    def test_offline_device_icons_keep_upstream_license_and_provenance(self):
        folder = Path(__file__).resolve().parents[1]/'ui/markdown_assets'
        pack = json.loads((folder/'diagram_icons.json').read_text(encoding='utf-8'))
        self.assertEqual(pack['prefix'],'lucide')
        self.assertEqual(set(pack['icons']),{'smartphone','car-front','bluetooth','wifi','usb','router','cloud','server','database','monitor'})
        for value in pack['icons'].values():
            self.assertNotIn('<script',value['body'])
            self.assertNotIn('href=',value['body'])
            self.assertIn('currentColor',value['body'])
        license_text = (folder/'diagram_icons/LICENSE').read_text(encoding='utf-8')
        self.assertIn('ISC License',license_text)
        self.assertIn('The MIT License',license_text)

    def test_gallery_defaults_to_real_preview_and_copies_complete_fence(self):
        dialog = DiagramExamplesDialog(can_insert=True,preview_factory=Preview)
        self.addCleanup(dialog.deleteLater)
        dialog.show()
        self.assertEqual(dialog.tabs.currentIndex(),0)
        self.assertEqual(dialog.example.id,'phone-car')
        self.assertIn('lucide:smartphone',dialog.preview.markdown)
        self.assertIn('lucide:car-front',dialog.preview.markdown)
        for text in ('A2DP','HFP','GATT','TCP/IP','USB'):
            self.assertIn(text,dialog.preview.markdown)
        for index,example in enumerate(EXAMPLES):
            dialog.examples.setCurrentRow(index)
            self.assertEqual(dialog.preview.markdown,example.markdown)
            QTest.mouseClick(dialog.copy_source_button,Qt.MouseButton.LeftButton)
            self.assertEqual(QApplication.clipboard().text(),example.markdown)
        QTest.mouseClick(dialog.insert_button,Qt.MouseButton.LeftButton)
        self.assertEqual(dialog.result(),QDialog.DialogCode.Accepted)
        self.assertEqual(dialog.selected_markdown,EXAMPLES[-1].markdown)

    def test_markdown_blocks_and_plugins_share_caret_and_line_ending_semantics(self):
        diagram = EXAMPLES[0].markdown
        for eol in ('\n','\r\n'):
            source = '当前光标'+eol+'后文'+eol+'```powershell'+eol+'Write-Output keep'+eol+'```'
            updated = insert_markdown_block(source,diagram,len('当前光标'))
            self.assertTrue(updated.startswith('当前光标'+eol*2+'```mermaid'))
            self.assertIn(eol*2+'后文',updated)
            self.assertTrue(updated.endswith('Write-Output keep'+eol+'```'))
            plugin = '```powershell\nWrite-Output one\n```'
            self.assertEqual(insert_plugins(source,plugin,2),insert_markdown_block(source,plugin,2))
        with self.assertRaises(ValueError):
            insert_markdown_block('正文',diagram,30)

    def test_document_context_inserts_example_at_captured_caret_and_blocks_stale_result(self):
        entry = dict(kind='prose',raw='前文后文')
        view = SimpleNamespace(_last_render_token=1,editable_source=lambda _:dict(entry))
        scroll = json.dumps(dict(insertion=dict(before='前文',after='后文')))
        committed = []
        class Dialog:
            def __init__(self,*_,**__):
                self.selected_markdown = EXAMPLES[0].markdown
            def exec(self):
                return True
            def deleteLater(self):
                pass
        choose = lambda menu,*_:next(action for action in menu.actions() if action.text()=='插入图表 / 示意图…')
        # QMenu requires a QWidget parent; a tiny Preview supplies the source registry.
        preview = Preview()
        self.addCleanup(preview.deleteLater)
        preview._last_render_token = 1
        preview.editable_source = view.editable_source
        with patch.object(QMenu,'exec',choose),patch('ui.components.diagram_examples_dialog.DiagramExamplesDialog',Dialog):
            show_insertion_menu(preview,0,entry,scroll,committed.append)
        self.assertEqual(committed,['前文\n\n'+EXAMPLES[0].markdown+'\n\n后文'])
        class StaleDialog(Dialog):
            def exec(self):
                preview._last_render_token += 1
                return True
        with patch.object(QMenu,'exec',choose),patch('ui.components.diagram_examples_dialog.DiagramExamplesDialog',StaleDialog),patch('ui.components.preview_insertion_menu.QMessageBox.information'):
            show_insertion_menu(preview,0,entry,scroll,committed.append)
        self.assertEqual(len(committed),1)

    def test_example_document_uses_renderable_fences_and_preserves_protocol_labels(self):
        text = examples_document()
        self.assertEqual(text.count('```mermaid'),len(EXAMPLES))
        self.assertIn('手机与车载系统连接',text)
        self.assertIn('TCP/IP',text)
        self.assertNotIn('┌',text)


if __name__=='__main__':
    unittest.main()
