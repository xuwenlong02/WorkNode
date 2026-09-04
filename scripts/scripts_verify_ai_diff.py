"""验证：AI 输出增强 —— 思考引用块 + Edit/Write 代码差异展示（不实例化 QWebEngineView）。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.ai_module import message_handler as mh

# ---------- 1. _extract_file_diff / _build_diff_text 纯逻辑 ----------
# 1.1 Edit：oldString/newString
tr_edit = {
    "filePath": "E:/proj/lib/a.dart",
    "oldString": "  return a + b;\n",
    "newString": "  return a * b;  # 修复\n",
}
fd = mh._extract_file_diff(tr_edit)
assert fd == ("E:/proj/lib/a.dart", "  return a + b;\n", "  return a * b;  # 修复\n"), fd
diff = mh._build_diff_text(fd[1], fd[2])
assert "@@" in diff and "-  return a + b;" in diff and "+  return a * b;  # 修复" in diff, diff
assert not any(ln.startswith("---") or ln.startswith("+++") for ln in diff.splitlines()), "不应包含文件名行"

# 1.2 Write 新建：type=create + content → 全部为 + 行
tr_write = {"type": "create", "filePath": "E:/proj/new.py", "content": "print('hi')\n"}
fd2 = mh._extract_file_diff(tr_write)
assert fd2 == ("E:/proj/new.py", "", "print('hi')\n"), fd2
diff2 = mh._build_diff_text(fd2[1], fd2[2])
lines2 = diff2.splitlines()
assert all(ln.startswith(("+", "@@", " ")) or not ln.strip() for ln in lines2), lines2

# 1.3 非文件修改（Bash/Read）→ None
assert mh._extract_file_diff({"stdout": "ok", "stderr": ""}) is None
assert mh._extract_file_diff(None) is None
assert mh._extract_file_diff("not a dict") is None

# 1.4 超大差异截断
big_old = "\n".join(f"line{i}" for i in range(200))
big_new = "\n".join(f"CHANGED{i}" for i in range(200))
bd = mh._build_diff_text(big_old, big_new)
assert "已截断" in bd and len(bd.splitlines()) <= 152, len(bd.splitlines())
print("[OK] _extract_file_diff / _build_diff_text")

# ---------- 2. handle_user_message 发射 tool_diff ----------
def make_um(tool_use_result, content_val="ok", is_err=False):
    class FakeBlock:
        def __init__(self):
            self.tool_use_id = "t_1"
            self.content = content_val
            self.is_error = is_err
    class FakeUM:
        pass
    um = FakeUM()
    um.tool_use_result = tool_use_result
    um.content = [FakeBlock()]
    return um

calls = []
def emit(text, subtype):
    calls.append((subtype, text))

# 2.1 Edit 结果 → tool_diff（不产生通用 tool_result）
mh.handle_user_message(make_um(tr_edit), emit)
assert any(s == "tool_diff(t_1)" for s, _ in calls), calls
assert not any(s == "tool_result(t_1)" for s, _ in calls), calls
# 2.2 Bash 结果 → 仍走通用 tool_result
mh.handle_user_message(make_um({"stdout": "ok"}), emit)
assert any(s == "tool_result(t_1)" for s, _ in calls), calls
# 2.3 无 tool_use_result → 通用 tool_result
mh.handle_user_message(make_um(None), emit)
assert calls[-1][0] == "tool_result(t_1)", calls[-1]
print("[OK] handle_user_message 路由 tool_diff / tool_result")

# ---------- 3. MarkdownPreview.append_action_diff 渲染 ----------
from ui import markdown_preview as mp

captured = {}
class FakeWeb:
    def __init__(self):
        self.html = ""
    def runJavaScript(self, js, *a, **k):
        captured["js"] = (captured.get("js", "") + js)
        # 模拟 JS 执行成功（pageHeight 返回 1）
        if "pageHeight" in js:
            pass

class FakeMDP:
    def __init__(self):
        self.web = FakeWeb()
        self._action_placeholders = {"t_1": "Edit: E:/proj/lib/a.dart"}
        self._html_blocks = []
        self._append_html = self._fake_append
    def _fake_append(self, html):
        self._html_blocks.append(html)
    def append_markdown(self, t):
        pass

import re
def build_preview():
    # 用 __new__ 绕过 __init__（避免 QWebEngineView），再手工补实例变量
    m = mp.MarkdownPreview.__new__(mp.MarkdownPreview)
    m.web = FakeWeb()
    m._action_placeholders = {"t_1": "Edit: E:/proj/lib/a.dart"}
    m._html_blocks = []
    m._append_html = lambda html: m._html_blocks.append(html)
    return m

pv = build_preview()
pv.append_action_diff("t_1", diff)
block = pv._html_blocks[0]
assert "📝 Edit: E:/proj/lib/a.dart" in block, block
assert "color:#1a7f37" in block, "新增行应绿色"
assert "color:#cf222e" in block, "删除行应红色"
assert "color:#0550ae" in block, "@@ 行应蓝色"
assert "<details open>" in block, "差异默认展开"
assert '<code class="hljs">' in block, "差异代码块应带 hljs class（跳过 _inject_dom 的二次高亮，保住内联颜色）"
assert "-  return a + b;" in block, "删除行内容应出现"
assert "+  return a * b;  # 修复" in block, "新增行内容应出现"
# 关键：内容必须被转义，不能有未转义 HTML
esc_diff = "+ <b>bold</b>\n- <i>old</i>\n@@ ctx @@\n"
pv2 = build_preview()
pv2.append_action_diff("t_1", esc_diff)
b2 = pv2._html_blocks[0]
assert "<b>bold</b>" not in b2 and "&lt;b&gt;bold&lt;/b&gt;" in b2, b2
print("[OK] append_action_diff 彩色渲染 + 转义")

# ---------- 4. MainWindow._handle_ai_output 路由（ctx 首参版） ----------
import ui.main_window as mw_mod

class FakeTarget:
    def __init__(self):
        self.calls = []
    def append_action_diff(self, action_id, diff_text):
        self.calls.append(("diff", action_id, diff_text))
    def append_markdown(self, t):
        self.calls.append(("md", t))

def _make_win():
    """MainWindow 壳 + FakeCtx（多项目并行后输出槽首参是 workspace ctx）。"""
    win = mw_mod.MainWindow.__new__(mw_mod.MainWindow)

    class _FakeCtx:
        key = "_default"
        panel = None
        lightweight = False

        def __init__(self):
            self.output_target = FakeTarget()  # 自定义输出目标（SKILL 场景同构）
            self.ai_output = FakeTarget()
            self.ai_out_project_dir = None
            self.task_tool_ids = set()
            self.last_system_line = ""
            self.last_system_ts = {}
            self.ai_result_parts = []

        def display_target(self):
            return self.output_target or self.ai_output

    ctx = _FakeCtx()
    win._workspaces = {"_default": ctx}
    win._active_key = "_default"
    win._pending_permission_meta = {}
    win.dock_ai_output = type("Dock", (), {"raise_": lambda s: None})()
    for name in ("_ws_alive", "_active_workspace", "_display_ai",
                 "_append_ai_output_ctx", "_handle_ai_output"):
        setattr(win, name, getattr(mw_mod.MainWindow, name).__get__(win))
    win._is_task_tool_summary = mw_mod.MainWindow._is_task_tool_summary
    win._ctx = ctx
    return win

win = _make_win()
ctx = win._ctx
target = ctx.output_target

# 4.1 tool_diff → append_action_diff（路由到 display_target）
win._handle_ai_output(ctx, diff, "tool_diff(t_1)")
assert target.calls and target.calls[0][0] == "diff", target.calls
assert target.calls[0][1] == "t_1"

# 4.2 thinking → 引用块 markdown
target.calls.clear()
win._handle_ai_output(ctx, "\n💭 先看一下现状。\n\n再动手。\n", "thinking")
md_text = target.calls[0][1]
assert "> 💭 先看一下现状。" in md_text and "> 再动手。" in md_text, repr(md_text)
assert all(ln.startswith("> ") or ln == ">" for ln in md_text.splitlines() if ln.strip() or ln == ">"), repr(md_text)

# 4.3 assistant 普通文本原样（自定义目标 → 不持久化、不进 dock 页）
target.calls.clear()
assert ctx.ai_output.calls == []
win._handle_ai_output(ctx, "分析结果正文", "assistant")
assert target.calls[0][1] == "分析结果正文"
assert ctx.ai_output.calls == [], "自定义目标不应同时写入 dock AI 输出页"

print("[OK] _handle_ai_output 路由（tool_diff / thinking / assistant）")
print("\n=== ALL VERIFICATIONS PASSED ===")
