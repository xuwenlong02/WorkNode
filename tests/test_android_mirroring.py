"""Real TCP framing and H.264 decoding; ADB/device processes are simulated."""
from fractions import Fraction
import io
from pathlib import Path
import socket
import struct
import subprocess
import tempfile
import threading
import time
import unittest

from core.devices import DeviceRef
from core.devices.mirroring import MirrorManager, MirrorError
from core.devices.mirroring.android import AndroidStream, H264Decoder, control_packet, video_record


def wait_for(predicate, timeout=5):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return
        time.sleep(.01)
    raise AssertionError('condition timed out')


def h264(width, height):
    import av
    encoder = av.CodecContext.create('libx264', 'w')
    encoder.width, encoder.height = width, height
    encoder.pix_fmt = 'yuv420p'
    encoder.time_base = Fraction(1, 15)
    encoder.options = {'preset': 'ultrafast', 'tune': 'zerolatency'}
    frame = av.VideoFrame(width, height, 'rgb24')
    plane = frame.planes[0]
    data = bytearray(plane.buffer_size)
    for row in range(height):
        data[row*plane.line_size:row*plane.line_size+width*3] = b'\x3c\x78\xb4'*width
    plane.update(data)
    frame.pts = 0
    return [bytes(packet) for packet in list(encoder.encode(frame)) + list(encoder.encode(None))]


class FakeProcess:
    def __init__(self):
        self.stdout, self.stderr, self.stdin = io.BytesIO(), io.BytesIO(), io.BytesIO()
        self.returncode = None
        self.pid = 99999999
        self.finished = threading.Event()
    def poll(self):
        return self.returncode
    def wait(self, timeout=None):
        if not self.finished.wait(timeout):
            raise subprocess.TimeoutExpired('fake adb', timeout)
        return self.returncode
    def terminate(self):
        self.returncode = 0
        self.finished.set()
    kill = terminate


class WireServer:
    def __init__(self, emit_frame=True):
        self.emit_frame = emit_frame
        self.listener = socket.socket()
        self.listener.bind(('127.0.0.1', 0))
        self.listener.listen()
        self.port = self.listener.getsockname()[1]
        self.control_data = bytearray()
        self.ready = threading.Event()
        self.finished = threading.Event()
        self.video = self.control = None
        self.process = FakeProcess()
        self.thread = threading.Thread(target=self.run, daemon=True)
        self.thread.start()

    def run(self):
        try:
            self.video, _ = self.listener.accept()
            self.video.sendall(b'\0')
            self.control, _ = self.listener.accept()
            self.video.sendall(b'QA fixture\0'.ljust(64, b'\0') + b'h264')
            if self.emit_frame:
                self.send_frame(64, 96)
            self.ready.set()
            while data := self.control.recv(1024):
                self.control_data.extend(data)
        except OSError:
            pass
        finally:
            self.close()
            self.process.terminate()
            self.finished.set()

    def send_frame(self, width, height):
        self.video.sendall(struct.pack('>III', 0x80000000, width, height))
        for packet in h264(width, height):
            self.video.sendall(struct.pack('>QI', 1 << 61, len(packet)) + packet)

    def close(self):
        for sock in (self.listener, self.video, self.control):
            if sock:
                try:
                    sock.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass
                sock.close()


class FakeService:
    def __init__(self, folder, wire):
        self.folder, self.wire = Path(folder), wire
        self.calls, self.leases = [], []
        self.version = 'scrcpy 5.0.1 <https://github.com/Genymobile/scrcpy>'
        (self.folder/'scrcpy.exe').write_bytes(b'fixture')
        (self.folder/'scrcpy-server').write_bytes(b'fixture')

    def tool(self, key):
        return str(self.folder/('scrcpy.exe' if key == 'scrcpy' else 'adb.exe'))
    def argv(self, device):
        return [self.tool('android'), '-s', device.serial]
    def acquire(self, device, owner, purpose):
        lease = (device, owner, purpose)
        self.leases.append(lease)
        return lease
    def release(self, lease):
        self.leases.remove(lease)
    def run(self, args, timeout=20):
        self.calls.append(args)
        if '--version' in args:
            return self.version
        if 'tcp:0' in args:
            return str(self.wire.port)
        return ''
    def shell(self, device, args, timeout=20):
        self.calls.append(args)
        if args[0] == 'cat':
            return '99999 (app_process) S ' + '0 '*18 + '12345 0 0'
        return ''
    def push(self, device, local, remote, timeout=20):
        self.calls.append(['push', str(local), remote])


class AndroidWireTests(unittest.TestCase):
    def test_session_config_media_records_and_bounds(self):
        source = io.BytesIO(struct.pack('>III', 0x80000000, 1920, 1080)
            + struct.pack('>QI', 1 << 62, 3) + b'SPS' + struct.pack('>QI', 1 << 61, 4) + b'IDR!')
        self.assertEqual(video_record(source.read), ('session', (1920, 1080)))
        self.assertEqual(video_record(source.read), ('config', b'SPS'))
        self.assertEqual(video_record(source.read), ('media', b'IDR!'))
        for invalid in (struct.pack('>III', 0x80000000, 9000, 100), struct.pack('>QI', 0, 17000000)):
            with self.assertRaises(MirrorError):
                video_record(io.BytesIO(invalid).read)

    def test_control_packets_use_screen_dimensions_and_named_key_down_up(self):
        tap = control_packet({'type':'touch_down','x':32,'y':47}, (64,96))
        self.assertEqual(len(tap), 32)
        self.assertEqual(struct.unpack('>BBQiiHHHII', tap), (2,0,(1<<64)-2,32,47,64,96,65535,0,0))
        up = control_packet({'type':'touch_up','x':32,'y':47}, (64,96))
        self.assertEqual(struct.unpack('>H', up[22:24])[0], 0)
        key = control_packet({'type':'key','key_code':4}, (64,96))
        self.assertEqual(len(key), 28)
        self.assertEqual(struct.unpack('>BBIII', key[14:]), (0,1,4,0,0))

    def test_actual_h264_decoder_survives_rotation_without_numpy(self):
        decoder = H264Decoder()
        for width, height in ((64,96),(96,64)):
            decoder.reset()
            frames = []
            for packet in h264(width, height):
                frames.extend(decoder.decode('media', packet))
            self.assertEqual(len(frames), 1)
            self.assertEqual((frames[0].width, frames[0].height), (width,height))
            self.assertLess(abs(frames[0].rgb[1]-120), 6)

    def test_tcp_video_control_rotation_and_exact_owned_cleanup(self):
        wire = WireServer()
        self.addCleanup(wire.close)
        with tempfile.TemporaryDirectory() as folder:
            service = FakeService(folder, wire)
            commands = []
            def popen(args, **kwargs):
                commands.append(args)
                return wire.process
            manager = MirrorManager(service, popen=popen)
            session = manager.start(DeviceRef('android','Android-QA-only'), 'QA-project', dict(android_embedded=True))
            try:
                wait_for(lambda: session.state in ('streaming','failed'))
                self.assertEqual(session.state, 'streaming', session.error)
                self.assertEqual(session.mode, 'embedded')
                self.assertEqual(session.latest_frame.width, 64)
                session.send_input('key', key='back')
                session.send_input('touch_down', x=32, y=48)
                session.send_input('touch_up', x=32, y=48)
                wait_for(lambda: len(wire.control_data) >= 92)
                self.assertEqual(wire.control_data[:28], control_packet({'type':'key','key_code':4}, (64,96)))
                wire.send_frame(96, 64)
                wait_for(lambda: session.latest_frame.width == 96)
                session.stop()
                self.assertTrue(session.wait(4), session.error)
                self.assertEqual(session.state, 'stopped')
                self.assertFalse(service.leases)
                self.assertTrue(wire.finished.wait(1))
                self.assertTrue(any(call[-2:] == ['--remove', f'tcp:{wire.port}'] for call in service.calls))
                remote = '/data/local/tmp/worknode-scrcpy-'+session.id+'.jar'
                self.assertTrue(any(call == ['rm', '-f', remote, remote+'.pid'] for call in service.calls))
                self.assertTrue(any(call[:2] == ['sh','-c'] and 'kill 99999' in call[-1] for call in service.calls))
                self.assertIn('cleanup=false', commands[0][-1])
                self.assertNotIn('scrcpy-server.jar', commands[0][-1])
            finally:
                session.stop()
                session.wait(4)

    def test_unsupported_version_fails_before_upload_and_releases_lease(self):
        wire = WireServer()
        self.addCleanup(wire.close)
        with tempfile.TemporaryDirectory() as folder:
            service = FakeService(folder, wire)
            service.version = 'scrcpy 4.0'
            manager = MirrorManager(service)
            session = manager.start(DeviceRef('android','QA'), 'project', dict(android_embedded=True))
            self.assertTrue(session.wait(3))
            self.assertIn('5.0.1', session.error)
            self.assertFalse(service.leases)
            self.assertEqual(len(service.calls), 1)

    def test_cancel_before_first_video_packet_does_not_leave_worker_or_lease(self):
        wire = WireServer(emit_frame=False)
        self.addCleanup(wire.close)
        with tempfile.TemporaryDirectory() as folder:
            service = FakeService(folder, wire)
            manager = MirrorManager(service, popen=lambda *a,**kw: wire.process)
            session = manager.start(DeviceRef('android','QA'), 'project', dict(android_embedded=True))
            self.assertTrue(wire.ready.wait(3))
            self.assertIsNone(session.latest_frame)
            manager.shutdown()
            self.assertTrue(session.wait(3))
            self.assertFalse(service.leases)
            self.assertFalse(manager.sessions())
            self.assertEqual(session.state,'stopped')

    def test_cleanup_never_kills_reused_pid_or_unverified_process(self):
        from types import SimpleNamespace
        from unittest.mock import Mock
        identity = '99999 (app process) S ' + '0 '*18 + '12345 0'
        self.assertEqual(AndroidStream._identity(identity), ('99999','12345'))
        for current in (identity.replace('12345','54321'), 'invalid'):
            service = Mock()
            service.shell.side_effect = [identity, current]
            session = SimpleNamespace(id='abc',service=service,device=DeviceRef('android','QA'),
                _process=object(),_emit=Mock())
            stream = AndroidStream(session)
            stream._terminate_remote()
            self.assertEqual(service.shell.call_count, 2)


if __name__ == '__main__':
    unittest.main()
