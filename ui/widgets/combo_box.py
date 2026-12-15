"""A themed desktop dropdown with an explicit, palette-aware arrow."""
from PyQt6.QtCore import QRect
from PyQt6.QtGui import QPainter, QPalette

from .menu_icons import draw_menu_glyph
from .qt import QComboBox, QStyle, QStyleOptionComboBox


class ChoiceBox(QComboBox):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setProperty('widgetRole', 'choice')
        self.setMinimumContentsLength(12)
        self.setSizeAdjustPolicy(self.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)

    def paintEvent(self, event):
        super().paintEvent(event)
        option = QStyleOptionComboBox()
        self.initStyleOption(option)
        arrow = self.style().subControlRect(QStyle.ComplexControl.CC_ComboBox, option,
                                             QStyle.SubControl.SC_ComboBoxArrow, self)
        if not arrow.isValid():
            return
        size = 14
        rect = QRect(arrow.x() + (arrow.width() - size) // 2,
                     arrow.y() + (arrow.height() - size) // 2, size, size)
        role = QPalette.ColorRole.ButtonText if self.isEnabled() else QPalette.ColorRole.PlaceholderText
        with QPainter(self) as painter:
            draw_menu_glyph(painter, rect, 'chevron_down', option.palette.color(role))
