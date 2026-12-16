"""验证：MarkdownPreview 原地更新（停留式）机制。

WebEngine 在沙箱中会崩（exit 127），这里用 FakeWeb 桩替换 web，
只验证 update_transient/_inject_transient 生成的 JS：
- 同 key 更新 → 原地替换 outerHTML（不换行堆积）
- 新 key 首次 → 追加到容器末尾（带 nearBottom 跟随）
- 文本正确 HTML 转义 + JS 字符串 JSON 转义
- 不写 _buffer/_append_log（瞬态内容不持久化、不进入全量重渲回放）
"""
import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import ui.widgets.markdown_preview as mdp


class FakeSignal:
    def __init__(self):
        self._slots = []

    def connect(self, slot):
        self._slots.append(slot)

    def emit(self, *args):
        for s in list(self._slots):
            s(*args)


class FakePage:
    def __init__(self):
        self.js_calls = []

    def setWebChannel(self, ch):
        pass

    def runJavaScript(self, js):
        self.js_calls.append(js)


class FakeWeb:
    def __init__(self, parent=None):
        self._page = FakePage()

    def page(self):
        return self._page

    def setHtml(self, html):
        pass


def make_md(run_id: str = ""):
    obj = mdp.MarkdownPreview.__new__(mdp.MarkdownPreview)
    obj._buffer = ""
    obj._append_log = []
    # 瞬态行的插入目标由 _active_run_id 决定（并发 run 各归各组），
    # 这里等效于真类 __init__ 里的默认值
    obj._active_run_id = run_id
    obj.web = FakeWeb()
    obj.update_transient = mdp.MarkdownPreview.update_transient.__get__(obj)
    obj._inject_transient = mdp.MarkdownPreview._inject_transient.__get__(obj)
    return obj


md = make_md()
# ── 1. 首次更新：生成追加 JS + 正确转义 ──
md.update_transient("system:thinking_tokens", "💭 思考中 (25 tokens)")
assert len(md.web._page.js_calls) == 1, "应生成一条 runJavaScript"
js = md.web._page.js_calls[0]
assert "data-transient-key=" in js, "JS 应含 data-transient-key 选择器"
assert "thinking_tokens" in js, "JS 应含 key"
assert "transient-line" in js, "JS 应含瞬态行 class"
assert "outerHTML" in js, "JS 应含原地替换逻辑"
assert "nearBottom" in js, "首次追加应带底部跟随"
# HTML 转义：含 < > & 的文本应被转义，不能原样注入 HTML
md2 = make_md()
md2.update_transient("k", "<script>alert(1)</script> & \"x\"")
js2 = md2.web._page.js_calls[0]
assert "&lt;script&gt;" in js2, f"文本应 HTML 转义，实际 {js2!r}"
assert "<script>" not in js2, "原始 <script> 不应出现在注入 HTML 里"
assert "&quot;" in js2 or r"\\\"x\\\"" in js2, "引号应转义"
print("[OK] update_transient 生成追加 JS，文本正确转义")

# ── 2. 不进入 buffer / 不记日志（瞬态不持久化、不参与全量重渲）──
assert md._buffer == "", "update_transient 不应写 _buffer"
assert md._append_log == [], "update_transient 不应写 _append_log"
print("[OK] 瞬态内容不进入 _buffer/_append_log（不持久化）")

# ── 3. 空文本丢弃 ──
md3 = make_md()
md3.update_transient("k", "  ")
assert md3.web._page.js_calls == [], "空文本应丢弃"
print("[OK] 空文本丢弃")

# ── 4. 同 key 二次更新 → 仍是替换路径（外层 JS 同构，靠 key 区分）──
md4 = make_md()
md4.update_transient("system:thinking_tokens", "A")
first = md4.web._page.js_calls[0]
md4.update_transient("system:thinking_tokens", "B")
second = md4.web._page.js_calls[1]
assert first != second, "两次更新的 JS 应不同（内容不同）"
assert "思考中" not in js and "outerHTML" in second, "二次更新仍是替换语义"
# 不同 key 是不同逻辑行 → 各追加一次（JS 都含追加分支）
md5 = make_md()
md5.update_transient("k1", "A")
md5.update_transient("k2", "B")
assert len(md5.web._page.js_calls) == 2, "不同 key 各自首次追加"
print("[OK] 同 key 原地替换，不同 key 各占一行")

# ── 5. 归属：瞬态行落进该 run 的分组体，无归属时退回内容容器 ──
md6 = make_md("run001")
md6.update_transient("run001:system:thinking_tokens", "A")
js6 = md6.web._page.js_calls[0]
assert 'wbAppendTarget("run001")' in js6, f"应按 run 定位插入目标：{js6!r}"
md7 = make_md()
md7.update_transient("system:thinking_tokens", "A")
assert 'wbAppendTarget("")' in md7.web._page.js_calls[0], "无归属应退回内容容器"
print("[OK] 瞬态行按 run 归属（并发 run 不再互相覆盖）")

print("\n=== ALL VERIFICATIONS PASSED ===")
