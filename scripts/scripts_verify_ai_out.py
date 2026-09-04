"""验证 ai_out.md 持久化 + 输出路由逻辑（不实例化 QWebEngineView）。

多项目并行后 MainWindow 的输出槽首参是 ProjectWorkspace（ctx），本脚本
用 FakeCtx（镜像 workspace 接口）+ __new__ 绕过 __init__ 的 MainWindow 壳
验证路由：各 ctx 的 ai_out.md 隔离、output_target 路由、切换项目停 AI 调度。
"""
import io
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# ---------- 1. core/ai_output.py 纯逻辑单测 ----------
from core import ai_output

with tempfile.TemporaryDirectory() as tmp:
    proj = os.path.join(tmp, "projA")
    p = ai_output.ai_output_path(proj)
    assert p == os.path.join(proj, ".workbuddy", "ai_out.md"), p
    # 缺失文件读取返回空
    assert ai_output.read_ai_output(proj) == "", "缺失文件应返回空串"
    # 追加后读回
    ai_output.append_ai_output(proj, "## 分析过程\n")
    ai_output.append_ai_output(proj, "- 步骤1\n")
    assert ai_output.read_ai_output(proj) == "## 分析过程\n- 步骤1\n", "追加读回不一致"
    # 空文本不写入
    ai_output.append_ai_output(proj, "")
    assert ai_output.read_ai_output(proj) == "## 分析过程\n- 步骤1\n", "空文本不应写入"
    print("[OK] core/ai_output.py 单测通过")

# ---- 伪输出控件（记录调用）----
class FakeMDP:
    def __init__(self, name):
        self.name = name
        self.buffer = ""
        self.calls = []
    def set_markdown(self, t):
        self.calls.append(("set_markdown", t))
        self.buffer = t
    def append_markdown(self, t):
        self.calls.append(("append_markdown", t))
        self.buffer += t
    def append_action_placeholder(self, aid, summary):
        self.calls.append(("placeholder", aid, summary))
    def append_action_result(self, aid, content, summary="", is_error=False, expanded=False):
        self.calls.append(("result", aid, content, is_error))
    def append_ask_user(self, qid, payload):
        self.calls.append(("ask_user", qid, payload))
    def update_task_list(self, items):
        self.calls.append(("task_list", items))


class FakeCtx:
    """镜像 ProjectWorkspace 的对外接口（display_target/begin_run 等）。"""
    def __init__(self, key, mdp, active_win=None):
        self.key = key
        self.panel = None
        self.lightweight = False
        self.ai_output = mdp
        self.output_target = None
        self.ai_out_project_dir = None
        self.ai_output_shown = False
        self.task_tool_ids = set()
        self.last_system_line = ""
        self.last_system_ts = {}
        self.ai_result_parts = []
        self.ai_on_result = None
        self.ai_on_usage = None
    def begin_run(self, output_widget=None, on_result=None, on_usage=None):
        self.ai_result_parts = []
        self.output_target = output_widget
        self.ai_on_result = on_result
        self.ai_on_usage = on_usage
        self.last_system_line = ""
        self.last_system_ts = {}
    def display_target(self):
        return self.output_target or self.ai_output


def make_main_window():
    """绕过 __init__，手工拼一个带 workspace 的 MainWindow 逻辑壳子。"""
    import ui.main_window as mw_mod
    win = mw_mod.MainWindow.__new__(mw_mod.MainWindow)
    ctx = FakeCtx("_default", FakeMDP("dock"))
    win._workspaces = {"_default": ctx}
    win._active_key = "_default"
    win._pending_permission_meta = {}
    win.dock_ai_output = type("Dock", (), {"raise_": lambda s: None})()
    # 依赖的方法（ctx 首参版）
    for name in (
        "_ws_alive", "_active_workspace", "_display_ai",
        "_append_ai_output_ctx", "append_ai_output",
        "_handle_ai_output", "_bind_workspace_project",
    ):
        setattr(win, name, getattr(mw_mod.MainWindow, name).__get__(win))
    return win, ctx


# ---------- 2. _bind_workspace_project 装载项目 ai_out.md ----------
with tempfile.TemporaryDirectory() as tmp:
    proj = os.path.join(tmp, "projB")
    ai_output.append_ai_output(proj, "# 已有记录\n")
    win, ctx = make_main_window()
    win._bind_workspace_project(ctx, proj)
    assert ctx.ai_out_project_dir == proj, "ai_out_project_dir 未更新"
    assert ctx.ai_output.buffer == "# 已有记录\n", f"应加载已有记录，实际 {ctx.ai_output.buffer!r}"
    assert ctx.ai_output_shown is True, "ai_output_shown 应为 True（装载后不再抢 Dock）"

    # append_ai_output 持久化到当前项目文件
    win._append_ai_output_ctx(ctx, "\n=== 新的分析 ===\n")
    assert ai_output.read_ai_output(proj) == "# 已有记录\n\n=== 新的分析 ===\n", "持久化写入失败"
    assert ctx.ai_output.buffer == "# 已有记录\n\n=== 新的分析 ===\n", "预览 buffer 与文件不一致"

    # 空目录绑定：无项目（不持久化，仅清空展示）
    win._bind_workspace_project(ctx, "")
    assert ctx.ai_out_project_dir is None
    assert ctx.ai_output.buffer == "*暂无 AI 输出记录*"
    ctx.ai_output.buffer = ""
    win._append_ai_output_ctx(ctx, "无项目输出\n")
    assert ctx.ai_output.buffer == "无项目输出\n"

print("[OK] _bind_workspace_project / _append_ai_output_ctx 持久化逻辑通过")

# 2a. Phase 3 后 workspace 不再切项目（面板一 Tab 一项目），
# 绑定方法不再承担「切换时停 AI」——主窗口源码不得再含切换停止调度
import ui.main_window as _mw
_src = open(_mw.__file__, encoding="utf-8").read()
assert "_on_ws_project_loaded" not in _src, "过渡期的 _on_ws_project_loaded 应已删除"
assert "已切换项目" not in _src, "切换项目停止 AI 的提示文案应已删除（Tab 模型无切换）"
print("[OK] 过渡期切换停止逻辑已移除")

# ---------- 3. run_ai output_widget 路由 ----------
# 默认（None）→ 本 ctx 输出页；自定义 → skill 输出区，不持久化
win2, ctx2 = make_main_window()
with tempfile.TemporaryDirectory() as tmp:
    proj = os.path.join(tmp, "projC")
    win2._bind_workspace_project(ctx2, proj)
    skill_out = FakeMDP("skill")
    # 模拟 run_ai 的 begin_run 设置目标
    ctx2.begin_run(output_widget=skill_out)
    win2._handle_ai_output(ctx2, "一段流式文本", "assistant")
    assert skill_out.buffer == "一段流式文本", "自定义目标未收到流式输出"
    assert ctx2.ai_output.buffer == "*暂无 AI 输出记录*", "SKILL 输出不应进 dock"
    assert ai_output.read_ai_output(proj) == "", "SKILL 输出不应写入 ai_out.md"

    # 工具占位符/结果路由到自定义目标
    win2._handle_ai_output(ctx2, "🔧 Bash: ls", "tool_use(t_1)")
    assert ("placeholder", "t_1", "Bash: ls") in skill_out.calls, "占位符未路由到自定义目标"
    win2._handle_ai_output(ctx2, "✅ 成功\n内容", "tool_result(t_1)")
    assert ("result", "t_1", "内容", False) in skill_out.calls, "结果未路由到自定义目标"

    # 回到默认（None）→ 本 ctx 输出页，且持久化
    ctx2.begin_run()
    win2._handle_ai_output(ctx2, "开始工作的输出", "assistant")
    assert ctx2.ai_output.buffer == "*暂无 AI 输出记录*开始工作的输出", "默认目标应显示到本 ctx 输出页"
    assert ai_output.read_ai_output(proj) == "开始工作的输出", "默认目标应写入 ai_out.md"

print("[OK] run_ai output_widget 路由逻辑通过")

# ---------- 3a. 双 workspace 的 ai_out.md 隔离 ----------
with tempfile.TemporaryDirectory() as tmp:
    projA = os.path.join(tmp, "wsA")
    projB = os.path.join(tmp, "wsB")
    ai_output.append_ai_output(projA, "# A 的记录\n")
    ai_output.append_ai_output(projB, "# B 的记录\n")
    win4, ctxA = make_main_window()
    ctxB = FakeCtx("wsB", FakeMDP("dockB"))
    win4._workspaces["wsB"] = ctxB
    win4._bind_workspace_project(ctxA, projA)
    win4._bind_workspace_project(ctxB, projB)
    # 各自追加，互不污染对方文件
    win4._append_ai_output_ctx(ctxA, "A 的输出\n")
    win4._append_ai_output_ctx(ctxB, "B 的输出\n")
    assert ai_output.read_ai_output(projA) == "# A 的记录\nA 的输出\n", "A 文件被污染"
    assert ai_output.read_ai_output(projB) == "# B 的记录\nB 的输出\n", "B 文件被污染"
    assert ctxA.ai_output.buffer.endswith("A 的输出\n") and "B" not in ctxA.ai_output.buffer
    assert ctxB.ai_output.buffer.endswith("B 的输出\n") and "A 的输出" not in ctxB.ai_output.buffer

print("[OK] 双 workspace ai_out.md 隔离通过")

# ---------- 4. 输出 Dock 显隐规则（_on_menu_changed 逻辑） ----------
def fake_dock():
    d = type("Dock", (), {})()
    d._visible = None
    d.setVisible = lambda v: setattr(d, "_visible", v)
    d.raise_ = lambda: setattr(d, "_raised", True)
    return d

def make_menu_window():
    import ui.main_window as mw_mod
    win = mw_mod.MainWindow.__new__(mw_mod.MainWindow)
    win.project_picker = type("Picker", (), {"refresh": lambda s: None})()
    win._output_docks = [fake_dock() for _ in range(4)]
    win.dock_ai_output = win._output_docks[0]
    win._on_menu_changed = mw_mod.MainWindow._on_menu_changed.__get__(win)
    win.stacked_widget = type("SW", (), {"setCurrentIndex": lambda s, i: None,
                                         "currentWidget": lambda s: None,
                                         "count": lambda s: 99})()
    win.page_changed = type("PC", (), {"emit": lambda s, i: None})()
    win.menu_list = type("ML", (), {"count": lambda s: 5,
                                    "item": lambda s, i: type("I", (), {"setBackground": lambda s, c: None,
                                                                         "setForeground": lambda s, c: None})()})()
    return win

mw = make_menu_window()
mw._on_menu_changed(0)
assert all(d._visible is True for d in mw._output_docks), "开始工作界面应显示输出 Dock"
assert mw._output_docks[0]._raised, "开始工作应提升 AI 输出 Dock"
mw._on_menu_changed(2)
assert all(d._visible is False for d in mw._output_docks), "其它界面应隐藏输出 Dock"

print("[OK] 输出 Dock 显隐规则通过")
print("\n=== ALL VERIFICATIONS PASSED ===")
