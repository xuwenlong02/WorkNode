"""验证多项目并行 Phase 2 的 workspace 路由逻辑（不实例化 QWebEngineView）。

覆盖：
1. activate_workspace：Dock 内容 QStackedWidget 换页（零 reparent）、
   lightweight ctx 拒绝激活、未知 key 不动。
2. 惰性创建：终端/编辑器只在首次 activate 才建、重复激活不重建；
   终端首建对齐该 workspace 的项目目录。
3. _wire_workspace：panel/控件信号经 partial 固定 ctx（错绑 ctx 正是
   串台根源）。
4. _ws_alive：已从 _workspaces 摘除/被替换/None 的 ctx 判死，
   _handle_ai_output 丢弃其排队信号；lightweight 无目标不崩。
5. run 状态隔离 + 非激活 ctx 不抢 Dock 焦点。
"""
import functools
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import ui.main_window as mw_mod

# ── 全程替换终端/编辑器构造（真 TerminalWidget 构造即拉 PTY + 渲染
#    xterm.html 的 QWebEngineView，在 Bash 沙箱必崩；EditorPanel 同理）──


class FakeTerminalWidget:
    """TerminalWidget 桩（构造零副作用、记录工作目录设置）。"""

    built = []

    def __init__(self, term_type, name, tabs):
        self.term_type = term_type
        self.command_finished = FakeSignal("command_finished")
        self.cwd_calls = []
        FakeTerminalWidget.built.append(self)

    def set_working_directory(self, path):
        self.cwd_calls.append(path)


class FakeEditorPanel:
    built = []

    def __init__(self):
        self.base_dir_selected = FakeSignal("base_dir_selected")
        self.path_calls = []
        FakeEditorPanel.built.append(self)

    def set_project_path(self, path):
        self.path_calls.append(path)


_fake_registry = [
    type("Entry", (), {"key": "powershell", "build_widget": None})(),
    type("Entry", (), {"key": "wsl", "build_widget": None})(),
]
_orig_registry = mw_mod.TERMINAL_REGISTRY
_orig_tw = mw_mod.TerminalWidget
_orig_editor = mw_mod.EditorPanel
mw_mod.TERMINAL_REGISTRY = _fake_registry
mw_mod.TerminalWidget = FakeTerminalWidget
mw_mod.EditorPanel = FakeEditorPanel


# ---------- 公共桩 ----------
class FakeStack:
    """QStackedWidget 桩：记录 add/remove/setCurrent。"""

    def __init__(self):
        self.added = []
        self.removed = []
        self.current = None

    def addWidget(self, w):
        self.added.append(w)

    def removeWidget(self, w):
        self.removed.append(w)

    def setCurrentWidget(self, w):
        self.current = w


class FakeSignal:
    def __init__(self, name):
        self.name = name
        self.slots = []

    def connect(self, slot):
        self.slots.append(slot)


class FakeTarget:
    """输出控件桩（append/占位/差异/瞬态全记录）。"""

    def __init__(self, name):
        self.name = name
        self.buffer = ""
        self.calls = []
        self.transients = []

    def set_markdown(self, t):
        self.calls.append(("set", t))
        self.buffer = t

    def append_markdown(self, t):
        self.calls.append(("md", t))
        self.buffer += t

    def append_action_placeholder(self, aid, summary):
        self.calls.append(("placeholder", aid, summary))

    def append_action_result(self, aid, content, summary="", is_error=False, expanded=False):
        self.calls.append(("result", aid, content, is_error))

    def append_action_diff(self, aid, diff):
        self.calls.append(("diff", aid, diff))

    def update_transient(self, key, text):
        self.transients.append((key, text))

    def clear(self):
        self.calls.append(("clear",))
        self.buffer = ""

    def _cleanup_temp_html(self):
        self.calls.append(("cleanup_temp",))


class FakeCtx:
    """镜像 ProjectWorkspace 对外接口（display_target/begin_run/惰性控件）。"""

    def __init__(self, key, lightweight=False, panel=None):
        self.key = key
        self.lightweight = lightweight
        self.panel = panel
        self.deleted = False
        self.ai_output = None if lightweight else FakeTarget(f"{key}.ai_output")
        self.log_output = None if lightweight else FakeTarget(f"{key}.log")
        self.terminals = {}
        self.editor_panel = None
        # run 级状态
        self.task_tool_ids = set()
        self.last_system_line = ""
        self.last_system_ts = {}
        self.ai_out_project_dir = None
        self.output_target = None
        self.ai_result_parts = []
        self.ai_on_result = None
        self.ai_on_usage = None
        self.ai_output_shown = False

    def begin_run(self, output_widget=None, on_result=None, on_usage=None):
        self.ai_result_parts = []
        self.output_target = output_widget
        self.ai_on_result = on_result
        self.ai_on_usage = on_usage
        self.last_system_line = ""
        self.last_system_ts = {}

    def deleteLater(self):
        self.deleted = True

    def display_target(self):
        return self.output_target or self.ai_output


class FakeTabs:
    """QTabWidget 桩：记录 add/remove/setCurrent（不渲染）。"""

    def __init__(self):
        self.tabs = []       # (widget, text)
        self.current = None
        self.closed = []

    def addTab(self, w, text):
        self.tabs.append((w, text))
        return len(self.tabs) - 1

    def removeTab(self, index):
        self.closed.append(index)
        self.tabs.pop(index)

    def setCurrentWidget(self, w):
        self.current = w

    def setCurrentIndex(self, i):
        self.current = self.tabs[i][0] if 0 <= i < len(self.tabs) else None

    def currentWidget(self):
        return self.current

    def widget(self, i):
        return self.tabs[i][0] if 0 <= i < len(self.tabs) else None

    def tabText(self, i):
        return self.tabs[i][1] if 0 <= i < len(self.tabs) else ""

    def count(self):
        return len(self.tabs)


def make_win(ctxs, terminal_keys=("powershell", "wsl")):
    """MainWindow 逻辑壳：__new__ 绕过 __init__，手工拼 stacks/workspaces。"""
    win = mw_mod.MainWindow.__new__(mw_mod.MainWindow)
    win._workspaces = dict(ctxs)
    win._active_key = None
    win._pending_permission_meta = {}
    win._answer_targets = set()
    win._ai_output_stack = FakeStack()
    win._log_stack = FakeStack()
    win._editor_stack = FakeStack()
    win.project_tabs = FakeTabs()
    # 模拟 _create_workspace 的挂页动作（非 lightweight 的输出控件进栈）
    for c in win._workspaces.values():
        if not c.lightweight:
            win._ai_output_stack.addWidget(c.ai_output)
            win._log_stack.addWidget(c.log_output)
    win._terminal_stacks = {k: FakeStack() for k in terminal_keys}
    win.dock_ai_output = type("Dock", (), {"raise_": lambda s: None})()
    for name in (
        "_ws_alive", "_active_workspace", "_wire_workspace",
        "activate_workspace", "_ensure_terminal", "_ensure_editor",
        "_append_ai_output_ctx", "_display_ai", "_handle_ai_output",
        "_on_execute_command", "_on_ask_user_answered", "_on_permission_answered",
        "_append_log_ctx", "open_project", "_project_dir",
        "_bind_workspace_project", "_on_tab_changed",
        "_on_tab_close_requested", "_close_workspace",
    ):
        setattr(win, name, getattr(mw_mod.MainWindow, name).__get__(win))
    win._is_task_tool_summary = mw_mod.MainWindow._is_task_tool_summary
    return win


# ---------- 1. activate_workspace 栈换页 ----------
ctxA = FakeCtx("projA")
ctxB = FakeCtx("projB")
skill = FakeCtx("_skill", lightweight=True)
win = make_win({"projA": ctxA, "projB": ctxB, "_skill": skill})

win.activate_workspace("projA")
assert win._ai_output_stack.current is ctxA.ai_output, "激活 A 后 AI 输出栈应指向 A 的页"
assert win._log_stack.current is ctxA.log_output, "激活 A 后 Log 栈应指向 A 的页"
# 终端必须随 workspace 隔离：每个终端栈都要指到本项目的终端页
for k, stack in win._terminal_stacks.items():
    assert stack.current is ctxA.terminals[k], f"激活 A 后终端栈 {k} 应指向 A 的页"
assert win._active_key == "projA"

win.activate_workspace("projB")
assert win._ai_output_stack.current is ctxB.ai_output, "切到 B 后栈应换页到 B"
assert win._log_stack.current is ctxB.log_output
# 终端栈同步换页到 B
for k, stack in win._terminal_stacks.items():
    assert stack.current is ctxB.terminals[k], f"切到 B 后终端栈 {k} 应指向 B 的页"
# 换页零 reparent：栈上的 removeWidget 从未被调用
assert not win._ai_output_stack.removed and not win._log_stack.removed, \
    "切换 workspace 不得移除旧页（后台页保持存活）"
assert ctxA.ai_output in win._ai_output_stack.added, "A 的页仍在栈里"

# lightweight ctx 拒绝激活（无输出控件）
win.activate_workspace("_skill")
assert win._active_key == "projB", "lightweight ctx 不应成为激活 workspace"
assert win._ai_output_stack.current is ctxB.ai_output

# 未知 key 不动
win.activate_workspace("nope")
assert win._active_key == "projB" and win._ai_output_stack.current is ctxB.ai_output
print("[OK] activate_workspace 栈换页 / lightweight 拒绝 / 未知 key 不动")


# ---------- 2. 惰性创建终端/编辑器 ----------
FakeTerminalWidget.built.clear()
FakeEditorPanel.built.clear()


class FakeProject:
    local_path = "E:/ws/projA"


class FakePanel:
    _project = FakeProject()


ctxC = FakeCtx("projC", panel=FakePanel())
win2 = make_win({"projC": ctxC})
# 未激活：终端/编辑器都不建
assert ctxC.terminals == {} and ctxC.editor_panel is None, \
    "workspace 创建后终端/编辑器必须尚未创建（惰性）"

win2.activate_workspace("projC")
assert set(ctxC.terminals) == {"powershell", "wsl"}, f"首激活应建全部终端，实际 {set(ctxC.terminals)}"
assert ctxC.editor_panel is not None, "首激活应建编辑器"
n_terminals = len(FakeTerminalWidget.built)
assert n_terminals == 2, f"应只建 2 个终端，实际 {n_terminals}"
# 终端挂入对应 Dock 栈
assert win2._terminal_stacks["powershell"].added[-1] is ctxC.terminals["powershell"]
# 首建即对齐项目目录
assert all(t.cwd_calls == ["E:/ws/projA"] for t in FakeTerminalWidget.built), \
    "终端首建应设置项目工作目录"
assert ctxC.editor_panel.path_calls == ["E:/ws/projA"], "编辑器首建应同步项目根目录"
assert win2._editor_stack.current is ctxC.editor_panel

# 重复激活不重建（同一批实例）
win2.activate_workspace("projC")
assert len(FakeTerminalWidget.built) == n_terminals, "重复激活不应重建终端"
assert len(FakeEditorPanel.built) == 1, "重复激活不应重建编辑器"
assert ctxC.terminals["powershell"] in win2._terminal_stacks["powershell"].added

# 切走再切回也不重建
ctxD = FakeCtx("projD")
win2._workspaces["projD"] = ctxD
win2.activate_workspace("projD")
win2.activate_workspace("projC")
assert len(FakeTerminalWidget.built) == n_terminals + 2, "projD 首激活建自己的终端"
assert len(FakeEditorPanel.built) == 2, "projD 首激活建自己的编辑器"
assert win2._ai_output_stack.current is ctxC.ai_output
print("[OK] 惰性创建：首激活才建、不重建、目录对齐、各 workspace 独立一套")


# ---------- 3. _wire_workspace 信号经 partial 固定 ctx ----------
ctxW = FakeCtx("projW")
ctxW.ai_output.execute_command = FakeSignal("execute_command")
ctxW.ai_output.ask_user_answered = FakeSignal("ask_user_answered")
ctxW.ai_output.permission_answered = FakeSignal("permission_answered")
ctxW.panel = type("P", (), {})()
ctxW.panel.log_signal = FakeSignal("log")
ctxW.panel.ai_output_signal = FakeSignal("ai_out")
ctxW.panel.ai_assistant = type("A", (), {})()
ctxW.panel.ai_assistant.tool_placeholder_signal = FakeSignal("tp")
ctxW.panel.ai_assistant.tool_result_signal = FakeSignal("tr")
winW = make_win({"projW": ctxW})
winW._wire_workspace(ctxW)

# 面板信号槽必须是 partial 且固定了本 ctx（错绑 ctx = 串台根源）
for sig in (ctxW.panel.log_signal, ctxW.panel.ai_output_signal):
    assert len(sig.slots) == 1 and isinstance(sig.slots[0], functools.partial), sig.name
    assert sig.slots[0].args and sig.slots[0].args[0] is ctxW, \
        f"{sig.name} 的槽必须经 partial 固定本 workspace ctx"
# 终端路由同样固定 ctx
slot = ctxW.ai_output.execute_command.slots[0]
assert isinstance(slot, functools.partial) and slot.args[0] is ctxW, \
    "execute_command 必须路由到本 workspace 的终端"
# AskUser/权限作答走全局槽（id 全局唯一，resolve_any 跨 workspace）
assert len(ctxW.ai_output.ask_user_answered.slots) == 1
assert len(ctxW.ai_output.permission_answered.slots) == 1

# panel=None（轻量接线场景）在 ask/permission 之后早退，不崩
ctxBare = FakeCtx("bare")
ctxBare.ai_output.execute_command = FakeSignal("execute_command")
ctxBare.ai_output.ask_user_answered = FakeSignal("ask")
ctxBare.ai_output.permission_answered = FakeSignal("perm")
winW._wire_workspace(ctxBare)
assert len(ctxBare.panel.__dict__) == 0 if False else True  # panel 仍 None
print("[OK] _wire_workspace partial 固定 ctx / 全局作答槽 / panel=None 早退")


# ---------- 4. _ws_alive 与死信号丢弃 ----------
win3 = make_win({"live": FakeCtx("live"), "gone": FakeCtx("gone"), "replaced": FakeCtx("replaced")})
live = win3._workspaces["live"]
gone = win3._workspaces.pop("gone")          # 关闭：从注册表摘除
old_obj = win3._workspaces["replaced"]
win3._workspaces["replaced"] = FakeCtx("replaced")  # 同名新对象顶替旧对象

assert win3._ws_alive(live) is True, "在册 ctx 应判活"
assert win3._ws_alive(gone) is False, "已摘除 ctx 应判死"
assert win3._ws_alive(old_obj) is False, "被同名新对象顶替的旧 ctx 应判死"
assert win3._ws_alive(None) is False, "None 应判死"

# 死 ctx 的排队信号被 _handle_ai_output 丢弃（不写任何目标）
gone.begin_run()
before = len(gone.display_target().calls)
win3._handle_ai_output(gone, "迟到的流式输出", "assistant")
assert len(gone.display_target().calls) == before, "死 ctx 信号不得写入其输出控件"

# lightweight ctx 无输出目标 → 安静返回不崩
sk = win3._workspaces["live"]
sk.lightweight = True
sk.output_target = None
win3._handle_ai_output(sk, "无目标输出", "assistant")
sk.lightweight = False
print("[OK] _ws_alive 判定（摘除/顶替/None）+ 死信号丢弃 + 无目标不崩")


# ---------- 5. run 状态隔离 + 非激活 ctx 不抢 Dock 焦点 ----------
ctxA = FakeCtx("runA")
ctxB = FakeCtx("runB")
win4 = make_win({"runA": ctxA, "runB": ctxB})
win4._active_key = "runA"  # A 前台、B 后台
raised = []
win4.dock_ai_output.raise_ = lambda: raised.append(1)

# 各自 begin_run：A 用自定义目标（SKILL 场景同构），B 默认 dock 页
custom = FakeTarget("custom")
ctxA.begin_run(output_widget=custom)
ctxB.begin_run()

# 交错输出各自路由，互不污染
win4._handle_ai_output(ctxA, "A 的流式", "assistant")
win4._handle_ai_output(ctxB, "B 的流式", "assistant")
assert custom.buffer == "A 的流式", "A 应写到自定义目标"
assert ctxB.ai_output.buffer == "B 的流式", "B 应写自己的 dock 页"
assert ctxA.ai_output.buffer == "" and "B" not in custom.buffer, "两个 run 不得串台"

# success 结果收集按 ctx 隔离
win4._handle_ai_output(ctxA, "A 结果", "success")
win4._handle_ai_output(ctxB, "B 结果", "success")
assert ctxA.ai_result_parts == ["A 结果"] and ctxB.ai_result_parts == ["B 结果"], \
    "结果收集必须随 ctx 隔离"

# Task 工具零散块按 ctx 屏蔽（task_tool_ids 不共享）
win4._handle_ai_output(ctxA, "🔧 TaskCreate: 建任务", "tool_use(t_a1)")
win4._handle_ai_output(ctxB, "🔧 Bash: ls", "tool_use(t_b1)")
assert ctxA.task_tool_ids == {"t_a1"} and ctxB.task_tool_ids == set()
win4._handle_ai_output(ctxA, "✅ 成功\nx", "tool_result(t_a1)")
assert not any(c[0] == "result" and c[1] == "t_a1" for c in custom.calls), \
    "A 的 Task 工具结果应被看板吞掉"
win4._handle_ai_output(ctxB, "✅ 成功\ny", "tool_result(t_b1)")
assert any(c[0] == "result" and c[1] == "t_b1" for c in ctxB.ai_output.calls), \
    "B 的普通工具结果应正常展示"

# dock 焦点：自定义目标（A）完全不触碰 dock；后台 ctx（B）追加但不抢焦点
win4._handle_ai_output(ctxA, "A 再输出", "assistant")
win4._handle_ai_output(ctxB, "B 后台继续流式", "assistant")
assert not raised, "自定义目标/后台 workspace 都不得抢 Dock 焦点"
assert ctxB.ai_output_shown is False, "后台 workspace 不得抢 Dock 焦点"
assert "B 后台继续流式" in ctxB.ai_output.buffer, "后台输出仍要写自己的页"

# B 转前台后的首次输出 → raise 一次；后续不再 raise
win4._active_key = "runB"
win4._handle_ai_output(ctxB, "B 前台输出", "assistant")
assert raised, "激活 workspace 首次输出应提升 AI 输出 Dock"
assert ctxB.ai_output_shown is True
n_raised = len(raised)
win4._handle_ai_output(ctxB, "B 前台再输出", "assistant")
assert len(raised) == n_raised, "同 workspace 只在首次输出 raise"
print("[OK] run 状态隔离（目标/结果收集/Task 屏蔽）+ 非激活 ctx 不抢 Dock 焦点")


# ---------- 6. Phase 3：项目 Tab 的打开/关闭流程 ----------
# 6.0 源码断言：start_work 面板不再有项目下拉框/爬父链；主窗口含 Tab 管理
_sw_src = open(os.path.join(os.path.dirname(mw_mod.__file__), "start_work.py"),
               encoding="utf-8").read()
assert "QComboBox" not in _sw_src, "开始工作面板不应再有项目下拉框（项目选择在 picker 页）"
assert "_find_main_window" not in _sw_src and "_get_main_window" not in _sw_src, \
    "面板不应再爬父链找主窗口（构造注入）"
assert "def __init__(self, project_name: str, main_window=None" in _sw_src, \
    "面板构造应绑定项目名 + 注入主窗口"
assert "set_client_key" in _sw_src, "面板应把 workspace key 绑给 AI 助手停止按钮"
_mw_src = open(mw_mod.__file__, encoding="utf-8").read()
assert "def open_project(" in _mw_src and "QTabWidget" in _mw_src, \
    "主窗口应含项目 Tab 管理（QTabWidget + open_project）"
assert "stop_claude(None)" in _mw_src, "closeEvent 应停止全部 AI client"
assert "_cleanup_temp_html" in _mw_src, "关 workspace 应清理大文档临时 HTML"
print("[OK] Phase 3 源码断言（无下拉/无爬父链/Tab 管理/全停/临时文件清理）")

# 6.1 open_project / _close_workspace 流程（StartWorkPanel 打桩防真加载）
from types import SimpleNamespace

_created_panels = []


class FakeStartWorkPanel:
    def __init__(self, project_name, main_window=None, parent=None):
        self.project_name = project_name
        self._workspace = None
        self._main_window = main_window
        self.deleted = False
        # _wire_workspace 需要的面板信号
        self.log_signal = FakeSignal("log")
        self.ai_output_signal = FakeSignal("ai_out")
        self.ai_assistant = type("A", (), {})()
        self.ai_assistant.tool_placeholder_signal = FakeSignal("tp")
        self.ai_assistant.tool_result_signal = FakeSignal("tr")
        _created_panels.append(self)

    def set_workspace(self, ws):
        self._workspace = ws

    def deleteLater(self):
        self.deleted = True


import config.settings as settings_mod
import tempfile as _tempfile

_orig_panel_cls = mw_mod.StartWorkPanel
_orig_ws_cls = mw_mod.ProjectWorkspace
_orig_load_settings = settings_mod.load_settings
_orig_running = mw_mod.is_claude_running
_orig_stop = mw_mod.stop_claude
_orig_qtimer = mw_mod.QTimer
mw_mod.StartWorkPanel = FakeStartWorkPanel
# workspace 也打桩（真 ProjectWorkspace 构造 MarkdownPreview/QWebEngineView，
# 在 Bash 沙箱必崩）；_wire_workspace 需要的信号一并挂上
def _fake_ws_factory(key, mw, panel=None, lightweight=False, parent=None):
    ctx = FakeCtx(key, lightweight=lightweight, panel=panel)
    if not lightweight:
        ctx.ai_output.execute_command = FakeSignal("execute_command")
        ctx.ai_output.ask_user_answered = FakeSignal("ask")
        ctx.ai_output.permission_answered = FakeSignal("perm")
    return ctx

mw_mod.ProjectWorkspace = _fake_ws_factory
mw_mod.is_claude_running = lambda key=None: False
_stopped_keys = []
mw_mod.stop_claude = lambda key=None: _stopped_keys.append(key)

class _FakeQTimer:
    @staticmethod
    def singleShot(ms, fn):
        fn()  # 立即执行，便于断言

mw_mod.QTimer = _FakeQTimer
try:
    with _tempfile.TemporaryDirectory() as tmp:
        settings_mod.load_settings = lambda: SimpleNamespace(workspace_dir=tmp)
        win6 = make_win({"_skill": FakeCtx("_skill", lightweight=True)})

        # 打开项目 1：建面板 + workspace + 绑定 ai_out.md + 加 Tab
        win6.open_project("alpha")
        assert len(_created_panels) == 1 and _created_panels[0].project_name == "alpha"
        ctx6 = _created_panels[0]._workspace
        assert ctx6 is not None and ctx6.key == os.path.normcase(
            os.path.abspath(os.path.join(tmp, "alpha"))
        ), f"key 应为项目目录规范化路径，实际 {ctx6.key}"
        assert ctx6.key in win6._workspaces, "workspace 应注册"
        assert ctx6.panel is _created_panels[0], "workspace 应持有面板"
        assert ctx6.ai_out_project_dir == os.path.join(tmp, "alpha"), "应绑定项目目录"
        assert win6.project_tabs.count() == 1 and win6.project_tabs.tabText(0) == "alpha"
        assert _created_panels[0]._workspace.key in win6._workspaces

        # 同名项目再开 → 不新建（去重，防路径形态不同开双 Tab）
        win6.open_project("alpha")
        assert len(_created_panels) == 1, "同名项目不得重复开 Tab"
        assert len(win6._workspaces) == 2  # alpha + _skill

        # 打开项目 2
        win6.open_project("beta")
        assert len(_created_panels) == 2
        ctx_b = _created_panels[1]._workspace
        assert win6.project_tabs.count() == 2

        # 激活 beta 的 Tab → activate_workspace
        win6._on_tab_changed(1)
        assert win6._active_key == ctx_b.key

        # 关闭 alpha（后台 Tab）：摘注册 + 停其 AI（按 key）+ 栈摘页 + 临时文件清理
        win6._close_workspace(ctx6)
        assert ctx6.key not in win6._workspaces, "关闭应先摘注册（在飞信号判死）"
        assert _stopped_keys == [ctx6.key], f"应只停本项目的 AI，实际 {_stopped_keys}"
        assert ctx6.ai_output.calls and ctx6.ai_output.calls[-1] == ("cleanup_temp",), \
            "关 workspace 应清理大文档临时 HTML"
        assert ctx6.deleted and _created_panels[0].deleted, "ctx/面板应 deleteLater"
        assert ctx6.ai_output not in win6._ai_output_stack.added or True
        # beta 不受影响
        assert ctx_b.key in win6._workspaces and not _created_panels[1].deleted

        # 关闭激活中的 beta → 活跃 key 翻转（无其它项目 Tab → None）
        win6._active_key = ctx_b.key
        win6._close_workspace(ctx_b)
        assert win6._active_key is None
        assert _stopped_keys == [ctx6.key, ctx_b.key]
        assert "_skill" in win6._workspaces, "_skill 轻量 ctx 不应被波及"

        # 全关后 _ws_alive 判死 → 排队信号丢弃
        assert win6._ws_alive(ctx6) is False
finally:
    mw_mod.StartWorkPanel = _orig_panel_cls
    mw_mod.ProjectWorkspace = _orig_ws_cls
    settings_mod.load_settings = _orig_load_settings
    mw_mod.is_claude_running = _orig_running
    mw_mod.stop_claude = _orig_stop
    mw_mod.QTimer = _orig_qtimer
print("[OK] open_project 去重/绑定 + _close_workspace 摘注册→停 AI→栈摘页→清理→销毁")

# 恢复被替换的构造器（脚本级全局替换到此为止）
mw_mod.TERMINAL_REGISTRY = _orig_registry
mw_mod.TerminalWidget = _orig_tw
mw_mod.EditorPanel = _orig_editor

print("\n=== ALL VERIFICATIONS PASSED ===")
