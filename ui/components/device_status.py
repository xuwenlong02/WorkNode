"""Device messages shared by feature pages and the permanent window status bar."""
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QLabel, QSizePolicy


class DeviceStatusLabel(QLabel):
    changed = pyqtSignal(str)

    def setText(self, message):
        message = str(message)
        changed = message != self.text()
        super().setText(message)
        if changed:
            self.changed.emit(message)


class DeviceStatusBar(QLabel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._message = ''
        self.setTextFormat(Qt.TextFormat.PlainText)
        self.setMinimumWidth(180)
        self.setMaximumWidth(620)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self.setContentsMargins(8, 0, 8, 0)
        self.set_status('尚未检测')

    def set_status(self, message):
        self._message = '设备 · ' + str(message).replace('\n', ' · ')
        self.setToolTip(self._message)
        self._render()

    def _render(self):
        self.setText(self.fontMetrics().elidedText(self._message, Qt.TextElideMode.ElideRight,
                                                  max(1, self.contentsRect().width())))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._render()
