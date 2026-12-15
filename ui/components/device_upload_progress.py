"""Thread-safe, upload-scoped progress; stale workers cannot update a new view."""
from ui.i18n import tr
from pathlib import Path
import uuid

from PyQt6.QtCore import Qt, pyqtSignal
from ui.widgets.qt import QWidget, QVBoxLayout, QLabel, QProgressBar


def file_size(value):
    if value is None:
        return '未知大小'
    for unit in ('B', 'KiB', 'MiB', 'GiB', 'TiB'):
        if value < 1024 or unit == 'TiB':
            return f'{value:.1f} {unit}' if unit != 'B' else f'{value:.0f} B'
        value /= 1024


class DeviceUploadProgress(QWidget):
    updated = pyqtSignal(object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._token = None
        self._total = None
        self._transferred = 0
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 6, 0, 2)
        layout.setSpacing(5)
        self.title = QLabel()
        self.detail = QLabel()
        for label in (self.title, self.detail):
            label.setTextFormat(Qt.TextFormat.PlainText)
            label.setWordWrap(True)
        self.bar = QProgressBar()
        self.bar.setObjectName('deviceUploadProgress')
        layout.addWidget(self.title)
        layout.addWidget(self.bar)
        layout.addWidget(self.detail)
        self.updated.connect(self._apply)
        self.hide()

    def start(self, source):
        token = uuid.uuid4().hex
        self._token = token
        self._total = None
        self._transferred = 0
        self.title.setText('正在上传：' + Path(source).name)
        self.title.setToolTip(str(source))
        self.detail.setText(tr('正在准备上传…'))
        self.bar.setRange(0, 0)
        self.show()
        def report(value):
            try:
                self.updated.emit((token, value))
            except RuntimeError:
                pass  # The containing project/view may already have closed.
        return report

    def _apply(self, event):
        token, value = event
        if token != self._token:
            return
        self._total = value['total']
        transferred = value['transferred']
        if transferred is not None:
            self._transferred = max(self._transferred, transferred)
        sizes = f'{file_size(self._transferred)} / {file_size(self._total)}'
        if value.get('phase') == 'verifying':
            self.bar.setRange(0, 0)
            self.detail.setText('传输完成，正在确认保存 · ' + sizes)
        elif transferred is None:
            self.bar.setRange(0, 0)
            self.detail.setText('正在发送，等待设备进度 · 已确认 ' + sizes)
        else:
            self.bar.setRange(0, 1000)
            self.bar.setValue(min(999, self._transferred * 1000 // max(1, self._total)))
            self.detail.setText('正在发送 · ' + sizes)

    def finish(self, success):
        self._token = None
        self.bar.setRange(0, 1000)
        if success:
            self.bar.setValue(1000)
            self.detail.setText('上传完成 · ' + file_size(self._total))
        else:
            self.bar.setValue(min(999, self._transferred * 1000 // max(1, self._total or 0)))
            self.detail.setText('上传失败 · 已确认 ' + file_size(self._transferred)
                + ' / ' + file_size(self._total))

    def reset(self):
        self._token = None
        self.hide()
