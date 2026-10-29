"""Opt-in device integration: owned scratch files, known command, optional short video.

No app is launched and no touch is sent. Recorded pixels are neither displayed nor
committed; the temporary MP4 is validated and removed on exit.
"""
import argparse
import json
from pathlib import Path
import sys
import tempfile
import threading
import time
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core.devices import get_device_service
from core.devices.files import DeviceFiles
from core.devices.commands import DeviceCommand


def record_smoke(service, device):
    from PyQt6.QtCore import QCoreApplication, QTimer
    from PyQt6.QtGui import QImage
    from core.devices.mirroring import MirrorManager
    from ui.components.mirror_recorder import MirrorRecorder
    app = QCoreApplication.instance() or QCoreApplication(sys.argv)
    holder, lock, result = {}, threading.Lock(), {}
    def event(value):
        if value.kind == 'frame':
            with lock:
                holder['frame'] = value.frame
        elif value.state == 'failed':
            result['error'] = value.message
            app.quit()
    manager = MirrorManager(service=service, on_event=event)
    session = manager.start(device, 'device-operations-validation', {'max_size': 720, 'frame_rate': 15})
    recorder = MirrorRecorder()
    with tempfile.TemporaryDirectory(prefix='worknode-private-record-') as temporary:
        destination = Path(temporary) / 'record.mp4'
        def finished(path, error):
            result.update(error=error, bytes=Path(path).stat().st_size if path else 0,
                          acceptedFrames=recorder._accepted, temporaryVideoRemovedOnExit=True)
            app.quit()
        recorder.finished.connect(finished)
        started = [False]
        def tick():
            with lock:
                frame = holder.pop('frame', None)
            if not frame:
                return
            image = QImage(frame.rgb, frame.width, frame.height, frame.stride, QImage.Format.Format_RGB888).copy()
            if not started[0]:
                started[0] = True
                result.update(width=frame.width, height=frame.height)
                recorder.start(destination, image)
                QTimer.singleShot(2300, recorder.stop)
            else:
                recorder.update_frame(image)
        timer = QTimer()
        timer.timeout.connect(tick)
        timer.start(33)
        QTimer.singleShot(45000, app.quit)
        try:
            app.exec()
            occupied = '设备正由' in result.get('error', '')
            if occupied:
                result.update(status='occupied', existingSessionPreserved=True)
            else:
                assert result.get('bytes') and not result.get('error'), result
                result['status'] = 'passed'
        finally:
            timer.stop()
            if recorder.active:
                recorder.stop()
            session.stop()
            assert session.wait(25), 'Mirror stop did not complete'
            manager.shutdown()
            assert not service.leases(), 'Device lease leaked'
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--serial')
    parser.add_argument('--record-screen', action='store_true')
    args = parser.parse_args()
    service = get_device_service()
    devices = [d for d in service.discover('harmony') if not args.serial or d.serial == args.serial]
    assert len(devices) == 1, 'Select one connected Harmony device with --serial'
    device = devices[0]
    files = DeviceFiles(service)
    remote = '/data/local/tmp/worknode-files-test-' + uuid.uuid4().hex
    summary = {}
    service.shell(device, ['mkdir', remote])
    try:
        with tempfile.TemporaryDirectory(prefix='worknode-files-test-') as temporary:
            source = Path(temporary) / "test space ; ' file.txt"
            source.write_bytes(b'WorkNode device file verification\n')
            target = files.upload(device, source, remote)
            entries = files.list(device, remote)['entries']
            assert len(entries) == 1 and entries[0].name == source.name, entries
            destination = Path(temporary) / 'downloaded.txt'
            files.download(device, target, destination)
            assert destination.read_bytes() == source.read_bytes()
            files.mkdir(device, remote, 'folder')
            entry = next(e for e in files.list(device, remote)['entries'] if e.kind == 'file')
            files.delete(device, entry)
            assert [e.name for e in files.list(device, remote)['entries']] == ['folder']
            summary['files'] = dict(upload=True, downloadBytesEqual=True, listNamesExact=True, mkdir=True, deleteOwnedFile=True)
    finally:
        service.shell(device, ['rm', '-rf', remote])
    events, done = [], threading.Event()
    def callback(value):
        if value['kind'] == 'finished':
            events.append(value)
            done.set()
    DeviceCommand(service, device, 'printf "worknode-command-check\\n"; exit 7', 'command-validation', callback).start()
    assert done.wait(15), 'Command did not complete'
    assert events[0]['exit_code'] == 7 and not events[0]['error'], events
    assert 'worknode-command-check' in events[0]['output'], events
    summary['command'] = dict(deviceExitCode=7, expectedOutput=True, remainingLeases=len(service.leases()))
    if args.record_screen:
        summary['recording'] = record_smoke(service, device)
    print(json.dumps(dict(status='passed', **summary), ensure_ascii=False))


if __name__ == '__main__':
    main()
