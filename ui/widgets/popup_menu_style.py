"""Paint popup rows on a shared grid without rewriting their QAction objects.

Qt still owns the menu, keyboard navigation, hit testing, submenus and shortcuts.
The style only allocates cells and draws them; the same action can keep its
toolbar label and icon while the popup uses the app's monochrome glyph.
"""
from PyQt6.QtCore import QPoint, QRect, QSize, Qt
from PyQt6.QtGui import QColor, QPalette
from ui.widgets.qt import QMenu, QProxyStyle, QStyle, QStyleOptionMenuItem

from .menu_icons import draw_menu_glyph, menu_entry

ICON_SIZE = 16
ICON_LEFT = 10
LABEL_LEFT = 36
RIGHT_INSET = 8
STATE_SIZE = 14
TRAILING_WIDTH = 2 * STATE_SIZE + RIGHT_INSET
ROW_HEIGHT = 30
TYPE = QStyleOptionMenuItem.MenuItemType
CHECK = QStyleOptionMenuItem.CheckType
STATE = QStyle.StateFlag


def _parts(text):
    return text.partition('\t')[::2]


def _slot(rect, x, size, direction):
    cell = QRect(x, rect.center().y() - (size - 1) // 2, size, size)
    return QStyle.visualRect(direction, rect, cell)


class PopupMenuStyle(QProxyStyle):
    def __init__(self):
        super().__init__('Fusion')
        self.colors = {}

    def _color(self, opt, key, role):
        value = self.colors.get(key)
        return QColor(value) if value else opt.palette.color(role)

    def styleHint(self, hint, option=None, widget=None, returnData=None):
        if isinstance(widget, QMenu) and hint == QStyle.StyleHint.SH_Menu_SupportsSections:
            return 1
        return super().styleHint(hint, option, widget, returnData)

    def sizeFromContents(self, kind, opt, size, widget=None):
        if (kind != QStyle.ContentsType.CT_MenuItem or not isinstance(widget, QMenu)
                or not isinstance(opt, QStyleOptionMenuItem)):
            return super().sizeFromContents(kind, opt, size, widget)
        if opt.menuItemType == TYPE.Separator and not opt.text:
            return QSize(0, 9)
        label, _ = _parts(opt.text)
        # QMenu tracks the widest shortcut and adds it to every item after this call.
        width = opt.fontMetrics.size(int(Qt.TextFlag.TextShowMnemonic), label).width()
        return QSize(LABEL_LEFT + width + TRAILING_WIDTH + 10,
                     max(ROW_HEIGHT, opt.fontMetrics.height() + 12))

    def drawPrimitive(self, kind, opt, painter, widget=None):
        if isinstance(widget, QMenu):
            if kind == QStyle.PrimitiveElement.PE_PanelMenu:
                painter.fillRect(opt.rect, self._color(opt, 'background', QPalette.ColorRole.Window))
                painter.save()
                painter.setPen(self._color(opt, 'border', QPalette.ColorRole.Mid))
                painter.drawRect(opt.rect.adjusted(0, 0, -1, -1))
                painter.restore()
                return
            if kind == QStyle.PrimitiveElement.PE_FrameMenu:
                return  # The panel already painted the frame.
        super().drawPrimitive(kind, opt, painter, widget)

    def drawControl(self, kind, opt, painter, widget=None):
        if (kind != QStyle.ControlElement.CE_MenuItem or not isinstance(widget, QMenu)
                or not isinstance(opt, QStyleOptionMenuItem)):
            return super().drawControl(kind, opt, painter, widget)
        painter.save()
        try:
            self._paint_row(opt, painter, widget)
        finally:
            painter.restore()

    def _paint_row(self, opt, painter, menu):
        rect = opt.rect
        label, shortcut = _parts(opt.text)
        direction = opt.direction
        if opt.menuItemType == TYPE.Separator and not label:
            painter.setPen(self._color(opt, 'border', QPalette.ColorRole.Mid))
            painter.drawLine(QPoint(rect.left() + 8, rect.center().y()),
                             QPoint(rect.right() - 8, rect.center().y()))
            return

        enabled = bool(opt.state & STATE.State_Enabled) and opt.menuItemType != TYPE.Separator
        selected = enabled and bool(opt.state & STATE.State_Selected)
        if selected:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(self._color(opt, 'highlight', QPalette.ColorRole.Highlight))
            painter.drawRoundedRect(rect.adjusted(2, 0, -2, 0), 4, 4)
        color = self._color(opt, 'selected' if selected else 'normal', QPalette.ColorRole.WindowText)
        muted = self._color(opt, 'disabled', QPalette.ColorRole.PlaceholderText)
        foreground = color if enabled else muted
        painter.setPen(foreground)
        painter.setFont(opt.font)
        painter.setClipRect(rect, Qt.ClipOperation.IntersectClip)

        text_rect = rect.adjusted(LABEL_LEFT, 0, -TRAILING_WIDTH, 0)
        if opt.menuItemType != TYPE.Separator:
            action = menu.actionAt(rect.center())
            glyph, label = menu_entry(action, menu, label)
            icon = _slot(rect, rect.left() + ICON_LEFT, ICON_SIZE, direction)
            draw_menu_glyph(painter, icon, glyph, foreground)
            self._paint_indicators(opt, painter, foreground)
        if shortcut:
            width = max(opt.reservedShortcutWidth, opt.fontMetrics.horizontalAdvance(shortcut))
            slot = text_rect.adjusted(max(0, text_rect.width() - width), 0, 0, 0)
            painter.setPen(foreground if selected else muted)
            align = Qt.AlignmentFlag.AlignRight if direction == Qt.LayoutDirection.LeftToRight else Qt.AlignmentFlag.AlignLeft
            painter.drawText(self.visualRect(direction, rect, slot), int(align | Qt.AlignmentFlag.AlignVCenter), shortcut)
            painter.setPen(foreground)
            text_rect.setRight(slot.left() - 8)
        align = self.visualAlignment(direction, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        flags = Qt.TextFlag.TextShowMnemonic
        if not self.styleHint(QStyle.StyleHint.SH_UnderlineShortcut, opt, menu):
            flags |= Qt.TextFlag.TextHideMnemonic
        painter.drawText(self.visualRect(direction, rect, text_rect), int(align) | int(flags), label)

    def _paint_indicators(self, opt, painter, color):
        rect = opt.rect
        right = rect.right() - RIGHT_INSET - STATE_SIZE + 1
        submenu = opt.menuItemType == TYPE.SubMenu
        if opt.checkType != CHECK.NotCheckable:
            if opt.checkType == CHECK.Exclusive:
                kind = 'radio_on' if opt.checked else 'radio_off'
            else:
                kind = 'checked' if opt.checked else 'unchecked'
            slot = _slot(rect, right - (STATE_SIZE if submenu else 0), STATE_SIZE, opt.direction)
            draw_menu_glyph(painter, slot, kind, color)
        if submenu:
            slot = _slot(rect, right, STATE_SIZE, opt.direction)
            kind = 'chevron_left' if opt.direction == Qt.LayoutDirection.RightToLeft else 'chevron_right'
            draw_menu_glyph(painter, slot, kind, color)
