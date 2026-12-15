# -*- coding: utf-8 -*-
"""左侧导航折叠验证（ui/components/nav_sidebar.py + main_window 接线）。

契约（勿回退）：
  ① 56px 图标条：折叠态 item 文本 = emoji（与工具栏同套 🚀📦📚🧩⚙️）、
     全名进 tooltip、选中高亮仍走 QSS :selected；**默认全展开**（用户原则
     「不要默认隐藏」——盘上无偏好时绝不自作主张折叠）。
  ② 悬停临时展开：折叠页鼠标进入 → 展开但不落偏好；离开 300ms 收回
     （重进取消）；由此产生的临时态变化不持久化、不发 collapsed_changed。
  ③ 每页偏好记忆：toggle 只翻当前页；切页应用该页偏好（有效态翻转才发
     collapsed_changed）；持久化经 _layout_settings 的 nav_page_collapsed
     （JSON，照 dock_intent 模式）。
  ④ P1 自适应宽度：展开宽 120~300 可拖；**吸收规则**（切页/折叠时把落在
     展开区间的当前 dock 宽记为记忆宽）防「拖到 250 后每切一页被拽回 180」。
  ⑤ Ctrl+B 改绑折叠 action_nav_fold（用户拍板）；整栏显隐
     （dock_nav.toggleViewAction）保留但无快捷键；绝不接 visibilityChanged。
  ⑥ 导航 Dock 标题栏常隐（56px 放不下「导航」二字、悬停展开不换标题栏不闪）。

环境：组件级直接离屏构造（纯 QtWidgets 零 WebEngine）；宿主接线用裸
QMainWindow + 真 NavSidebar + MainWindow 方法直挂（勿实例化 MainWindow——
它经 StartWorkPanel 拉 WebEngine）。offscreen resizeDocks 的像素效果不保证
（无事件循环），宽度断言一律走 _resize_nav_dock 间谍 + desired_width()。
"""
import json
import os
import re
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
    from PyQt6.QtCore import QEvent, QPointF, QPoint, QSettings, Qt, QTimer
    from PyQt6.QtGui import QAction, QMouseEvent
    from PyQt6.QtWidgets import (
        QApplication,
        QDockWidget,
        QMainWindow,
        QStackedWidget,
        QWidget,
    )
    from ui.components.nav_sidebar import (
        NavSidebar,
        NAV_COLLAPSED_WIDTH,
        NAV_DEFAULT_EXPANDED_WIDTH,
        NAV_EXPANDED_MAX,
        NAV_EXPANDED_MIN,
        NAV_ITEMS,
        NAV_RETRACT_MS,
        PAGE_ORDER,
    )
    from ui.main_window import MainWindow
    from ui.widgets import theme as theme_mod

    app = QApplication([])

    def signals_recorder(sb):
        """挂两个记录表，返回 (collapsed, hover)。"""
        collapsed, hover = [], []
        sb.collapsed_changed.connect(collapsed.append)
        sb.hover_expand_changed.connect(hover.append)
        return collapsed, hover

    # ══════════════════ 1. 组件单体 ══════════════════
    sb = NavSidebar()
    check("1a objectName navSidebar / menu_list = leftNav",
          sb.objectName() == "navSidebar"
          and sb.menu_list.objectName() == "leftNav")
    check("1b 四个固定入口且顺序 = PAGE_ORDER",
          sb.menu_list.count() == 4
          and [sb.menu_list.item(i).data(Qt.ItemDataRole.UserRole)
               for i in range(len(PAGE_ORDER))] == PAGE_ORDER)
    check("1c 提案定值常量",
          NAV_COLLAPSED_WIDTH == 56 and NAV_RETRACT_MS == 300
          and NAV_EXPANDED_MIN == 120 and NAV_EXPANDED_MAX == 300
          and NAV_DEFAULT_EXPANDED_WIDTH == 180)
    check("1d 默认全展开（不要默认隐藏）",
          sb.is_collapsed() is False and sb.is_temp_expanded() is False
          and sb.is_effectively_expanded() and sb.desired_width() == 180)
    check("1e 初始文本 = 全名、tooltip 空",
          all(sb.menu_list.item(i).text() == NAV_ITEMS[i][1] for i in range(len(PAGE_ORDER)))
          and all(sb.menu_list.item(i).toolTip() == "" for i in range(len(PAGE_ORDER))))
    check("1f emoji 与工具栏同套", [e for _k, _n, e in NAV_ITEMS]
          == ["📝", "📂", "🧩", "⚙️"])
    check("1g 折叠按钮初态 ◀ 收起 + NoFocus（点击不抢列表选中）",
          sb._fold_btn.text() == "◀ 收起"
          and sb._fold_btn.focusPolicy() == Qt.FocusPolicy.NoFocus)
    check("1h 展开宽度约束 120~300",
          sb.minimumWidth() == 120 and sb.maximumWidth() == 300)

    # ══════════════════ 2. 折叠视觉 ══════════════════
    c_sig, h_sig = signals_recorder(sb)
    sb.toggle()
    check("2a toggle → 折叠 + collapsed_changed(True)",
          sb.is_collapsed() and c_sig == [True] and h_sig == [])
    check("2b 折叠态 item 文本 = emoji、tooltip = 全名",
          all(sb.menu_list.item(i).text() == NAV_ITEMS[i][2] for i in range(len(PAGE_ORDER)))
          and all(sb.menu_list.item(i).toolTip() == NAV_ITEMS[i][1]
                  for i in range(len(PAGE_ORDER))))
    check("2c 折叠态宽度约束 56/56（fixedWidth）",
          sb.minimumWidth() == 56 and sb.maximumWidth() == 56)
    check("2d navCollapsed 动态属性 True（QSS 属性选择器的依据）",
          sb.menu_list.property("navCollapsed") is True)
    check("2e 折叠按钮翻 ▶ + 展开提示",
          sb._fold_btn.text() == "▶"
          and "展开导航" in sb._fold_btn.toolTip()
          and "Ctrl+B" in sb._fold_btn.toolTip())
    check("2f 折叠态 desired_width = 56", sb.desired_width() == 56)
    sb.toggle()
    check("2g 再 toggle 全还原（文本/tooltip/约束/按钮/属性）",
          c_sig == [True, False]
          and all(sb.menu_list.item(i).text() == NAV_ITEMS[i][1] for i in range(len(PAGE_ORDER)))
          and all(sb.menu_list.item(i).toolTip() == "" for i in range(len(PAGE_ORDER)))
          and sb.minimumWidth() == 120 and sb.maximumWidth() == 300
          and sb._fold_btn.text() == "◀ 收起"
          and sb.menu_list.property("navCollapsed") is False
          and sb.desired_width() == 180)

    # ══════════════════ 3. 每页偏好内存 ══════════════════
    sb2 = NavSidebar()
    sb2.set_page("files")
    sb2.toggle()
    check("3a toggle 只翻当前页（products）",
          sb2.page_prefs() == {"files": True}
          and sb2.is_collapsed() and sb2.current_key() == "files")
    sb2.set_page("start")
    check("3b 切回 start 仍展开（每页各自记忆）",
          sb2.is_collapsed() is False and sb2.desired_width() == 180)
    sb3 = NavSidebar()
    sb3.set_page_prefs({"files": True, "bad_key": True, "start": "x",
                        "settings": False})
    check("3c set_page_prefs 剔非法键 + bool 归一",
          sb3.page_prefs() == {"files": True, "start": True, "settings": False})
    sb3.set_expanded_width(50)
    check("3d expanded_width 钳制下限 120", sb3.expanded_width() == 120)
    sb3.set_expanded_width(999)
    check("3e expanded_width 钳制上限 300", sb3.expanded_width() == 300)
    sb3f = NavSidebar()   # 新壳（sb3 当前页 start 已被 3c 折叠，desired 恒 56）
    sb3f.set_expanded_width(220)
    check("3f 合法值直收 + desired_width 跟随", sb3f.expanded_width() == 220
          and sb3f.desired_width() == 220)

    # ══════════════════ 4. 信号契约 ══════════════════
    sb4 = NavSidebar()
    c4, h4 = signals_recorder(sb4)
    sb4.set_page("files")  # 同为展开 → 有效态没翻 → 不发
    check("4a 同态切页不发 collapsed_changed", c4 == [] and h4 == [])
    sb4.toggle()             # products 折叠 → 发 True
    sb4.set_page("start")    # 折叠页 → 展开页 → 翻转 → 发 False
    check("4b 切页有效态翻转发 collapsed_changed",
          c4 == [True, False], c4)
    sb4.set_page("files")
    sb4.set_page("settings")   # products 折叠 → settings 展开：翻转发；再切 products 又翻
    check("4c 往返切页各发一次", len(c4) == 4, c4)
    sb4.set_page("files")
    sb4.set_page("files")  # 同键 no-op
    check("4d 同键 set_page no-op", len(c4) == 5, c4)

    # ══════════════════ 5. 悬停临时展开（直调 handle，离屏确定性） ══════════════════
    sb5 = NavSidebar()
    c5, h5 = signals_recorder(sb5)
    sb5.toggle()                       # start 折叠（无鼠标 → 直接 56）
    sb5._handle_enter()
    check("5a enter → 临时展开（视觉还原但偏好不变）",
          sb5.is_temp_expanded() and sb5.is_effectively_expanded()
          and sb5.page_prefs() == {"start": True}
          and sb5.menu_list.item(0).text() == "工作台"
          and h5 == [True])
    check("5b 临时展开宽度约束解除（120~300）",
          sb5.minimumWidth() == 120 and sb5.maximumWidth() == 300)
    check("5c 临时展开 desired_width = 记忆展开宽",
          sb5.desired_width() == NAV_DEFAULT_EXPANDED_WIDTH)
    sb5._handle_leave()
    check("5d leave → 300ms 收回定时器已启动",
          sb5._retract_timer.isActive() and sb5.is_temp_expanded())
    sb5._handle_enter()
    check("5e 重进取消定时器、维持临时展开",
          not sb5._retract_timer.isActive() and sb5.is_temp_expanded()
          and h5 == [True])
    sb5._handle_leave()
    sb5._retract()
    check("5f 到点收回：临时态结束、hover(False)、collapsed_changed 零发射",
          sb5.is_temp_expanded() is False and sb5.is_collapsed()
          and h5 == [True, False] and c5 == [True]
          and sb5.desired_width() == 56
          and sb5.menu_list.item(0).text() == "📝")
    sb5._retract()   # 幂等：已收回再收不炸不发
    check("5g 收回幂等", h5 == [True, False])
    check("5h 悬停全程偏好零写入", sb5.page_prefs() == {"start": True})

    # ══════════════════ 6. 空白区双击（item 双击绝不触发） ══════════════════
    sb6 = NavSidebar()
    nl = sb6.menu_list
    nl.resize(180, 400)
    nl.show()
    nl.doItemsLayout()
    fired = []
    nl.empty_area_double_clicked.connect(lambda: fired.append(1))
    item_rect = nl.visualItemRect(nl.item(0))
    check("6a 布局后 item 有几何（indexAt 前提）", item_rect.height() > 0)
    empty_pos = QPointF(nl.width() - 4, nl.height() - 4)   # 列表底部空白
    check("6b 该点确无 item", not nl.indexAt(empty_pos.toPoint()).isValid())
    # ⚠️ 事件必须发给 viewport() 不是列表本身：QAbstractScrollArea 的鼠标
    # 事件经 viewportEvent 派发（真实点击也走这条路），直接 sendEvent(list)
    # 根本到不了 mouseDoubleClickEvent（探针实证过，勿改回）。
    ev = QMouseEvent(QEvent.Type.MouseButtonDblClick, empty_pos,
                     Qt.MouseButton.LeftButton, Qt.MouseButton.LeftButton,
                     Qt.KeyboardModifier.NoModifier)
    QApplication.sendEvent(nl.viewport(), ev)
    check("6c 空白双击发信号", fired == [1])
    item_pos = QPointF(item_rect.center())
    ev2 = QMouseEvent(QEvent.Type.MouseButtonDblClick, item_pos,
                      Qt.MouseButton.LeftButton, Qt.MouseButton.LeftButton,
                      Qt.KeyboardModifier.NoModifier)
    QApplication.sendEvent(nl.viewport(), ev2)
    check("6d item 上双击不发（选中语义归列表）", fired == [1])
    ev3 = QMouseEvent(QEvent.Type.MouseButtonDblClick, empty_pos,
                      Qt.MouseButton.RightButton, Qt.MouseButton.RightButton,
                      Qt.KeyboardModifier.NoModifier)
    QApplication.sendEvent(nl.viewport(), ev3)
    check("6e 非左键双击不发", fired == [1])

    # ══════════════════ 7. 宿主接线：宽度 / 吸收 / snap-back ══════════════════
    ini_dir = tempfile.mkdtemp(prefix="wb_navcoll_")

    def make_host(tag):
        """裸 QMainWindow + 真 NavSidebar Dock + 方法嫁接 + resize 间谍。"""
        win = QMainWindow()
        win.setObjectName(f"host_{tag}")
        _central = QWidget()
        _central.setFixedSize(0, 0)
        win.setCentralWidget(_central)
        win.nav_sidebar = NavSidebar()
        win.menu_list = win.nav_sidebar.menu_list
        dock = QDockWidget("导航", win)
        dock.setObjectName("导航")
        dock.setWidget(win.nav_sidebar)
        win.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, dock)
        win.dock_nav = dock
        stack = QStackedWidget()
        stack.addWidget(QWidget())
        stack.addWidget(QWidget())
        win.stacked_widget = stack
        center = QDockWidget("主视图", win)
        center.setObjectName("主视图")
        center.setWidget(stack)
        win.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, center)
        win.action_nav_fold = QAction("◀ 收起导航", win, checkable=True)
        for name in ("_nav_key_for_index", "_apply_nav_page_state",
                     "_apply_nav_width_if_needed", "_toggle_nav_fold",
                     "_on_nav_collapsed_changed", "_on_nav_hover_expand_changed",
                     "_resize_nav_dock", "_sync_nav_action_checked",
                     "_nav_state_payload", "_save_nav_prefs",
                     "_load_nav_prefs", "_restore_nav_prefs",
                     "_save_layout"):
            setattr(win, name, getattr(MainWindow, name).__get__(win))
        win._resize_calls = []
        real_resize = win._resize_nav_dock

        def spy(w):
            win._resize_calls.append(w)
            real_resize(w)
        win._resize_nav_dock = spy
        # 信号接线复刻 _connect_signals（生产在 _connect_signals 里连；
        # 缺了它 toggle 只改视觉、宿主不调宽度/不落盘）
        win.nav_sidebar.collapsed_changed.connect(win._on_nav_collapsed_changed)
        win.nav_sidebar.hover_expand_changed.connect(
            win._on_nav_hover_expand_changed)
        win.nav_sidebar.menu_list.empty_area_double_clicked.connect(
            win._toggle_nav_fold)
        return win

    def host_settings(win, path):
        win._layout_settings = lambda: QSettings(path, QSettings.Format.IniFormat)

    # 7a 折叠/展开经宿主走 spy + 菜单勾选同步。offscreen 下 dock 实际宽度
    # 不可预测（无事件循环的布局），width() 一并打桩定基线，吸收才可断言。
    w1 = make_host("a")
    w1.show()
    host_settings(w1, os.path.join(ini_dir, "a.ini"))
    w1.dock_nav.width = lambda: 220        # 确定基线（∈ 展开区间 → 吸收为恒等）
    w1.nav_sidebar.set_expanded_width(220)
    w1._toggle_nav_fold()
    check("7a 折叠：spy 收 56 + 偏好落盘 + 菜单勾选同步",
          w1._resize_calls == [56]
          and w1.nav_sidebar.is_collapsed()
          and w1.action_nav_fold.isChecked())
    w1.dock_nav.width = lambda: 56
    w1._toggle_nav_fold()
    check("7b 展开：spy 收记忆宽 220 + 菜单取消勾选",
          w1._resize_calls == [56, 220]
          and not w1.action_nav_fold.isChecked())
    w1._toggle_nav_fold()   # 7b 展开把 {"start": False} 覆盖落盘了；再折叠取最新态
    s1 = QSettings(os.path.join(ini_dir, "a.ini"), QSettings.Format.IniFormat)
    check("7c 折叠偏好已持久化（nav_page_collapsed）",
          json.loads(s1.value("nav_page_collapsed"))["collapsed"]
          == {"start": True})

    # 7d 吸收规则：拖到 250 后折叠 → 250 成为记忆宽（防拖宽丢失）
    w2 = make_host("d")
    w2.show()
    host_settings(w2, os.path.join(ini_dir, "d.ini"))
    w2.dock_nav.width = lambda: 250          # 模拟拖宽（offscreen resizeDocks 不生效）
    w2.dock_nav.isVisible = lambda: True
    w2._toggle_nav_fold()
    check("7d 折叠时吸收当前宽 250 为记忆展开宽",
          w2.nav_sidebar.expanded_width() == 250
          and w2._resize_calls[-1] == 56)
    w2.dock_nav.width = lambda: 56
    w2._toggle_nav_fold()
    check("7e 展开回记忆宽 250（56 不被吸收）",
          w2.nav_sidebar.expanded_width() == 250
          and w2._resize_calls[-1] == 250)

    # 7f snap-back：拖 250 → 切页往返不回弹 180
    w3 = make_host("f")
    w3.show()
    host_settings(w3, os.path.join(ini_dir, "f.ini"))
    w3.dock_nav.width = lambda: 250
    w3.dock_nav.isVisible = lambda: True
    w3._apply_nav_page_state(0)              # 吸收 250
    w3._apply_nav_page_state(1)              # 切走
    w3._apply_nav_page_state(0)              # 切回
    check("7f 切页往返记忆宽保持 250（snap-back 已防）",
          w3.nav_sidebar.expanded_width() == 250
          and 180 not in w3._resize_calls and 250 not in w3._resize_calls)
    # 7g 越界宽度不吸收（56 折叠态 / 320 超上限都不进记忆）
    w3.dock_nav.width = lambda: 56
    w3._apply_nav_page_state(1)
    check("7g 折叠宽 56 不被吸收", w3.nav_sidebar.expanded_width() == 250)

    # ══════════════════ 8. 切页 × 悬停矩阵（组件级） ══════════════════
    sb8 = NavSidebar()
    c8, h8 = signals_recorder(sb8)
    sb8.toggle()                              # start 折叠
    sb8.set_page("settings")
    sb8.toggle()                              # settings 也折叠
    sb8.set_page("start")
    sb8.underMouse = lambda: True
    sb8._handle_enter()                       # start 折叠页临时展开
    sb8.set_page("settings")                  # 临时展开中切到另一折叠页
    # c8 三条都是铺垫发射：toggle(start)=True、set_page("settings" 展开页)=False、
    # toggle(settings)=True；**互切本身零新增**（最后两次 set_page 无翻转）
    check("8a 折叠页间互切：保持临时展开、偏好不变、无 collapsed_changed",
          sb8.is_temp_expanded() and sb8.current_key() == "settings"
          and sb8.page_prefs() == {"start": True, "settings": True}
          and c8 == [True, False, True] and h8 == [True])
    sb8.underMouse = lambda: False
    sb8._handle_leave()
    sb8._retract()
    check("8b 离开后收回 56（两页偏好原样）",
          sb8.is_temp_expanded() is False and sb8.desired_width() == 56
          and sb8.page_prefs() == {"start": True, "settings": True}
          and h8 == [True, False])
    sb8.underMouse = lambda: True
    sb8._handle_enter()                       # settings 折叠页再临时展开
    sb8.set_page("files")                   # 切到展开页：临时态结束、真展开
    check("8c 临时展开中切展开页：定时器停、真展开（默认记忆宽 180）、偏好零变化",
          sb8.is_temp_expanded() is False
          and not sb8._retract_timer.isActive()
          and sb8.is_effectively_expanded()
          and sb8.desired_width() == 180
          and sb8.page_prefs() == {"start": True, "settings": True})
    check("8d 8c 不发 collapsed_changed（有效态一直是展开）", len(c8) == 3, c8)
    # 8e 折叠页间互切（鼠标不在）：宽度恒 56，互不串扰
    sb8.underMouse = lambda: False
    sb8.set_page("start")
    check("8e 切回折叠页直接 56", sb8.is_collapsed()
          and sb8.desired_width() == 56)

    # ══════════════════ 9. 持久化（JSON 往返 / 坏值 / 恢复纠宽） ══════════════════
    w4 = make_host("p")
    w4.show()
    ini4 = os.path.join(ini_dir, "p.ini")
    host_settings(w4, ini4)
    w4._toggle_nav_fold()                     # start 折叠 + 落盘
    s4 = QSettings(ini4, QSettings.Format.IniFormat)
    payload = json.loads(s4.value("nav_page_collapsed"))
    check("9a 落盘结构 {collapsed, expanded_width}",
          set(payload.keys()) == {"collapsed", "expanded_width"}
          and payload["collapsed"] == {"start": True}
          and isinstance(payload["expanded_width"], int))

    def restore_with(raw_value):
        """新壳 + 指定盘值 → _restore_nav_prefs，返回 (壳, 盘值解析结果)。"""
        ini = os.path.join(ini_dir, f"r{abs(hash(str(raw_value))) % 99999}.ini")
        s = QSettings(ini, QSettings.Format.IniFormat)
        s.setValue("nav_page_collapsed", raw_value)
        s.sync()
        w = make_host("r")
        w.show()
        host_settings(w, ini)
        w._restore_nav_prefs()
        return w

    w5 = restore_with(json.dumps({"collapsed": {"files": True},
                                  "expanded_width": 240}))
    # offscreen resizeDocks 不生效（dock 实际宽≠240）——桩成记忆宽，切页发射引发
    # 的宿主吸收才幂等；真机上 resizeDocks 已真把 dock 摆到 240，同一语义
    w5.dock_nav.width = lambda: 240
    check("9b 偏好恢复：products 折叠 + 记忆宽 240",
          w5.nav_sidebar.page_prefs() == {"files": True}
          and w5.nav_sidebar.expanded_width() == 240)
    w5.nav_sidebar.set_page("files")
    check("9c 折叠偏好页 desired 56 / 展开页 desired 240",
          w5.nav_sidebar.desired_width() == 56)
    w5.nav_sidebar.set_page("start")
    check("9d 展开偏好页 desired = 记忆宽 240（restoreState 焐熟 56 的纠偏源）",
          w5.nav_sidebar.desired_width() == 240)
    w6 = restore_with("{not-json")
    check("9e 坏 JSON → 默认全展开 + 默认宽 180（不要默认隐藏）",
          w6.nav_sidebar.page_prefs() == {}
          and w6.nav_sidebar.expanded_width() == 180
          and w6.nav_sidebar.is_collapsed() is False)
    w7 = restore_with(json.dumps({"collapsed": ["bad"], "expanded_width": "x"}))
    check("9f 结构坏（列表/字符串）→ 逐项回默认",
          w7.nav_sidebar.page_prefs() == {}
          and w7.nav_sidebar.expanded_width() == 180)

    # ══════════════════ 10. 宿主源码漂移守卫 ══════════════════
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    with open(os.path.join(root, "ui", "main_window.py"),
              encoding="utf-8") as f:
        src = f.read()
    check("10a Ctrl+B 绑折叠 action_nav_fold（用户拍板改绑）",
          'self.action_nav_fold.setShortcut(QKeySequence("Ctrl+B"))' in src
          and "◀ 收起导航" in src)
    check("10b 整栏显隐无快捷键（原 nav_toggle.setShortcut 已删）",
          "nav_toggle.setShortcut" not in src
          and 'bind(nav_toggle, "切换左侧导航栏")' in src
          and "self.dock_nav.toggleViewAction()" in src)
    check("10c _on_menu_changed 接 _apply_nav_page_state",
          "_apply_nav_page_state(index)" in _func_body(src, "_on_menu_changed"))
    check("10d _on_dock_action_toggled 含导航宽度自愈（toggled，非 visibilityChanged）",
          "dock is self.dock_nav" in _func_body(src, "_on_dock_action_toggled")
          and "_apply_nav_width_if_needed" in _func_body(src, "_on_dock_action_toggled")
          and "visibilityChanged.connect" not in src)
    check("10e _save_layout 落导航偏好（_save_nav_prefs）",
          "_save_nav_prefs" in _func_body(src, "_save_layout"))
    check("10f _load_layout 在回退分支前恢复导航偏好（blob 焐熟 56 的纠正时序）",
          "_restore_nav_prefs" in _func_body(src, "_restore_dock_layout")
          and _func_body(src, "_restore_dock_layout").index("_restore_nav_prefs")
          < _func_body(src, "_restore_dock_layout").index("if not restored"))
    check("10g 导航 Dock 标题栏常隐（56px 放不下、悬停展开不闪）",
          "self.dock_nav.setTitleBarWidget(QWidget())" in src)
    check("10h 导航真容器（NavSidebar + menu_list 别名，勿回退为裸 QListWidget）",
          "self.nav_sidebar = NavSidebar()" in src
          and "self.menu_list = self.nav_sidebar.menu_list" in src)
    check("10i 布局重置后纠正导航宽（默认摆 180 → 按偏好纠 56）",
          _func_body(src, "_apply_default_dock_layout").endswith(
              "self._apply_nav_width_if_needed()")
          or "_apply_nav_width_if_needed()" in _func_body(src, "_apply_default_dock_layout"))
    check("10j 触发用 triggered（非 toggled）+ 显式回写同步（防 setChecked 反向触发）",
          "self.action_nav_fold.triggered.connect(self._toggle_nav_fold)" in src)

    # ══════════════════ 11. 组件源码 + 主题守卫 ══════════════════
    with open(os.path.join(root, "ui", "components", "nav_sidebar.py"),
              encoding="utf-8") as f:
        nsrc = f.read()
    check("11a 组件零硬编码色（无 #rrggbb / 无 setStyleSheet）",
          not re.search(r"#[0-9a-fA-F]{3,8}\b", nsrc)
          and "setStyleSheet" not in nsrc)
    check("11b 收回定时器真接线（timeout → _retract）",
          "self._retract_timer.timeout.connect(self._retract)" in nsrc
          and "setInterval(NAV_RETRACT_MS)" in nsrc)
    _toggle_body = nsrc[nsrc.index("def toggle("):]
    check("11c toggle 先改视觉后 emit（宿主 resizeDocks 落在合法约束内）",
          _toggle_body.index("self._apply_state()")
          < _toggle_body.index("self.collapsed_changed.emit"))

    for theme_name in ("light", "dark"):
        qss = theme_mod.build_qss(theme_mod.THEMES[theme_name])
        check(f"11d-{theme_name} 折叠三选择器齐备 + 无 @@ 残留",
              'QListWidget#leftNav[navCollapsed="true"]' in qss
              and "QWidget#navSidebar" in qss
              and "QPushButton#navFoldBtn" in qss
              and "@@" not in qss)
    check("11e 折叠态不另设选中样式（沿用既有 :selected，一处真相）",
          'QListWidget#leftNav[navCollapsed="true"]::item:selected' not in
          theme_mod.build_qss(theme_mod.THEMES["light"]))

    print(f"\n=== nav_collapse: {PASSED} passed, {FAILED} failed ===")
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
