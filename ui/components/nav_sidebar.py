"""左侧导航折叠组件（NavSidebar）——56px 图标条折叠态 + 悬停临时展开 + 每页偏好。

纯 QtWidgets、零业务逻辑、零硬编码颜色（样式全走 theme.py 的 #navSidebar /
#navFoldBtn / #leftNav[navCollapsed="true"] 选择器），可离屏单测。

职责边界（勿越）：
- 本组件只管「视觉态 + 每页偏好内存 + 悬停临时展开」；Dock 宽度（resizeDocks）、
  标题栏、菜单勾选、QSettings 持久化都在 MainWindow 侧，经两条信号驱动：
  - ``collapsed_changed(bool)``：当前页折叠偏好**有效态**翻转（toggle / 切页应用）
    时发；临时展开/收回**不发**。宿主据此调 Dock 宽度 + 持久化 + 同步菜单。
  - ``hover_expand_changed(bool)``：折叠页上鼠标进入临时展开 / 300ms 收回时发。
    宿主只调宽度，绝不写偏好。
  两个信号都**先改视觉与宽度约束、后 emit**——宿主的 resizeDocks 永远落在
  已经合法的约束内。
"""

from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QFont, QMouseEvent
from ui.i18n import language, tr
from ui.widgets.qt import (
    QFrame,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

# 折叠图标条宽（提案定值：56px，只留竖排 emoji）
NAV_COLLAPSED_WIDTH = 56
# 展开宽度拖拽区间（P1 自适应：原 min120/max180 放宽到 max300）
NAV_EXPANDED_MIN = 120
NAV_EXPANDED_MAX = 300
NAV_DEFAULT_EXPANDED_WIDTH = 180
# 鼠标离开折叠态导航后延迟收回（提案定值 300ms）
NAV_RETRACT_MS = 300

# 与 stacked_widget 页序一一对应；emoji 与顶部工具栏 _page_actions 同一套。
# 「代码开发」已合并进「开始工作」的项目 Tab（ProjectWorkTab 任务/代码切换），
# 不再是独立导航页（勿回退；nav_page_collapsed 偏好按页名键存，存量
# "code" 键经 set_page_prefs 的 `key in PAGE_ORDER` 过滤自动失效，无迁移）。
PAGE_ORDER = ["start", "files", "design", "settings"]
NAV_ITEMS = [
    ("start", "工作台", "📝"),
    ("files", "文件浏览", "📂"),
    ("design", "插件设计", "🧩"),
    ("settings", "设置", "⚙️"),
]


class NavList(QListWidget):
    """导航列表——只加一件事：空白区双击发信号（折叠/展开的第二入口）。

    点在 item 上的双击走 QListWidget 原生路径（选中即切页），**不**触发折叠，
    否则用户想快点进某页会误触发折叠。
    """

    empty_area_double_clicked = pyqtSignal()

    def mouseDoubleClickEvent(self, e: QMouseEvent) -> None:
        if e.button() == Qt.MouseButton.LeftButton:
            idx = self.indexAt(e.position().toPoint())
            if not idx.isValid():
                self.empty_area_double_clicked.emit()
                e.accept()
                return
        super().mouseDoubleClickEvent(e)


class NavSidebar(QWidget):
    """左导航容器：菜单列表 + 底部折叠按钮 + 折叠/悬停/每页偏好状态机。"""

    collapsed_changed = pyqtSignal(bool)
    hover_expand_changed = pyqtSignal(bool)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("navSidebar")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)

        # ---- 菜单列表（构造参数自 main_window 原样迁入，objectName 恒定 leftNav）----
        self.menu_list = NavList()
        self.menu_list.setObjectName("leftNav")
        self.menu_list.setFrameShape(QFrame.Shape.NoFrame)
        self.menu_list.setSpacing(4)
        self.menu_list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.menu_list.setWordWrap(True)
        self.menu_list.setResizeMode(QListWidget.ResizeMode.Adjust)
        self.menu_list.setFont(QFont("Microsoft YaHei", 10))
        # Keep the existing row-to-page mapping, with a pinned control outside the scroll area.
        self.settings_button = QPushButton()
        self.settings_button.setObjectName("navSettings")
        self.settings_button.setCheckable(True)
        self.settings_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.settings_button.clicked.connect(self._open_settings)
        self.menu_list.currentRowChanged.connect(self._sync_settings)

        # ---- 底部折叠按钮 ----
        self._fold_btn = QPushButton("◀ 收起")
        self._fold_btn.setObjectName("navFoldBtn")
        # NoFocus：点击它绝不抢走列表选中（不然当前页高亮丢失）
        self._fold_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._fold_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._fold_btn.setToolTip("收起导航 (Ctrl+B)")
        self._fold_btn.clicked.connect(self.toggle)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.menu_list, 1)
        layout.addWidget(self.settings_button)
        layout.addWidget(self._fold_btn)

        # ---- 状态 ----
        # 每页折叠偏好（缺键 = 展开；持久化在宿主侧，这里只是内存）
        self._prefs: dict[str, bool] = {}
        self._expanded_width = NAV_DEFAULT_EXPANDED_WIDTH
        self._temp_expanded = False
        self._current_key = "start"
        self._retract_timer = QTimer(self)
        self._retract_timer.setSingleShot(True)
        self._retract_timer.setInterval(NAV_RETRACT_MS)
        self._retract_timer.timeout.connect(self._retract)

        self.set_items(NAV_ITEMS)
        language.changed.connect(self._refresh_labels)

    def _sync_settings(self, row):
        self.settings_button.setChecked(row == self._settings_row)

    def _open_settings(self):
        self.menu_list.setCurrentRow(self._settings_row)
        self._sync_settings(self.menu_list.currentRow())

    # ---- 查询 ----

    def current_key(self) -> str:
        return self._current_key

    def is_collapsed(self) -> bool:
        """当前页的**偏好**折叠态（不含临时展开）。"""
        return bool(self._prefs.get(self._current_key, False))

    def is_temp_expanded(self) -> bool:
        return self._temp_expanded

    def is_effectively_expanded(self) -> bool:
        """用户此刻实际看到的展开态 = 偏好展开，或折叠但正被悬停临时展开。"""
        return (not self.is_collapsed()) or self._temp_expanded

    def desired_width(self) -> int:
        """宿主 resizeDocks 的宽度唯一事实源。"""
        if not self.is_effectively_expanded():
            return NAV_COLLAPSED_WIDTH
        return self._expanded_width

    def expanded_width(self) -> int:
        return self._expanded_width

    def page_prefs(self) -> dict[str, bool]:
        return dict(self._prefs)

    # ---- 状态变更 ----

    def set_expanded_width(self, width: int) -> None:
        self._expanded_width = max(NAV_EXPANDED_MIN,
                                   min(NAV_EXPANDED_MAX, int(width)))

    def set_page_prefs(self, prefs: dict | None) -> None:
        """灌入盘上偏好（启动/恢复用；只收合法键、bool 归一，容忍坏 JSON 残渣）。

        不发任何信号——宿主灌完自己调宽度校正与菜单同步（_restore_nav_prefs）。
        """
        clean: dict[str, bool] = {}
        for key, val in (prefs or {}).items():
            if key in {item[0] for item in self._items}:
                clean[key] = bool(val)
        self._prefs = clean
        self._apply_state()

    def set_page(self, key: str) -> None:
        """切页：应用该页折叠偏好。有效态翻转才发 collapsed_changed。

        悬停临时展开中的切页：目标页折叠且鼠标还在导航上 → 维持临时展开
        （用完即走，鼠标离开照常 300ms 收回）；目标页展开 → 直接真展开。
        由此引入的临时态变化**静默**（最终收回经 hover_expand_changed(False) 表达）。
        """
        if key not in {item[0] for item in self._items} or key == self._current_key:
            return
        prev_effective_collapsed = not self.is_effectively_expanded()
        self._current_key = key
        self._retract_timer.stop()
        if self.is_collapsed() and self.underMouse():
            self._temp_expanded = True
        else:
            self._temp_expanded = False
        self._apply_state()
        if (not self.is_effectively_expanded()) != prev_effective_collapsed:
            self.collapsed_changed.emit(self.is_collapsed())

    def toggle(self) -> None:
        """翻转当前页折叠偏好（底部按钮 / Ctrl+B / 菜单 / 空白双击的汇合点）。"""
        self._prefs[self._current_key] = not self.is_collapsed()
        self._retract_timer.stop()
        self._temp_expanded = False
        self._apply_state()
        self.collapsed_changed.emit(self.is_collapsed())

    # ---- 悬停临时展开 ----

    def enterEvent(self, e) -> None:
        super().enterEvent(e)
        self._handle_enter()

    def leaveEvent(self, e) -> None:
        super().leaveEvent(e)
        self._handle_leave()

    def _handle_enter(self) -> None:
        """鼠标进入：折叠页临时展开（取消待收回的定时器）。验证脚本直调入口。"""
        if not self.is_collapsed():
            return
        self._retract_timer.stop()
        if not self._temp_expanded:
            self._set_temp(True)

    def _handle_leave(self) -> None:
        """鼠标离开：折叠且正临时展开 → 300ms 后收回（重进会取消）。"""
        if self.is_collapsed() and self._temp_expanded:
            self._retract_timer.start()

    def _retract(self) -> None:
        """定时器到点收回（仍折叠、仍临时态、鼠标确已不在导航上才收）。"""
        if (self.is_collapsed() and self._temp_expanded
                and not self.underMouse()):
            self._set_temp(False)

    def _set_temp(self, expanded: bool) -> None:
        if self._temp_expanded == expanded:
            return
        self._temp_expanded = expanded
        if not expanded:
            self._retract_timer.stop()
        self._apply_state()
        self.hover_expand_changed.emit(expanded)

    # ---- 视觉应用 ----

    def _apply_state(self) -> None:
        """把当前状态刷到控件上（不发信号——信号由状态变更方法负责）。

        顺序刻意先宽度约束后属性刷样式：宿主随后的 resizeDocks 永远合法。
        """
        collapsed = self.is_collapsed()
        self._refresh_labels()
        if collapsed and not self._temp_expanded:
            self.setFixedWidth(NAV_COLLAPSED_WIDTH)
        else:
            self.setMinimumWidth(NAV_EXPANDED_MIN)
            self.setMaximumWidth(NAV_EXPANDED_MAX)
        prev_prop = self.menu_list.property("navCollapsed")
        self.menu_list.setProperty("navCollapsed", collapsed)
        if bool(prev_prop) != collapsed:
            st = self.menu_list.style()
            st.unpolish(self.menu_list)
            st.polish(self.menu_list)
        self.menu_list.update()

    def _refresh_labels(self):
        expanded_visual = self.is_effectively_expanded()
        for row, (key, name, emoji) in enumerate(self._items):
            item = self.menu_list.item(row)
            name = tr(name)
            if key == 'settings':
                self.settings_button.setText(name if expanded_visual else emoji)
                self.settings_button.setAccessibleName(name)
                self.settings_button.setToolTip(name)
            if expanded_visual:
                item.setText(name)
                item.setToolTip("")
            else:
                item.setText(emoji)
                item.setToolTip(name)
        if not expanded_visual:
            self._fold_btn.setText("▶")
            self._fold_btn.setToolTip(tr("展开导航 (Ctrl+B)"))
        else:
            self._fold_btn.setText(tr("◀ 收起"))
            self._fold_btn.setToolTip(tr("收起导航 (Ctrl+B)"))

    def set_items(self, items):
        """Update extension entries without changing a user's selected page by row."""
        current = self._current_key
        self._items = list(items)
        blocked = self.menu_list.blockSignals(True)
        self.menu_list.clear()
        for key, name, _icon in self._items:
            item = QListWidgetItem(name)
            item.setData(Qt.ItemDataRole.UserRole, key)
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.menu_list.addItem(item)
        keys = [item[0] for item in self._items]
        self._settings_row = keys.index('settings')
        self.menu_list.setRowHidden(self._settings_row, True)
        self._current_key = current if current in keys else 'start'
        self.menu_list.setCurrentRow(keys.index(self._current_key))
        self.menu_list.blockSignals(blocked)
        self._sync_settings(self.menu_list.currentRow())
        self._apply_state()
