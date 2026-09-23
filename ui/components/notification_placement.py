"""桌面通知的贴边定位 —— **纯几何**（只用 QRect/QSize/QPoint，零 QWidget）。

`DesktopToast`（纯文本提醒）与 `CardNotificationWindow`（可交互卡片）都贴屏幕右下角。
两处都在 `show()` **之前**算坐标，之后就再也不重算，于是出现「右下角通知右侧/底部被
屏幕边缘遮住」：

- 纯文本 toast 的正文是 `setWordWrap(True)` 的 QLabel，`adjustSize()` 拿到的
  `sizeHint()` 高度**不含按固定宽换行后的行数** → 高度偏小、底部文字被裁；
- 可交互卡片内嵌 `MarkdownPreview`（WebEngine）**异步渲染**，`show()` 后内容把它撑高，
  但坐标没跟着更新 → 底部越出屏幕。

所以定位公式必须满足两点：①**夹进** `availableGeometry()`（窗口比可用区还大时也不越界）；
②可被重复调用（窗口尺寸变化后重新贴边）。抽成纯函数即可无 GUI 单测
（离屏环境显示置顶 translucent 窗后不能再 `processEvents()`，见 CLAUDE.md 验证约定）。
"""

from __future__ import annotations

from PyQt6.QtCore import QPoint, QRect, QSize


def fit_size(screen_rect: QRect, window_size: QSize, margin: int) -> QSize:
    """把窗口尺寸夹进可用区（四边各留 ``margin``）。

    可用区比窗口还小时返回可用区内的最大尺寸（不会返回 0，避免窗口消失）。
    """
    max_w = max(1, screen_rect.width() - margin * 2)
    max_h = max(1, screen_rect.height() - margin * 2)
    return QSize(min(window_size.width(), max_w), min(window_size.height(), max_h))


def bottom_right_position(screen_rect: QRect, window_size: QSize, margin: int) -> QPoint:
    """贴右下角，并保证四边都留在可用区内。

    与既有实现保持同一口径（``x = right - margin - width``，故窗口右缘落在
    ``right - margin``），只是多了「窗口大于可用区时回落到左上角 + margin」的收口。
    """
    fitted = fit_size(screen_rect, window_size, margin)
    x = screen_rect.right() - margin - fitted.width()
    y = screen_rect.bottom() - margin - fitted.height()
    x = max(screen_rect.left() + margin, x)
    y = max(screen_rect.top() + margin, y)
    return QPoint(x, y)
