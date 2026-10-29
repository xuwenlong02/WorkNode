# -*- coding: utf-8 -*-
"""输出 Dock 空闲自动隐藏验证（ui/main_window.py 第三显隐层）。

契约（勿回退）：
  ① 3 分钟空闲自动隐藏：`_OUTPUT_AUTO_HIDE_MS = 3*60*1000`，单发 QTimer；
     到点收起 AI 输出/Log/终端（`isHidden`），只动自动隐藏层——
     `_dock_visible_intent` 一字不改（不污染持久化的 dock_intent）。
  ② 「使用」的唯一判据 = 鼠标/焦点在输出 Dock 内（用户原话：AI 活动、
     AI 起跑不算使用、也不自动恢复——`run_ai` / `_maybe_raise_ai_dock`
     **不得**触碰空闲计时；焦点停在 Dock 内时 focusChanged 不再触发，
     靠到点复查 `_output_docks_in_use` 续期）。
  ③ 恢复路径 = 用户操作：🪛 窗口勾选（toggleViewAction checked 撤销自动
     隐藏层）、切页（_on_menu_changed 清层 + 仅开始工作页续计时）。
     `changeEvent` 自动恢复**已按用户要求删除**（回到窗口不算使用）。
  ④ 开关可关：「⏱ 空闲 3 分钟自动隐藏输出窗口」经 _layout_settings
     持久化（output_auto_hide 键），关 = 停计时 + 撤销已生效的隐藏；
     IniFormat 的 "false" 字符串必须显式解析（bool("false") 是 True）。
  ⑤ 源码漂移守卫：AI 路径零接线 / changeEvent 已删 / 意图唯一写入点不变 /
     收敛式仍含页面门控 ∧ 意图 ∧ ¬自动隐藏。
  ⑥ 抽屉按钮 = 常驻双向开关（用户拍板「显示时可手动隐藏、隐藏时可手动
     显示」）：把手长在**输出区自身**（右列，Log·终端 标签组正下方），
     不落主窗口底部 Dock 区（用户原话「输出是在开始工作界面独立的，
     把抽屉放主界面怎么隐藏」）——输出区展开时 ⬇（点击整体向下收起、
     工作界面占满），全隐（自动收起或手动全关）时 ⬆（点击展开回**默认
     高度**，`_resize_output_docks_default`）；两个方向都经
     toggleViewAction().setChecked **走唯一意图写入点**，勿写平行展开/
     收起逻辑；按钮不进 _all_docks()/_output_docks；**高度钉在
     QDockWidget 本体（setFixedHeight）**——只钉 body 时 Dock 被布局
     拉成 ~280px 大空白带（真机截图报障根因）。
  ⑦ 🏠 首页（项目选择页，project_tabs Tab 0）**不算开始工作态**（用户拍板
     「在首页，输出窗口应该自动隐藏」——输出 Dock 右列会把项目
     卡片矩阵挤成单列）：`_is_start_page` = 开始工作页 ∧ 项目 Tab；
     切页/切 Tab 统一走收敛点 `_on_output_area_context_changed`（清自动
     隐藏层 → 页面门控 → 真开始工作态提升 AI 输出并续计时，否则停表），
     左导航 `_on_menu_changed` 与 `project_tabs.currentChanged` 第二条
     连接两处共用。

环境：裸 QMainWindow + 手工建 5 真 Dock + MainWindow 方法直挂（同
scripts_verify_view_layout 的壳）；offscreen 勿 processEvents，可见性
断言一律走 isHidden()。
"""
import functools
import json
import os
import sys
import tempfile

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


def _func_body(src: str, name: str) -> str:
    """取类方法函数体（def name( 到下一个同级 def 之间），供接线断言。"""
    start = src.index(f"def {name}(")
    end = src.index("\n    def ", start + 1)
    return src[start:end]


def main() -> int:
    import ui.main_window as mw_mod
    from PyQt6.QtCore import QSettings, Qt, QTimer
    from PyQt6.QtWidgets import (
        QApplication,
        QMainWindow,
        QPushButton,
        QStackedWidget,
        QTabWidget,
        QWidget,
    )
    from ui.main_window import MainWindow

    app = QApplication([])

    def build_window():
        """裸 QMainWindow + 5 真 Dock + 方法嫁接（对齐生产 objectName）。"""
        win = QMainWindow()
        win.setObjectName("mainWin")
        _central = QWidget()
        _central.setFixedSize(0, 0)
        win.setCentralWidget(_central)
        names_areas = [
            ("导航", Qt.DockWidgetArea.LeftDockWidgetArea),
            ("主视图", Qt.DockWidgetArea.RightDockWidgetArea),
            ("AI 输出", Qt.DockWidgetArea.RightDockWidgetArea),
            ("Log", Qt.DockWidgetArea.RightDockWidgetArea),
            ("终端", Qt.DockWidgetArea.RightDockWidgetArea),
        ]
        for name, area in names_areas:
            dock = mw_mod.QDockWidget(name, win)
            dock.setObjectName(name)
            content = QWidget()
            content.setObjectName(f"{name}-content")
            # 程序性 setFocus 要能落到内容上（裸 QWidget 默认 NoFocus）
            content.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
            dock.setWidget(content)
            win.addDockWidget(area, dock)
            setattr(win, f"dock_{_attr_of(name)}", dock)
        win._output_docks = [win.dock_ai_output, win.dock_log_output,
                             win.dock_terminal]
        win._dock_visible_intent = {}
        win._dock_vis_guard = False
        win._output_auto_hidden = False
        win._output_idle_timer = QTimer(win)
        win._output_idle_timer.setSingleShot(True)
        # timeout 连接必须放在方法嫁接之后（裸壳此刻还没有 _on_output_idle_timeout）
        stack = QStackedWidget()
        stack.addWidget(QWidget())
        stack.addWidget(QWidget())
        stack.addWidget(QWidget())
        win.stacked_widget = stack
        # （合并「代码开发」后门控不再有第二栈：任务/代码切换在项目 Tab 容器
        # ProjectWorkTab 内部，两视图共享输出区——门控只看 _is_start_page）
        # _is_start_page 的第二条件：项目 Tab（0=🏠 首页 / >0=项目）——首页
        # 不算开始工作态（输出 Dock 门控）；默认停在项目 Tab 模拟「已开项目」
        tabs = QTabWidget()
        tabs.addTab(QWidget(), "🏠 首页")
        tabs.addTab(QWidget(), "项目A")
        tabs.setCurrentIndex(1)
        win.project_tabs = tabs
        for name in ("_all_docks", "_is_start_page", "_output_area_visible",
                     "_apply_default_dock_layout",
                     "_apply_dock_visibility_for_page", "_on_dock_action_toggled",
                     "_output_docks_in_use", "_restart_output_idle_timer",
                     "_touch_output_activity", "_set_output_auto_hidden",
                     "_on_output_idle_timeout", "_on_app_focus_changed",
                     "_auto_hide_enabled", "_on_auto_hide_toggled",
                     "_on_output_area_context_changed",
                     "ensure_ai_output_visible",
                     "_create_drawer_strip", "_on_drawer_strip_clicked",
                     "_sync_drawer_strip_arrow", "_resize_output_docks_default",
                     "_save_layout",
                     # _save_layout 现在会落导航折叠偏好（_save_nav_prefs）
                     "_apply_nav_width_if_needed", "_resize_nav_dock",
                     "_sync_nav_action_checked", "_nav_state_payload",
                     "_save_nav_prefs", "_load_nav_prefs", "_restore_nav_prefs"):
            setattr(win, name, getattr(MainWindow, name).__get__(win))
        # 真 NavSidebar（导航折叠：嫁接的 _save_layout 经 _save_nav_prefs 触到它）
        from ui.components.nav_sidebar import NavSidebar
        nav = NavSidebar()
        # §3e 把焦点挪到导航 Dock 以示「不在输出 Dock」——裸 QWidget 默认
        # NoFocus，setFocus 会空转、焦点仍留在 Log 内容上（同 92 行注释的问题）
        nav.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        win.dock_nav.setWidget(nav)
        win.nav_sidebar = nav
        win.menu_list = nav.menu_list
        win._output_idle_timer.timeout.connect(win._on_output_idle_timeout)
        for dock in win._all_docks():
            dock.toggleViewAction().toggled.connect(
                functools.partial(win._on_dock_action_toggled, dock))
        # 抽屉条（生产创建代码直挂；必须在首个 _apply_default_dock_layout
        # 之前建好——收敛函数引用 _drawer_strip）
        win._create_drawer_strip()
        return win

    def _attr_of(name):
        return {"导航": "nav", "主视图": "center", "AI 输出": "ai_output",
                "Log": "log_output", "终端": "terminal"}[name]

    ini_path = os.path.join(tempfile.mkdtemp(prefix="wb_autohide_"), "layout.ini")
    logs = []

    def fake_settings():
        return QSettings(ini_path, QSettings.Format.IniFormat)

    def clear_focus():
        """active 窗口里 Qt 会把初始焦点落进某输出 Dock 内容（测试件全是
        StrongFocus）——到点复查会当成「使用中」续期。断「无人使用」前先清。"""
        fw = QApplication.focusWidget()
        if fw is not None:
            fw.clearFocus()

    win = build_window()
    win._layout_settings = fake_settings
    win.append_log = logs.append
    win.show()
    app.setActiveWindow(win)   # offscreen 下 setFocus 需要窗口处于 active 状态
    win._apply_default_dock_layout()
    pill = win._drawer_strip.findChild(QPushButton, "outputDrawerHandle")

    # ══════════════════ 1. 行为：到点收起，意图零污染 ══════════════════
    check("1a 默认全亮（收起前提）",
          all(not d.isHidden() for d in win._output_docks))
    clear_focus()
    win._on_output_idle_timeout()
    check("1b 空闲到点 → 输出 Dock 全收起",
          all(d.isHidden() for d in win._output_docks))
    check("1b2 收起 ≠ 消失：抽屉按钮常驻可见，箭头翻 ⬆（展开方向）",
          not win._drawer_strip.isHidden() and pill.accessibleName() == "展开输出窗口",
          (win._drawer_strip.isHidden(), pill.text()))
    check("1c 只动自动隐藏层——用户意图一字不改（不污染 dock_intent）",
          win._output_auto_hidden is True
          and all(win._dock_visible_intent.get(d.objectName(), True) is True
                  for d in win._all_docks()),
          win._dock_visible_intent)
    check("1d 收起落日志（可发现性，指向 ⬆ 按钮）",
          any("输出窗口已收起" in t for t in logs), logs)
    win._on_output_idle_timeout()
    check("1e 已收起再到点 = 幂等（不重复刷日志）",
          sum("输出窗口已收起" in t for t in logs) == 1, logs)

    # ══════════════════ 2. 恢复路径（都是用户操作） ══════════════════
    act_ai = win.dock_ai_output.toggleViewAction()
    act_ai.setChecked(True)
    check("2a 🪛 窗口勾选 → 撤销自动隐藏层 + 该 Dock 复活",
          win._output_auto_hidden is False and not win.dock_ai_output.isHidden())
    check("2a2 有任一输出 Dock 可见 → 按钮常驻可见，箭头保持 ⬇（收起方向）",
          not win._drawer_strip.isHidden() and pill.accessibleName() == "收起输出窗口")
    check("2b 勾选写意图（唯一写入点语义不变）",
          win._dock_visible_intent.get("AI 输出") is True)
    check("2c 勾选后空闲计时重新武装（开始工作页）",
          win._output_idle_timer.isActive())
    # 用户关掉 AI 输出（checked False）再收起，其余 Dock 应照常收起
    act_ai.setChecked(False)
    clear_focus()
    win._on_output_idle_timeout()
    check("2d 其余输出 Dock 照常收起（Log/终端）",
          win.dock_log_output.isHidden() and win.dock_terminal.isHidden()
          and win._output_auto_hidden is True)
    check("2d2 手动关一个 + 自动收起其余 → 全隐，箭头翻 ⬆",
          not win._drawer_strip.isHidden() and pill.accessibleName() == "展开输出窗口")
    win._set_output_auto_hidden(False)
    check("2e 撤销自动隐藏层 → 按意图恢复（用户关掉的 AI 输出不复活）",
          not win.dock_log_output.isHidden()
          and win.dock_ai_output.isHidden(),
          (win.dock_ai_output.isHidden(), win.dock_log_output.isHidden()))

    # ══════════════════ 3. 「使用」判据 = 鼠标/焦点在输出 Dock ══════════════════
    win._touch_output_activity()          # 先武装计时（用户刚碰过输出窗口）
    log_content = win.dock_log_output.widget()
    win.dock_log_output.raise_()          # Log/终端叠标签，先翻到 Log 页才可见
    log_content.setFocus()
    check("3a 焦点进入输出 Dock（offscreen setFocus 生效前提）",
          QApplication.focusWidget() is log_content,
          QApplication.focusWidget())
    check("3b _output_docks_in_use = True",
          win._output_docks_in_use())
    check("3c-0 计时已武装", win._output_idle_timer.isActive())
    win._on_output_idle_timeout()
    check("3c 焦点在 Dock 内 → 到点不收起、续期",
          not win.dock_log_output.isHidden() and win._output_auto_hidden is False
          and win._output_idle_timer.isActive())
    # 焦点进入 → _on_app_focus_changed 重置计时
    win._output_idle_timer.stop()
    win._on_app_focus_changed(None, log_content)
    check("3d focusChanged 槽重置计时",
          win._output_idle_timer.isActive())
    # 焦点不在输出 Dock（导航 Dock 内容）→ 到点照常收起。
    # 焦点目标必须是**可见**控件（setFocus 落在隐藏控件上会被 Qt 推迟）
    nav_content = win.dock_nav.widget()
    nav_content.setFocus()
    check("3e 焦点在非输出控件 → 不算使用",
          not win._output_docks_in_use())
    win._on_output_idle_timeout()
    check("3f 无人使用 → 收起（含焦点刚离开输出 Dock 的场景）",
          win.dock_log_output.isHidden() and win.dock_terminal.isHidden())

    # ══════════════════ 4. AI 活动/起跑不算使用、不恢复（源码守卫） ══════════════════
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    with open(os.path.join(root, "ui", "main_window.py"), "r", encoding="utf-8") as f:
        src = f.read()
    check("4a run_ai 不触碰空闲计时/不恢复（AI 起跑不算使用）",
          "_touch_output_activity" not in _func_body(src, "run_ai"))
    check("4b _maybe_raise_ai_dock 不触碰空闲计时（AI 输出到达不算使用）",
          "_touch_output_activity" not in _func_body(src, "_maybe_raise_ai_dock"))
    check("4c changeEvent 自动恢复已删（回到窗口不算使用，用户拍板）",
          "def changeEvent" not in src)
    check("4d 在用判据只有焦点（无在飞 run 豁免）",
          "_any_run_alive" not in _func_body(src, "_output_docks_in_use"))
    check("4e 常量 = 3 分钟",
          mw_mod._OUTPUT_AUTO_HIDE_MS == 3 * 60 * 1000
          and "_OUTPUT_AUTO_HIDE_MS = 3 * 60 * 1000" in src)
    check("4f 计时器单发 + 到点接 _on_output_idle_timeout",
          "setSingleShot(True)" in src
          and "self._output_idle_timer.timeout.connect(self._on_output_idle_timeout)"
          in src)
    check("4g 焦点跟踪接线（focusChanged → _on_app_focus_changed）",
          "focusChanged.connect(self._on_app_focus_changed)" in src)
    check("4h 意图唯一写入点未被改动",
          "self._dock_visible_intent[dock.objectName()] = checked" in src)
    check("4i 收敛式 = 页面门控 ∧ 意图 ∧ ¬自动隐藏",
          "and not self._output_auto_hidden" in src)
    check("4j 切页清自动隐藏层 + 仅真开始工作态续计时（收敛点，勿回退成 _on_menu_changed 内联）",
          "self._output_auto_hidden = False" in
          _func_body(src, "_on_output_area_context_changed")
          and "_restart_output_idle_timer" in
          _func_body(src, "_on_output_area_context_changed")
          and "_output_idle_timer.stop()" in
          _func_body(src, "_on_output_area_context_changed")
          and "_on_output_area_context_changed()" in _func_body(src, "_on_menu_changed")
          and "self.project_tabs.currentChanged.connect("
              "self._on_output_area_context_changed)" in src)
    check("4k 勾选找回撤销自动隐藏层（否则立即又被收起）",
          "self._output_auto_hidden = False" in _func_body(src, "_on_dock_action_toggled"))
    check("4l 自动隐藏层不进持久化（dock_intent 只装用户意图）",
          "_output_auto_hidden" not in _func_body(src, "_save_layout"))
    check("4m 不接线 visibilityChanged（既有守卫不回退）",
          "visibilityChanged.connect" not in src)
    check("4n 抽屉条与输出 Dock 同点收敛：开始工作页（任务/代码两视图）常驻 + 箭头按全隐态翻转",
          "self._drawer_strip.setVisible(outputs_allowed)" in
          _func_body(src, "_apply_dock_visibility_for_page")
          and "_sync_drawer_strip_arrow(all_output_hidden)" in
          _func_body(src, "_apply_dock_visibility_for_page"))
    check("4o 抽屉把手 = 输出区（右列）底部不可动不可浮小条 + 高度钉在 Dock 本体，不进 _all_docks",
          "NoDockWidgetFeatures" in _func_body(src, "_create_drawer_strip")
          and "RightDockWidgetArea" in _func_body(src, "_create_drawer_strip")
          and "setFixedHeight(_DRAWER_STRIP_H)" in
          _func_body(src, "_create_drawer_strip")
          and "strip.setFixedHeight" in _func_body(src, "_create_drawer_strip")
          and "_drawer_strip" not in _func_body(src, "_all_docks"))
    check("4o2 把手长在输出区：默认摆位与布局恢复都 addDockWidget 追加到右列最底，不再落主窗口底部 Dock 区",
          "RightDockWidgetArea" in _func_body(src, "_apply_default_dock_layout")
          and "_drawer_strip" in _func_body(src, "_apply_default_dock_layout")
          and "RightDockWidgetArea" in _func_body(src, "_restore_dock_layout")
          and "_drawer_strip" in _func_body(src, "_restore_dock_layout")
          and "BottomDockWidgetArea" not in
          _func_body(src, "_create_drawer_strip"))
    check("4p 抽屉按钮双向都经唯一意图写入点，展开回默认高度",
          "setChecked(True)" in _func_body(src, "_on_drawer_strip_clicked")
          and "setChecked(False)" in _func_body(src, "_on_drawer_strip_clicked")
          and "_resize_output_docks_default" in
          _func_body(src, "_on_drawer_strip_clicked")
          and "_dock_visible_intent" not in
          _func_body(src, "_on_drawer_strip_clicked"))
    check("4p2 默认高度唯一事实源：默认摆位与抽屉展开共用 _resize_output_docks_default",
          "_resize_output_docks_default" in
          _func_body(src, "_apply_default_dock_layout"))
    check("4q AI 路径不碰抽屉（AI 活动不展开/收起输出区）",
          "_drawer_strip" not in _func_body(src, "run_ai")
          and "_drawer_strip" not in _func_body(src, "_maybe_raise_ai_dock"))

    # ══════════════════ 5. 开关：持久化 + 即时生效 ══════════════════
    check("5a 默认开（无存量）", win._auto_hide_enabled() is True)
    win._on_auto_hide_toggled(False)
    s = fake_settings()
    s.sync()
    check("5b 关 = 停计时 + 撤销已生效隐藏 + 落盘",
          win._output_idle_timer.isActive() is False
          and win._output_auto_hidden is False
          and not win.dock_log_output.isHidden()
          and str(s.value("output_auto_hide")).lower() == "false",
          s.value("output_auto_hide"))
    check("5b2 关开关撤销收起 → 按钮常驻，箭头回 ⬇（Log/终端部分可见）",
          not win._drawer_strip.isHidden() and pill.accessibleName() == "收起输出窗口")
    check("5c IniFormat 的 \"false\" 字符串必须解析为 False（bool(\"false\") 陷阱）",
          win._auto_hide_enabled() is False)
    win._on_output_idle_timeout()
    check("5d 关掉后到点不收起",
          all(not d.isHidden() for d in win._output_docks if d.objectName() != "AI 输出"))
    win._on_auto_hide_toggled(True)
    check("5e 重开 = 恢复计时（开始工作页）",
          win._output_idle_timer.isActive() and win._auto_hide_enabled() is True)
    # 5f 非输出页态不计时（门控本就全隐）：其它页（如工作产出）不算
    win.stacked_widget.setCurrentIndex(1)
    win._output_idle_timer.stop()
    win._restart_output_idle_timer()
    check("5f 非开始工作页不武装计时", win._output_idle_timer.isActive() is False)
    win.stacked_widget.setCurrentIndex(0)
    # 5f2 任务/代码两视图共享计时：合并后「💻 代码」在项目 Tab 容器内部切换，
    # 视图不参与门控（ProjectWorkTab.view_changed 不接任何 MainWindow 逻辑）
    from ui.components.project_work_tab import ProjectWorkTab, VIEW_CODE, VIEW_TASK
    ctab = ProjectWorkTab(QWidget())
    ctab.set_view(VIEW_CODE)
    win._restart_output_idle_timer()
    check("5f2 开始工作页项目 Tab → 武装计时（任务/代码视图无差）",
          win._output_area_visible() is True
          and win._output_idle_timer.isActive() is True)
    ctab.set_view(VIEW_TASK)
    ctab.deleteLater()

    # ══════════════════ 6. dock_intent 往返不被自动隐藏污染 ══════════════════
    act_ai.setChecked(True)               # 先把 AI 输出意图还原为开
    intent_before = dict(win._dock_visible_intent)
    clear_focus()
    win._on_output_idle_timeout()          # 收起（自动层）
    win._save_layout()
    s = fake_settings()
    s.sync()
    intent_on_disk = json.loads(s.value("dock_intent"))
    check("6a 盘上 dock_intent 与用户意图逐项一致（自动隐藏不落意图）",
          intent_on_disk == intent_before, (intent_on_disk, intent_before))
    win._set_output_auto_hidden(False)
    check("6b 撤销后输出 Dock 全部还原",
          all(not d.isHidden() for d in win._output_docks))

    # ══════════════════ 7. 抽屉按钮：常驻双向开关（收起 ⇄ 展开回默认高度）══════════════════
    for dock in win._output_docks:
        dock.toggleViewAction().setChecked(False)
    check("7a 手动全关三个输出 Dock → 全隐，箭头翻 ⬆（自动层不动）",
          all(d.isHidden() for d in win._output_docks)
          and not win._drawer_strip.isHidden() and pill.accessibleName() == "展开输出窗口"
          and win._output_auto_hidden is False)
    check("7a2 按钮存在（objectName 定位）", pill is not None)
    # 展开是否真的回「默认高度」：给 _resize_output_docks_default 装窃听器
    resize_calls = []
    _orig_resize = win._resize_output_docks_default

    def _spy_resize():
        resize_calls.append(1)
        _orig_resize()

    win._resize_output_docks_default = _spy_resize
    def finish_drawer():
        from PyQt6.QtCore import QCoreApplication, QEvent
        transition = win._drawer_transition
        if transition is not None:
            transition.animation.setCurrentTime(transition.animation.duration())
            QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    pill.click()
    check("7b ⬆ 点击 → 三个输出 Dock 全部展开 + 默认高度恢复 + 箭头回 ⬇",
          all(not d.isHidden() for d in win._output_docks)
          and not win._drawer_strip.isHidden() and pill.accessibleName() == "收起输出窗口"
          and bool(resize_calls),
          (pill.text(), len(resize_calls)))
    check("7c 展开经唯一意图写入点（意图全 True）",
          all(win._dock_visible_intent.get(d.objectName(), True) is True
              for d in win._output_docks))
    check("7d 展开后空闲计时重新武装（开始工作页）",
          win._output_idle_timer.isActive())
    win.dock_ai_output.toggleViewAction().setChecked(False)
    win.dock_log_output.toggleViewAction().setChecked(False)
    check("7e 部分可见（终端还在）→ 按钮常驻，箭头保持 ⬇",
          not win._drawer_strip.isHidden() and pill.accessibleName() == "收起输出窗口"
          and not win.dock_terminal.isHidden())
    win.dock_terminal.toggleViewAction().setChecked(False)
    check("7f 关满三个 → 箭头翻 ⬆",
          not win._drawer_strip.isHidden() and pill.accessibleName() == "展开输出窗口")
    win._apply_dock_visibility_for_page(False)
    check("7g 非开始工作页 → 按钮随页面门控隐藏",
          win._drawer_strip.isHidden())
    win._apply_dock_visibility_for_page(True)
    check("7g2 回到开始工作页（仍全隐）→ 按钮重新可见 + ⬆",
          not win._drawer_strip.isHidden() and pill.accessibleName() == "展开输出窗口")
    pill.click()
    check("7h 收起态点 ⬆ → 再展开 + 默认高度再次恢复 + 箭头 ⬇",
          all(not d.isHidden() for d in win._output_docks)
          and pill.accessibleName() == "收起输出窗口")
    check("7h2 无整窗快照遮罩且 Dock 动画关闭", win._drawer_transition is None
          and not win.isAnimated() and win.updatesEnabled())
    finish_drawer()
    pill.click()
    check("7i 展开态点 ⬇ → 整体向下收起 + 箭头翻 ⬆（手动收起不是自动层）",
          all(d.isHidden() for d in win._output_docks)
          and pill.accessibleName() == "展开输出窗口"
          and win._output_auto_hidden is False)
    check("7i2 手动收起 = 用户意图（意图全 False，🪛 菜单可逐个找回）",
          all(win._dock_visible_intent.get(d.objectName()) is False
              for d in win._output_docks))
    resize_calls.clear()
    finish_drawer()
    pill.click()
    check("7j 收起态再点 ⬆ → 又展开 + 默认高度又恢复（双向往返不卡死）",
          all(not d.isHidden() for d in win._output_docks)
          and pill.accessibleName() == "收起输出窗口" and bool(resize_calls))

    # ══════════════════ 8. 🏠 首页（Tab 0）不算开始工作态 ══════════════════
    # 用户报「首页项目卡片第二列不显示」+「首页输出窗口应自动隐藏」：输出
    # Dock 右列把卡片矩阵（双列需 ~1052px）挤成单列——首页输出 Dock +
    # 抽屉条全隐（程序性、意图零污染）、停表；切回项目 Tab 按意图恢复并重新
    # 计时。两向统一走收敛点 _on_output_area_context_changed（生产接线：
    # _on_menu_changed 直调 + project_tabs.currentChanged 第二条连接）
    logs_before = sum("输出窗口已收起" in t for t in logs)
    win.project_tabs.setCurrentIndex(0)
    win._on_output_area_context_changed()
    check("8a 首页 Tab 不算开始工作态（_is_start_page False）",
          win._is_start_page() is False)
    check("8a2 首页输出 Dock 全隐 + action 置灰 + 抽屉条隐藏（整列让给卡片矩阵）",
          all(d.isHidden() for d in win._output_docks)
          and all(not d.toggleViewAction().isEnabled() for d in win._output_docks)
          and win._drawer_strip.isHidden())
    check("8b 首页是程序性显隐——意图零污染（仍全 True）",
          all(win._dock_visible_intent.get(d.objectName()) is True
              for d in win._output_docks))
    check("8b2 首页停表 + 自动隐藏层保持未生效",
          win._output_idle_timer.isActive() is False
          and win._output_auto_hidden is False)
    win._on_output_idle_timeout()
    check("8b3 首页到点槽直调 = no-op（无收起日志新增）",
          win._output_auto_hidden is False
          and sum("输出窗口已收起" in t for t in logs) == logs_before)
    win._touch_output_activity()
    check("8c 首页碰输出窗口也不武装计时（非真开始工作态不计时）",
          win._output_idle_timer.isActive() is False)
    win.project_tabs.setCurrentIndex(1)
    win._on_output_area_context_changed()
    check("8d 切回项目 Tab → 按意图恢复全亮 + 重新计时（收敛点统一两向）",
          all(not d.isHidden() for d in win._output_docks)
          and win._output_idle_timer.isActive())

    # ══════════════════ 9. ensure_ai_output_visible（▶ 反馈面板必须可见）══════════════════
    # 真机报「点击开始流水线没反应」：⛔ 失败横幅落进被收起的 AI 输出面板——
    # raise_() 对隐藏 Dock 是空操作，界面上无任何变化。▶ 执行流程起跑前由
    # start_work._on_flow_run_requested 调本方法把面板拉回（勿回退）。
    # 9a 自动隐藏层收起（意图仍开）→ 只清瞬态层、不写用户意图
    resize_calls.clear()
    win._set_output_auto_hidden(True)
    check("9a 前置：自动层把输出 Dock 收起", win.dock_ai_output.isHidden())
    win.ensure_ai_output_visible()
    check("9a 自动层收起 → ensure 恢复可见 + 清瞬态层 + 默认高度重摆",
          not win.dock_ai_output.isHidden() and win._output_auto_hidden is False
          and bool(resize_calls))
    check("9a2 意图零污染（仍全 True，没走意图写入点）",
          all(win._dock_visible_intent.get(d.objectName()) is True
              for d in win._output_docks))
    # 9b 抽屉手动收起（意图全关）→ ensure 经唯一意图写入点勾回 AI 输出
    resize_calls.clear()
    pill.click()                       # ⬇ 整体收起（7i 语义）
    win.ensure_ai_output_visible()
    check("9b 手动收起 → ensure 勾回 AI 输出（意图写回 True）",
          not win.dock_ai_output.isHidden()
          and win._dock_visible_intent.get("AI 输出") is True)
    check("9b2 其余输出 Dock 不被连带展开（只救反馈面板这一个）",
          win.dock_log_output.isHidden() and win.dock_terminal.isHidden()
          and win._dock_visible_intent.get("Log") is False)
    # 9c 面板已可见 → no-op（不重摆高度）
    resize_calls.clear()
    win.ensure_ai_output_visible()
    check("9c 已可见 → no-op（无重摆）", not resize_calls)
    # 9d 首页让位：非开始工作页程序性全隐，ensure 不强拉面板进无关页面
    win.project_tabs.setCurrentIndex(0)
    win._on_output_area_context_changed()
    win.ensure_ai_output_visible()
    check("9d 首页让位：ensure 不拉面板（页面门控优先）",
          win.dock_ai_output.isHidden())
    win.project_tabs.setCurrentIndex(1)
    win._on_output_area_context_changed()

    # ══════════════════ 10. 项目 Tab「💻 代码」视图：输出共享 + 空闲自动隐藏照常 ══════════════════
    # 用户需求：代码视图与任务视图共享输出窗口（同一组 Dock 实例；「💻 代码」
    # 合并进项目 Tab 容器后就在 Tab 内切换）。门控 = _output_area_visible
    # （开始工作页 ∧ 项目 Tab），视图不参与——空闲收起 / ensure 拉回照常。
    win.stacked_widget.setCurrentIndex(0)
    ctab = ProjectWorkTab(QWidget())
    ctab.set_view(VIEW_CODE)
    win._on_output_area_context_changed()
    check("10a 项目 Tab「💻 代码」视图输出 Dock 共享显示 + 计时武装",
          not win.dock_ai_output.isHidden()
          and not win._drawer_strip.isHidden()
          and win._output_idle_timer.isActive())
    clear_focus()
    win._on_output_idle_timeout()
    check("10b 代码视图空闲到点照常收起（自动层，意图零污染）",
          all(d.isHidden() for d in win._output_docks)
          and win._output_auto_hidden is True
          and win._dock_visible_intent.get("AI 输出") is True)
    resize_calls.clear()
    win.ensure_ai_output_visible()
    check("10c ensure 在代码视图照常拉回 AI 输出（▶ 反馈面板）",
          not win.dock_ai_output.isHidden()
          and win._output_auto_hidden is False
          and bool(resize_calls))
    ctab.deleteLater()
    # 项目全关回落让位（生产由 _close_workspace 显式调收敛点；这里用 🏠
    # 首页 Tab 复现同一「无项目让位」语义）
    win.project_tabs.setCurrentIndex(0)
    win._on_output_area_context_changed()
    check("10d 🏠 首页回落 → 输出让位 + 停表（无项目让位语义）",
          all(d.isHidden() for d in win._output_docks)
          and win._drawer_strip.isHidden()
          and win._output_idle_timer.isActive() is False)
    # 复位回项目 Tab（保持收尾前状态干净）
    win.project_tabs.setCurrentIndex(1)
    win._on_output_area_context_changed()

    print(f"\n=== autohide_docks: {PASSED} passed, {FAILED} failed ===")
    # 收尾卫生（offscreen 勿 processEvents）：显式停表 + 关窗 + del，把 C++
    # 析构拉回受控顺序——解释器落幕后 QApplication 析构阶段会原生中止
    # （exit 127 无 traceback，faulthandler 也拍不到栈）
    win._output_idle_timer.stop()
    win.hide()
    del win
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
