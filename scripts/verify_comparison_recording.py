"""Encode/decode two gapless comparison videos; generated frames, no devices."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from PyQt6.QtCore import QCoreApplication, QEventLoop, QTimer
from PyQt6.QtGui import QImage, QColor
import av
from ui.components.comparison_recording import ComparisonRecording
from core.devices.recording import validate_mp4


def image(width, height, color):
    frame = QImage(width, height, QImage.Format.Format_RGB888)
    frame.fill(QColor(color))
    return frame


def main():
    app = QCoreApplication(sys.argv)
    destination = ROOT / '.worknode/ai_work/comparison-recording'
    destination.mkdir(parents=True, exist_ok=True)
    entries = [(('A', 'one'), image(100, 200, '#dc2626')), (('B', 'two'), image(160, 240, '#2563eb'))]
    recorder = ComparisonRecording(lambda: entries)
    reports = []
    # Reusing the same recorder catches stale stop/terminal flags on the next run.
    for index in range(2):
        loop = QEventLoop()
        result = {}
        def finished(path, error):
            result.update(path=path, error=error)
            loop.quit()
        recorder.finished.connect(finished)
        path = destination / f'comparison-{index+1}.mp4'
        recorder.start(path)
        timer = QTimer()
        timer.setSingleShot(True)
        def stop():
            if index == 0:
                recorder.stop()
            else:
                entries[0] = (entries[0][0], image(200, 100, '#dc2626'))
                recorder.update()  # Rotation finalizes the original video.
        timer.timeout.connect(stop)
        timer.start(1000)
        deadline = QTimer()
        deadline.setSingleShot(True)
        deadline.timeout.connect(loop.quit)
        deadline.start(12000)
        loop.exec()
        deadline.stop()
        recorder.finished.disconnect(finished)
        assert not recorder.active and result.get('path') and not result.get('error'), result
        assert validate_mp4(path) > 0
        count = 0
        with av.open(str(path)) as container:
            stream = container.streams.video[0]
            assert (stream.width, stream.height) == (280, 240), (stream.width, stream.height)
            assert not container.streams.audio
            for frame in container.decode(stream):
                rgb = frame.reformat(format='rgb24')
                plane = rgb.planes[0]
                pixels = bytes(plane)
                def pixel(x, y):
                    offset = y*plane.line_size + x*3
                    return tuple(pixels[offset:offset+3])
                left, right = pixel(116, 120), pixel(124, 120)
                assert left[0] > left[1]+100 and left[0] > left[2]+100, left
                assert right[2] > right[0]+100, right
                assert all(min(pixel(x, 120)) < 100 for x in range(280)), 'Unexpected gap in video'
                count += 1
        assert count >= 5, count
        if index == 1:
            assert recorder.reason, 'Rotation must stop the recording'
        reports.append(dict(file=path.name, frames=count, dimensions=[280, 240], seam='gapless',
                            stoppedOnRotation=bool(recorder.reason)))
    report = dict(status='passed', fixture='generated device-color frames; no device/desktop capture', recordings=reports)
    (destination/'result.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report))


if __name__ == '__main__':
    main()
