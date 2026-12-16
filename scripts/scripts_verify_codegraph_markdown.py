"""Readable graph evidence must preserve exact code and raw facts."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PyQt6.QtCore import QUrl
from PyQt6.QtWidgets import QApplication, QDialog
from ui.components.codegraph_document_view import GraphDocumentView
from ui.components.codegraph_documents import evidence_markdown, dependency_markdown
from ui.widgets.theme import apply_theme, THEMES


class MarkdownTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.view = GraphDocumentView()
        self.addCleanup(self.view.close)

    def test_markdown_renders_headings_lists_and_tables_and_keeps_raw(self):
        markdown = '# API\n\n**Description**\n\n- first\n- second\n\n| Name | Return |\n| --- | --- |\n| send | bool |\n'
        self.view.set_document(markdown)
        rendered = self.view.browser.toPlainText()
        self.assertIn('Description', rendered)
        self.assertNotIn('**Description**', rendered)
        self.assertNotIn('| --- |', rendered)
        self.assertEqual(self.view.browser.document().firstBlock().blockFormat().headingLevel(), 1)
        self.assertEqual(self.view.toPlainText(), markdown)
        self.assertTrue(self.view.raw.isReadOnly())
        self.assertTrue(self.view.browser.isReadOnly())

    def test_source_remains_literal_even_when_it_contains_markdown_or_html(self):
        source = '1: # not a heading\n2: ```\n3: <widget> & **value**\n4: [not a link](https://example.org)'
        self.view.show_evidence(dict(status='source', source=source))
        rendered = self.view.browser.toPlainText()
        for text in ('# not a heading', '<widget>', '**value**', '[not a link]'):
            self.assertIn(text, rendered)
        self.assertTrue(self.view.toPlainText().endswith(source))

    def test_blackbox_api_has_code_and_renders_original_docs(self):
        details = dict(name='send', signature='def send(message: str) -> bool:', parameters='(message: str)',
                       returns='bool', documentation='### Usage\n\n**Submit** a message.', usage='send(...)')
        evidence = dict(status='public API', source='raw evidence', details=details)
        self.view.show_evidence(evidence)
        rendered = self.view.browser.toPlainText()
        self.assertIn(details['signature'], rendered)
        self.assertIn('Submit a message.', rendered)
        self.assertNotIn('**Submit**', rendered)
        self.assertEqual(self.view.toPlainText(), 'public API\n\nraw evidence')

    def test_dependency_markdown_separates_provenance_and_document_content(self):
        row = dict(target='acme_sdk', reason='documented', file='src/main.py', line=2,
                   evidence=[dict(kind='skill_query', skill='lookup', source='https://example.org/api',
                                  excerpt='# Interface\n\n**send** returns bool.')])
        self.view.set_document(dependency_markdown(row), raw='exact record')
        rendered = self.view.browser.toPlainText()
        self.assertIn('acme_sdk', rendered)
        self.assertIn('lookup', rendered)
        self.assertIn('send returns bool.', rendered)
        self.assertEqual(self.view.toPlainText(), 'exact record')

    def test_document_links_only_open_when_clicked_and_scripts_are_previewed(self):
        with patch('ui.components.codegraph_document_view.QDesktopServices.openUrl') as open_url:
            self.view.set_document('[API](https://example.org/api)\n\n![image](https://example.org/image.png)')
            open_url.assert_not_called()
            self.view._open_link(QUrl('javascript:alert(1)'))
            open_url.assert_not_called()
            self.view._open_link(QUrl('https://example.org/api'))
            open_url.assert_called_once()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'script.py'
            marker = Path(directory) / 'executed'
            script = 'from pathlib import Path\nPath(' + repr(str(marker)) + ').touch()'
            path.write_text(script, encoding='utf-8')
            self.view._open_link(QUrl.fromLocalFile(str(path)))
            dialog = self.view.findChild(QDialog)
            self.assertIsNotNone(dialog)
            self.assertEqual(dialog.findChild(GraphDocumentView).toPlainText(), script)
            self.assertFalse(marker.exists())
            dialog.close()

    def test_theme_change_keeps_document_and_original_text(self):
        markdown = '# Title\n\n`value`\n'
        self.view.set_document(markdown)
        apply_theme(self.app, 'dark')
        self.assertIn(THEMES['dark'].accent, self.view.browser.document().defaultStyleSheet())
        self.assertEqual(self.view.toPlainText(), markdown)
        self.assertIn('Title', self.view.browser.toPlainText())
        self.assertFalse(self.view.styleSheet())
        apply_theme(self.app, 'light')

    def test_relative_provenance_links_use_project_and_web_document_base(self):
        row = dict(target='sdk', reason='documented', file='app/main.py', line=1,
                   evidence=[dict(kind='project', source='sdk/client.py')])
        with tempfile.TemporaryDirectory() as directory:
            markdown = dependency_markdown(row, directory)
            self.assertIn(QUrl.fromLocalFile(str(Path(directory) / 'sdk/client.py')).toString(), markdown)
        self.view.set_document('[types](types.md)', base='https://example.org/api/index.md')
        with patch('ui.components.codegraph_document_view.QDesktopServices.openUrl') as open_url:
            self.view._open_link(QUrl('types.md'))
            self.assertEqual(open_url.call_args.args[0].toString(), 'https://example.org/api/types.md')

    def test_long_new_document_starts_at_top(self):
        self.view.resize(300, 200)
        self.view.set_document('\n\n'.join('# Section ' + str(index) for index in range(100)))
        self.assertEqual(self.view.browser.verticalScrollBar().value(), 0)


if __name__ == '__main__':
    unittest.main()
