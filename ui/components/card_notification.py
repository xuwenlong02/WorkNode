"""界面隐藏时可交互卡片通知 —— 内嵌 MarkdownPreview，渲染与作答和面板完全一致。

触发场景：AI 发起 AskUserQuestion / 权限请求但主窗口隐藏/最小化/未聚焦（`_card_ui_hidden`），
此时旧方案只弹纯文本 toast +「查看」按钮把主窗口调回前台；本窗口直接把提问/权限卡片
渲染进**同一个 MarkdownPreview 渲染器**（同一套 HTML/JS/WebChannel），用户可在通知上
直接选择/作答，经 `ask_user_answered`/`permission_answered` 信号回传宿主（MainWindow
连到 `_on_ask_user_answered`/`_on_permission_answered` → 同一 `resolve_any` 全局路由），
效果与在主面板卡片上作答完全相同（勿回退）。

设计要点（勿触碰）：
- **frameless + 置顶 + 可交互**：`FramelessWindowHint | WindowStaysOnTopHint`，**不加**
  `WindowDoesNotAcceptFocus`（需要点击选项/输入自定义回答）；用 `WA_ShowWithoutActivating`
  弹出不强制抢焦点，用户点击时才聚焦。
- **懒实例化由宿主负责**：MainWindow 只在真正要弹时才构造本窗口；即便 import 本模块也
  不触发 WebEngine（构造 `MarkdownPreview()` 才动 WebEngine）。
- **多卡堆叠**：多个请求各占一块；宿主跟踪未决 id 和类型，处理后同步置灰，
  全部处理完则隐藏，下批请求到来前清空旧内容。手动关闭仅隐藏，保留未回答请求。

安全：仅运行期实例化（Bash 沙箱不可 new WebEngine，verify 只做源码断言）。
"""

from __future__ import annotations

from ui.i18n import tr
import math

from PyQt6.QtCore import QSize, Qt, QTimer
from ui.widgets.qt import (
    QApplication, QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget,
)

from ui.widgets.markdown_preview import MarkdownPreview
from ui.document_links import bind_preview_links
from ui.components.notification_placement import bottom_right_position, fit_size

# 贴屏幕右下角的边距与窗口宽度（高度由内容撑起，超限走内嵌页面滚动）
_MARGIN = 14
_WINDOW_WIDTH = 640
_MIN_HEIGHT = 320


class CardNotificationWindow(QWidget):
    """可交互卡片通知窗（内嵌 MarkdownPreview）。`show_ask_user`/`show_permission` 即弹。"""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(None)
        self.setWindowFlags(
            Qt.WindowType.Tool
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.resize(_WINDOW_WIDTH, _MIN_HEIGHT)
        # 不抢焦点（弹出时）；用户点击卡片才聚焦，可作答/输入
        self.setStyleSheet(
            "QWidget { font-family: 'Microsoft YaHei'; }"
            "QFrame#cardNotifShell { background: #1c1c23; border: 1px solid #464854; border-radius: 10px; }"
            "QPushButton#cardNotifClose { background: transparent; color: #9a9aa5; border: none; font-size: 12px; }"
            "QPushButton#cardNotifClose:hover { color: #ffffff; }"
        )
        self._build_ui()
        # WebEngine 的 sizeHint 不随 HTML 内容变化；渲染/追加后测量真实正文。
        # 合并连续尺寸信号，避免图片加载和窗口调整造成频繁跳动。
        self._measure_generation = 0
        self._resize_timer = QTimer(self)
        self._resize_timer.setSingleShot(True)
        self._resize_timer.setInterval(60)
        self._resize_timer.timeout.connect(self._measure_content)
        self._preview.web.loadFinished.connect(self._schedule_content_resize)
        self._preview.web.page().contentsSizeChanged.connect(self._schedule_content_resize)

    def _build_ui(self) -> None:
        self._shell = QFrame(self)
        self._shell.setObjectName("cardNotifShell")
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(self._shell)

        lay = QVBoxLayout(self._shell)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        # 标题行：图标 + 标题 + 关闭（frameless 无系统关闭钮，自绘一条）
        bar = QHBoxLayout()
        bar.setContentsMargins(12, 8, 8, 8)
        bar.setSpacing(6)
        self._title_label = QLabel(tr("🤖 AI 需要您的确认"))
        self._title_label.setStyleSheet("color: #ffffff; font-size: 12px; font-weight: bold;")
        bar.addWidget(self._title_label, 1)
        close_btn = QPushButton("✕")
        close_btn.setObjectName("cardNotifClose")
        close_btn.setFixedSize(20, 20)
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.clicked.connect(self.hide)
        bar.addWidget(close_btn)
        lay.addLayout(bar)

        # 内容：内嵌 MarkdownPreview（与面板同一渲染器，100% 一致）
        self._preview = MarkdownPreview(self._shell)
        bind_preview_links(self._preview)
        self._preview.setMinimumHeight(0)
        lay.addWidget(self._preview, 1)

    # ———— 对外接口 ————
    def connect_answers(self, ask_slot, perm_slot) -> None:
        """把内嵌 MarkdownPreview 的作答信号连到宿主的作答槽（跨 workspace 全局路由）。

        宿主（MainWindow）连到 `_on_ask_user_answered`/`_on_permission_answered`，
        与面板卡片同一套 `resolve_any` 回传路径 → 在通知上作答与在主面板作答完全一致。
        """
        self._preview.ask_user_answered.connect(ask_slot)
        self._preview.permission_answered.connect(perm_slot)

    def show_ask_user(self, question_id: str, payload: dict) -> None:
        """追加渲染一条 AI 提问卡片并弹到屏幕右下角。"""
        self._title_label.setText(tr("🤖 AI 提问"))
        self._preview.append_ask_user(question_id, payload)
        self._show()

    def show_permission(self, request_id: str, payload: dict) -> None:
        """追加渲染一条权限确认卡片并弹到屏幕右下角。"""
        self._title_label.setText(tr("🔐 权限请求"))
        self._preview.append_permission(request_id, payload)
        self._show()

    def mark_resolved(self, kind: str, card_id: str, note: str) -> None:
        """Sync answers and expired requests from either the popup or the main output."""
        if kind == 'perm':
            self._preview.mark_permission_state(card_id, note)
        else:
            self._preview.mark_ask_user_state(card_id, note, lock_process=True)

    def clear(self) -> None:
        """Start a new notification batch without replaying resolved requests."""
        self._preview.clear()

    # ———— 定位 ————
    def _show(self) -> None:
        self._clamp_to_screen()
        self._position_bottom_right()
        self.show()
        self._schedule_content_resize()
        # 内嵌页面已由 MarkdownPreview 处理（首次 append → _render），无需额外触发

    def _schedule_content_resize(self, *_args) -> None:
        if self.isVisible():
            self._measure_generation += 1
            self._resize_timer.start()

    def _measure_content(self) -> None:
        if not self.isVisible() or not self._preview._page_ready:
            return
        generation = self._measure_generation
        self._preview.web.page().runJavaScript(
            "document.body ? Math.ceil(document.body.getBoundingClientRect().height) : 0",
            lambda height: self._resize_for_content(height, generation),
        )

    def _resize_for_content(self, height, generation: int) -> None:
        if generation != self._measure_generation or not self.isVisible():
            return
        if not isinstance(height, (int, float)) or not math.isfinite(height) or height <= 0:
            return
        # HTML 高度不包含通知的标题栏；仅将窗口限制在屏幕内，网页保持正常滚动。
        chrome_height = self.height() - self._preview.web.height()
        desired = QSize(_WINDOW_WIDTH, max(_MIN_HEIGHT, math.ceil(height) + chrome_height))
        fitted = fit_size(self._screen_rect(), desired, _MARGIN)
        if fitted != self.size():
            self.resize(fitted)
        self._position_bottom_right()

    def _screen_rect(self):
        return (self.screen() or QApplication.primaryScreen()).availableGeometry()

    def _clamp_to_screen(self) -> None:
        """夹进可用区（卡片内容很长时也不会顶出屏幕上下缘）。"""
        fitted = fit_size(self._screen_rect(), self.size(), _MARGIN)
        if fitted != self.size():
            self.resize(fitted)

    def _position_bottom_right(self) -> None:
        self.move(bottom_right_position(self._screen_rect(), self.size(), _MARGIN))

    # ———— 尺寸变化后重新贴边（勿回退）————
    # 内嵌 MarkdownPreview（WebEngine）是**异步渲染**的：show() 之后才取得内容高度，
    # 若坐标只在 show() 前算一次，卡片下半部分会越出屏幕（用户报过「下边被遮住」）。
    def showEvent(self, event) -> None:  # noqa: N802 - Qt 命名
        super().showEvent(event)
        self._position_bottom_right()

    def resizeEvent(self, event) -> None:  # noqa: N802 - Qt 命名
        super().resizeEvent(event)
        if self.isVisible():
            self._position_bottom_right()

    def hideEvent(self, event) -> None:  # noqa: N802 - Qt 命名
        self._resize_timer.stop()
        self._measure_generation += 1
        super().hideEvent(event)
