"""Two-line list rows using the common WorkNode selection and native checkboxes."""
from PyQt6.QtCore import QRect, QSize, Qt
from PyQt6.QtGui import QColor, QFont, QFontMetrics, QIcon, QPalette
from ui.widgets.qt import QApplication, QStyledItemDelegate, QStyleOptionViewItem, QStyle
from ui.widgets.theme import DEFAULT_THEME, THEMES

_STATE = QStyle.StateFlag
_FEATURE = QStyleOptionViewItem.ViewItemFeature


class DescribedItemDelegate(QStyledItemDelegate):
    def __init__(self, parent=None, *, description_role=Qt.ItemDataRole.UserRole):
        super().__init__(parent)
        self.description_role = description_role

    @staticmethod
    def description_font(font):
        font = QFont(font)
        font.setBold(False)
        if font.pointSizeF() > 0:
            font.setPointSizeF(max(8, font.pointSizeF() - 1))
        else:
            font.setPixelSize(max(10, font.pixelSize() - 2))
        return font

    @classmethod
    def row_height(cls, font):
        return max(52, max(18, QFontMetrics(font).height()) + QFontMetrics(cls.description_font(font)).height() + 18)

    def _title_option(self, option, index):
        opt = QStyleOptionViewItem(option)
        self.initStyleOption(opt, index)
        opt.font.setBold(True)
        opt.fontMetrics = QFontMetrics(opt.font)
        height = max(opt.fontMetrics.height(), 18, opt.decorationSize.height() if not opt.icon.isNull() else 0)
        opt.rect = QRect(opt.rect.x(), opt.rect.y() + 5, opt.rect.width(), height + 4)
        return opt

    def sizeHint(self, option, index):
        native = super().sizeHint(option, index)
        if index.data(self.description_role) is None:
            # Placeholders and live status rows have no second line. The view's
            # zero-padding style would otherwise leave only the text height.
            return QSize(native.width(), max(native.height(), option.fontMetrics.height() + 20))
        return QSize(0, max(native.height(), self.row_height(option.font)))

    def paint(self, painter, option, index):
        description = index.data(self.description_role)
        if description is None:
            return super().paint(painter, option, index)
        opt = self._title_option(option, index)
        style = opt.widget.style() if opt.widget else QApplication.style()
        self._paint_background(painter, option)
        painter.save()
        painter.setClipRect(option.rect)
        self._paint_marks(painter, opt, style)
        text_rect = style.subElementRect(QStyle.SubElement.SE_ItemViewItemText, opt, opt.widget)
        text_rect = text_rect.adjusted(6, 0, -4, 0)
        group = QPalette.ColorGroup.Normal if opt.state & _STATE.State_Enabled else QPalette.ColorGroup.Disabled
        title_color = opt.palette.color(group, QPalette.ColorRole.Text)
        theme = THEMES[getattr(QApplication.instance(), '_wb_theme_name', DEFAULT_THEME)]
        detail_color = QColor(theme.badge_idle_text)
        if opt.state & _STATE.State_Selected and group == QPalette.ColorGroup.Normal:
            title_color = detail_color = QColor(theme.badge_info_text)
        self._draw_line(painter, text_rect, opt.font, title_color, opt.text, opt.direction)
        text_rect.setTop(opt.rect.bottom() + 2)
        text_rect.setBottom(option.rect.bottom() - 5)
        self._draw_line(painter, text_rect, self.description_font(opt.font), detail_color, str(description), opt.direction)
        painter.restore()

    @staticmethod
    def _paint_background(painter, opt):
        theme = THEMES[getattr(QApplication.instance(), '_wb_theme_name', DEFAULT_THEME)]
        selected = bool(opt.state & _STATE.State_Selected)
        hover = bool(opt.state & _STATE.State_MouseOver and opt.state & _STATE.State_Enabled)
        if not selected and not hover:
            return
        painter.save()
        painter.setRenderHint(painter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(theme.badge_info_bg if selected else theme.tab_hover_bg))
        row = opt.rect.adjusted(4, 2, -4, -2)
        painter.drawRoundedRect(row, 6, 6)
        if opt.state & _STATE.State_HasFocus and opt.widget and opt.widget.hasFocus():
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QColor(theme.accent))
            painter.drawRoundedRect(row, 6, 6)
        painter.restore()

    @staticmethod
    def _draw_line(painter, rect, font, color, text, direction):
        if not rect.isValid():
            return
        painter.setFont(font)
        painter.setPen(color)
        align = QStyle.visualAlignment(direction, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        painter.drawText(rect, align, QFontMetrics(font).elidedText(text, Qt.TextElideMode.ElideRight, rect.width()))

    @staticmethod
    def _paint_marks(painter, opt, style):
        if opt.features & _FEATURE.HasCheckIndicator:
            mark = QStyleOptionViewItem(opt)
            mark.rect = style.subElementRect(QStyle.SubElement.SE_ItemViewItemCheckIndicator, opt, opt.widget)
            mark.state &= ~(_STATE.State_On | _STATE.State_Off | _STATE.State_NoChange)
            mark.state |= {Qt.CheckState.Checked: _STATE.State_On, Qt.CheckState.Unchecked: _STATE.State_Off,
                           Qt.CheckState.PartiallyChecked: _STATE.State_NoChange}[opt.checkState]
            style.drawPrimitive(QStyle.PrimitiveElement.PE_IndicatorItemViewItemCheck, mark, painter, opt.widget)
        if not opt.icon.isNull():
            icon_rect = style.subElementRect(QStyle.SubElement.SE_ItemViewItemDecoration, opt, opt.widget)
            mode = QIcon.Mode.Normal if opt.state & _STATE.State_Enabled else QIcon.Mode.Disabled
            opt.icon.paint(painter, icon_rect, Qt.AlignmentFlag.AlignCenter, mode)

    def editorEvent(self, event, model, option, index):
        opt = self._title_option(option, index) if index.data(self.description_role) is not None else option
        return super().editorEvent(event, model, opt, index)


def configure_described_list(widget, *, description_role=Qt.ItemDataRole.UserRole):
    widget.setProperty('describedRows', True)
    widget.setSpacing(2)
    widget.setVerticalScrollMode(widget.ScrollMode.ScrollPerPixel)
    widget.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    widget.setItemDelegate(DescribedItemDelegate(widget, description_role=description_role))
