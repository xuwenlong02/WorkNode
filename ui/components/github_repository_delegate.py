"""Lightweight repository cards: presentation only, with native list navigation.

The model keeps the repository in UserRole, its original rank in UserRole + 1,
and the documentation state in STATE_ROLE. Colors derive from the active Qt
palette, so switching themes does not rebuild items or reset the selection.
"""
from PyQt6.QtCore import QRect, QRectF, QSize, Qt
from PyQt6.QtGui import QColor, QFont, QFontMetrics, QPen
from PyQt6.QtWidgets import QAbstractItemView, QApplication, QStyle, QStyledItemDelegate

STATE_ROLE = Qt.ItemDataRole.UserRole + 2


def _mix(background, foreground, weight):
    return QColor(*(round(a * (1 - weight) + b * weight) for a, b in zip(
        background.getRgb()[:3], foreground.getRgb()[:3], strict=True)))


def _font(base, delta=0, bold=False):
    font = QFont(base)
    font.setBold(bold)
    if font.pointSizeF() > 0:
        font.setPointSizeF(max(8, font.pointSizeF() + delta))
    else:
        font.setPixelSize(max(11, font.pixelSize() + round(delta * 1.33)))
    return font


def _compact(number):
    if number >= 1_000_000:
        return f'{number / 1_000_000:.1f}m'
    if number >= 10_000:
        return f'{number / 1000:.1f}k'
    return f'{number:,}'


class GitHubRepositoryDelegate(QStyledItemDelegate):
    @staticmethod
    def _fonts(base):
        return _font(base, 1, True), _font(base, -1), _font(base, 2, True)

    def sizeHint(self, option, index):
        title, secondary, _ = self._fonts(option.font)
        height = QFontMetrics(title).height() + 3 * QFontMetrics(secondary).height() + 42
        return QSize(0, height)

    @staticmethod
    def _text(painter, rect, text, font, color, align=Qt.AlignmentFlag.AlignLeft):
        if rect.width() <= 0:
            return
        painter.setFont(font)
        painter.setPen(color)
        text = QFontMetrics(font).elidedText(str(text), Qt.TextElideMode.ElideRight, rect.width())
        painter.drawText(rect, align | Qt.AlignmentFlag.AlignVCenter, text)

    def paint(self, painter, option, index):
        repo = index.data(Qt.ItemDataRole.UserRole)
        if repo is None:
            return super().paint(painter, option, index)
        rank = index.data(Qt.ItemDataRole.UserRole + 1) or 0
        state = index.data(STATE_ROLE) or '待获取介绍'
        owner, _, name = repo.full_name.partition('/')
        title, secondary, metric = self._fonts(option.font)
        title_h, small_h = QFontMetrics(title).height(), QFontMetrics(secondary).height()
        # The list's transparent QSS background turns the option's Base into a
        # transparent brush. Use the application's actual theme palette instead.
        palette = QApplication.palette()
        base, text, accent = palette.base().color(), palette.text().color(), palette.highlight().color()
        dark = base.lightness() < 128
        muted = _mix(base, text, .66)
        accent_text = _mix(accent, text, .34) if dark else accent
        selected = bool(option.state & QStyle.StateFlag.State_Selected)
        hovered = bool(option.state & QStyle.StateFlag.State_MouseOver)
        weight = (.16 if dark else .065) if selected else ((.10 if dark else .025) if hovered else 0)
        background = _mix(base, accent, weight)
        border = _mix(base, accent if selected else text, .65 if selected else (.23 if dark else .13))
        card = option.rect.adjusted(1, 1, -1, -1)
        painter.save()
        painter.setClipRect(option.rect)
        painter.setRenderHint(painter.RenderHint.Antialiasing)
        painter.setPen(QPen(border, 1))
        painter.setBrush(background)
        painter.drawRoundedRect(QRectF(card).adjusted(.5, .5, -.5, -.5), 10, 10)
        if selected:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(accent)
            painter.drawRoundedRect(QRectF(card.left() + 1, card.top() + 17, 3, card.height() - 34), 1.5, 1.5)

        x, y = card.left() + 14, card.top() + 13
        end = card.right() - 14
        badge = QRect(x, y + 1, 28, 25)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(_mix(base, accent, .16 if dark else .09) if rank <= 3 else _mix(base, text, .045))
        painter.drawRoundedRect(QRectF(badge), 6, 6)
        self._text(painter, badge, f'{rank:02d}', _font(secondary, bold=rank <= 3),
                   accent_text if rank <= 3 else muted, Qt.AlignmentFlag.AlignHCenter)

        body_x = x + 39
        gain = f'+{repo.daily_stars:,}' if repo.daily_stars is not None else _compact(repo.stars)
        gain_width = max(77, QFontMetrics(metric).horizontalAdvance(gain) + 2)
        gain_x = end - gain_width
        name_width = max(0, gain_x - body_x - 12)
        self._text(painter, QRect(body_x, y, name_width, title_h + 2), name, title, text)
        self._text(painter, QRect(body_x, y + title_h + 3, name_width, small_h), owner, secondary, muted)
        self._text(painter, QRect(gain_x, y - 2, gain_width, title_h + 5), gain, metric, accent_text,
                   Qt.AlignmentFlag.AlignRight)
        self._text(painter, QRect(gain_x, y + title_h + 3, gain_width, small_h),
                   '今日 Stars' if repo.daily_stars is not None else '累计 Stars', secondary,
                   muted, Qt.AlignmentFlag.AlignRight)

        description_y = y + title_h + small_h + 11
        self._text(painter, QRect(x, description_y, end - x, small_h + 2),
                   repo.description or '仓库暂未提供简介', secondary, muted)
        footer_y = card.bottom() - 13 - small_h
        state_width = QFontMetrics(secondary).horizontalAdvance(state) + 8
        state_x = end - state_width
        self._text(painter, QRect(state_x, footer_y, state_width, small_h), state, secondary,
                   accent_text if state == '获取失败' else muted, Qt.AlignmentFlag.AlignRight)
        footer = f'{repo.language or "未标注语言"}  ·  ★ {_compact(repo.stars)}'
        self._text(painter, QRect(x, footer_y, state_x - x - 8, small_h), footer, secondary, muted)
        if option.state & QStyle.StateFlag.State_HasFocus:
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(accent_text, 1, Qt.PenStyle.DotLine))
            painter.drawRoundedRect(QRectF(card).adjusted(3, 3, -3, -3), 8, 8)
        painter.restore()


def configure_repository_list(view):
    view.setObjectName('githubRepositoryList')
    view.setItemDelegate(GitHubRepositoryDelegate(view))
    view.setSpacing(5)
    view.setUniformItemSizes(True)
    view.setMouseTracking(True)
    view.setCursor(Qt.CursorShape.PointingHandCursor)
    view.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
    view.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
