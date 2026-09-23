"""A clipped bottom-sheet transition for an existing dock layout."""

from PyQt6.QtCore import QEasingCurve, QPoint, QPropertyAnimation, QRectF, Qt
from PyQt6.QtGui import QPainter, QPalette, QRegion
from PyQt6.QtWidgets import QLabel, QPushButton, QWidget


class DrawerHandle(QPushButton):
    """Small visible grip with a larger mouse/keyboard target."""

    def __init__(self):
        super().__init__("")
        self.setFixedSize(72, 14)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        role = QPalette.ColorRole.Highlight if self.underMouse() or self.hasFocus() else QPalette.ColorRole.ButtonText
        color = self.palette().color(role)
        color.setAlpha(220 if self.underMouse() or self.hasFocus() else 100)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(color)
        painter.drawRoundedRect(QRectF(12, 5, 48, 4), 2, 2)


class DrawerTransition(QWidget):
    """Animate a snapshot while the dock manager settles its final layout.

    The live widgets retain their parents, focus and running terminal sessions.
    The temporary surface blocks clicks on moving content and deletes itself.
    """

    def __init__(self, parent, rect, snapshot, opening, before=None, after=None):
        super().__init__(parent)
        self._before = before
        self._after = after
        self._progress = 0.0
        self._opening = opening
        self._drawer_rect = rect
        self.setGeometry(parent.rect() if before is not None else rect)
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, True)
        viewport = QWidget(self)
        viewport.setGeometry(rect if before is not None else self.rect())
        sheet = QLabel(viewport)
        sheet.setPixmap(snapshot)
        sheet.resize(rect.size())
        self.animation = QPropertyAnimation(sheet, b"pos", self)
        self.animation.setDuration(260)
        self.animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        top, bottom = QPoint(0, 0), QPoint(0, rect.height())
        self.animation.setStartValue(bottom if opening else top)
        self.animation.setEndValue(top if opening else bottom)
        def update_background(position):
            fraction = position.y() / max(1, rect.height())
            self._progress = 1 - fraction if opening else fraction
            self.update()
        self.animation.valueChanged.connect(update_background)
        self.animation.finished.connect(self.deleteLater)

    def paintEvent(self, event):
        painter = QPainter(self)
        if self._before is None:
            painter.fillRect(self.rect(), self.palette().window())
            return
        # Behind the moving sheet show the expanded workspace, never a second
        # copy of the dock from the full-window snapshot.
        painter.setClipRegion(QRegion(self.rect()) - QRegion(self._drawer_rect))
        painter.drawPixmap(0, 0, self._before)
        if self._after is not None:
            painter.setOpacity(self._progress)
            painter.drawPixmap(0, 0, self._after)
        painter.setOpacity(1)
        painter.setClipRect(self._drawer_rect)
        painter.drawPixmap(0, 0, self._before if self._opening or self._after is None else self._after)

    def start(self):
        self.show()
        self.raise_()
        self.animation.start()
