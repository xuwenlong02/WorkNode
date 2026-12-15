"""工作产出入口卡片（纯展示控件，对齐 project_card.py 的卡片语言）。

- objectName 主题化（``#docEntryCard`` 系列 QSS 在 ui/theme.py），零硬编码色；
- 投影用数值 rgba 的 ``QGraphicsDropShadowEffect``（QSS 不支持 box-shadow）；
- ``WA_Hover`` 保证 :hover 重绘可靠；``clicked`` 信号 + mouseReleaseEvent
  抄 project_card.py 的写法（左键释放在卡内才算点击）。
"""

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QColor, QMouseEvent
from ui.i18n import bind
from ui.widgets.qt import (
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)


class DocEntryCard(QWidget):
    """工作产出入口卡片：图标、标题和描述。"""

    clicked = pyqtSignal()

    CARD_WIDTH = 260
    CARD_HEIGHT = 168

    def __init__(self, icon: str, title: str, desc: str, parent=None):
        super().__init__(parent)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setObjectName("docEntryCard")
        self.setFixedSize(self.CARD_WIDTH, self.CARD_HEIGHT)

        # 轻投影（数值 rgba，随主题引擎注入的 QSS 描边共同承担层次）
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(20)
        shadow.setOffset(0, 2)
        shadow.setColor(QColor(0, 0, 0, 30))
        self.setGraphicsEffect(shadow)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(8)

        head = QHBoxLayout()
        head.setSpacing(8)
        icon_label = QLabel(icon)
        icon_label.setObjectName("docEntryCardIcon")
        head.addWidget(icon_label)
        title_label = bind(QLabel(), title)
        title_label.setWordWrap(True)
        title_label.setObjectName("docEntryCardTitle")
        head.addWidget(title_label)
        head.addStretch()
        layout.addLayout(head)

        desc_label = bind(QLabel(), desc)
        desc_label.setObjectName("docEntryCardDesc")
        desc_label.setWordWrap(True)
        layout.addWidget(desc_label)
        layout.addStretch()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        """左键释放在卡内 → 点击信号（抄 project_card.py 写法）"""
        if event.button() == Qt.MouseButton.LeftButton and self.rect().contains(event.pos()):
            self.clicked.emit()
        super().mouseReleaseEvent(event)

    def set_fill_width(self, fill):
        self.setMinimumWidth(self.CARD_WIDTH)
        self.setMaximumWidth(16777215 if fill else self.CARD_WIDTH)
