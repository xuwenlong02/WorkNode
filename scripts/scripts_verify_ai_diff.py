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
from ui.widgets import markdown_preview as mp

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
assert "color:#c0392b" in block, "删除行应红色"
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
from PyQt6.QtCore import QObject
from ui.project_workspace import ProjectWorkspace

class FakeTarget:
    def __init__(self):
        self.calls = []
    def append_action_diff(self, action_id, diff_text):
        self.calls.append(("diff", action_id, diff_text))
    def append_markdown(self, t):
        self.calls.append(("md", t))

class _FakeTabs(FakeTarget):
    """AI 输出会话标签容器桩（协议方法 + 唯一子 preview = 自身）。

    begin_run/display_target 走真实现，只调容器协议；owns 只认自身——
    自定义目标（FakeTarget）不属于容器，验证「skill 目标不进 dock 页/不落盘」。
    """

    def ensure_run_view(self, run_id, session_id="", label_hint=""):
        return self

    def bind_run_session(self, run_id, session_id, label_hint=""):
        return self

    def main_preview(self):
        return self

    def owns(self, target):
        return target is self

    def append_shared(self, text):
        self.append_markdown(text)

    def show_view(self, target=None):
        pass

    def load_sessions(self, project_dir, mainline_sid="", titles=None):
        pass


class _FakeCtx(ProjectWorkspace):
    """真 ProjectWorkspace 的 run 级状态机 + 假输出控件。

    **不写镜像假件**：同项目并发 run 的隔离（每 run 一份 target/收集区/
    task_tool_ids）正是本次改动要保证的东西，手抄一份单值字段的假 ctx 恰好会把
    「后开的 run 覆写先开 run 的 target」这个 bug 掩盖掉（旧的 _FakeCtx 就是如此）。
    不调 super().__init__()：真实现会实例化 QWebEngineView（Bash 沙箱必崩）。
    """

    def __init__(self):
        # 初始化 sip 侧（QObject），否则 sip.isdeleted(ctx) 判为已删除 → _ws_alive 恒假
        QObject.__init__(self)
        self.key = "_default"
        self.main_window = None
        self.panel = None
        self.lightweight = False
        self.output_target = FakeTarget()  # 自定义输出目标（SKILL 场景同构）
        self.ai_output = _FakeTabs()
        self.log_output = None
        self.terminals = {}
        self.editor_panel = None
        self.ai_out_project_dir = None
        self.ai_output_shown = False
        self.runs = {}
        self._run_seq = 0
        self.current_run_id = None


def _make_win():
    """MainWindow 壳 + FakeCtx（多项目并行后输出槽首参是 workspace ctx）。"""
    win = mw_mod.MainWindow.__new__(mw_mod.MainWindow)
    ctx = _FakeCtx()
    win._workspaces = {"_default": ctx}
    win._active_key = "_default"
    win._pending_permission_meta = {}
    win._pending_ask_meta = {}
    # 代码审阅卡元信息（tool_diff 分支的抑制判定读它；空 = 全走兜底渲染）
    win._code_change_meta = {}
    win.dock_ai_output = type("Dock", (), {"raise_": lambda s: None})()
    for name in ("_ws_alive", "_active_workspace", "_display_ai", "_take_run",
                 "_append_ai_output_ctx", "_handle_ai_output"):
        setattr(win, name, getattr(mw_mod.MainWindow, name).__get__(win))
    win._is_task_tool_summary = mw_mod.MainWindow._is_task_tool_summary
    win._ctx = ctx
    return win

win = _make_win()
ctx = win._ctx
target = ctx.output_target
# run 级状态（target 按 run 存）：槽侧据此路由，故先 begin_run 拿到 run_id
run_id = ctx.begin_run(output_widget=target).run_id


def _payloads(calls):
    """滤掉相位标记行（<!-- AI_PHASE:… --> 改道 _display_ai 的 'md' 条目）。"""
    return [c for c in calls if not (c[0] == "md" and "AI_PHASE:" in c[1])]


# 4.1 tool_diff → append_action_diff（路由到 display_target；先落 development 相位标记）
win._handle_ai_output(ctx, run_id, diff, "tool_diff(t_1)")
assert target.calls and target.calls[0] == ("md", "\n\n<!-- AI_PHASE:development -->\n\n"), target.calls
body = _payloads(target.calls)
assert body and body[0][0] == "diff", target.calls
assert body[0][1] == "t_1"

# 4.2 thinking → 引用块 markdown（analysis 相位标记先行）
target.calls.clear()
win._handle_ai_output(ctx, run_id, "\n💭 先看一下现状。\n\n再动手。\n", "thinking")
assert target.calls[0] == ("md", "\n\n<!-- AI_PHASE:analysis -->\n\n"), target.calls
md_text = _payloads(target.calls)[0][1]
assert "> 💭 先看一下现状。" in md_text and "> 再动手。" in md_text, repr(md_text)
assert all(ln.startswith("> ") or ln == ">" for ln in md_text.splitlines() if ln.strip() or ln == ">"), repr(md_text)

# 4.3 assistant 普通文本原样（自定义目标 → 不持久化、不进 dock 页）
target.calls.clear()
assert ctx.ai_output.calls == []
win._handle_ai_output(ctx, run_id, "分析结果正文", "assistant")
# 同相位复入会先落一行空归属切换（_display_ai("")），正文随后
assert _payloads(target.calls)[-1][1] == "分析结果正文"
assert ctx.ai_output.calls == [], "自定义目标不应同时写入 dock AI 输出页"

# 4.4 同 ctx 再开一条 run（普通 AI 按钮/另一条流水线）→ 带上自己的目标，
#     先开 run 的路由不被打乱（旧单值 output_target 会被后者覆写）
other = FakeTarget()
rid2 = ctx.begin_run(output_widget=other).run_id
win._handle_ai_output(ctx, run_id, "第一条 run 的后续输出", "assistant")
win._handle_ai_output(ctx, rid2, "第二条 run 的输出", "assistant")
assert _payloads(target.calls)[-1][1] == "第一条 run 的后续输出", "先开 run 的目标被后续 run 顶掉了"
assert _payloads(other.calls)[-1][1] == "第二条 run 的输出"
assert all(c[1] != "第二条 run 的输出" for c in target.calls), "两条 run 输出串台"

print("[OK] _handle_ai_output 路由（tool_diff / thinking / assistant）")
print("\n=== ALL VERIFICATIONS PASSED ===")
