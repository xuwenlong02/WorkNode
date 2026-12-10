"""MP4 encoding from device frames through Qt's bounded video-frame input."""
import os
from pathlib import Path
import time
import uuid

from PyQt6.QtCore import QObject, QTimer, QUrl, QSize, Qt, pyqtSignal
from PyQt6.QtGui import QImage, QPainter
from core.devices.recording import validate_mp4


class MirrorRecorder(QObject):
    state_changed = pyqtSignal(str)
    finished = pyqtSignal(str, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.active = False
        self._terminal = False
        self._stopping = False
        self._error = ''
        self._accepted = 0
        self._image = QImage()
        self._timer = QTimer(self)
        self._timer.setInterval(67)
        self._timer.timeout.connect(self._feed)
        self._poll = QTimer(self)
        self._poll.setInterval(100)
        self._poll.timeout.connect(self._check)
        self._ever_recording = False

    def start(self, path, image):
        if self.active or image.isNull():
            raise RuntimeError('请在投屏收到画面后开始录屏')
        try:
            from PyQt6.QtMultimedia import QVideoFrameInput, QMediaCaptureSession, QMediaRecorder, QMediaFormat
        except ImportError as exc:
            raise RuntimeError('MP4 录屏需要 PyQt6 6.8 或更新版本') from exc
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._temporary = self.path.with_name(self.path.stem + '.' + uuid.uuid4().hex + '.part.mp4')
        format = QMediaFormat(QMediaFormat.FileFormat.MPEG4)
        supported = format.supportedVideoCodecs(QMediaFormat.ConversionMode.Encode)
        codec = next((c for c in (QMediaFormat.VideoCodec.H264, QMediaFormat.VideoCodec.MPEG4) if c in supported), None)
        if codec is None:
            raise RuntimeError('本机 Qt Multimedia 没有可用的 MP4 视频编码器')
        format.setVideoCodec(codec)
        self._terminal = self._stopping = self._ever_recording = False
        self._error, self._accepted = '', 0
        self._capture = QMediaCaptureSession(self)
        self._input = QVideoFrameInput(self)
        self._recorder = QMediaRecorder(self)
        self._capture.setVideoFrameInput(self._input)
        self._capture.setRecorder(self._recorder)
        self._recorder.setMediaFormat(format)
        self._size = QSize((image.width() + 1) // 2 * 2, (image.height() + 1) // 2 * 2)
        self._recorder.setVideoResolution(self._size)
        self._recorder.setVideoFrameRate(15)
        self._recorder.setOutputLocation(QUrl.fromLocalFile(str(self._temporary.resolve())))
        # Some PyQt builds cannot bind QMediaRecorder's enum-valued signals.
        # Poll the public state/error properties, keeping the Qt event loop free.
        self._image = image.copy()
        self.active = True
        self._started_at = time.monotonic()
        self._recorder.record()
        self._timer.start()
        self._poll.start()
        self.state_changed.emit('正在录屏（无声，MP4）')

    def update_frame(self, image):
        if self.active and not self._stopping and not image.isNull():
            self._image = image.copy()

    def _feed(self):
        from PyQt6.QtMultimedia import QVideoFrame, QMediaRecorder
        if not self.active or self._stopping or self._recorder.recorderState() != QMediaRecorder.RecorderState.RecordingState:
            return
        if time.monotonic() - self._started_at > 3600 or (self._temporary.exists() and self._temporary.stat().st_size > 2 * 1024**3):
            self.stop()
            return
        image = self._image
        if image.size() != self._size:
            canvas = QImage(self._size, QImage.Format.Format_RGB888)
            canvas.fill(Qt.GlobalColor.white)
            scaled = image.scaled(self._size, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            painter = QPainter(canvas)
            painter.drawImage((canvas.width() - scaled.width()) // 2, (canvas.height() - scaled.height()) // 2, scaled)
            painter.end()
            image = canvas
        frame = QVideoFrame(image)
        now = int((time.monotonic() - self._started_at) * 1_000_000)
        frame.setStartTime(now)
        frame.setEndTime(now + 66667)
        if self._input.sendVideoFrame(frame):
            self._accepted += 1

    def stop(self):
        if not self.active or self._stopping:
            return
        from PyQt6.QtMultimedia import QVideoFrame
        self._stopping = True
        self._timer.stop()
        self.state_changed.emit('正在完成 MP4 文件…')
        self._input.sendVideoFrame(QVideoFrame())
        self._recorder.stop()
        if not self._terminal:
            QTimer.singleShot(0, lambda: self._state(self._recorder.recorderState()))

    def _failed(self, message):
        self._error = message or '录屏编码失败'
        self.stop()

    def _check(self):
        from PyQt6.QtMultimedia import QMediaRecorder
        if not self.active:
            return
        state = self._recorder.recorderState()
        if state == QMediaRecorder.RecorderState.RecordingState:
            self._ever_recording = True
        if self._recorder.error() != QMediaRecorder.Error.NoError:
            self._failed(self._recorder.errorString())
        elif not self._ever_recording and time.monotonic() - self._started_at > 5:
            self._failed('录屏编码器未能启动')
        if self._stopping or self._ever_recording or self._error:
            self._state(self._recorder.recorderState())

    def _state(self, state):
        from PyQt6.QtMultimedia import QMediaRecorder
        if state != QMediaRecorder.RecorderState.StoppedState or not self.active or self._terminal:
            return
        self._terminal = True
        self._timer.stop()
        self._poll.stop()
        self.active = False
        error, saved = self._error, ''
        try:
            if error:
                raise RuntimeError(error)
            if not self._accepted:
                raise RuntimeError('录屏没有收到可编码的画面')
            validate_mp4(self._temporary)
            os.replace(self._temporary, self.path)
            saved = str(self.path)
        except (OSError, RuntimeError) as exc:
            error = str(exc)
        finally:
            self._temporary.unlink(missing_ok=True)
            self._capture.setRecorder(None)
            self._capture.setVideoFrameInput(None)
            for obj in (self._capture, self._input, self._recorder):
                obj.deleteLater()
        self.finished.emit(saved, error)
