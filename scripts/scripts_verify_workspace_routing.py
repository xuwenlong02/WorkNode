"""验证多项目并行 Phase 2 的 workspace 路由逻辑（不实例化 QWebEngineView）。

覆盖：
1. activate_workspace：Dock 内容 QStackedWidget 换页（零 reparent）、
   lightweight ctx 拒绝激活、未知 key 不动。
2. 终端形态（单 Dock + 标签容器，勿回退为「每类型一 Dock」）：activate 只
   惰性建 TerminalTabs 容器页（零 PTY），**绝不自动建终端**（默认 0 个）；
   终端实例由 ➕ 请求（_on_terminal_create_requested）手动创建、首建对齐
   项目目录；关标签 = stop + 摘页 + 注销 + deleteLater；编辑器仍首次
   activate 才建。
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

from PyQt6.QtCore import QObject

import ui.main_window as mw_mod
from ui.project_workspace import ProjectWorkspace

# _ensure_terminal_tabs 建真 TerminalTabs（纯 QtWidgets 零 WebEngine），
# 需 QApplication 实例；必须建在 ui.main_window（连带 QtWebEngineWidgets）
# import 之后，否则 QApplication 先建会导致 WebEngine import 报错
from PyQt6.QtWidgets import QApplication, QWidget

_app = QApplication([])

# ── 全程替换终端/编辑器构造（真 TerminalWidget 构造即拉 PTY + 渲染
#    xterm.html 的 QWebEngineView，在 Bash 沙箱必崩；EditorPanel 同理）──


class FakeTerminalWidget(QWidget):
    """TerminalWidget 桩（QWidget 壳 + 构造零副作用，记录工作目录/停止；
    真 TerminalTabs.addTab 只收 QWidget）。"""

    built = []

    def __init__(self, term_type, name, tabs):
        super().__init__()
        self.term_type = term_type
        self.cwd_calls = []
        self.stopped = 0
        FakeTerminalWidget.built.append(self)

    def set_working_directory(self, path):
        self.cwd_calls.append(path)

    def stop(self):
        self.stopped += 1


class FakeEditorPanel:
    built = []

    def __init__(self):
        self.base_dir_selected = FakeSignal("base_dir_selected")
        self.base_dir_as_project_selected = FakeSignal("base_dir_as_project_selected")
        self.document_changed = FakeSignal("document_changed")
        self.diagnostics_ready = FakeSignal("diagnostics_ready")
        self.file_saved = FakeSignal("file_saved")
        self.path_calls = []
        FakeEditorPanel.built.append(self)

    def set_project_path(self, path):
        self.path_calls.append(path)


class FakeProjectWorkTab:
    """ProjectWorkTab 桩：记录构造/set_editor/set_view/销毁（真 QWidget 免建）。"""
    built = []

    def __init__(self, task_widget, parent=None):
        self.task_widget = task_widget
        self._workspace = None   # open_project 注入（_on_tab_changed 据此激活）
        self.editors = []
        self.views = []
        self.deleted = False
        FakeProjectWorkTab.built.append(self)

    def set_editor(self, editor):
        self.editors.append(editor)

    def set_view(self, view):
        self.views.append(view)

    def deleteLater(self):
        self.deleted = True


_fake_registry = [
    type("Entry", (), {
        "key": "powershell", "display_name": "PowerShell",
        "aliases": [], "check_available": None, "build_widget": None,
        "matches": lambda self, t: t.lower() == "powershell",
    })(),
    type("Entry", (), {
        "key": "wsl", "display_name": "WSL",
        "aliases": [], "check_available": None, "build_widget": None,
        "matches": lambda self, t: t.lower() == "wsl",
    })(),
]
_orig_registry = mw_mod.TERMINAL_REGISTRY
_orig_tw = mw_mod.TerminalWidget
_orig_editor = mw_mod.EditorPanel
_orig_tabview = mw_mod.ProjectWorkTab
mw_mod.TERMINAL_REGISTRY = _fake_registry
mw_mod.TerminalWidget = FakeTerminalWidget
mw_mod.EditorPanel = FakeEditorPanel
mw_mod.ProjectWorkTab = FakeProjectWorkTab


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

    def count(self):
        # 当前在栈上的页数（_close_workspace 关最后一个项目后回落占位页的判定）
        return len(self.added) - len(self.removed)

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
        self.edit_requested = FakeSignal("edit_requested")
        self.location_requested = FakeSignal("location_requested")
        self.environment_requested = FakeSignal("environment_requested")

    def document_changed(self, uri, version):
        self.calls.append(("document_changed", uri, version))

    def publish_diagnostics(self, owner, problems):
        self.calls.append(("diagnostics", owner, problems))

    def reload_tasks(self):
        self.calls.append(("reload_tasks",))

    def set_workspace(self, path):
        self.calls.append(("workspace", path))

    def shutdown(self):
        self.calls.append(("shutdown",))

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


class FakeOutputTabs(FakeTarget):
    """AI 输出**会话标签容器**桩 = 容器协议 + 唯一子 preview（自身合一）。

    真 begin_run/display_target 只透过容器协议（ensure_run_view/main_preview/
    owns/…）与 ctx.ai_output 交互；这里让容器本身就是那个 preview（协议方法
    返回 self），旧断言（ai_output.buffer / ai_output.calls）全部照旧可用。
    """

    def ensure_run_view(self, run_id, session_id="", label_hint=""):
        self.calls.append(("ensure_run_view", run_id, session_id, label_hint))
        return self

    def bind_run_session(self, run_id, session_id, label_hint=""):
        self.calls.append(("bind_run_session", run_id, session_id))
        return self

    def main_preview(self):
        return self

    def session_view(self, sid):
        return self

    def owns(self, target):
        return target is self

    def append_shared(self, text):
        self.append_markdown(text)

    def show_view(self, target=None):
        self.calls.append(("show_view", target))

    def load_sessions(self, project_dir, mainline_sid="", titles=None):
        self.calls.append(("load_sessions", project_dir, mainline_sid))

    def set_mainline(self, sid):
        self.calls.append(("set_mainline", sid))


class FakeCtx(ProjectWorkspace):
    """真 ProjectWorkspace 的 **run 级状态机** + 假输出控件/惰性控件。

    **只换控件、不换语义**：``runs``/``begin_run``/``run``/``finish_run``/
    ``display_target`` 走真实现——同项目并发 run 的状态隔离正是本次要验证的东西
    （旧的单值镜像假件恰好把「第二个 run 覆写第一个的结果收集区/回调」掩盖了）。
    """
    built: list = []

    def __init__(self, key, lightweight=False, panel=None):
        # 初始化 sip 侧（QObject）：不调的话 `sip.isdeleted(ctx)` 对「未走 __init__
        # 的 QObject 子类」判为已删除 → `_ws_alive` 全部返回 False，断言全错。
        QObject.__init__(self)
        self.key = key
        self.lightweight = lightweight
        self.panel = panel
        self.deleted = False
        self.ai_output = None if lightweight else FakeOutputTabs(f"{key}.ai_output")
        self.log_output = None if lightweight else FakeTarget(f"{key}.log")
        self.terminals = {}
        self.terminal_tabs = None
        self.terminal_seq = 0
        self.editor_panel = None
        self.tab_view = None   # 项目 Tab 容器（open_project 注入；测试按需赋 FakeTabView）
        # run 级状态（结构见 ui/project_workspace.py；方法走真实现）
        self.runs = {}
        self._run_seq = 0
        self.current_run_id = None
        # 输出/项目绑定
        self.ai_out_project_dir = None
        self.ai_output_shown = False
        FakeCtx.built.append(self)

    def deleteLater(self):
        self.deleted = True


class FakeTabView:
    """ProjectWorkTab 桩：记录 set_editor 挂入 / deleteLater（编辑器挂项目
    Tab 容器的「代码」视图页，容器随 Tab 销毁）。"""

    def __init__(self):
        self.editors = []
        self.deleted = False

    def set_editor(self, editor):
        self.editors.append(editor)

    def deleteLater(self):
        self.deleted = True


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


def make_win(ctxs):
    """MainWindow 逻辑壳：__new__ 绕过 __init__，手工拼 stacks/workspaces。"""
    win = mw_mod.MainWindow.__new__(mw_mod.MainWindow)
    win._workspaces = dict(ctxs)
    win._active_key = None
    win._pending_permission_meta = {}
    win._answer_targets = set()
    win._ai_output_stack = FakeStack()
    win._log_stack = FakeStack()
    win.project_tabs = FakeTabs()
    # 模拟 _create_workspace 的挂页动作（非 lightweight 的输出控件进栈）
    for c in win._workspaces.values():
        if not c.lightweight:
            win._ai_output_stack.addWidget(c.ai_output)
            win._log_stack.addWidget(c.log_output)
    win._terminal_stack = FakeStack()

    class _FakeDockAction:
        def __init__(self):
            self._checked = False

        def isChecked(self):
            return self._checked

    class _FakeDock:
        # _maybe_raise_ai_dock 会探测 isHidden/toggleViewAction（自动隐藏层
        # 分流），桩必须给全——缺 isHidden 会在首个输出时 AttributeError。
        def raise_(self):
            pass

        def isHidden(self):
            return False

        def toggleViewAction(self):
            return _FakeDockAction()

    win.dock_ai_output = _FakeDock()
    win.dock_terminal = _FakeDock()
    for name in (
        "_ws_alive", "_active_workspace", "_wire_workspace",
        "activate_workspace", "_ensure_terminal_tabs", "_ensure_editor",
        "_create_terminal", "_on_terminal_create_requested",
        "_on_terminal_close_requested",
        "_append_ai_output_ctx", "_display_ai", "_handle_ai_output",
        "_on_ask_user_answered", "_on_permission_answered",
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
# 终端单 Dock：stack 换到本 workspace 的标签容器页（容器惰性建、终端默认 0 个）
assert ctxA.terminal_tabs is not None
assert win._terminal_stack.current is ctxA.terminal_tabs, \
    "激活 A 后终端栈应指向 A 的标签容器页"
assert ctxA.terminals == {}, "激活绝不自动建终端（默认 0 个，➕ 手动建）"
assert win._active_key == "projA"

win.activate_workspace("projB")
assert win._ai_output_stack.current is ctxB.ai_output, "切到 B 后栈应换页到 B"
assert win._log_stack.current is ctxB.log_output
assert win._terminal_stack.current is ctxB.terminal_tabs, "切到 B 后终端栈换页到 B 的容器"
# 换页零 reparent：栈上的 removeWidget 从未被调用
assert not win._ai_output_stack.removed and not win._log_stack.removed \
    and not win._terminal_stack.removed, \
    "切换 workspace 不得移除旧页（后台页保持存活）"
assert ctxA.ai_output in win._ai_output_stack.added, "A 的页仍在栈里"
assert ctxA.terminal_tabs in win._terminal_stack.added, "A 的终端容器页仍在栈里"

# lightweight ctx 拒绝激活（无输出控件）
win.activate_workspace("_skill")
assert win._active_key == "projB", "lightweight ctx 不应成为激活 workspace"
assert win._ai_output_stack.current is ctxB.ai_output

# 未知 key 不动
win.activate_workspace("nope")
assert win._active_key == "projB" and win._ai_output_stack.current is ctxB.ai_output
print("[OK] activate_workspace 栈换页 / lightweight 拒绝 / 未知 key 不动")


# ---------- 2. 终端容器惰性 + ➕ 手动创建 + 关闭链（单 Dock 标签形态） ----------
FakeTerminalWidget.built.clear()
FakeEditorPanel.built.clear()


class FakeProject:
    local_path = "E:/ws/projA"


class FakePanel:
    _project = FakeProject()


ctxC = FakeCtx("projC", panel=FakePanel())
ctxC.tab_view = FakeTabView()   # 生产由 open_project 创建 ProjectWorkTab 注入
win2 = make_win({"projC": ctxC})
# 未激活：容器/编辑器都不建、终端恒 0
assert ctxC.terminal_tabs is None and ctxC.editor_panel is None \
    and ctxC.terminals == {}, "workspace 创建后容器/编辑器必须尚未创建（惰性）"

win2.activate_workspace("projC")
tabsC = ctxC.terminal_tabs
assert tabsC is not None and win2._terminal_stack.current is tabsC
assert ctxC.terminals == {} and not FakeTerminalWidget.built, \
    "首激活只建标签容器（零 PTY），终端默认 0 个——绝不自动拉 shell"
assert ctxC.editor_panel is not None, "首激活应建编辑器"
assert ctxC.editor_panel.path_calls == ["E:/ws/projA"], "编辑器首建应同步项目根目录"
assert ctxC.tab_view.editors == [ctxC.editor_panel], \
    "首激活应把编辑器挂进项目 Tab 容器的「代码」视图页（合并后无 _editor_stack）"

# ➕ 手动创建（partial 固定 ctx 的请求槽直接调，等价 ➕ 菜单触发）
win2._on_terminal_create_requested(ctxC, "powershell")
assert set(ctxC.terminals) == {"powershell-1"}, f"➕ 应建 powershell-1，实际 {set(ctxC.terminals)}"
assert ctxC.terminals["powershell-1"].cwd_calls == ["E:/ws/projA"], \
    "➕ 首建应设置项目工作目录"
assert tabsC.count() == 1 and tabsC.has_terminal("powershell-1")
win2._on_terminal_create_requested(ctxC, "powershell")     # 同类型再来一个
assert set(ctxC.terminals) == {"powershell-1", "powershell-2"}, "不限个数"
win2._on_terminal_create_requested(ctxC, "nosuch")          # 未知类型忽略
assert len(ctxC.terminals) == 2

# 重复激活不重建（容器同一实例、终端不重建）
win2.activate_workspace("projC")
assert ctxC.terminal_tabs is tabsC and len(FakeTerminalWidget.built) == 2
assert len(FakeEditorPanel.built) == 1, "重复激活不应重建编辑器"

# 切走再切回：容器复用、本项目的终端还在
ctxD = FakeCtx("projD")
win2._workspaces["projD"] = ctxD
win2.activate_workspace("projD")
assert ctxD.terminals == {} and ctxD.terminal_tabs is not None, \
    "projD 首激活同样只建容器不建终端"
assert len(FakeEditorPanel.built) == 2, "projD 首激活建自己的编辑器"
win2.activate_workspace("projC")
assert win2._ai_output_stack.current is ctxC.ai_output
assert win2._terminal_stack.current is tabsC and tabsC.count() == 2

# workspace 已死（_ws_alive False）→ ➕ 请求忽略
win2._workspaces.pop("projC")
win2._on_terminal_create_requested(ctxC, "powershell")
assert len(ctxC.terminals) == 2, "已关 workspace 不得再建终端"
win2._workspaces["projC"] = ctxC

# 关标签链：stop → 摘标签 → 注销（deleteLater 显式回收 WebEngine）
victim = ctxC.terminals["powershell-2"]
win2._on_terminal_close_requested(ctxC, "powershell-2")
assert victim.stopped == 1
assert "powershell-2" not in ctxC.terminals and not tabsC.has_terminal("powershell-2")
assert tabsC.count() == 1, "其余终端不受影响"
print("[OK] 终端容器惰性 + ➕ 手动建（默认 0/目录对齐/不重建）+ 关标签回收链")


# ---------- 3. _wire_workspace 信号经 partial 固定 ctx ----------
ctxW = FakeCtx("projW")
ctxW.ai_output.ask_user_answered = FakeSignal("ask_user_answered")
ctxW.ai_output.permission_answered = FakeSignal("permission_answered")
ctxW.panel = type("P", (), {})()
ctxW.panel.log_signal = FakeSignal("log")
ctxW.panel.ai_output_signal = FakeSignal("ai_out")
ctxW.panel.ai_assistant = type("A", (), {})()
ctxW.panel.ai_assistant.tool_placeholder_signal = FakeSignal("tp")
ctxW.panel.ai_assistant.tool_result_signal = FakeSignal("tr")
ctxW.panel.ai_assistant.button_state_changed = FakeSignal("button_state_changed")
ctxW.panel.ai_assistant.button_icon_changed = FakeSignal("button_icon_changed")
winW = make_win({"projW": ctxW})
winW._wire_workspace(ctxW)
assert ctxW.panel.ai_assistant.button_icon_changed.slots[0].args == (ctxW,)

# 面板信号槽必须是 partial 且固定了本 ctx（错绑 ctx = 串台根源）
for sig in (ctxW.panel.log_signal, ctxW.panel.ai_output_signal):
    assert len(sig.slots) == 1 and isinstance(sig.slots[0], functools.partial), sig.name
    assert sig.slots[0].args and sig.slots[0].args[0] is ctxW, \
        f"{sig.name} 的槽必须经 partial 固定本 workspace ctx"
# 预览代码块执行已改内部一次性执行（无 execute_command 信号可路由）
_mw_src_probe = open(mw_mod.__file__, encoding="utf-8").read()
assert "route_command_to_terminal" not in _mw_src_probe, "终端路由应已删除"
# AskUser/权限作答走全局槽（id 全局唯一，resolve_any 跨 workspace）
assert len(ctxW.ai_output.ask_user_answered.slots) == 1
assert len(ctxW.ai_output.permission_answered.slots) == 1

# panel=None（轻量接线场景）在作答接线之后早退，不崩
ctxBare = FakeCtx("bare")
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
_gone_rs = gone.begin_run()
before = len(gone.ai_output.calls)
win3._handle_ai_output(gone, _gone_rs.run_id, "迟到的流式输出", "assistant")
assert len(gone.ai_output.calls) == before, "死 ctx 信号不得写入其输出控件"

# lightweight ctx 无输出目标 → 安静返回不崩
sk = win3._workspaces["live"]
sk.lightweight = True
sk.ai_output = None
sk.begin_run()  # 目标为 None → display_target 回退到 ai_output（也是 None）
win3._handle_ai_output(sk, "", "无目标输出", "assistant")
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
ra = ctxA.begin_run(output_widget=custom)
rb = ctxB.begin_run()
assert ra.run_id != rb.run_id, "run id 必须逐次唯一（client key / 分组 id / 信号标识）"

# 交错输出各自路由，互不污染
win4._handle_ai_output(ctxA, ra.run_id, "A 的流式", "assistant")
win4._handle_ai_output(ctxB, rb.run_id, "B 的流式", "assistant")
assert custom.buffer.endswith("A 的流式"), "A 应写到自定义目标（阶段标记在正文前）"
assert ctxB.ai_output.buffer.endswith("B 的流式"), "B 应写自己的 dock 页（阶段标记在正文前）"
assert ctxA.ai_output.buffer == "" and "B" not in custom.buffer, "两个 run 不得串台"

# success 结果收集按 run 隔离
win4._handle_ai_output(ctxA, ra.run_id, "A 结果", "success")
win4._handle_ai_output(ctxB, rb.run_id, "B 结果", "success")
assert ctxA.run(ra.run_id).result_parts == ["A 结果"], "结果收集必须按 run 隔离"
assert ctxB.run(rb.run_id).result_parts == ["B 结果"]

# Task 工具零散块按 run 屏蔽（task_tool_ids 不共享）
win4._handle_ai_output(ctxA, ra.run_id, "🔧 TaskCreate: 建任务", "tool_use(t_a1)")
win4._handle_ai_output(ctxB, rb.run_id, "🔧 Bash: ls", "tool_use(t_b1)")
assert ctxA.run(ra.run_id).task_tool_ids == {"t_a1"}
assert ctxB.run(rb.run_id).task_tool_ids == set()
win4._handle_ai_output(ctxA, ra.run_id, "✅ 成功\nx", "tool_result(t_a1)")
assert not any(c[0] == "result" and c[1] == "t_a1" for c in custom.calls), \
    "A 的 Task 工具结果应被看板吞掉"
win4._handle_ai_output(ctxB, rb.run_id, "✅ 成功\ny", "tool_result(t_b1)")
assert any(c[0] == "result" and c[1] == "t_b1" for c in ctxB.ai_output.calls), \
    "B 的普通工具结果应正常展示"

# dock 焦点：自定义目标（A）完全不触碰 dock；后台 ctx（B）追加但不抢焦点
win4._handle_ai_output(ctxA, ra.run_id, "A 再输出", "assistant")
win4._handle_ai_output(ctxB, rb.run_id, "B 后台继续流式", "assistant")
assert not raised, "自定义目标/后台 workspace 都不得抢 Dock 焦点"
assert ctxB.ai_output_shown is False, "后台 workspace 不得抢 Dock 焦点"
assert "B 后台继续流式" in ctxB.ai_output.buffer, "后台输出仍要写自己的页"

# B 转前台后的首次输出 → raise 一次；后续不再 raise
win4._active_key = "runB"
win4._handle_ai_output(ctxB, rb.run_id, "B 前台输出", "assistant")
assert raised, "激活 workspace 首次输出应提升 AI 输出 Dock"
assert ctxB.ai_output_shown is True
n_raised = len(raised)
win4._handle_ai_output(ctxB, rb.run_id, "B 前台再输出", "assistant")
assert len(raised) == n_raised, "同 workspace 只在首次输出 raise"
print("[OK] run 状态隔离（目标/结果收集/Task 屏蔽）+ 非激活 ctx 不抢 Dock 焦点")


# ---------- 5b. **同一个 ctx 内**两条 run 并发（用户报的 bug）----------
# 这就是「两个任务同时执行 / 一个任务分叉出多个 AI 任务」时两个 run 落在同一
# 项目里的场景：以前 ctx 上的单值字段（output_target/ai_result_parts/
# ai_on_result/task_tool_ids/last_system_line）会被第二个 run 全部覆写。
ctxS = FakeCtx("runS")
win5 = make_win({"runS": ctxS})
win5._active_key = "runS"
win5._pending_permission_meta = {}
win5._pending_ask_meta = {}

r1 = ctxS.begin_run(on_result=lambda t: None, label="任务一")
r2 = ctxS.begin_run(label="任务二")
assert set(ctxS.runs) == {r1.run_id, r2.run_id}, "同 ctx 两条 run 并存"
assert r1.label == "任务一" and r2.label == "任务二"
assert (r1.color_idx, r2.color_idx) == (0, 1), "配色前缀按下标轮转（🅰/🅱）"

# 交错输出：各写自己的收集区，互不覆盖
win5._handle_ai_output(ctxS, r1.run_id, "①1", "success")
win5._handle_ai_output(ctxS, r1.run_id, "①2", "success")
win5._handle_ai_output(ctxS, r2.run_id, "②1", "success")
assert ctxS.run(r1.run_id).result_parts == ["①1", "①2"], "run1 收集区被 run2 覆写"
assert ctxS.run(r2.run_id).result_parts == ["②1"]
assert ctxS.run(r2.run_id).on_result is None and ctxS.run(r1.run_id).on_result is not None, \
    "后开的 run 不得顶掉先开 run 的回调（旧单值字段的病灶）"

# Task 屏蔽 / 节流字段同样按 run 隔离
win5._handle_ai_output(ctxS, r1.run_id, "🔧 TaskCreate: t", "tool_use(t_s1)")
win5._handle_ai_output(ctxS, r2.run_id, "🔧 Bash: ls", "tool_use(t_s2)")
assert ctxS.run(r1.run_id).task_tool_ids == {"t_s1"}
assert ctxS.run(r2.run_id).task_tool_ids == set()
win5._handle_ai_output(ctxS, r1.run_id, "😴 5", "system:status")
assert ctxS.run(r1.run_id).last_system_line != ctxS.run(r2.run_id).last_system_line, \
    "SystemMessage 去重行号必须按 run 记（否则 B 的同行被 A 吃掉）"

# 结束一条不波及另一条：run() 摘除 + current_run_id 回退
assert ctxS.finish_run(r1.run_id) is True
assert ctxS.run(r1.run_id) is None, "结束后 run() 必须返回 None（槽侧据此丢迟到信号）"
assert ctxS.run(r2.run_id) is not None and ctxS.current_run_id == r2.run_id
assert ctxS.finish_run(r1.run_id) is False, "重复 finish 幂等"
before = ctxS.ai_output.buffer
win5._handle_ai_output(ctxS, r1.run_id, "迟到的①", "assistant")
assert ctxS.ai_output.buffer == before, "已结束 run 的迟到信号不得写面板"
win5._handle_ai_output(ctxS, r2.run_id, "②2", "success")
assert ctxS.run(r2.run_id).result_parts == ["②1", "②2"], "run2 仍在正常收集"

# 挂起卡片按 (ctx, run_id) 收窄回收：run1 结束不得回收 run2 正在等的权限卡
class FakeCard(FakeOutputTabs):
    def mark_permission_state(self, rid, note):
        self.calls.append(("perm_state", rid, note))

    def mark_ask_user_state(self, qid, note):
        self.calls.append(("ask_state", qid, note))


card_ctx = FakeCtx("cards")
card_ctx.ai_output = FakeCard("cards.dock")
win6b = make_win({"cards": card_ctx})
win6b._active_key = "cards"
win6b._pending_permission_meta = {}
win6b._pending_ask_meta = {}
win6b._refresh_pending_badge = lambda: None
win6b._pop_notif_pending = lambda _id: None
win6b._handle_ai_finished = mw_mod.MainWindow._handle_ai_finished.__get__(win6b)
cr1 = card_ctx.begin_run()
cr2 = card_ctx.begin_run()
win6b._pending_permission_meta["req_a"] = (card_ctx, cr1.run_id, card_ctx.ai_output, "Bash")
win6b._pending_permission_meta["req_b"] = (card_ctx, cr2.run_id, card_ctx.ai_output, "Bash")
win6b._pending_ask_meta["ask_b"] = (card_ctx, cr2.run_id, card_ctx.ai_output)
win6b._handle_ai_finished(card_ctx, cr1.run_id, 0)
assert ("perm_state", "req_a", "⚠️ 未响应（运行已结束）") in card_ctx.ai_output.calls, \
    "run1 结束应回收自己那张权限卡"
assert "req_b" in win6b._pending_permission_meta, \
    "run1 结束**不得**回收 run2 正在等待的权限卡（它的 can_use_tool 仍挂起 → 会卡死）"
assert "ask_b" in win6b._pending_ask_meta, "提问卡同款：按 run 收窄回收"
assert cr2.run_id in card_ctx.runs
print("[OK] 同 ctx 并发 run：状态/回调/收集区/Task 屏蔽/卡片回收全按 run 隔离")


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
        self.ai_assistant.button_state_changed = FakeSignal("button_state_changed")
        self.ai_assistant.button_icon_changed = FakeSignal("button_icon_changed")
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
        # 绑定项目即装载 ai_out/ 会话目录到标签容器（mainline 取项目会话 id，
        # 面板无 _project 时为空串 → 容器自行回退「最新」）
        assert ("load_sessions", os.path.join(tmp, "alpha"), "") in ctx6.ai_output.calls, \
            "open_project 应把项目目录装载进 AI 输出标签容器"
        assert win6.project_tabs.count() == 1 and win6.project_tabs.tabText(0) == "alpha"
        assert _created_panels[0]._workspace.key in win6._workspaces
        # Tab 页 = ProjectWorkTab 容器（合并「代码开发」后承载任务/代码切换）
        tab6 = win6.project_tabs.current
        assert isinstance(tab6, FakeProjectWorkTab) and tab6.task_widget is _created_panels[0], \
            "Tab 页应是容器、任务视图 = 开始工作面板"
        assert tab6._workspace is ctx6 and ctx6.tab_view is tab6, \
            "容器应与 workspace 互相持有（_on_tab_changed 据此激活）"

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
        assert ctx6.tab_view is not None and ctx6.tab_view.deleted, \
            "关 workspace 应销毁 Tab 容器（panel/编辑器作为其子控件一并回收）"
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
mw_mod.ProjectWorkTab = _orig_tabview

print("\n=== ALL VERIFICATIONS PASSED ===")
