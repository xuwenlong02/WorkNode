"""终端标签容器：单个「终端」Dock 内的多标签终端页。

纯 UI 组件、零终端生命周期业务——PTY 的拉起（创建 TerminalWidget）与停止
（widget.stop()）全在宿主 MainWindow；本控件只发请求信号、收 add/remove
指令（高内聚低耦合：换终端实现不动这里，改标签交互不动宿主）。

动态终端形态（勿回退为「每类型一个 Dock」）：
- Dock 集合与 objectName 必须固定（saveState 依赖），动态多实例只能
  单 Dock + 标签页承载；
- 默认 0 个终端（空状态提示「点击 ➕ 新建」），不限个数，用户经 ➕ 菜单
  选类型创建，标签可关闭（关闭请求交宿主停 PTY）；
- ➕ 挂**标签栏同行右侧**（QTabWidget 右上角 corner widget，VSCode 式，
  用户指定的形态）。空状态是**覆盖层**——盖在标签栏下方的页区上，而不是
  用 QStackedWidget 把 QTabWidget 整个换走：换页会连标签栏 + corner 里的
  ➕ 一起藏掉（真机反馈过「提示点 ➕ 底下却没有 ➕」，那正是当初 ➕ 被迫
  顶到独立一行的根因）；QTabWidget 空时不收标签栏，corner 里的 ➕ 恒可见。
"""

from ui.i18n import tr
from PyQt6.QtCore import QPoint, Qt, pyqtSignal
from ui.widgets.qt import (
    QLabel,
    QMenu,
    QTabWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)


class TerminalTabs(QWidget):
    """一个 workspace 的终端标签容器（挂终端 Dock 的 stack 页）。"""

    # 请求创建终端（参数 = TerminalProfile.key）
    terminal_create_requested = pyqtSignal(str)
    terminal_refresh_requested = pyqtSignal()
    terminal_profiles_requested = pyqtSignal()
    # 请求关闭终端（参数 = 终端实例 tid，如 "gitbash-3"；停 PTY 由宿主管）
    terminal_close_requested = pyqtSignal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._available_types: list[tuple[str, str]] = []
        self._discovering = False

        # 标签页容器（可关闭、可拖动排序）——恒为唯一主体，空状态不换走它
        self._tabs = QTabWidget()
        self._tabs.setTabsClosable(True)
        self._tabs.setMovable(True)
        self._tabs.tabCloseRequested.connect(self._on_tab_close_requested)

        # 空状态覆盖层：挂在 _tabs 里的 QLabel，盖在标签栏下方页区上、
        # 仅 0 个终端时显示（几何由 _relayout_empty 维护，勿盖到标签栏——
        # ➕ 在标签栏里，盖住会吃掉它的点击）
        self._empty_label = QLabel(tr("尚无终端——点击右上角 ➕ 新建终端"), self._tabs)
        self._empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._empty_label.setObjectName("mutedText")
        self._empty_label.hide()

        # ➕ 新建按钮：挂标签栏同行右侧（QTabWidget 右上角 corner widget，
        # VSCode 式）。0 个终端时标签栏仍在 → ➕ 恒可见；弹出类型菜单，
        # aboutToShow 时按最新 available_types 重建（宿主注入前/注入后都能用）
        self._plus_btn = QToolButton()
        self._plus_btn.setText("➕")
        self._plus_btn.setToolTip(tr("新建终端"))
        self._plus_btn.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self._plus_btn.setMenu(QMenu(self._plus_btn))
        self._plus_btn.menu().aboutToShow.connect(self._rebuild_plus_menu)  # type: ignore[union-attr]
        self._tabs.setCornerWidget(self._plus_btn, Qt.Corner.TopRightCorner)
        # Qt 对 0 个 tab 的 QTabBar sizeHint 高度为 0——标签行塌没、corner 里
        # 的 ➕ 一并被排成 0 高（真机反馈过「提示点 ➕ 底下没有 ➕」的另一根因；
        # 排 corner 几何只认 ➕ 自身的最小高，不认标签栏的）。两处最小高保住
        # ➕ 所在行：空状态 = 空标签条 + 右侧 ➕（VSCode 式）
        _hint_h = self._plus_btn.sizeHint().height()
        self._tabs.tabBar().setMinimumHeight(_hint_h)
        self._plus_btn.setMinimumHeight(_hint_h)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self._tabs)
        # 构造即把覆盖层置为显示态（默认 0 个终端）：可见性随父级，几何由
        # 后续 resizeEvent/_relayout_empty 修正
        self._relayout_empty()

    # ---- 宿主注入 / 查询 ----

    def set_available_types(self, types: list[tuple[str, str]]) -> None:
        """注入可选终端类型 [(entry.key, display_name), ...]（宿主已按可用性过滤）。"""
        self._available_types = list(types)

    def set_discovering(self, discovering: bool) -> None:
        self._discovering = discovering

    def count(self) -> int:
        """当前终端标签数。"""
        return self._tabs.count()

    def has_terminal(self, tid: str) -> bool:
        """tid 是否在标签页里。"""
        return self._tab_index(tid) >= 0

    def current_tid(self) -> str:
        """当前激活标签的 tid（无终端返回空串）。"""
        idx = self._tabs.currentIndex()
        if idx < 0:
            return ""
        data = self._tabs.tabBar().tabData(idx)
        return data if isinstance(data, str) else ""

    # ---- 宿主指令 ----

    def add_terminal(self, tid: str, widget: QWidget, label: str) -> None:
        """挂一个终端页并自动切到它（空状态覆盖层随之隐藏）。"""
        idx = self._tabs.addTab(widget, label)
        # tabData 是 QTabBar 的 API（QTabWidget 未透传）
        self._tabs.tabBar().setTabData(idx, tid)
        self._tabs.setCurrentIndex(idx)
        self._relayout_empty()

    def remove_terminal(self, tid: str) -> None:
        """摘一个终端页；归零显示空状态覆盖层。"""
        idx = self._tab_index(tid)
        if idx < 0:
            return
        self._tabs.removeTab(idx)
        if self._tabs.count() == 0:
            self._relayout_empty()

    # ---- 内部 ----

    def resizeEvent(self, event) -> None:  # noqa: N802（Qt 命名）
        super().resizeEvent(event)
        self._relayout_empty()

    def _relayout_empty(self) -> None:
        """空状态覆盖层显隐 + 几何（标签栏下方、盖满剩余页区）。

        几何取本控件尺寸（layout 零边距，_tabs 铺满同面积），避免布局激活
        延迟时读到 _tabs 的陈旧宽高。"""
        if self._tabs.count() > 0:
            self._empty_label.hide()
            return
        tb = self._tabs.tabBar()
        top = tb.mapTo(self._tabs, QPoint(0, 0)).y() + tb.height()
        self._empty_label.setGeometry(0, top, self.width(), max(0, self.height() - top))
        self._empty_label.raise_()
        self._empty_label.show()

    def _tab_index(self, tid: str) -> int:
        """tid → 标签下标（不存在返回 -1）。"""
        for i in range(self._tabs.count()):
            if self._tabs.tabBar().tabData(i) == tid:
                return i
        return -1

    def _rebuild_plus_menu(self) -> None:
        """➕ 菜单每次弹出前按 available_types 重建。"""
        menu = self._plus_btn.menu()
        if menu is None:
            return
        menu.clear()
        for key, label in self._available_types:
            act = menu.addAction(label)
            act.setProperty('menuIconKind', 'terminal')
            act.setProperty('menuLiteralLabel', True)
            act.triggered.connect(lambda _=False, k=key: self.terminal_create_requested.emit(k))
        if self._discovering:
            menu.addAction(tr("正在检测可用终端…")).setEnabled(False)
        elif not self._available_types:
            menu.addAction(tr("尚未发现可用终端")).setEnabled(False)
        menu.addSeparator()
        refresh = menu.addAction(tr("重新检测终端"))
        refresh.setEnabled(not self._discovering)
        refresh.triggered.connect(lambda _=False: self.terminal_refresh_requested.emit())
        menu.addAction(tr("自定义终端…")).triggered.connect(lambda _=False: self.terminal_profiles_requested.emit())

    def _on_tab_close_requested(self, index: int) -> None:
        """标签 ✕ → 关闭请求（停 PTY 由宿主做，本控件不碰终端生命周期）。"""
        data = self._tabs.tabBar().tabData(index)
        if isinstance(data, str) and data:
            self.terminal_close_requested.emit(data)
