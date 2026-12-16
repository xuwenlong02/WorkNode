"""Labels 列绘制代理 - 用 QPainter 绘制圆角背景框标签

将 LabelInfo 列表渲染为带圆角背景色的标签块，每个标签独占一行。
QTextDocument 的 CSS 不支持 border-radius，故用 QPainter 直接绘制圆角矩形。
"""

from ui.widgets.qt import QStyledItemDelegate, QStyleOptionViewItem
from PyQt6.QtCore import Qt, QSize, QModelIndex, QRectF, QPointF
from PyQt6.QtGui import QColor, QPalette, QPainter, QFontMetricsF

from models.data_models import LabelInfo


def _norm_color(c: str, default: str) -> QColor:
    """规范化颜色字符串为 QColor，缺失返回默认色。"""
    if not c:
        return QColor(default)
    s = c.strip()
    if not s.startswith("#"):
        s = "#" + s
    col = QColor(s)
    return col if col.isValid() else QColor(default)


class LabelDelegate(QStyledItemDelegate):
    """绘制 Labels 列：每个标签一行，圆角背景框。"""

    # 标签内边距和圆角半径
    _PAD_X = 6.0
    _PAD_Y = 2.0
    _RADIUS = 6.0
    _LINE_GAP = 4.0  # 行间距

    def _draw_labels(self, painter: QPainter, rect: QRectF, labels: list, font, selected: bool, highlighted_text: QColor) -> float:
        """绘制标签列表，返回绘制的总高度"""
        if not labels:
            painter.setPen(QColor("#bbb") if not selected else highlighted_text)
            painter.setFont(font)
            painter.drawText(rect, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, "-")
            return font.pixelSize() if font.pixelSize() > 0 else 16.0

        fm = QFontMetricsF(font)
        line_height = fm.height() + self._PAD_Y * 2
        y = rect.top() + 2
        for lb in labels:
            text = lb.name
            text_w = fm.horizontalAdvance(text)
            box_w = text_w + self._PAD_X * 2
            box_h = line_height
            box = QRectF(rect.left() + 2, y, box_w, box_h)

            bg = _norm_color(lb.color, "#6c757d")
            fg = _norm_color(lb.text_color, "#ffffff")

            # 绘制圆角背景框
            painter.setBrush(bg)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRoundedRect(box, self._RADIUS, self._RADIUS)

            # 绘制文字
            painter.setPen(fg)
            painter.setFont(font)
            text_rect = QRectF(box.left() + self._PAD_X, box.top(), text_w, box.height())
            painter.drawText(text_rect, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, text)

            y += line_height + self._LINE_GAP
        return y - rect.top() - 2

    def paint(self, painter: QPainter, option, index: QModelIndex):
        """自定义绘制"""
        from ui.widgets.qt import QStyle
        opt = QStyleOptionViewItem(option)
        self.initStyleOption(opt, index)
        labels = index.data(Qt.ItemDataRole.UserRole) or []

        painter.save()
        # 背景
        if opt.state & QStyle.StateFlag.State_Selected:
            painter.fillRect(opt.rect, opt.palette.highlight())
            hi_text = opt.palette.highlightedText().color()
        else:
            painter.fillRect(opt.rect, opt.palette.base())
            hi_text = opt.palette.text().color()

        # 绘制标签
        rect = QRectF(opt.rect)
        font = opt.font
        font.setPointSize(9)
        self._draw_labels(painter, rect, labels, font, opt.state & QStyle.StateFlag.State_Selected, hi_text)
        painter.restore()

    def sizeHint(self, option, index: QModelIndex) -> QSize:
        """根据标签数量计算尺寸"""
        labels = index.data(Qt.ItemDataRole.UserRole) or []
        if not labels:
            return QSize(option.rect.width() if option.rect.width() > 0 else 200, 34)
        font = option.font
        font.setPointSize(9)
        fm = QFontMetricsF(font)
        line_height = fm.height() + self._PAD_Y * 2
        h = int(len(labels) * line_height + (len(labels) - 1) * self._LINE_GAP + 6)
        w = option.rect.width() if option.rect.width() > 0 else 200
        return QSize(w, max(h, 34))
