"""Device shell raw input, lifecycle and intentional shared mirror ownership."""
import threading
import time
import unittest
from unittest.mock import Mock
from core.devices import DeviceRef
from core.devices.service import DeviceService
from core.devices.models import DeviceBusyError
from core.devices.terminal import DevicePty


def wait_for(fn):
    deadline = time.monotonic()+3
    while time.monotonic()<deadline:
        if fn(): return
        time.sleep(.01)
    raise AssertionError('timed out')


class FakePty:
    def __init__(self):
        self.alive = True
        self.inputs = []
        self.sizes = []
        self.exitstatus = 0
    def isalive(self): return self.alive
    def write(self,data):
        self.inputs.append(data)
        return len(data.encode('utf-8'))
    def read(self,size): return '\x1b[32m中文\x1b[0m'
    def setwinsize(self,*size): self.sizes.append(size)
    def close(self,force=True): self.alive = False
    terminate = close


class DeviceTerminalTests(unittest.TestCase):
    def test_raw_controls_resize_and_cleanup_lease(self):
        for platform in ('android','harmony'):
            service = DeviceService(paths=Mock())
            service.paths.resolve.return_value = platform+'-tool'
            device = DeviceRef(platform,'SERIAL')
            native = FakePty()
            spawn = Mock(return_value=native)
            pty = DevicePty(service,device,'project',spawn=spawn)
            try:
                actual = spawn.call_args.args[0]
                expected = [platform+'-tool','-s' if platform=='android' else '-t','SERIAL','shell']+(['-tt'] if platform=='android' else [])
                self.assertEqual(actual[-len(expected):],expected)
                raw = 'cd /data/local/tmp\r\t\x1b[A\x03中文'
                pty.write(raw)
                self.assertEqual(pty.read(),'\x1b[32m中文\x1b[0m')
                pty.setwinsize(40,120)
                wait_for(lambda:''.join(native.inputs)==raw and native.sizes)
                self.assertEqual(''.join(native.inputs),raw)
                self.assertEqual(pty.read(),'\x1b[32m中文\x1b[0m')
                self.assertEqual(len(service.leases(device)),1)
            finally:
                pty.close()
                self.assertTrue(pty.done.wait(3))
            self.assertFalse(service.leases(device))

    def test_only_same_project_terminal_and_mirror_can_share(self):
        service = DeviceService()
        device = DeviceRef('harmony','one')
        for first,second in [('设备终端','设备投屏'),('设备投屏','设备终端')]:
            a = service.acquire(device,'A',first)
            b = service.acquire(device,'A',second)
            for owner,purpose in [('B','设备终端'),('A','hypium'),('A','profiler'),('A','设备终端')]:
                with self.assertRaises(DeviceBusyError): service.acquire(device,owner,purpose)
            service.release(a);service.release(b)
        terminal = service.acquire(device,'A','设备终端')
        for purpose in ('screenshot','install','recording'):
            lease = service.acquire(device,'A',purpose)
            service.release(lease)
        service.release(terminal)

    def test_spawn_failure_releases_lease(self):
        service = DeviceService(paths=Mock())
        service.paths.resolve.return_value = 'tool'
        with self.assertRaisesRegex(OSError,'fail'):
            DevicePty(service,DeviceRef('android','one'),'A',spawn=Mock(side_effect=OSError('fail')))
        self.assertFalse(service.leases())


if __name__ == '__main__':
    unittest.main()
