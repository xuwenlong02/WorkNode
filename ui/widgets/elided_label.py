"""A one-line label that keeps its full value accessible when space is limited."""
import os

from PyQt6.QtCore import QEvent, Qt
from ui.widgets.qt import QLabel, QSizePolicy


def directory_label(path, metrics, max_width=320, *, prefix=''):
    """Keep a short path readable, and show only its last folder when it overflows."""
    title = prefix + path
    if metrics.horizontalAdvance(title) > max_width:
        return os.path.basename(os.path.normpath(path)) or path
    return title


class ElidedLabel(QLabel):
    def __init__(self, parent=None):
        self._full_text = ''
        super().__init__(parent)
        self.setTextFormat(Qt.TextFormat.PlainText)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)

    def set_full_text(self, text):
        self._full_text = str(text)
        self.setToolTip(self._full_text)
        self.setAccessibleName(self._full_text)
        self._render()

    def _render(self):
        self.setText(self.fontMetrics().elidedText(
            self._full_text, Qt.TextElideMode.ElideRight, max(0, self.contentsRect().width())))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._render()

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() in (QEvent.Type.FontChange, QEvent.Type.StyleChange):
            self._render()
