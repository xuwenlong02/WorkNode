# -*- coding: utf-8 -*-
"""视图布局管理验证（ui/main_window.py 的 🪛 窗口/📐 布局 + 显隐意图跟踪）。

契约（勿回退）：
  ① _apply_default_dock_layout 可重入：remove→re-add 不销毁内容控件，
     连调两次 Dock 全部有位、tab 关系保持（「拖乱后还原」的地基）；
  ② 显隐**意图**跟踪：toggleViewAction().toggled 是唯一写入点（菜单勾选与
     标题栏 ✕ 同源）；程序性显隐（页面门控/restoreState/重摆）经守卫不写
     意图——用户关掉的 Dock 切走页面再切回来**仍然隐藏**；
  ③ 页面门控：非「开始工作」页输出 Dock 全隐 + toggleViewAction 置灰
     （防 Dock 闯进无关页面），导航/主视图不参与门控；
  ④ 布局三动作（覆写 _layout_settings 指临时 ini，绝不碰真实注册表）：
     保存→挪动→还原成功；垃圾 state / 版本不符（v1 存量）→ 默认布局回退；
     dock_intent 独立于 saveState 往返（intent 不被页面门控污染）；
  ⑤ 源码漂移守卫（_LAYOUT_VERSION=5 / 不监听 visibilityChanged / 意图唯一
     写入点 / setEnabled 门控 / 中央占位塌 0 / resizeDocks 默认尺寸 /
     Ctrl+B 绑折叠 action_nav_fold——整栏显隐无快捷键）。
  ⑥ 抽屉按钮 = 常驻双向开关（收起 ≠ 消失）：把手长在**输出区自身**（右列
     Log·终端 标签组正下方，不落主窗口底部 Dock 区）——输出区展开时 ⬇
     （点击整体收起）、全隐时 ⬆（点击展开回默认高度）；非开始工作页随
     页面门控隐藏；按钮不进 _all_docks()。
  ⑦ 几何校验门槛 + 保存卫生（v5 二次毒案）：最大化态存盘的 geometry blob
     是原生崩溃毒源（restoreGeometry+restoreState 后首次 show() 崩 Chromium
     合成器；版本门槛拦不住——Dock 结构没变）——_inspect_geometry_blob
     拒最大化态/畸形 blob；最大化时不覆写 geometry（偏好单独记
     layout_maximized 键，size 落还原矩形），最大化在干净窗口上经
     setWindowState 重建，绝不 restore 毒 blob。

环境：裸 QMainWindow + 手工建 5 真 Dock（代码编辑器已是「代码开发」独立页，
不再是 Dock）+ MainWindow 方法直挂
（MainWindow.__new__ 壳绕过 QMainWindow.__init__ 会崩 C++ 层）；
offscreen 勿 processEvents。可见性断言一律走 isHidden()/toggleViewAction
（窗口未 show 时 isVisible() 恒 False，不可用）。
"""
import json
import os
import sys
import tempfile
from functools import partial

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
    import ui.main_window as mw_mod
    from PyQt6.QtCore import QByteArray, QSettings, QSize, Qt, QTimer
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
        # 对齐生产 _setup_ui：中央占位必须塌 0——普通 QWidget 会被 QMainWindow
        # 内部布局吞掉上千像素（左右 Dock 挤到边缘、中间大片空白的真机事故）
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
            dock.setWidget(content)
            win.addDockWidget(area, dock)
            setattr(win, f"dock_{_attr_of(name)}", dock)
        win._output_docks = [win.dock_ai_output, win.dock_log_output,
                             win.dock_terminal]
        win._dock_visible_intent = {}
        win._dock_vis_guard = False
        # 空闲自动隐藏层（勿回退为写意图）：嫁接方法会读写，置「未隐藏」初态
        win._output_auto_hidden = False
        win._output_idle_timer = QTimer(win)
        win._output_idle_timer.setSingleShot(True)
        # _output_area_visible 依赖的页面栈（0=开始工作 / 1=代码开发 / 2=其它页）
        stack = QStackedWidget()
        stack.addWidget(QWidget())
        stack.addWidget(QWidget())
        stack.addWidget(QWidget())
        win.stacked_widget = stack
        # _output_area_visible 的代码开发页条件：_editor_stack（0=占位页·无项目
        # / 1=某项目的编辑器页）；默认停在占位页，测试里按需切
        estack = QStackedWidget()
        estack.addWidget(QWidget())  # 0 - 占位（无项目）
        estack.addWidget(QWidget())  # 1 - 项目编辑器页
        win._editor_stack = estack
        # _is_start_page 的第二条件：项目 Tab（0=🏠 首页 / 1=项目）——首页
        # 不算开始工作态（输出 Dock 门控）；默认停在项目 Tab 模拟「已开项目」
        tabs = QTabWidget()
        tabs.addTab(QWidget(), "🏠 首页")
        tabs.addTab(QWidget(), "项目A")
        tabs.setCurrentIndex(1)
        win.project_tabs = tabs
        # 真 NavSidebar（导航折叠：_save_layout/_load_layout 嫁接体会经
        # _save_nav_prefs/_restore_nav_prefs 触到它）
        from ui.components.nav_sidebar import NavSidebar
        nav = NavSidebar()
        win.dock_nav.setWidget(nav)
        win.nav_sidebar = nav
        win.menu_list = nav.menu_list
        for name in ("_all_docks", "_is_start_page", "_output_area_visible",
                     "_apply_default_dock_layout",
                     "_apply_dock_visibility_for_page", "_on_dock_action_toggled",
                     "_restart_output_idle_timer", "_on_output_area_context_changed",
                     "_create_drawer_strip", "_on_drawer_strip_clicked",
                     "_sync_drawer_strip_arrow", "_resize_output_docks_default",
                     "_save_layout", "_load_layout", "_on_save_layout_action",
                     "_on_reset_layout_action",
                     "_apply_nav_page_state", "_apply_nav_width_if_needed",
                     "_nav_key_for_index", "_toggle_nav_fold",
                     "_on_nav_collapsed_changed", "_on_nav_hover_expand_changed",
                     "_resize_nav_dock", "_sync_nav_action_checked",
                     "_nav_state_payload", "_save_nav_prefs",
                     "_load_nav_prefs", "_restore_nav_prefs"):
            setattr(win, name, getattr(MainWindow, name).__get__(win))
        # 几何校验门槛是 staticmethod：**不进**上面的 __get__ 嫁接循环（会把
        # win 绑成 self、凭空多传一参）——实例属性直赋函数即原样可调
        win._inspect_geometry_blob = MainWindow._inspect_geometry_blob
        # 抽屉条（收敛函数引用 _drawer_strip，必须先建；生产创建代码直挂）
        win._create_drawer_strip()
        # 对齐 _build_menu_bar 的接线（toggled → 意图写入点）
        for dock in win._all_docks():
            dock.toggleViewAction().toggled.connect(
                partial(win._on_dock_action_toggled, dock))
        return win

    def _attr_of(name):
        return {"导航": "nav", "主视图": "center", "AI 输出": "ai_output",
                "Log": "log_output", "终端": "terminal"}[name]

    ini_path = os.path.join(tempfile.mkdtemp(prefix="wb_layout_"), "layout.ini")
    logs = []

    def fake_settings():
        return QSettings(ini_path, QSettings.Format.IniFormat)

    # ══════════════════ 1. 可重入默认摆放 ══════════════════
    win = build_window()
    win._layout_settings = fake_settings
    win.append_log = logs.append
    # 未显示窗口的 toggleViewAction 恒为 unchecked（checked 跟随真实可见性），
    # setChecked 会空转——offscreen show 一次让 action 状态对齐生产
    # （普通 QMainWindow 非 translucent，安全；勿 processEvents）
    win.show()
    win._apply_default_dock_layout()

    def all_docked():
        return all(win.dockWidgetArea(d) != Qt.DockWidgetArea.NoDockWidgetArea
                   for d in win._all_docks())

    check("1a 默认摆放后 5 Dock 全有位", all_docked())
    check("1b Log/终端 叠成一组标签",
          win.dock_terminal in win.tabifiedDockWidgets(win.dock_log_output))
    check("1c 主视图与 AI 输出垂直分栏（右侧上下）",
          win.dockWidgetArea(win.dock_center) == Qt.DockWidgetArea.RightDockWidgetArea
          and win.dockWidgetArea(win.dock_ai_output) == Qt.DockWidgetArea.RightDockWidgetArea)
    check("1d 导航在左侧", win.dockWidgetArea(win.dock_nav)
          == Qt.DockWidgetArea.LeftDockWidgetArea)
    marker = win.dock_ai_output.widget()
    win._apply_default_dock_layout()               # 第二次（可重入）
    check("1e 连调两次不产生孤儿（全有位 + tab 关系保持）",
          all_docked()
          and win.dock_terminal in win.tabifiedDockWidgets(win.dock_log_output))
    check("1f 重摆不销毁内容控件（removeDockWidget 只摘不毁）",
          win.dock_ai_output.widget() is marker)
    check("1g 重摆即意图复位全 True",
          all(win._dock_visible_intent.get(d.objectName()) is True
              for d in win._all_docks()), win._dock_visible_intent)

    # ---------- 1b. 默认尺寸几何（生产时序：resize→摆位→show）----------
    # 事故背景：默认布局不显式给尺寸时，Qt 按空 stack 的 sizeHint 分配 → 右侧
    # 列被压到百来像素、剩余空间全被中央占位吞掉（左右 Dock 之间大片空白）
    gwin = build_window()
    gwin._layout_settings = fake_settings
    gwin.resize(1400, 800)
    gwin._apply_default_dock_layout()
    gwin.show()
    check("1h 中央占位塌 0（不吞空白）",
          gwin.centralWidget().width() <= 12,
          f"central w={gwin.centralWidget().width()}")
    check("1i 右侧列拿到主要宽度（主视图 ≥ 60% 窗宽）",
          gwin.dock_center.width() >= 840, f"w={gwin.dock_center.width()}")
    check("1j 导航保持窄列（≤ 200px）",
          gwin.dock_nav.width() <= 200, f"w={gwin.dock_nav.width()}")
    check("1k 主视图在上、AI 输出在其下",
          gwin.dock_ai_output.y() > gwin.dock_center.y() + 100,
          f"center y={gwin.dock_center.y()} ai y={gwin.dock_ai_output.y()}")

    # ══════════════════ 2. 意图跟踪 + 页面门控 ══════════════════
    # 开始工作页（index 0）：输出 Dock 按意图可见
    win.stacked_widget.setCurrentIndex(0)
    win._apply_dock_visibility_for_page(True)
    check("2a 开始工作页输出 Dock 可见（isHidden False）",
          all(not d.isHidden() for d in win._output_docks))
    check("2a2 输出 Dock 全可见 → 抽屉按钮常驻可见，箭头 ⬇（收起方向）",
          not win._drawer_strip.isHidden()
          and win._drawer_strip.findChild(QPushButton, "outputDrawerHandle").accessibleName() == "收起输出窗口")
    # 用户经菜单勾选关掉 Log（意图唯一写入点的模拟路径）。Dock 的实际隐藏由
    # Qt 延迟到事件循环（offscreen 勿 processEvents），故此处断 action 状态 +
    # 意图；Dock 级隐藏在 2f 由程序性 setVisible 同步断言
    act_log = win.dock_log_output.toggleViewAction()
    act_log.setChecked(False)
    check("2b 菜单取消勾选 → 意图 False + action 取消勾选",
          win._dock_visible_intent.get("Log") is False
          and act_log.isChecked() is False)
    # 切到非开始工作页：全部隐藏 + action 置灰，意图**不被污染**
    win.stacked_widget.setCurrentIndex(1)
    win._apply_dock_visibility_for_page(False)
    check("2c 非开始工作页输出 Dock 全隐",
          all(d.isHidden() for d in win._output_docks))
    check("2c2 非开始工作页 → 抽屉条随页面门控隐藏（输出区所属页面才常驻）",
          win._drawer_strip.isHidden())
    check("2d 非开始工作页 toggleViewAction 置灰",
          all(not d.toggleViewAction().isEnabled() for d in win._output_docks))
    check("2e 页面门控是程序性显隐（守卫）——意图仍是用户值",
          win._dock_visible_intent.get("AI 输出") is True
          and win._dock_visible_intent.get("Log") is False,
          win._dock_visible_intent)
    # 切回开始工作页：关掉的 Dock **仍然隐藏**（不能复活）
    win.stacked_widget.setCurrentIndex(0)
    win._apply_dock_visibility_for_page(True)
    check("2f 切回开始工作页：关掉的 Dock 仍隐藏、其余恢复",
          win.dock_log_output.isHidden()
          and not win.dock_ai_output.isHidden()
          and not win.dock_terminal.isHidden())
    check("2f2 部分可见（Log 关）→ 按钮常驻，箭头保持 ⬇",
          not win._drawer_strip.isHidden()
          and win._drawer_strip.findChild(QPushButton, "outputDrawerHandle").accessibleName() == "收起输出窗口")
    check("2g 切回后 action 恢复可用", act_log.isEnabled())
    # 导航/主视图不参与门控
    win._apply_dock_visibility_for_page(False)
    check("2h 导航/主视图不受页面门控",
          not win.dock_nav.isHidden() and not win.dock_center.isHidden())
    win._apply_dock_visibility_for_page(True)
    # trigger() 路径（同源）：再点开 Log
    act_log.trigger()
    check("2i trigger 路径同样写意图（勾选=想看）",
          win._dock_visible_intent.get("Log") is True
          and not win.dock_log_output.isHidden())
    # 开始工作页手动全关三个输出 Dock → 箭头翻 ⬆（收起 ≠ 消失）
    for act in (win.dock_ai_output.toggleViewAction(),
                win.dock_log_output.toggleViewAction(),
                win.dock_terminal.toggleViewAction()):
        act.setChecked(False)
    check("2j 开始工作页手动全关 → 按钮常驻，箭头翻 ⬆",
          all(d.isHidden() for d in win._output_docks)
          and not win._drawer_strip.isHidden()
          and win._drawer_strip.findChild(QPushButton, "outputDrawerHandle").accessibleName() == "展开输出窗口"
          and "_drawer_strip" not in [d.objectName() for d in win._all_docks()])
    win.dock_ai_output.toggleViewAction().setChecked(True)
    check("2k 任一输出 Dock 复活 → 箭头回 ⬇",
          not win.dock_ai_output.isHidden()
          and win._drawer_strip.findChild(QPushButton, "outputDrawerHandle").accessibleName() == "收起输出窗口")
    # 双向开关：⬇ 一键收起（工作界面占满）→ ⬆ 展开回默认高度
    pill = win._drawer_strip.findChild(QPushButton, "outputDrawerHandle")
    pill.click()
    check("2l 展开态点 ⬇ → 整体收起 + 箭头 ⬆ + 意图全 False（用户意图）",
          all(d.isHidden() for d in win._output_docks)
          and pill.accessibleName() == "展开输出窗口"
          and all(win._dock_visible_intent.get(d.objectName()) is False
                  for d in win._output_docks))
    pill.click()
    check("2l2 收起态点 ⬆ → 全部展开 + 箭头 ⬇ + 意图回 True",
          all(not d.isHidden() for d in win._output_docks)
          and pill.accessibleName() == "收起输出窗口"
          and all(win._dock_visible_intent.get(d.objectName()) is True
                  for d in win._output_docks))
    # 复位 Log/终端意图：第 3 组按「全 True 基线 - AI 输出」校准，2j 的残留
    # False 会被 3 组的 save/restore 往返持久化，3f 的 Log 可见断言必炸
    win.dock_log_output.toggleViewAction().setChecked(True)
    win.dock_terminal.toggleViewAction().setChecked(True)

    # ---------- 2m. 🏠 首页门控（Tab 0 不算开始工作态）----------
    # 用户报「首页第二列卡片不显示」+「首页输出窗口应该自动隐藏」：输出 Dock
    # 右列把卡片矩阵挤成单列——首页输出 Dock + 抽屉条全隐（程序性、
    # 意图零污染），切回项目 Tab 按意图恢复；两向都走统一收敛点
    win.project_tabs.setCurrentIndex(0)
    win._on_output_area_context_changed()
    check("2m 首页 Tab 不算开始工作态（_is_start_page False）",
          win._is_start_page() is False)
    check("2m2 首页输出 Dock 全隐 + action 置灰 + 抽屉条隐藏",
          all(d.isHidden() for d in win._output_docks)
          and all(not d.toggleViewAction().isEnabled() for d in win._output_docks)
          and win._drawer_strip.isHidden())
    check("2m3 首页是程序性显隐——意图零污染（仍全 True）",
          all(win._dock_visible_intent.get(d.objectName()) is True
              for d in win._output_docks))
    check("2m4 首页停表（不武装空闲计时）",
          win._output_idle_timer.isActive() is False)
    win.project_tabs.setCurrentIndex(1)
    win._on_output_area_context_changed()
    check("2m5 切回项目 Tab → 按意图恢复 + 重新计时",
          all(not d.isHidden() for d in win._output_docks)
          and win._output_idle_timer.isActive())

    # ---------- 2n. 代码开发页门控（输出 Dock 与开始工作页共享同一组实例）----------
    # 用户需求：代码开发界面也要输出窗口（终端/AI 输出），且与开始工作页共享、
    # 项目同步。共享 = 同一组 Dock 实例（内容 stack 按 workspace 换页、零
    # reparent），门控统一 _output_area_visible：代码开发页 ∧ 已激活项目
    # （_editor_stack 非占位页）才放行；占位页（无项目）同 🏠 语义全隐让位
    win.stacked_widget.setCurrentIndex(1)
    win._editor_stack.setCurrentIndex(0)  # 占位页：无项目
    win._on_output_area_context_changed()
    check("2n 代码开发页无项目（占位页）→ 输出 Dock 全隐 + 抽屉条隐藏",
          win._output_area_visible() is False
          and all(d.isHidden() for d in win._output_docks)
          and win._drawer_strip.isHidden())
    win._editor_stack.setCurrentIndex(1)  # 某项目的编辑器页（已激活项目）
    win._on_output_area_context_changed()
    check("2n2 代码开发页已激活项目 → 共享显示输出 Dock（同一组实例）+ 计时武装",
          win._output_area_visible() is True
          and all(not d.isHidden() for d in win._output_docks)
          and not win._drawer_strip.isHidden()
          and win._output_idle_timer.isActive())
    # 意图跨页共享：在代码开发页关掉 Log → 切回开始工作页仍尊重该意图
    win.dock_log_output.toggleViewAction().setChecked(False)
    check("2n3 代码开发页关 Log → 意图写入（两页共享同一份意图）",
          win._dock_visible_intent.get("Log") is False
          and win.dock_log_output.isHidden()
          and not win.dock_ai_output.isHidden())
    win.stacked_widget.setCurrentIndex(0)
    win._on_output_area_context_changed()
    check("2n4 切回开始工作页 → 共享意图生效（Log 仍隐、其余可见）",
          win.dock_log_output.isHidden() and not win.dock_ai_output.isHidden())
    win.dock_log_output.toggleViewAction().setChecked(True)

    # ══════════════════ 3. 布局三动作（临时 ini） ══════════════════
    # 制造一个可还原的差异状态：AI 输出意图关 + 终端挪到顶部
    win.dock_ai_output.toggleViewAction().setChecked(False)
    win.addDockWidget(Qt.DockWidgetArea.TopDockWidgetArea, win.dock_terminal)
    saved_intent = dict(win._dock_visible_intent)
    win._save_layout()
    fake_settings().sync()
    s = fake_settings()
    check("3a 保存写入 state/version/intent",
          s.contains("state") and s.contains("layout_version")
          and s.contains("dock_intent"))
    version_val = s.value("layout_version")
    check("3b 版本号 = _LAYOUT_VERSION(5)",
          int(version_val) == mw_mod._LAYOUT_VERSION, version_val)
    # 挪乱 + 意图漂移 → 还原
    win._apply_default_dock_layout()               # 意图复位全 True、位置全默认
    check("3c 还原前差异成立（终端已回默认位）",
          win.dockWidgetArea(win.dock_terminal) == Qt.DockWidgetArea.RightDockWidgetArea)
    # 把意图改成与保存值不同，验证 load 会用盘上的值覆盖
    win._dock_visible_intent["AI 输出"] = True
    win._load_layout()
    check("3d 还原成功：挪动的 Dock 回到保存位（顶部）",
          win.dockWidgetArea(win.dock_terminal) == Qt.DockWidgetArea.TopDockWidgetArea,
          win.dockWidgetArea(win.dock_terminal))
    check("3e dock_intent 独立往返（AI 输出 False 从盘恢复）",
          win._dock_visible_intent.get("AI 输出") == saved_intent.get("AI 输出") is False,
          (win._dock_visible_intent, saved_intent))
    check("3f 还原后按意图收敛（AI 输出隐藏）",
          win.dock_ai_output.isHidden() and not win.dock_log_output.isHidden())

    # —— 3g 垃圾 state → 默认回退 ——
    s = fake_settings()
    s.setValue("state", QByteArray(b"garbage-not-a-state"))
    s.setValue("layout_version", mw_mod._LAYOUT_VERSION)
    s.sync()
    win._load_layout()
    check("3g 垃圾 state → 默认布局回退（终端回右侧）",
          win.dockWidgetArea(win.dock_terminal) == Qt.DockWidgetArea.RightDockWidgetArea)
    check("3h 回退连带意图复位全 True",
          all(v is True for v in win._dock_visible_intent.values()),
          win._dock_visible_intent)

    # —— 3i v1 存量（版本不符，state 本身有效）→ 默认回退 ——
    win._apply_default_dock_layout()
    win._save_layout()                             # 重存一份**有效** state
    s = fake_settings()
    s.setValue("layout_version", 1)                # 旧版：每终端类型一 Dock
    s.sync()
    win.addDockWidget(Qt.DockWidgetArea.TopDockWidgetArea, win.dock_terminal)
    win._load_layout()
    check("3i 版本不符（v1 有效存量）→ 默认布局（双门槛第二道）",
          win.dockWidgetArea(win.dock_terminal) == Qt.DockWidgetArea.RightDockWidgetArea
          and all(v is True for v in win._dock_visible_intent.values()))

    # —— 3j 无任何设置（首次启动）→ 默认 ——
    ini2 = ini_path + ".fresh.ini"
    win._layout_settings = lambda: QSettings(ini2, QSettings.Format.IniFormat)
    win.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, win.dock_log_output)
    win._load_layout()
    check("3j 无存量 → 默认布局",
          win.dockWidgetArea(win.dock_log_output) == Qt.DockWidgetArea.RightDockWidgetArea)

    # —— 3k 菜单动作（保存/重置的宿主包装） ——
    win._layout_settings = fake_settings
    win._on_save_layout_action()
    check("3k 💾 保存动作落日志", any("布局已保存" in t for t in logs), logs)
    win.addDockWidget(Qt.DockWidgetArea.TopDockWidgetArea, win.dock_terminal)
    win._on_reset_layout_action()
    check("3l ↩️ 重置 = 默认摆放 + 保存",
          win.dockWidgetArea(win.dock_terminal) == Qt.DockWidgetArea.RightDockWidgetArea
          and any("重置为默认" in t for t in logs))
    s = fake_settings()
    state_after_reset = s.value("state")
    check("3m 重置后盘上 state 已更新（下次启动也是默认位）",
          isinstance(state_after_reset, QByteArray) and not state_after_reset.isEmpty())

    # —— 3n dock_intent 坏 JSON 不炸（防御） ——
    s.setValue("dock_intent", "{not-json")
    s.setValue("layout_version", mw_mod._LAYOUT_VERSION)
    s.sync()
    win._load_layout()
    check("3n 坏 intent JSON 静默忽略（不抛错、布局照常还原）",
          win.dockWidgetArea(win.dock_terminal) == Qt.DockWidgetArea.RightDockWidgetArea)

    # ══════════════════ 3b. 几何校验门槛（v5 二次毒案）══════════════════
    # 2026-09-16 真机 `python main.py` 启动即崩：注册表 geometry blob 存于
    # 最大化态（状态字 word[11]=0x02000000 + 还原中的小客户区矩形），
    # restoreGeometry+restoreState 后首次 show() 触发 Chromium 合成器原生
    # 崩。版本门槛拦不住（Dock 结构没变），故加**几何校验门槛** + 保存卫生。
    import struct

    # —— 校验器（纯函数，真窗口产真 blob：offscreen 最大化照常落状态字）——
    probe = QMainWindow()
    probe.resize(700, 500)
    probe.show()
    poison_blob = probe.saveGeometry()           # 正常态 → 合法 blob
    probe.setWindowState(Qt.WindowState.WindowMaximized)
    maximized_blob = probe.saveGeometry()        # 最大化态 → 毒 blob（同用户注册表签名）
    probe.setWindowState(Qt.WindowState.WindowNoState)
    ok, maxi = MainWindow._inspect_geometry_blob(poison_blob)
    check("3o 正常态 blob 放行", ok is True and maxi is False, (ok, maxi))
    ok, maxi = MainWindow._inspect_geometry_blob(maximized_blob)
    check("3p 毒 blob（最大化态存盘）→ 拒用且报最大化偏好",
          ok is False and maxi is True, (ok, maxi))
    data = bytearray(bytes(poison_blob))
    struct.pack_into(">i", data, 12, -6)         # word[3]=外框 y1=-6（贴顶）
    ok, maxi = MainWindow._inspect_geometry_blob(QByteArray(bytes(data)))
    check("3q 贴顶负 y1（-6px）合法不误拒（有符号解读，无符号当巨数误拒）",
          ok is True and maxi is False, (ok, maxi))
    bad_magic = bytearray(bytes(poison_blob))
    struct.pack_into(">i", bad_magic, 0, 0x0BADBEEF)
    insane = bytearray(bytes(poison_blob))
    struct.pack_into(">i", insane, 24, 100000)   # word[6]=客户区 x1 巨大 → lo>hi
    check("3r 畸形 blob（短/坏 magic/矩形逆序）一律拒且不误报最大化",
          MainWindow._inspect_geometry_blob(QByteArray(b"\x01\xd9")) == (False, False)
          and MainWindow._inspect_geometry_blob(QByteArray(bytes(bad_magic))) == (False, False)
          and MainWindow._inspect_geometry_blob(QByteArray(bytes(insane))) == (False, False))

    # —— 保存卫生：最大化态不覆写 geometry（毒源隔离）——
    win.setWindowState(Qt.WindowState.WindowNoState)
    win._save_layout()                            # 先存一份正常态基线（有效 state）
    s = fake_settings()
    s.setValue("geometry", QByteArray(b"SENTINEL-NORMAL-GEOM"))
    s.setValue("layout_maximized", False)
    s.sync()
    win.setWindowState(Qt.WindowState.WindowMaximized)
    win._save_layout()
    s = fake_settings()
    check("3s 最大化时保存：geometry 不被覆写（毒源隔离）+ layout_maximized=true",
          bytes(s.value("geometry")) == b"SENTINEL-NORMAL-GEOM"
          and str(s.value("layout_maximized")).lower() == "true",
          (s.value("geometry"), s.value("layout_maximized")))
    sz = s.value("size")
    check("3s2 最大化时 size 落还原矩形（非全屏，重开不至于占满）",
          isinstance(sz, QSize) and sz == win.normalGeometry().size(),
          (sz, win.normalGeometry().size()))

    # —— 加载门槛：毒 geometry → 不还原 + 干净窗口上重建最大化 ——
    win.setWindowState(Qt.WindowState.WindowNoState)
    s = fake_settings()
    s.setValue("geometry", maximized_blob)        # 有效 state/version + 毒 geometry
    s.remove("layout_maximized")
    s.sync()
    normal_before = win.geometry()
    win._load_layout()
    check("3t 毒 geometry 拒还原（还原矩形不中毒）+ 最大化偏好重建（setWindowState）",
          win.isMaximized() and win.normalGeometry() == normal_before,
          (win.isMaximized(), win.normalGeometry(), normal_before))

    # —— IniFormat bool 陷阱：layout_maximized 存的是 "true"/"false" 字符串，
    #     bool("false") 是 True——必须显式解析（output_auto_hide 踩过的坑）——
    win.setWindowState(Qt.WindowState.WindowNoState)
    s = fake_settings()
    s.setValue("geometry", poison_blob)
    s.setValue("layout_maximized", "false")
    s.sync()
    win._load_layout()
    check("3u layout_maximized='false' 字符串 → 不最大化（IniFormat bool 陷阱）",
          not win.isMaximized())
    s.setValue("layout_maximized", "true")
    s.sync()
    win._load_layout()
    check("3v layout_maximized='true' → 正常 blob 照常还原 + 最大化偏好恢复",
          win.isMaximized())
    win.setWindowState(Qt.WindowState.WindowNoState)

    # ══════════════════ 4. 源码漂移守卫 ══════════════════
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    with open(os.path.join(root, "ui", "main_window.py"), "r", encoding="utf-8") as f:
        src = f.read()
    check("4a _LAYOUT_VERSION = 5（v4 存量 geometry+state 组合原生崩溃，作废重摆）",
          "_LAYOUT_VERSION = 5" in src)
    check("4b 不接线 visibilityChanged（tab 切换会误记关闭；docstring 提及不算）",
          "visibilityChanged.connect" not in src)
    check("4c 意图写入只在 toggled 槽（= checked）",
          "self._dock_visible_intent[dock.objectName()] = checked" in src)
    check("4d 页面门控置灰接线（可见性 = 页面门控 ∧ 意图 ∧ ¬空闲自动隐藏；"
          "门控参数 = outputs_allowed，开始工作/代码开发两页共享）",
          "setEnabled(outputs_allowed)" in src
          and "is_start_page)" not in src
          and "dock.setVisible(visible)" in src
          and "self._dock_visible_intent.get(name, True)" in src
          and "not self._output_auto_hidden" in src)
    check("4e 意图独立持久化（json.dumps，不进 saveState）",
          'setValue("dock_intent", json.dumps' in src
          and "json.loads(intent_raw)" in src)
    check("4f 版本双门槛", "int(version) == _LAYOUT_VERSION" in src
          and "restored = self.restoreState(state)" in src)
    check("4g 窗口/布局子菜单存在",
          'addMenu("🪛 窗口")' in src and 'addMenu("📐 布局")' in src
          and "💾 保存当前布局" in src and "🔄 还原已保存布局" in src
          and "↩️ 重置为默认布局" in src)
    check("4h 每类型一终端 Dock 已删（v1 形态）",
          "_terminal_docks" not in src and "_terminal_stacks" not in src)
    check("4m 代码编辑器 Dock 已删（「代码开发」独立页形态：项目切换条包住"
          " _editor_stack，勿回退）",
          "dock_editor" not in src
          and "self.stacked_widget.addWidget(self._code_dev_page)" in src
          and "self._editor_stack.addWidget(self._editor_placeholder)" in src
          and '"代码编辑器"' not in src)
    check("4j 中央占位塌 0（setFixedSize(0,0)，防吞空白）",
          "setFixedSize(0, 0)" in src)
    check("4k 默认尺寸显式给（resizeDocks，不靠 sizeHint）",
          "resizeDocks(" in src)
    # 启动顺序回归：真实 MainWindow 构造无法在沙箱跑（WebEngine），此处断言
    # _setup_ui 源码先建 Dock 再建菜单栏——🪛 窗口子菜单在 _build_menu_bar 里
    # 迭代 _all_docks()，顺序反了即真机 AttributeError 启动崩溃（事故过一次）
    _s = src.index("def _setup_ui(self")
    _e = src.index("\n    def ", _s)
    _body = src[_s:_e]
    check("4i 启动顺序：_setup_ui 先 _setup_dock_output() 后 _build_menu_bar()",
          _body.index("self._setup_dock_output()") < _body.index("self._build_menu_bar()"))
    # 左导航开关（2026-09 折叠改版）：Ctrl+B 改绑折叠 action_nav_fold（用户拍板
    # 折叠是主交互）；整栏显隐仍是 dock_nav.toggleViewAction() 复用（同一
    # action 双菜单位置、intent 接线白拿），但**无快捷键**；绝不接 visibilityChanged
    check("4n Ctrl+B 改绑折叠导航（action_nav_fold），整栏显隐无快捷键",
          'self.action_nav_fold.setShortcut(QKeySequence("Ctrl+B"))' in src
          and "nav_toggle.setShortcut" not in src
          and "self.dock_nav.toggleViewAction()" in src
          and 'nav_toggle.setText("切换左侧导航栏")' in src
          and "◀ 收起导航" in src)
    # 首页门控（用户拍板「在首页，输出窗口应该自动隐藏」）：Tab 0 不算开始
    # 工作态；Tab 切换也走输出区收敛点（与 _on_tab_changed 的 workspace 激活
    # 分工，经 currentChanged 第二连接）
    check("4o 首页 Tab 门控：_is_start_page 叠加项目 Tab 条件 + Tab 切换接收敛点",
          "return self.project_tabs.currentIndex() > 0" in src
          and "self.project_tabs.currentChanged.connect("
              "self._on_output_area_context_changed)" in src
          and "self._on_output_area_context_changed()" in src)
    # 几何校验门槛（v5 二次毒案，2026-09-16）：最大化态存盘的 geometry blob
    # 是原生崩溃毒源（版本门槛拦不住——Dock 结构没变），加载侧校验 + 保存侧
    # 卫生双管；布局 contract ⑦
    check("4p 几何双门槛：_inspect_geometry_blob 校验 + 保存卫生（最大化不覆写）",
          "def _inspect_geometry_blob" in src
          and "self._inspect_geometry_blob(geometry)" in src
          and 'settings.setValue("layout_maximized", maximized)' in src
          and "self.normalGeometry()" in src
          and "Qt.WindowState.WindowMaximized" in src)

    print(f"\n=== view_layout: {PASSED} passed, {FAILED} failed ===")
    # 收尾卫生（offscreen 勿 processEvents）：先停表再显式关窗，把 C++ 析构
    # 拉回受控顺序——解释器落幕后 QApplication 析构阶段会原生中止（exit 127
    # 无 traceback，faulthandler 也拍不到栈），显式分步回收可定位也可避免
    win._output_idle_timer.stop()
    probe.hide()
    win.hide()
    gwin.hide()
    del win, gwin, probe
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
