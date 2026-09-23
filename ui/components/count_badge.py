"""数字气泡角标 —— 贴在宿主控件（通常是工具栏 QToolButton）右上角的小红丸。

原本「📋 待确认卡片 (N)」把未处理数写进 QAction 文本：数字一变按钮宽度就变，
整个工具栏跟着抖；且气泡形态（红底白字小圆角）比文本后缀醒目得多，这才是
用户要的「数字气泡」。挂在宿主控件内部右上角——Qt 子控件会被父控件矩形
裁剪，故不出界、只贴角。

纯 QtWidgets、零业务逻辑，可离屏单测（不碰 WebEngine）。红色是功能色
（对齐停止红一类），不随主题切换（CLAUDE.md #11）。
"""

from __future__ import annotations

from PyQt6.QtCore import QEvent, Qt
from PyQt6.QtWidgets import QLabel, QWidget

# 气泡尺寸：高 16px + border-radius 8px = 正圆视觉；单 digit 时 min-width 也是 16
_BADGE_QSS = (
    "QLabel {"
    "background: #e53935;"
    "color: white;"
    "border: 1px solid white;"
    "border-radius: 8px;"
    "min-width: 16px;"
    "max-height: 16px;"
    "padding: 0 4px;"
    "font-size: 10px;"
    "font-weight: 600;"
    "}"
)

# 显示上限：再大也只写 99+，避免长数字把气泡撑成胶囊条
_MAX_SHOWN = 99

# 贴角内缩：各留 1px，避免贴边裁出直角
_MARGIN = 1


class CountBadge(QLabel):
    """宿主控件右上角的数字气泡；``set_count(0)`` 隐藏、>99 显示 ``99+``。

    宿主 resize 时经 eventFilter 自动重新贴角（工具栏布局激活时按钮尺寸
    才定型，创建时宿主宽度还不是真实值）。气泡对鼠标完全透明
    （``WA_TransparentForMouseEvents``），盖住按钮一角也不挡点击。
    """

    def __init__(self, host: QWidget) -> None:
        super().__init__(host)
        self._host = host
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setStyleSheet(_BADGE_QSS)
        # 不吞点击：气泡盖在按钮右上角，点那里仍应触发按钮
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        host.installEventFilter(self)
        self.hide()

    def set_count(self, count: int) -> None:
        """按未处理数刷新气泡（<=0 隐藏；>99 显示 99+）。"""
        if count <= 0:
            self.hide()
            return
        self.setText(str(count) if count <= _MAX_SHOWN else f"{_MAX_SHOWN}+")
        self.adjustSize()
        self._reposition()
        self.show()
        self.raise_()

    def _reposition(self) -> None:
        """贴宿主右上角（内缩 _MARGIN px）。宿主未定型时宽度取到什么贴什么，
        下一次 Resize 事件会再修。"""
        host = self._host
        if host is None:
            return
        self.adjustSize()
        self.move(
            host.width() - self.width() - _MARGIN,
            _MARGIN,
        )

    def eventFilter(self, obj, event) -> bool:  # noqa: N802 - Qt 命名
        if obj is self._host and event.type() == QEvent.Type.Resize:
            if self.isVisible():
                self._reposition()
        return super().eventFilter(obj, event)

    def showEvent(self, event) -> None:  # noqa: N802 - Qt 命名
        # 首次 show 时宿主可能已定型，补一次贴角
        self._reposition()
        super().showEvent(event)
