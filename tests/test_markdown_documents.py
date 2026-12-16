"""Raw presentational HTML, remote URLs and standard-mode preview routing."""
import unittest
from html.parser import HTMLParser
from pathlib import Path
from unittest.mock import Mock

from PyQt6.QtCore import QUrl

from core.markdown.documents import document_url, render_document_markdown
from ui.widgets.markdown_preview import MarkdownPreview

SOURCE_URL = 'https://github.com/owner/project/blob/main/README.md'


class Tags(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.tags = []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))


class DocumentMarkdownTests(unittest.TestCase):
    def test_nested_badges_images_and_standard_blocks_are_preserved(self):
        source = (Path(__file__).parent / 'fixtures/markdown/inline-html.md').read_text(encoding='utf-8')
        rendered = render_document_markdown(source, SOURCE_URL)
        tags = Tags(rendered).tags
        self.assertEqual(sum(tag == 'kbd' for tag, _ in tags), 3)
        images = [attrs for tag, attrs in tags if tag == 'img']
        self.assertEqual(images[0]['src'], 'https://raw.githubusercontent.com/owner/project/main/docs/assets/claude-logo.svg')
        self.assertEqual(images[0]['width'], '16')
        self.assertEqual(images[0]['valign'], 'middle')
        self.assertIn('details', [tag for tag, _ in tags])
        self.assertIn('table', [tag for tag, _ in tags])
        self.assertIn('&lt;img src=', rendered)
        self.assertNotIn('exec-btn', rendered)
        self.assertNotIn('data-wb-edit', rendered)
        self.assertIn('https://github.com/owner/project/blob/main/docs/guide.md#usage', rendered)

    def test_remote_context_resolves_relative_urls_without_touching_local_paths(self):
        cases = [
            ('docs/guide.md', False, 'https://github.com/owner/project/blob/main/docs/guide.md'),
            ('../image.svg', True, 'https://raw.githubusercontent.com/owner/project/image.svg'),
            ('docs/my logo.svg', True, 'https://raw.githubusercontent.com/owner/project/main/docs/my logo.svg'),
            ('#usage', False, '#usage'),
            ('//example.test/icon.svg', True, 'https://example.test/icon.svg'),
        ]
        for value, image, expected in cases:
            with self.subTest(value=value):
                self.assertEqual(document_url(value, SOURCE_URL, image=image), expected)
        for value in ('file:///C:/private.png', 'C:/private.png', 'javascript:alert(1)',
                      'java\nscript:alert(1)', 'data:text/html,bad', 'vbscript:bad'):
            self.assertEqual(document_url(value, SOURCE_URL), '')

    def test_external_html_drops_scripts_handlers_host_controls_and_local_resources(self):
        source = '''<p onclick="evil()" data-wb-edit="0" class="exec-btn"><kbd>Visible</kbd>
<img src="file:///C:/private.png" onerror="evil()">
<a href="java&#x73;cript:evil()">Bad URL</a></p>
<script>window.evil=true</script><style>body{display:none}</style>
<iframe src="https://example.test"><p>hidden</p></iframe>
<base href="file:///C:/"><input autofocus onfocus="evil()">
<p id="content-container">still visible</p>'''
        rendered = render_document_markdown(source, SOURCE_URL)
        for value in ('onclick', 'onerror', 'onfocus', 'data-wb-edit', 'exec-btn', 'javascript:',
                      'file://', '<script', '<style', '<iframe', '<base', '<input', 'window.evil', 'display:none'):
            self.assertNotIn(value, rendered)
        self.assertIn('<kbd>Visible</kbd>', rendered)
        self.assertIn('still visible', rendered)

    def test_gitee_readme_images_use_raw_files_while_links_stay_on_blob_pages(self):
        source = 'https://gitee.com/owner/project/blob/master/docs/README.md'
        self.assertEqual(document_url('image.png', source, image=True),
                         'https://gitee.com/owner/project/raw/master/docs/image.png')
        self.assertEqual(document_url('guide.md', source),
                         'https://gitee.com/owner/project/blob/master/docs/guide.md')

    def test_standard_preview_does_not_expand_local_plugins_or_file_directives(self):
        preview = MarkdownPreview.__new__(MarkdownPreview)
        preview._standard_document = True
        preview._document_url = SOURCE_URL
        rendered = preview._markdown_to_html('```powershell\nGet-ChildItem\n```\n\n@OUTPUT C:/private\n\n@LESSON secret.md')
        self.assertIn('<code class="language-powershell">', rendered)
        self.assertIn('@OUTPUT C:/private', rendered)
        self.assertIn('@LESSON secret.md', rendered)
        self.assertNotIn('onclick', rendered)
        self.assertNotIn('exec-btn', rendered)

    def test_remote_context_link_signal_and_local_context_reset(self):
        preview = Mock(_document_url=SOURCE_URL)
        MarkdownPreview._on_link_activated(preview, 'docs/guide.md')
        preview.link_activated.emit.assert_called_once_with(QUrl(
            'https://github.com/owner/project/blob/main/docs/guide.md'))
        preview.link_activated.emit.reset_mock()
        MarkdownPreview._on_link_activated(preview, 'file:///C:/private.png')
        preview.link_activated.emit.assert_not_called()
        MarkdownPreview.set_document_path(preview, 'E:/project/README.md')
        self.assertEqual(preview._document_url, '')
        with self.assertRaises(ValueError):
            MarkdownPreview.set_document_url(preview, 'file:///C:/private.png')


if __name__ == '__main__':
    unittest.main()
