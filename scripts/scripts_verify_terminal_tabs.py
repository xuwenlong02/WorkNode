# -*- coding: utf-8 -*-
"""动态终端验证（ui/components/terminal_tabs.py + main_window 生命周期接线）。

形态（勿回退为「每类型一个 Dock」）：
  ① 单个「终端」Dock + TerminalTabs 标签页：默认 0 个终端（空状态为盖在
     页区上的**覆盖层**——不换走 QTabWidget，标签栏 + ➕ 恒在）；➕ 挂标签栏
     同行右侧（QTabWidget 右上角 corner widget，VSCode 式），菜单按宿主
     注入的类型重建、点选发 terminal_create_requested(key)；
  ② add_terminal 自动切新页 / remove_terminal 归零回空状态覆盖层 / 标签 ✕ 经
     tabCloseRequested 带 tid 发 terminal_close_requested（tabData 反查）；
  ③ MainWindow 接线（真方法嫁接在裸 QMainWindow 上，假 ctx + 配置快照，
     绝不建真 TerminalWidget/PTY）：_ensure_terminal_tabs 惰性 + 信号 partial
     固定 ctx；_create_terminal 的 tid 序号/同名后缀/项目目录对齐；
     _on_terminal_close_requested 的 stop→remove→pop→deleteLater；
     workspace 已关（_ws_alive False）忽略请求；
  ④ 源码漂移守卫：route_command_to_terminal/_ensure_terminal/_terminal_docks
     已删、单 Dock「终端」、activate_workspace 只换页不建终端。

环境：offscreen QtWidgets（TerminalTabs 纯 QtWidgets 零 WebEngine），
绝不 processEvents。
"""
import os
import sys
from functools import partial
from types import SimpleNamespace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

PASSED = 0
FAILED = 0


def check(label, cond, detail=""):
    global PASSED, FAILED
    if cond:
        PASSED += 1
        print(f"[OK] {label}")
    else:
        FAILED += 1
        print(f"[FAIL] {label} {detail}")


def main() -> int:
    from PyQt6.QtCore import Qt
    from PyQt6.QtWidgets import QApplication, QMainWindow, QStackedWidget, QWidget

    import ui.main_window as mw_mod
    import ui.terminal_widget as terminal_mod
    from ui.components.terminal_tabs import TerminalTabs
    from ui.main_window import MainWindow

    app = QApplication([])

    # ══════════════════ 1. TerminalTabs 纯 UI ══════════════════
    tabs = TerminalTabs()

    check("1a 初始 0 终端 + 空状态覆盖层为显示态",
          tabs.count() == 0 and tabs.current_tid() == ""
          and not tabs._empty_label.isHidden())

    # ➕ 挂标签栏同行右侧（corner widget，VSCode 式）——0 个终端时标签栏
    # 不收起，➕ 恒可见（旧的「顶层独立一行」已废；旧的 QStackedWidget 换页
    # 会把标签栏连同 ➕ 一起翻走，那正是当初被迫加独立一行的根因）
    tabs.resize(400, 300)
    tabs.show()
    _pos = tabs._plus_btn.mapTo(tabs, tabs._plus_btn.rect().topLeft())
    _bar_h = tabs._tabs.tabBar().height()
    check("1a2 ➕ 在标签栏同行右侧（corner，空状态标签行 + ➕ 仍可见）",
          tabs._tabs.cornerWidget(Qt.Corner.TopRightCorner) is tabs._plus_btn
          and tabs._tabs.tabBar().isVisible()
          and tabs._plus_btn.isVisible() and tabs._plus_btn.height() > 0
          and _pos.y() < _bar_h and _pos.x() > tabs.width() - 80,
          f"pos={_pos.x()},{_pos.y()} barH={_bar_h} "
          f"vis={tabs._plus_btn.isVisible()} h={tabs._plus_btn.height()}")
    _epos = tabs._empty_label.mapTo(tabs, tabs._empty_label.rect().topLeft())
    check("1a3 空状态覆盖层可见且在标签行下方（不盖 ➕）",
          tabs._empty_label.isVisible()
          and _epos.y() >= _bar_h - 1 and tabs._empty_label.height() > 0,
          f"pos={_epos.x()},{_epos.y()} barH={_bar_h} "
          f"h={tabs._empty_label.height()}")

    # ➕ 菜单重建与触发
    created = []
    tabs.terminal_create_requested.connect(lambda k: created.append(k))
    tabs.set_available_types([("gitbash", "Git Bash"), ("powershell", "PowerShell")])
    tabs._plus_btn.menu().aboutToShow.emit()          # 触发重建（对齐真实弹出）
    actions = tabs._plus_btn.menu().actions()
    check("1b ➕ 菜单按注入类型重建",
          [a.text() for a in actions] == ["Git Bash", "PowerShell", "", "重新检测终端", "自定义终端…"],
          [a.text() for a in actions])
    actions[0].trigger()
    check("1c 点选菜单项 → terminal_create_requested(key)",
          created == ["gitbash"], created)
    tabs.set_available_types([("wsl", "WSL")])
    tabs._plus_btn.menu().aboutToShow.emit()
    check("1d 类型更新后重建跟随",
          [a.text() for a in tabs._plus_btn.menu().actions()] == ["WSL", "", "重新检测终端", "自定义终端…"])

    # add / remove / 关标签信号
    closed = []
    tabs.terminal_close_requested.connect(lambda t: closed.append(t))
    w1, w2, w3 = QWidget(), QWidget(), QWidget()
    tabs.add_terminal("gitbash-1", w1, "Git Bash")
    tabs.add_terminal("gitbash-2", w2, "Git Bash 2")
    tabs.add_terminal("powershell-3", w3, "PowerShell")
    check("1e add ×3 计数 + 自动切最新（覆盖层隐藏）",
          tabs.count() == 3 and tabs.current_tid() == "powershell-3"
          and tabs._empty_label.isHidden())
    check("1f tabData 往返（has_terminal）",
          tabs.has_terminal("gitbash-2") and not tabs.has_terminal("wsl-9"))
    tabs._on_tab_close_requested(1)                   # 关中间标签（真实信号槽）
    check("1g 标签 ✕ 只发请求带 tid（摘标签由宿主做，tabData 反查）",
          closed == ["gitbash-2"] and tabs.count() == 3, closed)
    tabs.remove_terminal("gitbash-2")                 # 宿主停 PTY 后调它摘页
    tabs.remove_terminal("powershell-3")
    tabs.remove_terminal("gitbash-1")
    check("1h 移除归零回空状态覆盖层",
          tabs.count() == 0 and tabs._empty_label.isVisible()
          and tabs.current_tid() == "")
    tabs.remove_terminal("not-exist")                 # 未知 tid 无害
    check("1i 移除未知 tid 不抛错", tabs.count() == 0)
    del tabs

    # ══════════════════ 2. MainWindow 生命周期（方法嫁接 + 假件） ══════════════════

    class FakeTerminal(QWidget):
        """假终端：记录 stop/set_working_directory，绝不拉真 PTY。"""

        def __init__(self, *args, **kwargs):
            super().__init__()
            self.stopped = 0
            self.cwd = None
            self.deleted = False

        def stop(self):
            self.stopped += 1

        def set_working_directory(self, path):
            self.cwd = path

    class FakeEntry:
        """终端配置快照桩；生命周期验证不做实际系统发现。"""

        def __init__(self, key, name, available=True, aliases=()):
            self.key = key
            self.display_name = name
            self.aliases = list(aliases)
            self.program, self.args, self.family, self.env = key, [], "generic", {}
            self.check_available = (lambda: available) if available is not None else None
            self.build_widget = FakeTerminal

        def matches(self, terminal_type: str) -> bool:
            t = terminal_type.lower()
            return t == self.key.lower() or any(t == a.lower() for a in self.aliases)

    class FakeProject:
        local_path = "E:/proj/demo"

    class FakePanel:
        _project = FakeProject()

    class FakeCtx:
        def __init__(self, key="k1"):
            self.key = key
            self.lightweight = False
            self.terminals = {}
            self.terminal_tabs = None
            self.terminal_seq = 0
            self.panel = FakePanel()

    win = QMainWindow()
    win._terminal_stack = QStackedWidget()
    win._workspaces = {}
    win._active_key = "k1"
    win._terminal_discovered = True
    win._terminal_discovery_pending = False
    win._terminal_profiles = []
    win._refresh_terminal_profiles = lambda: None
    win._configure_terminal_profiles = lambda: None

    # 嫁接真实方法（MainWindow.__new__ 壳绕过 QMainWindow.__init__ 会崩 C++
    # 层；裸 QMainWindow + 方法直挂是仓库验证惯例）
    for name in ("_ws_alive", "_active_workspace", "_ensure_terminal_tabs",
                 "_terminal_types", "_create_terminal", "_on_terminal_create_requested",
                 "_on_terminal_close_requested"):
        setattr(win, name, getattr(MainWindow, name).__get__(win))

    # 假发现结果；系统发现本身由 test_terminal_profiles 覆盖。
    fake_registry = [FakeEntry("powershell", "PowerShell"),
                     FakeEntry("wsl", "WSL", available=False),
                     FakeEntry("gitbash", "Git Bash")]
    win._terminal_profiles = [entry for entry in fake_registry if entry.check_available()]
    orig_validate, orig_widget = mw_mod.validate_profile, mw_mod.TerminalWidget
    mw_mod.validate_profile = lambda profile: profile
    mw_mod.TerminalWidget = FakeTerminal

    try:
        ctx = FakeCtx()
        win._workspaces["k1"] = ctx

        # —— 2a 惰性创建 + 可用性过滤 + partial 固定 ctx ——
        t1 = win._ensure_terminal_tabs(ctx)
        check("2a 惰性建容器并挂 stack",
              ctx.terminal_tabs is t1
              and win._terminal_stack.indexOf(t1) >= 0)
        check("2b 二次调用复用同一实例", win._ensure_terminal_tabs(ctx) is t1)
        check("2c 仅把已发现的配置注入菜单",
              t1._available_types == [("powershell", "PowerShell"),
                                      ("gitbash", "Git Bash")],
              t1._available_types)

        # —— 2b ➕ 创建链 ——
        t1._plus_btn.menu().aboutToShow.emit()
        t1._plus_btn.menu().actions()[0].trigger()      # PowerShell
        t1._plus_btn.menu().aboutToShow.emit()
        t1._plus_btn.menu().actions()[1].trigger()      # Git Bash
        t1._plus_btn.menu().aboutToShow.emit()
        t1._plus_btn.menu().actions()[0].trigger()      # PowerShell 第 2 个
        check("2d tid 序号跨类型递增",
              sorted(ctx.terminals) == ["gitbash-2", "powershell-1", "powershell-3"]
              and ctx.terminal_seq == 3, sorted(ctx.terminals))
        labels = [t1._tabs.tabText(i) for i in range(t1._tabs.count())]
        check("2e 同类型第 2 个起标签加后缀",
              labels == ["PowerShell", "Git Bash", "PowerShell 2"], labels)
        check("2f 首建对齐项目目录",
              all(w.cwd == "E:/proj/demo" for w in ctx.terminals.values()))
        check("2g 创建后挂进标签页 + 当前指向最新",
              t1.count() == 3 and t1.current_tid() == "powershell-3")

        # —— 2c 未知类型 / workspace 已死 → 忽略 ——
        before = dict(ctx.terminals)
        win._on_terminal_create_requested(ctx, "nosuch")
        check("2h 未知类型不建", ctx.terminals == before)
        win._workspaces.pop("k1")
        win._on_terminal_create_requested(ctx, "powershell")
        check("2i workspace 已关（_ws_alive False）忽略创建",
              ctx.terminals == before)
        win._workspaces["k1"] = ctx

        # —— 2d 关闭链：stop → remove → pop → deleteLater ——
        victim = ctx.terminals["powershell-3"]
        win._on_terminal_close_requested(ctx, "powershell-3")
        check("2j 关闭 = 停 PTY + 摘标签 + 注销",
              victim.stopped == 1 and not ctx.terminals.get("powershell-3")
              and t1.count() == 2 and not t1.has_terminal("powershell-3"))
        check("2k 关闭后其它终端不受影响",
              sorted(ctx.terminals) == ["gitbash-2", "powershell-1"])
        win._on_terminal_close_requested(ctx, "ghost-tid")
        check("2l 关闭未知 tid 无害", t1.count() == 2)
    finally:
        mw_mod.validate_profile, mw_mod.TerminalWidget = orig_validate, orig_widget

    # ══════════════════ 3. 源码漂移守卫 ══════════════════
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    def read_src(rel):
        with open(os.path.join(root, rel), "r", encoding="utf-8") as f:
            return f.read()

    mw = read_src("ui/main_window.py")
    check("3a route_command_to_terminal/_ensure_terminal 已删",
          "route_command_to_terminal" not in mw and "def _ensure_terminal(" not in mw)
    check("3b 每类型一 Dock 的两 dict 已删",
          "_terminal_docks" not in mw and "_terminal_stacks" not in mw)
    check("3c 单 Dock「终端」", 'self._create_dock(\n            "终端"' in mw
          or '"终端"' in mw)
    check("3d 关闭链显式回收 WebEngine", "widget.deleteLater()" in mw)
    pw = read_src("ui/project_workspace.py")
    check("3e workspace 持 terminal_tabs/terminal_seq 字段",
          "self.terminal_tabs = None" in pw and "self.terminal_seq" in pw)
    check("3f 默认 0 个终端的语义注释", "默认 0" in pw)
    tt = read_src("ui/components/terminal_tabs.py")
    check("3g ➕ 挂 corner widget（独立顶行 / QStackedWidget 换页已废）",
          "setCornerWidget(self._plus_btn" in tt
          and "QStackedWidget(" not in tt and "top_row" not in tt)
    terminal_src = read_src("ui/terminal_widget.py")
    check("3h frontendReady 延迟启动 PTY（避开 WebChannel 同步回调重入）",
          "frontendReady.connect(self._schedule_pty_init)" in terminal_src
          and "QTimer.singleShot(0, self._run_scheduled_pty_init)" in terminal_src
          and "frontendReady.connect(self._init_pty)" not in terminal_src)
    check("3i 终端关闭后迟到的 frontendReady 不会重启 PTY",
          "self._accept_pty_start = False" in terminal_src
          and "if self._accept_pty_start:" in terminal_src)

    queued, starts = [], []
    original_timer = terminal_mod.QTimer
    terminal_mod.QTimer = SimpleNamespace(
        singleShot=lambda delay, callback: queued.append((delay, callback)))
    try:
        probe = SimpleNamespace(
            _accept_pty_start=True,
            _pty_start_pending=False,
            _pty=None,
            _init_pty=lambda: starts.append("started"),
        )
        probe._run_scheduled_pty_init = lambda: (
            terminal_mod.TerminalWidget._run_scheduled_pty_init(probe))
        terminal_mod.TerminalWidget._schedule_pty_init(probe)
        terminal_mod.TerminalWidget._schedule_pty_init(probe)
        check("3j frontendReady 回调内不直接启动，重复信号合并为一次排队",
              not starts and len(queued) == 1 and queued[0][0] == 0)
        queued.pop()[1]()
        check("3k 下一轮事件循环才启动 PTY", starts == ["started"])
        probe._accept_pty_start = False
        terminal_mod.TerminalWidget._schedule_pty_init(probe)
        check("3l stop 门控会丢弃迟到启动请求", not queued and len(starts) == 1)
    finally:
        terminal_mod.QTimer = original_timer

    print(f"\n=== terminal_tabs: {PASSED} passed, {FAILED} failed ===")
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
