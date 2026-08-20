"""验证 ai_out.md 持久化 + 输出路由逻辑（不实例化 QWebEngineView）。"""
import io
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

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

# ---- AI 输出目标（伪 MarkdownPreview，记录调用）----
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

# ---------- 2. 逻辑断言：输出 Dock 只在开始工作显示 ----------
def make_main_window():
    """绕过 __init__，手工拼一个 MainWindow 逻辑壳子。"""
    import ui.main_window as mw_mod
    win = mw_mod.MainWindow.__new__(mw_mod.MainWindow)

    win.ai_output = FakeMDP("dock")
    win.dock_ai_output = type("Dock", (), {"raise_": lambda s: None})()
    win._ai_out_project_dir = None
    win._ai_output_target = None
    win._ai_output_shown = False
    win._ai_result_parts = []
    win._task_tool_ids = set()
    win._last_system_line = ""
    win._ai_on_result = None
    win._ai_on_usage = None
    # 依赖的方法
    win._is_task_tool_summary = mw_mod.MainWindow._is_task_tool_summary
    win._display_ai = mw_mod.MainWindow._display_ai.__get__(win)
    win.append_ai_output = mw_mod.MainWindow.append_ai_output.__get__(win)
    win._on_project_loaded = mw_mod.MainWindow._on_project_loaded.__get__(win)
    win._handle_ai_output = mw_mod.MainWindow._handle_ai_output.__get__(win)
    return win

win = make_main_window()

# 3.1 _on_project_loaded 装载新项目 ai_out.md
with tempfile.TemporaryDirectory() as tmp:
    proj = os.path.join(tmp, "projB")
    ai_output.append_ai_output(proj, "# 已有记录\n")
    win._on_project_loaded(proj)
    assert win._ai_out_project_dir == proj, "ai_out_project_dir 未更新"
    assert win.ai_output.buffer == "# 已有记录\n", f"应加载已有记录，实际 {win.ai_output.buffer!r}"
    assert win._ai_output_shown is True, "_ai_output_shown 应为 True"

    # 3.2 append_ai_output 持久化到当前项目文件
    win.append_ai_output("\n=== 新的分析 ===\n")
    assert ai_output.read_ai_output(proj) == "# 已有记录\n\n=== 新的分析 ===\n", "持久化写入失败"
    assert win.ai_output.buffer == "# 已有记录\n\n=== 新的分析 ===\n", "预览 buffer 与文件不一致"

# 3.3 无项目时不持久化、正常显示
win._on_project_loaded("")
assert win._ai_out_project_dir is None
win.ai_output.buffer = ""
win.append_ai_output("无项目输出\n")
assert win.ai_output.buffer == "无项目输出\n"

print("[OK] _on_project_loaded / append_ai_output 持久化逻辑通过")

# ---------- 3. run_ai output_widget 路由 ----------
# 3.4 默认（None）→ dock；自定义 → skill_ai_output，不持久化
win2 = make_main_window()
with tempfile.TemporaryDirectory() as tmp:
    proj = os.path.join(tmp, "projC")
    win2._on_project_loaded(proj)
    skill_out = FakeMDP("skill")
    # 模拟 run_ai 开头设置目标
    win2._ai_output_target = skill_out
    win2._handle_ai_output("一段流式文本", "assistant")
    assert skill_out.buffer == "一段流式文本", "自定义目标未收到流式输出"
    assert win2.ai_output.buffer == "*暂无 AI 输出记录*", "SKILL 输出不应进 dock"
    assert ai_output.read_ai_output(proj) == "", "SKILL 输出不应写入 ai_out.md"

    # 3.5 工具占位符/结果路由到自定义目标
    win2._handle_ai_output("🔧 Bash: ls", "tool_use(t_1)")
    assert ("placeholder", "t_1", "Bash: ls") in skill_out.calls, "占位符未路由到自定义目标"
    win2._handle_ai_output("✅ 成功\n内容", "tool_result(t_1)")
    assert ("result", "t_1", "内容", False) in skill_out.calls, "结果未路由到自定义目标"

    # 3.6 回到默认（None）→ dock，且持久化
    win2._ai_output_target = None
    win2._handle_ai_output("开始工作的输出", "assistant")
    assert win2.ai_output.buffer == "*暂无 AI 输出记录*开始工作的输出", "默认目标应显示到 dock"
    assert ai_output.read_ai_output(proj) == "开始工作的输出", "默认目标应写入 ai_out.md"

print("[OK] run_ai output_widget 路由逻辑通过")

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
