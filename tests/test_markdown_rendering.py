"""Keep upstream Markdown output while bounding work per code fence."""
import unittest
from unittest.mock import patch

import markdown
from markdown.extensions.fenced_code import FencedBlockPreprocessor

from core.markdown.rendering import markdown_to_html


EXTENSIONS = ['extra', 'tables', 'fenced_code', 'toc', 'sane_lists', 'nl2br']


class MarkdownRenderingTests(unittest.TestCase):
    def test_matches_upstream_for_fences_attributes_html_and_surrounding_markdown(self):
        cases = [
            '# Title\n\nBefore **bold**.\n\n```python\na < b && c > d\n```\n\nAfter.',
            '```\nfirst\n```\n\n```json\n{"a":"<&\\\""}\n```\n',
            '~~~js\n`literal ticks`\n~~~\n\n`inline`\n',
            '````md\n```nested\n# code\n```\n````\n',
            '| A | B |\n| --- | --- |\n| C | D |\n\n```bash\necho hello\n```\n',
            '- First\n- Second\n\n> Quote\n\n```\n# not a heading\n```\n',
            '``` {.python #sample .extra title="hello & world"}\nx = 1\n```\n',
            '``` { .python strange="unterminated }\nx = 1\n```\n\n```js\nfoo()\n```',
            '<details markdown="1">\n<summary>Example</summary>\n\n```python\nx = 1\n```\n\n</details>\n',
            '<div>HTML stays HTML.</div>\n\n```html\n<script>bad()</script>\n```\n',
            '```python\nunclosed fence\n',
            '    ```\n    indented code\n    ```\n',
            '```python\r\nx = 1\r\n```\r\n',
            '```python\n```',
            'Plain text with no fences.\n',
            '```\nMDPLUGIN_0\nCODE_BLOCK_0\n```\n\n```\nsecond\n```',
        ]
        for source in cases:
            for extensions in (EXTENSIONS, ['fenced_code'], ['extra'], ['tables']):
                with self.subTest(source=source, extensions=extensions):
                    self.assertEqual(markdown_to_html(source, extensions=extensions),
                                     markdown.markdown(source, extensions=extensions))

    def test_preserves_extension_configuration_and_syntax_highlighting(self):
        source = '```python\nx = 1 < 2\n```\n'
        for extensions, configs in (
                (['extra', 'fenced_code'], {'fenced_code': {'lang_prefix': 'source-'}}),
                (['fenced_code', 'codehilite'], {'codehilite': {'use_pygments': False}}),
                (['extra', 'codehilite'], {'codehilite': {'guess_lang': False}})):
            with self.subTest(configs=configs):
                self.assertEqual(markdown_to_html(source, extensions=extensions, extension_configs=configs),
                                 markdown.markdown(source, extensions=extensions, extension_configs=configs))

    def test_fence_processor_never_receives_the_full_large_document(self):
        source = ''.join(f'Paragraph {index}\n\n```text\n' + ('x' * 2000) + '\n```\n\n' for index in range(700))
        original = FencedBlockPreprocessor.run
        processed = []
        def tracked(processor, lines):
            processed.append(sum(map(len, lines)))
            return original(processor, lines)
        with patch.object(FencedBlockPreprocessor, 'run', tracked):
            html = markdown_to_html(source, extensions=EXTENSIONS)
        self.assertEqual(html.count('<pre><code'), 700)
        self.assertEqual(len(processed), 700)
        self.assertLess(max(processed), 2100)
