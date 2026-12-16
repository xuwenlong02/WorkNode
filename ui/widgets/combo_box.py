"""Shared WorkNode dropdown, including editable choices and modal selection."""
from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtGui import QPainter, QPalette, QPen, QPolygonF

from .qt import (_ComboBoxBase, QDialog, QDialogButtonBox, QLabel, QStyle,
                 QStyleOptionComboBox, QStylePainter, QVBoxLayout)


class ChoiceBox(_ComboBoxBase):
    def __init__(self, parent=None):
        super().__init__(parent)
        # Set this before Qt constructs the popup and chooses its row delegate.
        # Fusion's menu mode overlays the current choice and clips the next row.
        self.setStyleSheet('combobox-popup: 0;')
        self.setMinimumContentsLength(12)
        self.setSizeAdjustPolicy(self.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)

    def paintEvent(self, event):
        option = QStyleOptionComboBox()
        self.initStyleOption(option)
        control = QStyle.ComplexControl.CC_ComboBox
        with QStylePainter(self) as painter:
            painter.drawComplexControl(control, option)
            # Editable boxes have their own line editor, cursor and completer.
            if not option.editable:
                field = self.style().subControlRect(control, option, QStyle.SubControl.SC_ComboBoxEditField, self)
                width = field.width() - (option.iconSize.width() + 4 if not option.currentIcon.isNull() else 0)
                if self.currentIndex() < 0:
                    option.currentText = self.placeholderText()
                    option.palette.setBrush(QPalette.ColorRole.ButtonText,
                                            option.palette.brush(QPalette.ColorRole.PlaceholderText))
                option.currentText = self.fontMetrics().elidedText(
                    option.currentText, Qt.TextElideMode.ElideRight, max(0, width))
            painter.drawControl(QStyle.ControlElement.CE_ComboBoxLabel, option)
            arrow = self.style().subControlRect(control, option, QStyle.SubControl.SC_ComboBoxArrow, self).center()
            pen = QPen(self.palette().color(QPalette.ColorRole.ButtonText), 1.5)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setPen(pen)
            painter.translate(arrow)
            painter.drawPolyline(QPolygonF([QPointF(-4, -2), QPointF(0, 2), QPointF(4, -2)]))


def choose_item(parent, title, label, items):
    """Pick a single existing value, returning (text, accepted)."""
    dialog = QDialog(parent)
    dialog.setWindowTitle(title)
    layout = QVBoxLayout(dialog)
    prompt = QLabel(label)
    picker = ChoiceBox()
    picker.addItems(items)
    picker.setMinimumWidth(320)
    prompt.setBuddy(picker)
    layout.addWidget(prompt)
    layout.addWidget(picker)
    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
    buttons.accepted.connect(dialog.accept)
    buttons.rejected.connect(dialog.reject)
    layout.addWidget(buttons)
    try:
        if dialog.exec() == QDialog.DialogCode.Accepted:
            return picker.currentText(), True
        return '', False
    finally:
        dialog.deleteLater()
