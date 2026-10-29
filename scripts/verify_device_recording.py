"""Real MP4 encode/decode smoke with generated pixels; no device or WebEngine."""
import json
import os
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from PyQt6.QtCore import QCoreApplication, QTimer
from PyQt6.QtGui import QImage, QColor
from ui.components.mirror_recorder import MirrorRecorder
from core.devices.recording import validate_mp4


def main():
    app = QCoreApplication(sys.argv)
    with tempfile.TemporaryDirectory(prefix='worknode-record-test-') as temporary:
        path = Path(temporary) / 'fixture.mp4'
        recorder = MirrorRecorder()
        result = {}
        image = QImage(320, 240, QImage.Format.Format_RGB888)
        image.fill(QColor('#146cb8'))
        def finished(saved, error):
            result.update(path=saved, error=error)
            app.quit()
        recorder.finished.connect(finished)
        recorder.start(path, image)
        timer = QTimer()
        count = [0]
        def update():
            count[0] += 1
            frame = QImage(240 if count[0] > 8 else 320, 320 if count[0] > 8 else 240, QImage.Format.Format_RGB888)
            frame.fill(QColor((count[0] * 19) % 255, 60, 180))
            recorder.update_frame(frame)
        timer.timeout.connect(update)
        timer.start(100)
        QTimer.singleShot(1600, recorder.stop)
        QTimer.singleShot(15000, app.quit)
        app.exec()
        assert not recorder.active, 'Recorder did not finish'
        assert result.get('path') and not result.get('error'), result
        size = validate_mp4(path)
        # cv2 is optional verification only; it is not an application dependency.
        try:
            import cv2
        except ImportError:
            decoded = None
        else:
            video = cv2.VideoCapture(str(path))
            ok, frame = video.read()
            assert ok and frame.shape[:2] == (240, 320), 'Encoded video could not be decoded'
            decoded = dict(width=int(video.get(cv2.CAP_PROP_FRAME_WIDTH)), height=int(video.get(cv2.CAP_PROP_FRAME_HEIGHT)),
                           frames=int(video.get(cv2.CAP_PROP_FRAME_COUNT)), fps=video.get(cv2.CAP_PROP_FPS))
            video.release()
        print(json.dumps(dict(status='passed', bytes=size, acceptedFrames=recorder._accepted, decoded=decoded,
                              fixture='generated RGB frames with rotation; no device pixels')))


if __name__ == '__main__':
    main()
