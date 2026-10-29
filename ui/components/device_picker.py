"""Compact native device picker with a theme-aware chevron and elided label."""
from PyQt6.QtCore import Qt, QPointF
from PyQt6.QtGui import QPainter, QPalette, QPen, QPolygonF
from PyQt6.QtWidgets import QComboBox, QStyle, QStyleOptionComboBox, QStylePainter


class DevicePicker(QComboBox):
    def paintEvent(self, event):
        option = QStyleOptionComboBox()
        self.initStyleOption(option)
        painter = QStylePainter(self)
        painter.drawComplexControl(QStyle.ComplexControl.CC_ComboBox, option)
        text_rect = self.style().subControlRect(QStyle.ComplexControl.CC_ComboBox,
            option, QStyle.SubControl.SC_ComboBoxEditField, self)
        option.currentText = self.fontMetrics().elidedText(option.currentText,
            Qt.TextElideMode.ElideRight, text_rect.width())
        painter.drawControl(QStyle.ControlElement.CE_ComboBoxLabel, option)
        arrow = self.style().subControlRect(QStyle.ComplexControl.CC_ComboBox,
            option, QStyle.SubControl.SC_ComboBoxArrow, self).center()
        group = QPalette.ColorGroup.Active if self.isEnabled() else QPalette.ColorGroup.Disabled
        pen = QPen(self.palette().color(group, QPalette.ColorRole.ButtonText), 1.5)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(pen)
        painter.drawPolyline(QPolygonF([QPointF(arrow.x()-4,arrow.y()-2),
            QPointF(arrow.x(),arrow.y()+2),QPointF(arrow.x()+4,arrow.y()-2)]))
