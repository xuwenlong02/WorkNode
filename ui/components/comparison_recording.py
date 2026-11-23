"""Gapless device-frame composition; desktop/window pixels never enter video."""
from PyQt6.QtCore import QObject, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QImage, QPainter

from .mirror_recorder import MirrorRecorder


def composition_sizes(images):
    if len(images) < 2 or any(image.isNull() for image in images):
        raise ValueError('请添加至少两台设备，并等待所有画面就绪')
    height = min(1080, max(image.height() for image in images))
    ratios = [image.width()/image.height() for image in images]
    height = max(2, int(min(height, 3840/sum(ratios)))//2*2)
    return [(max(2, round(height*ratio/2)*2), height) for ratio in ratios]


def compose_frames(images, sizes=None):
    sizes = sizes or composition_sizes(images)
    if len(images) != len(sizes) or any(image.isNull() for image in images):
        raise ValueError('录屏设备画面不完整')
    image = QImage(sum(w for w, _ in sizes), sizes[0][1], QImage.Format.Format_RGB888)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    x = 0
    for frame, (width, height) in zip(images, sizes):
        # Equal-height panes touch directly; no widget margins, headers or gap.
        scaled = frame.scaled(width, height, Qt.AspectRatioMode.IgnoreAspectRatio,
                              Qt.TransformationMode.SmoothTransformation)
        painter.drawImage(x, 0, scaled)
        x += width
    painter.end()
    return image


class ComparisonRecording(QObject):
    status = pyqtSignal(str)
    finished = pyqtSignal(str, str)

    def __init__(self, snapshot, parent=None):
        super().__init__(parent)
        self.snapshot = snapshot
        self.recorder = MirrorRecorder(self)
        self.recorder.state_changed.connect(self.status)
        self.recorder.finished.connect(self._finished)
        self.timer = QTimer(self)
        self.timer.setInterval(67)
        self.timer.timeout.connect(self.update)
        self.members = ()
        self.reason = ''

    @property
    def active(self):
        return self.recorder.active

    def start(self, path):
        entries = self.snapshot()
        images = [image for _, image in entries]
        self.sizes = composition_sizes(images)
        self.members = tuple((identity, image.width(), image.height()) for identity, image in entries)
        self.reason = ''
        self.recorder.start(path, compose_frames(images, self.sizes))
        self.timer.start()

    def update(self):
        try:
            entries = self.snapshot()
            members = tuple((identity, image.width(), image.height()) for identity, image in entries)
            if members != self.members:
                self.stop('设备或画面方向发生变化，已结束当前录屏')
                return
            self.recorder.update_frame(compose_frames([image for _, image in entries], self.sizes))
        except Exception as exc:
            self.stop(str(exc))

    def stop(self, reason=''):
        self.timer.stop()
        self.reason = reason or self.reason
        self.recorder.stop()

    def _finished(self, path, error):
        self.timer.stop()
        if self.reason and not error:
            self.status.emit(self.reason)
        self.finished.emit(path, error)
