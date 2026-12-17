"""Qt media playback on an ordinary widget, safe inside scroll areas and docks."""
from ui.i18n import tr
from pathlib import Path
import shutil

from PyQt6.QtCore import Qt, QUrl, pyqtSignal
from PyQt6.QtGui import QColor, QImage, QPainter
from PyQt6.QtMultimedia import QAudioOutput, QMediaPlayer, QVideoSink
from ui.widgets.qt import (QFileDialog, QHBoxLayout, QLabel, QPushButton,
                            QSizePolicy, QSlider, QVBoxLayout, QWidget)


def export_movie(parent, source, destination, title, report):
    target, _ = QFileDialog.getSaveFileName(parent, title, str(destination), 'MP4 视频 (*.mp4)')
    if target:
        try:
            shutil.copy2(source, target if target.lower().endswith('.mp4') else target + '.mp4')
            report(tr('成片已导出。'))
        except OSError as error:
            report(tr('导出失败：') + str(error))


class VideoSurface(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.image = QImage()
        self.message = '选择已生成的任务，或打开本地视频进行播放。'
        self.setMinimumSize(240, 160)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
        self.sink = QVideoSink(self)
        self.sink.videoFrameChanged.connect(self._frame_changed)

    def _frame_changed(self, frame):
        if frame.isValid():
            self.image = frame.toImage()
            self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor('#171923'))
        if self.image.isNull():
            painter.setPen(QColor('#d1d5db'))
            painter.drawText(self.rect().adjusted(16, 16, -16, -16),
                             Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, self.message)
        else:
            size = self.image.size().scaled(self.size(), Qt.AspectRatioMode.KeepAspectRatio)
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            painter.drawImage((self.width() - size.width()) // 2, (self.height() - size.height()) // 2,
                              self.image.scaled(size, Qt.AspectRatioMode.KeepAspectRatio,
                                                Qt.TransformationMode.SmoothTransformation))


class VideoPlayer(QWidget):
    status_changed = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.surface = VideoSurface()
        layout.addWidget(self.surface, 1)
        self.player = QMediaPlayer(self)
        self.audio = QAudioOutput(self)
        self.player.setAudioOutput(self.audio)
        self.player.setVideoSink(self.surface.sink)
        self.player.errorOccurred.connect(self._error)
        self.player.mediaStatusChanged.connect(lambda _state: self._sync())
        row = QHBoxLayout()
        self.play_button = QPushButton(tr('▶ 播放'))
        self.play_button.clicked.connect(self.toggle_play)
        row.addWidget(self.play_button)
        self.seek = QSlider(Qt.Orientation.Horizontal)
        self.seek.setRange(0, 0)
        self.seek.sliderMoved.connect(self.player.setPosition)
        row.addWidget(self.seek, 1)
        self.time_label = QLabel('00:00 / 00:00')
        row.addWidget(self.time_label)
        self.open_button = QPushButton(tr('打开视频…'))
        self.open_button.clicked.connect(self.open_video)
        row.addWidget(self.open_button)
        layout.addLayout(row)
        self.media_label = QLabel(self.surface.message)
        self.media_label.setWordWrap(True)
        layout.addWidget(self.media_label)
        self.player.playbackStateChanged.connect(lambda _state: self._sync())
        self.player.durationChanged.connect(self._duration_changed)
        self.player.positionChanged.connect(self._position_changed)
        self._sync()

    def set_source(self, path=None, *, message='此任务尚未生成视频，请查看制作记录。'):
        url = QUrl.fromLocalFile(str(Path(path).resolve())) if path and Path(path).is_file() else QUrl()
        if self.player.source() == url:
            if url.isEmpty():
                self.surface.message = message
                self.media_label.setText(message)
                self.surface.update()
            return
        self.player.stop()
        self.surface.image = QImage()
        self.surface.message = '正在加载视频…' if not url.isEmpty() else message
        self.media_label.setText(Path(path).name if not url.isEmpty() else message)
        self.surface.update()
        self.player.setSource(url)
        self._sync()

    def _sync(self):
        available = not self.player.source().isEmpty() and self.player.mediaStatus() != QMediaPlayer.MediaStatus.InvalidMedia
        self.play_button.setEnabled(available)
        self.play_button.setToolTip(tr('播放 / 暂停所选视频') if available else self.media_label.text())
        self.play_button.setText(tr('⏸ 暂停') if self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState else tr('▶ 播放'))
        self.seek.setEnabled(available and self.player.isSeekable())

    def _duration_changed(self, duration):
        self.seek.setRange(0, duration)
        self._position_changed(self.player.position())
        self._sync()

    def _position_changed(self, position):
        if not self.seek.isSliderDown():
            self.seek.setValue(position)
        def clock(value):
            seconds = max(0, value // 1000)
            return f'{seconds // 60:02}:{seconds % 60:02}'
        self.time_label.setText(clock(position) + ' / ' + clock(self.player.duration()))

    def toggle_play(self):
        if self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self.player.pause()
        elif not self.player.source().isEmpty():
            if self.player.mediaStatus() == QMediaPlayer.MediaStatus.EndOfMedia:
                self.player.setPosition(0)
            self.player.play()

    def open_video(self):
        path, _ = QFileDialog.getOpenFileName(self, tr('打开视频'), '', '视频 (*.mp4 *.mov *.mkv *.webm *.avi);;所有文件 (*)')
        if path:
            self.set_source(path)
            self.player.play()

    def _error(self, _code, text):
        self.surface.image = QImage()
        self.surface.message = '播放失败：' + text
        self.surface.update()
        self.media_label.setText(self.surface.message)
        self.status_changed.emit(self.surface.message)
        self._sync()

    def hideEvent(self, event):
        self.player.pause()
        super().hideEvent(event)
