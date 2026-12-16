"""折叠块的标题行、产出文件内容必须转义才能进页面（零 WebEngine：只看发给页面的 JS）。

真机事故（2026-12-08，flutter_webrtc 的会话 0c5d0971）：ExitPlanMode 的工具摘要是一整份计划，
结果块把摘要原样写进 <summary>，计划里的 ``SAMPLE t=<s>`` 成了没闭合的删除线标签——HTML 解析器
把它一路重建到后面的每个文字节点上，那个会话的输出全都带上了删除线。摘要来自模型的工具入参，
``<img onerror>`` 这类还会在预览页里执行脚本。
"""
import os
import re
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import ui.widgets.markdown_preview as mdp  # noqa: F401  QtWebEngineWidgets 先于 QApplication

from PyQt6.QtWidgets import QApplication  # noqa: E402

PLAN = ('# 计划：H264 硬解流畅性 A/B 对比验证\n\n## 方案\n\n- 用例流程：\n'
        '  5. hilog 输出逐秒行 `SAMPLE t=<s> decoded=<n> …` 和汇总行 `SUMMARY {…}`。\n'
        '  6. 断言仅保证测量有效。\n')


class FakePage:
    def __init__(self):
        self.js = []

    def runJavaScript(self, script, *_args):
        self.js.append(script)


class FakeWeb:
    def __init__(self):
        self._page = FakePage()

    def page(self):
        return self._page


def make(project=''):
    """页面已就绪的预览桩：每次追加都当场转成 HTML 发给（假）页面。"""
    view = mdp.MarkdownPreview.__new__(mdp.MarkdownPreview)
    view._code_blocks, view._lesson_cache, view._lesson_counter = [], {}, 0
    view._action_placeholders, view._edit_sources = {}, []
    view._project_path = project
    view._inline_edit, view._restore_scroll_y = False, None
    view._append_log, view._active_run_id, view._run_labels = [], '', {}
    view._buffer = ''
    view._page_initialized, view._page_ready, view._needs_render = True, True, False
    view.web = FakeWeb()
    return view


def sent(view):
    """发给页面的全部 HTML 片段。

    HTML 以 JSON 字符串的形式嵌在每段 JS 里（非 ASCII 字符是 ``\\uXXXX``；同一段 JS 的两个分支里
    各出现一次，只取第一处），逐个按 JSON 解回来再拼。
    """
    import json
    decoder, pieces = json.JSONDecoder(), []
    for script in view.web.page().js:
        for index, char in enumerate(script):
            if char != '"' or script[index - 2:index].strip() not in ('=', '+', '('):
                continue
            try:
                value, _end = decoder.raw_decode(script, index)
            except ValueError:
                continue
            if isinstance(value, str) and '<' in value:
                pieces.append(value)
                break
    return '\n'.join(pieces)


def headers(view):
    return re.findall(r'<summary>.*?</summary>', sent(view))


class SummaryEscapeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_plan_in_a_tool_summary_no_longer_becomes_a_strikethrough(self):
        view = make()
        # 主窗口的两步：工具调用的占位符（缓存整份摘要）→ 结果块（摘要进标题行）
        view.append_action_placeholder('toolu_01', 'ExitPlanMode: ' + PLAN)
        self.assertIn('<p>🔧 ExitPlanMode: # 计划：H264 硬解流畅性 A/B 对比验证</p>', sent(view), '占位符是一行文字')
        self.assertIn('<pre><code>ExitPlanMode: # 计划：H264 硬解流畅性 A/B 对比验证\n\n## 方案', sent(view),
                      '多行入参的原文折叠在下面')
        self.assertNotIn('<h2', sent(view), '入参不再按 Markdown 渲染：计划里的 ## 不会变成标题')
        self.assertNotIn('<s>', sent(view))
        view.append_action_result('toolu_01', 'User has approved your plan. You can now start coding.', is_error=False)
        self.assertEqual(headers(view), ['<summary>📄 完整入参（7 行）</summary>',
                                         '<summary>✅ ExitPlanMode: # 计划：H264 硬解流畅性 A/B 对比验证</summary>'],
                         '标题行只留第一行：整份计划塞进 <summary> 既没法看，又会把标签带进页面')
        self.assertNotIn('<s>', sent(view))

    def test_single_line_summary_is_just_one_line_of_text(self):
        view = make()
        view.append_action_placeholder('t', 'Bash: git log --oneline * `<s>`')
        self.assertEqual(sent(view).strip(), '<p>🔧 Bash: git log --oneline * `&lt;s&gt;`</p>',
                         '单行入参只有一行文字：星号、反引号按原样显示，不当 Markdown 语法')

    def test_every_entry_point_that_writes_text_into_a_header_escapes_it(self):
        view = make()
        view.append_action_placeholder('t2', 'Bash: echo "<b>加粗</b> <script>window.__pwned=1</script>"')
        view.append_action_result('t2', 'ok', is_error=False)
        view.append_action_placeholder('t3', 'Grep: <img src=x onerror=alert(1)> pattern')
        view.append_action_result('t3', 'No matches found', is_error=True)
        view.append_action_diff('t3', '@@ -1 +1 @@\n-old\n+b')
        view.append_action_block('Write: <s>坏.md', 'x' * 20)
        view.append_inout_block('标题 <s>坏', '进', '出')
        self.assertEqual(headers(view), [
            '<summary>✅ Bash: echo &quot;&lt;b&gt;加粗&lt;/b&gt; &lt;script&gt;window.__pwned=1&lt;/script&gt;&quot;</summary>',            '<summary>❌ Grep: &lt;img src=x onerror=alert(1)&gt; pattern</summary>',
            '<summary>📝 Grep: &lt;img src=x onerror=alert(1)&gt; pattern</summary>',
            '<summary>✅ Write: &lt;s&gt;坏.md</summary>',
            '<summary>📥 标题 &lt;s&gt;坏</summary>',
        ])
        view.append_action_result('t9', '没有占位符时用传入的摘要', summary='Read: <s>坏')
        self.assertEqual(headers(view)[-1], '<summary>✅ Read: &lt;s&gt;坏</summary>', '没有占位符时用传入的摘要，同样转义')
        for tag in ('<script', '<img', '<s>', '<b>'):
            self.assertNotIn(tag, sent(view))

    def test_multiline_and_long_summaries_become_one_short_line(self):
        view = make()
        view.append_action_placeholder('t', '\n\n   Bash:   ' + 'x' * 400 + '\nline two\n')
        view.append_action_result('t', 'y' * 20)
        header = headers(view)[-1]      # 多行入参的折叠块自己也有一个标题行，这里看结果块的那一个
        self.assertNotIn('\n', header)
        self.assertTrue(header.startswith('<summary>✅ Bash: x'))
        self.assertTrue(header.endswith('…</summary>'))
        self.assertEqual(header, '<summary>✅ Bash: ' + 'x' * 194 + '…</summary>', '第一行压成一行后截到 200 字再加省略号')
        self.assertEqual(headers(make()), [], '没追加过东西就不发标题行')
        bare = make()
        bare.append_action_result('t', 'y' * 20)
        self.assertEqual(headers(bare), ['<summary>✅ </summary>'], '没有摘要时标题行只有图标')

    def test_legacy_markers_and_output_files_are_escaped_too(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        folder = Path(temporary.name)
        view = make(str(folder))
        html = view._expand_action_markers('[ACTION_RESULT:Bash: <s>坏]✅\n' + '结果内容' * 10 + '\n')
        self.assertIn('<summary>✅ Bash: &lt;s&gt;坏</summary>', html)
        self.assertNotIn('<s>', html)
        (folder / '报告.html').write_text('<div>未闭合 <s> 删除线', encoding='utf-8')
        block = view._build_output_block_html('报告.html')
        self.assertIn('<pre><code>&lt;div&gt;未闭合 &lt;s&gt; 删除线</code></pre>', block, '产出文件按文字显示')
        self.assertNotIn('<s>', block)
        inout = view._expand_inout_blocks('<!-- @INOUT 标题 <s>坏 -->\n📥 IN:\n```\na\n```\n📤 OUT:\n```\nb\n```\n<!-- @ENDINOUT -->')
        self.assertIn('<summary>📥 标题 &lt;s&gt;坏</summary>', inout)
        self.assertNotIn('<s>', inout)


if __name__ == '__main__':
    unittest.main()
