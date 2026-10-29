"""Compact two-line choices, with native checkboxes aligned to the title."""
from PyQt6.QtCore import Qt, QSize
from PyQt6.QtGui import QFont, QFontMetrics, QPalette
from PyQt6.QtWidgets import QApplication, QStyledItemDelegate, QStyleOptionViewItem, QStyle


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
        title = QFont(font)
        title.setBold(True)
        return max(48, QFontMetrics(title).height() + QFontMetrics(cls.description_font(font)).height() + 12)

    def _title_option(self, option, index):
        opt = QStyleOptionViewItem(option)
        self.initStyleOption(opt, index)
        opt.font.setBold(True)
        opt.fontMetrics = QFontMetrics(opt.font)
        style = opt.widget.style() if opt.widget else QApplication.style()
        height = max(opt.fontMetrics.height(), style.pixelMetric(QStyle.PixelMetric.PM_IndicatorHeight, None, opt.widget))
        opt.rect = opt.rect.adjusted(0, 4, 0, 0)
        opt.rect.setHeight(height)
        return opt

    def sizeHint(self, option, index):
        if index.data(self.description_role) is None:
            return super().sizeHint(option, index)
        return QSize(0, self.row_height(option.font))

    def paint(self, painter, option, index):
        description = index.data(self.description_role)
        if description is None:
            return super().paint(painter, option, index)
        opt = self._title_option(option, index)
        style = opt.widget.style() if opt.widget else QApplication.style()
        background = QStyleOptionViewItem(opt)
        background.rect = option.rect
        background.text = ""
        background.features &= ~QStyleOptionViewItem.ViewItemFeature.HasCheckIndicator
        style.drawControl(QStyle.ControlElement.CE_ItemViewItem, background, painter, opt.widget)
        opt.state &= ~QStyle.StateFlag.State_HasFocus
        style.drawControl(QStyle.ControlElement.CE_ItemViewItem, opt, painter, opt.widget)
        text_rect = style.subElementRect(QStyle.SubElement.SE_ItemViewItemText, opt, opt.widget)
        desc_rect = text_rect.adjusted(0, 0, -3, 0)
        desc_rect.setTop(opt.rect.bottom() + 2)
        desc_rect.setBottom(option.rect.bottom() - 4)
        painter.save()
        font = self.description_font(opt.font)
        painter.setFont(font)
        selected = opt.state & QStyle.StateFlag.State_Selected
        color = opt.palette.color(QPalette.ColorRole.HighlightedText if selected else QPalette.ColorRole.Text)
        if not selected:
            color.setAlphaF(.72)
        painter.setPen(color)
        painter.drawText(desc_rect, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                         QFontMetrics(font).elidedText(str(description), Qt.TextElideMode.ElideRight, desc_rect.width()))
        painter.restore()

    def editorEvent(self, event, model, option, index):
        # Native hit testing must use exactly the first-row rectangle we paint.
        opt = self._title_option(option, index) if index.data(self.description_role) is not None else option
        return super().editorEvent(event, model, opt, index)


def configure_described_list(widget, *, description_role=Qt.ItemDataRole.UserRole):
    widget.setItemDelegate(DescribedItemDelegate(widget, description_role=description_role))
    widget.setSpacing(1)
    widget.setUniformItemSizes(True)
    name = widget.objectName()
    widget.setStyleSheet(
        f"QListWidget#{name} {{ padding: 3px; border-radius: 6px; }}"
        f"QListWidget#{name}::item {{ padding: 0px 6px; margin: 0; border-radius: 4px; }}"
        f"QListWidget#{name}::indicator {{ width: 18px; height: 18px; }}")
