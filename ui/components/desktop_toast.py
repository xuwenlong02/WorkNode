"""桌面右下角卡片通知 —— 界面隐藏时提醒 AI 提问 / 权限请求，避免多窗口时卡住。

触发场景：AI 发起 AskUserQuestion 或权限请求，但主窗口被最小化 / 藏在别的窗口后面 /
停在某个非输出页（AI 输出 Dock 被隐藏），内联卡片对用户不可见 → AI 会一直等
（权限默认按拒绝、AskUser 等到 3600s 超时），用户以为"卡住了"。弹出这张
**不抢焦点**的置顶斜角卡片提醒一下，点「查看」把主窗口和输出面板调回前台即可作答。

设计要点（勿回退）：
- **框架less + 置顶 + 不抢焦点**：`FramelessWindowHint|WindowStaysOnTopHint|WindowDoesNotAcceptFocus`
  + `WA_ShowWithoutActivating`，弹出的瞬间不打断用户在其它应用里的操作。
- **独立于主题引擎**：深色自绘卡片 + 内嵌 QSS，不读 theme token（通知类 UI 固定暗色对比最清晰）。
- **自动消失**：`show_message` 重置单发 QTimer（默认 15s），到时隐藏；新消息复用同一实例
  （覆盖替换，不叠一排），始终贴屏幕右下（availableGeometry 不含任务栏）。
- **点击「查看」** → 发 `requested_focus`，宿主（MainWindow）把主窗口提到前台；
  不弹模态窗、不阻塞 UI（并行多请求各占一张内联卡片，toast 只提醒不抢答）。
"""
from __future__ import annotations

from ui.i18n import tr
from PyQt6.QtCore import QRectF, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QPainter, QPainterPath
from ui.widgets.qt import (
    QApplication, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget,
)

from ui.components.notification_placement import bottom_right_position, fit_size

# 距屏幕右下角的边距
_MARGIN = 14
# 卡片固定宽度（正文按它换行）
_WIDTH = 360
# 自动消失时长（毫秒）
_DEFAULT_TIMEOUT_MS = 15_000


class DesktopToast(QWidget):
    """桌面右下角斜角卡片通知。``show_message(title, text)`` 即弹出/刷新。"""

    requested_focus = pyqtSignal()  # 用户点「查看」→ 宿主把主窗口/输出面板调回前台

    def __init__(self, screen=None, timeout_ms: int = _DEFAULT_TIMEOUT_MS):
        super().__init__(None)
        self._screen = screen or QApplication.primaryScreen()
        self._timeout_ms = timeout_ms

        self.setWindowFlags(
            Qt.WindowType.Tool
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.WindowDoesNotAcceptFocus
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setFixedWidth(_WIDTH)

        # 自动消失
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.hide)

        self._build_ui()

    # ———— UI ————
    def _build_ui(self) -> None:
        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 12, 14, 12)
        lay.setSpacing(6)

        # 标题行：图标 + 标题 + 关闭
        title_row = QHBoxLayout()
        title_row.setSpacing(6)
        self._icon_label = QLabel("🔔")
        self._icon_label.setFont(QFont("Segoe UI Emoji", 14))
        title_row.addWidget(self._icon_label)
        self._title_label = QLabel(tr("通知"))
        self._title_label.setFont(QFont("Microsoft YaHei", 10, QFont.Weight.Bold))
        self._title_label.setStyleSheet("color: #ffffff;")
        title_row.addWidget(self._title_label, 1)
        close_btn = QPushButton("✕")
        close_btn.setObjectName("toastClose")
        close_btn.setFixedSize(22, 22)
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.clicked.connect(self.hide)
        title_row.addWidget(close_btn)
        lay.addLayout(title_row)

        # 正文
        self._text_label = QLabel("")
        self._text_label.setWordWrap(True)
        self._text_label.setStyleSheet("color: #d6d6de; font-size: 12px;")
        # **必须给定宽**：换行标签的 sizeHint 不按父窗口宽度算，adjustSize() 会算出
        # 「不换行」的一行高度 → 卡片偏矮、正文底部被裁（用户报过「下边被遮住」）。
        # 按「卡片宽 - 左右内边距」定宽后，sizeHint 的高度才是真实换行高度。
        m = lay.contentsMargins()
        self._text_label.setFixedWidth(_WIDTH - m.left() - m.right())
        lay.addWidget(self._text_label)

        # 操作行：只看（→ 调回前台）
        action_row = QHBoxLayout()
        action_row.addStretch()
        view_btn = QPushButton(tr("查看"))
        view_btn.setObjectName("toastView")
        view_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        view_btn.clicked.connect(self._on_view_clicked)
        action_row.addWidget(view_btn)
        lay.addLayout(action_row)

    def _apply_style(self) -> None:
        # 卡片深色固定（不读主题 token，通知强调可见性）
        self.setStyleSheet(
            """
            QWidget { background: transparent; }
            QPushButton#toastView {
                background: #3498db; color: white; border: none;
                border-radius: 5px; padding: 4px 14px;
            }
            QPushButton#toastView:hover { background: #4aa8e0; }
            QPushButton#toastClose {
                background: transparent; color: #9a9aa5; border: none; font-size: 12px;
            }
            QPushButton#toastClose:hover { color: #ffffff; }
            """
        )

    # ———— 画布：圆角深色卡片 + 细描边 ————
    def paintEvent(self, _event) -> None:  # noqa: N802 - Qt 命名
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        path = QPainterPath()
        path.addRoundedRect(rect, 12, 12)
        p.fillPath(path, QColor(24, 24, 31, 245))
        p.setPen(QColor(70, 72, 84))
        p.drawPath(path)

    # ———— 对外接口 ————
    def show_message(self, title: str, text: str) -> None:
        """弹出（或刷新）通知卡片。标题/正文即时更新并重新贴右下角。"""
        self._icon_label.setText(self._icon_for(title))
        self._title_label.setText(title or "通知")
        self._text_label.setText(text or "")
        self.adjustSize()  # 高度随正文自适应；宽度已固定、正文标签也已定宽
        self._clamp_to_screen()
        self._position_bottom_right()
        self.show()
        self._timer.start(self._timeout_ms)

    def _icon_for(self, title: str) -> str:
        if "权限" in title or "🔐" in title:
            return "🔐"
        return "🤖"

    def _screen_rect(self):
        """可用区（不含任务栏）；未拿到屏幕时返回 None。"""
        return None if self._screen is None else self._screen.availableGeometry()

    def _clamp_to_screen(self) -> None:
        """把过高/过宽的卡片夹进可用区（长正文也不会顶出屏幕）。"""
        geo = self._screen_rect()
        if geo is None:
            return
        fitted = fit_size(geo, self.size(), _MARGIN)
        if fitted != self.size():
            self.resize(fitted)

    def _position_bottom_right(self) -> None:
        geo = self._screen_rect()
        if geo is None:
            return
        self.move(bottom_right_position(geo, self.size(), _MARGIN))

    # ———— 尺寸变化后重新贴边 ————
    # 卡片宽度固定为人眼友好的 360，但高度随正文浮动；show() 之后布局才最终化，
    # 故显示时与每次 resize 都重新贴右下角（否则会停在用旧高度算出的位置上）。
    def showEvent(self, event) -> None:  # noqa: N802 - Qt 命名
        super().showEvent(event)
        self._position_bottom_right()

    def resizeEvent(self, event) -> None:  # noqa: N802 - Qt 命名
        super().resizeEvent(event)
        if self.isVisible():
            self._position_bottom_right()

    def _on_view_clicked(self) -> None:
        self.requested_focus.emit()
        self.hide()
