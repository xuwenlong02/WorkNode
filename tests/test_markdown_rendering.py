"""Keep upstream Markdown output while bounding work per code fence."""
import re
from html import escape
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


#: 用户原样贴出、报「渲染失败」的那张图（未改一个字符）。
DIAGRAM = (
    'stateDiagram-v2\n'
    '    [*] --> Idle: 构造\n'
    '    Idle --> Initialized: Init() 成功（引擎 Init, 接收面已建）\n'
    '    Initialized --> Capturing: Start() → STATE_STARTED\n'
    '    Capturing --> Stopped: Stop() / 用户取消 / 系统中止\n'
    '    Stopped --> Capturing: Start()（引擎单次使用, 重建）\n'
    '    Capturing --> Released: Release()\n'
    '    Initialized --> Released: Release()\n'
    '    note right of Capturing\n'
    '        显示旋转：状态不变，画布不变\n'
    '        applyConstraints：ResizeCanvas，状态不变\n'
    '    end note\n'
)


def in_fence(source, indent=0, lead=''):
    """把 source 逐行放进一个缩进 indent 格的 ```mermaid 围栏（lead = 引用标记）。"""
    pad = ' ' * indent
    body = ''.join(lead + pad + line + '\n' for line in source.rstrip('\n').split('\n'))
    return lead + pad + '```mermaid\n' + body + lead + pad + '```\n'


def code_blocks(html, language='mermaid'):
    # <pre> 上可能带就地编辑注入的属性（data-wb-edit）
    return re.findall(r'<pre[^>]*><code class="language-%s">(.*?)</code></pre>' % language, html, re.S)


#: 任务卡正文进到 Markdown 时的形态：首行顶格，其余各行带着列表项的 2 格缩进。
INDENTED_BODY = ''.join('  ' + line + '\n' for line in DIAGRAM.rstrip('\n').split('\n'))


class PrefixedFenceTests(unittest.TestCase):
    """带缩进 / 引用前缀的围栏（2026-11-28 mermaid「渲染失败」的根因，勿回退）。

    上游 ``fenced_code`` 只认顶格围栏；带缩进的 ``` 被当成行内代码的起止符，
    整张图变成一段行内文字——和图的语法无关。
    """

    def render(self, text):
        return markdown_to_html(text, extensions=EXTENSIONS)

    def test_indented_fence_is_a_code_block_inside_the_list_item(self):
        html = self.render('- item\n\n' + in_fence(DIAGRAM, 2))
        self.assertIn('<li>\n<p>item</p>\n<pre><code class="language-mermaid">', html)
        self.assertEqual(code_blocks(html), [escape(DIAGRAM, quote=False)])
        self.assertNotIn('<code>mermaid', html, '整块退化成行内代码（修复前的样子）')

    def test_nested_list_task_body_and_blockquote(self):
        nested = self.render('- outer\n  - inner\n\n' + in_fence(DIAGRAM, 4) + '\n  - sibling\n')
        self.assertIn('<li>\n<p>inner</p>\n<pre><code class="language-mermaid">', nested)
        self.assertEqual(nested.count('<ul>'), 1, '兄弟条目仍在同一个列表里')
        task = self.render('- [ ] task\n  body\n\n' + in_fence(DIAGRAM, 2))
        self.assertEqual(code_blocks(task), [escape(DIAGRAM, quote=False)])
        quote = self.render('> text\n>\n' + in_fence(DIAGRAM, 0, lead='> '))
        self.assertIn('<blockquote>', quote)
        self.assertEqual(code_blocks(quote), [escape(DIAGRAM, quote=False)])

    def test_code_text_is_identical_to_top_level_in_every_container(self):
        expected = code_blocks(self.render(in_fence(DIAGRAM)))[0]
        for text in ('- item\n' + in_fence(DIAGRAM, 2),                          # 紧跟条目文字
                     '- outer\n  - inner\n\n' + in_fence(DIAGRAM, 4),
                     '> ' + in_fence(DIAGRAM, 2, lead='> ').replace('\n', '\n> ', 0),
                     in_fence(DIAGRAM, 3)):                                      # 顶格缩进 < 4
            with self.subTest(text=text[:40]):
                self.assertEqual(code_blocks(self.render(text)), [expected])

    def test_task_card_body_shape_opener_flush_closer_indented(self):
        # 任务正文的首行被去掉缩进、后面的行还带着缩进：```mermaid / 「  stateDiagram-v2」/「  ```」
        html = self.render('```mermaid\n' + INDENTED_BODY + '  ```\n')
        self.assertEqual(code_blocks(html), [escape(INDENTED_BODY, quote=False)])
        after = self.render('```python\nx = 1\n  ```\n\nafter **bold**\n')
        self.assertEqual(code_blocks(after, 'python'), ['x = 1\n'])
        self.assertIn('<p>after <strong>bold</strong></p>', after, '围栏之后的正文恢复为正文')

    def test_comment_between_item_and_fence_detaches_the_block_instead_of_nesting_it(self):
        # 就地编辑在正文两侧插的分界注释在顶格：解析到它时列表已经结束
        for indent, item in ((2, '- item'), (4, '- outer\n  - inner')):
            html = self.render(item + '\n\n<!-- WBPROSE_CLOSE_0 -->\n\n' + in_fence(DIAGRAM, indent))
            with self.subTest(indent=indent):
                self.assertEqual(code_blocks(html), [escape(DIAGRAM, quote=False)])
                self.assertNotIn('<pre><code><pre>', html, '占位符不能落进缩进代码块里')
                self.assertRegex(html, r'</ul>\s*(?:<!--[^>]*-->\s*)*<pre><code class="language-mermaid">',
                                '代码块是完整的 mermaid 块，排在列表之后')

    def test_documents_upstream_already_renders_are_unchanged(self):
        for source in ('    ```\n    indented code\n    ```\n',            # 顶格缩进 ≥ 4 = 缩进代码块
                       'para\n\n    ```mermaid\n    x\n    ```\n',
                       '```text\n  ```\n  inner\n```\n',                 # 顶格闭行在前，缩进 ``` 是内容
                       '```python\nunclosed fence\n',
                       '- item\n\n  ```mermaid\n  unclosed\n\n- next\n'):   # 没闭合：与上游一致
            with self.subTest(source=source):
                self.assertEqual(markdown_to_html(source, extensions=EXTENSIONS),
                                 markdown.markdown(source, extensions=EXTENSIONS))

    def test_task_card_renders_the_diagram_through_the_tasklist_plugin(self):
        from core.md_plugins import PluginContext
        from core.md_plugins.builtins import build_tasklist_html
        from core.md_plugins.task_list import parse_tasklist_content
        carrier = '- [ ] 任务卡\n' + in_fence(DIAGRAM, 2)
        _heading, tasks = parse_tasklist_content(carrier, 'T')
        html = build_tasklist_html(tasks, 'T', PluginContext(project_path='.'))
        self.assertIn('<details class="task-item-body"', html)
        self.assertEqual(code_blocks(html), [escape(INDENTED_BODY, quote=False)])

    def test_preview_pipeline_renders_the_diagram_with_and_without_inline_editing(self):
        import os
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        from ui.widgets.markdown_preview import MarkdownPreview
        document = ('## 步骤\n\n' + in_fence(DIAGRAM) + '\n- 列表项：\n\n' + in_fence(DIAGRAM, 2)
                    + '\n> 引用\n>\n' + in_fence(DIAGRAM, 0, lead='> ') + '\n- outer\n  - inner\n\n' + in_fence(DIAGRAM, 4))
        expected = escape(DIAGRAM, quote=False)
        for inline_edit in (False, True):
            with self.subTest(inline_edit=inline_edit):
                preview = MarkdownPreview.__new__(MarkdownPreview)
                preview._code_blocks, preview._lesson_cache, preview._edit_sources = [], {}, []
                preview._lesson_counter, preview._action_placeholders = 0, {}
                preview._project_path, preview._document_provider = 'D:/p', None
                preview._inline_edit = inline_edit
                html_out = preview._markdown_to_html(document)
                self.assertEqual(code_blocks(html_out), [expected] * 4)
                self.assertNotIn('<code>mermaid', html_out)
                self.assertNotIn('<pre><code>```', html_out)
