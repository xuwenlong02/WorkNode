"""Blocked bridge pipes must not freeze native input, frames, or Stop deadlines."""
import subprocess
import threading
import time
import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from core.devices import DeviceRef
from core.devices.mirroring.manager import MirrorSession
from core.devices.mirroring.models import Frame, MirrorOptions


class BackpressureTests(unittest.TestCase):
    def setUp(self):
        self.release = threading.Event()
        self.entered = threading.Event()
        self.addCleanup(self.release.set)
        entered, release = self.entered, self.release
        class Pipe:
            def write(self, value):
                entered.set()
                release.wait(5)
                return len(value)
            def flush(self):
                pass
            def close(self):
                pass
        self.process = Mock(stdin=Pipe(), stdout=None, stderr=None)
        self.process.poll.return_value = None
        manager = SimpleNamespace(service=Mock(), _notify=Mock())
        self.session = MirrorSession(manager, DeviceRef('harmony', 'QA'), 'test', MirrorOptions(), None)
        self.session.state = 'streaming'
        self.session.latest_frame = Frame(1, 1, 3, b'\0\0\0')
        self.session._process = self.process
        self.writer = threading.Thread(target=lambda: self.session._write_command({'type': 'text', 'text': 'first'}), daemon=True)
        self.writer.start()
        self.assertTrue(self.entered.wait(1))

    def tearDown(self):
        self.release.set()
        self.writer.join(2)

    def test_slow_pipe_keeps_burst_input_and_frame_notifications_responsive(self):
        completed = threading.Event()
        def produce():
            for _ in range(200):
                self.session.send_input('text', text='x')
            self.session._emit('frame', frame=self.session.latest_frame)
            completed.set()
        producer = threading.Thread(target=produce, daemon=True)
        started = time.monotonic()
        producer.start()
        try:
            self.assertTrue(completed.wait(.5), 'GUI-facing enqueue is blocked by bridge I/O')
            self.assertLess(time.monotonic() - started, .5)
            self.assertEqual(len(self.session._input), 200)
            self.session.manager._notify.assert_called_once()
        finally:
            self.release.set()
            producer.join(2)

    def test_stop_reaches_its_process_deadline_even_with_a_full_stdin_pipe(self):
        self.process.wait.side_effect = [subprocess.TimeoutExpired('owned bridge', 14), 0]
        self.process.terminate.side_effect = self.release.set
        stopped = threading.Thread(target=self.session._stop_process, daemon=True)
        stopped.start()
        try:
            stopped.join(1)
            self.assertFalse(stopped.is_alive(), 'Stop never reached the process wait timeout')
            self.process.terminate.assert_called_once()
            self.assertTrue(self.session._process_cleaned.is_set())
        finally:
            self.release.set()
            stopped.join(2)


if __name__ == '__main__':
    unittest.main()
