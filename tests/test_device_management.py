"""Transport parsing and device ownership regressions; no real devices."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import tempfile
import sys
import threading
import time
import unittest
from unittest.mock import Mock, patch

from core.devices import DeviceRef, DeviceService, DeviceBusyError
from core.devices.tools import ToolPaths


class DeviceServiceTests(unittest.TestCase):
    def setUp(self):
        self.paths = Mock()
        self.paths.resolve.side_effect = lambda kind: {'android': 'adb', 'harmony': 'hdc'}.get(kind, kind)
        self.run = Mock(return_value=subprocess.CompletedProcess([], 0, b'', b''))
        self.service = DeviceService(self.paths, runner=self.run)
        self.device = DeviceRef('harmony', '192.168.1.4:33449')

    def test_discovery_keeps_authorization_states_and_platform_identity(self):
        def result(argv, **_):
            text = ('List of devices attached\nsame device model:Pixel_8 transport_id:1\nlocked unauthorized\n'
                    if argv[0] == 'adb' else 'same\n192.168.1.4:33449\n')
            return subprocess.CompletedProcess(argv, 0, text.encode(), b'')
        self.run.side_effect = result
        devices = self.service.discover()
        self.assertEqual([d.key for d in devices], ['android:same', 'android:locked', 'harmony:same', 'harmony:192.168.1.4:33449'])
        self.assertEqual(devices[0].name, 'Pixel 8')
        with self.assertRaisesRegex(RuntimeError, '授权'):
            self.service.acquire(devices[1], 'workspace', 'mirror')

    def test_missing_one_platform_does_not_discard_other_platform_devices(self):
        self.run.side_effect = [OSError('no adb'), subprocess.CompletedProcess([], 0, b'hos-device\n', b'')]
        devices = self.service.discover()
        self.assertEqual([d.key for d in devices], ['harmony:hos-device'])
        self.assertIn('android', self.service.discovery_errors)

    def test_diagnostic_hdc_text_never_becomes_a_serial(self):
        self.run.return_value = subprocess.CompletedProcess([], 0, b'[Fail] server unavailable', b'')
        self.assertEqual(self.service.discover('harmony'), [])
        self.assertIn('无法识别', self.service.discovery_errors['harmony'])

    def test_network_connection_validates_endpoint_and_zero_exit_failure(self):
        for value in ('usb-serial', '-bad:123', 'https://host:123', 'host:0', 'host:65536', 'a\x00:1'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.service.endpoint(value)
        self.assertEqual(self.service.endpoint('[::1]:5555'), '[::1]:5555')
        self.run.return_value = subprocess.CompletedProcess([], 0, b'[Fail] Connection rejected', b'')
        with self.assertRaisesRegex(RuntimeError, 'rejected'):
            self.service.connect('harmony', '192.168.1.4:33449')
        self.run.return_value = subprocess.CompletedProcess([], 0, b'Connect OK', b'')
        self.assertEqual(self.service.connect('harmony', '192.168.1.4:33449'), 'Connect OK')
        self.assertEqual(self.run.call_args.args[0], ['hdc', 'tconn', '192.168.1.4:33449'])

    def test_network_disconnect_refuses_an_in_use_device(self):
        lease = self.service.acquire(self.device, 'other-workspace', 'mirror')
        with self.assertRaises(DeviceBusyError):
            self.service.disconnect(self.device)
        self.run.assert_not_called()
        self.service.release(lease)
        self.service.disconnect(self.device)
        self.assertEqual(self.run.call_args.args[0], ['hdc', 'tconn', self.device.serial, '-remove'])

    def test_zero_exit_disconnect_rejection_is_not_reported_as_success(self):
        self.run.return_value = subprocess.CompletedProcess([], 0, b'[Fail] cannot remove target', b'')
        with self.assertRaisesRegex(RuntimeError, '断开设备失败'):
            self.service.disconnect(self.device)
        self.assertFalse(self.service.leases())

    def test_shell_quotes_device_arguments_without_host_shell(self):
        def result(argv, **_):
            import re
            marker = re.search(r'__WORKNODE_EXIT_[0-9a-f]+__', argv[-1])[0]
            return subprocess.CompletedProcess(argv, 0, ('\n' + marker + '0\n').encode(), b'')
        self.run.side_effect = result
        self.service.shell(self.device, ['echo', "a'b; $(touch x) & spaces"], timeout=3)
        argv = self.run.call_args.args[0]
        self.assertEqual(argv[:4], ['hdc', '-t', self.device.serial, 'shell'])
        import shlex
        self.assertTrue(argv[4].startswith(shlex.join(['echo', "a'b; $(touch x) & spaces"]) + '; '))
        self.assertNotIn('shell', self.run.call_args.kwargs)

    def test_zero_host_exit_does_not_hide_remote_shell_failure(self):
        import re
        def result(argv, **_):
            marker = re.search(r'__WORKNODE_EXIT_[0-9a-f]+__', argv[-1])[0]
            return subprocess.CompletedProcess(argv, 0, ('permission denied\n' + marker + '1\n').encode(), b'')
        self.run.side_effect = result
        with self.assertRaisesRegex(RuntimeError, 'permission denied'):
            self.service.shell(self.device, ['kill', '42'])
        self.run.side_effect = None
        self.run.return_value = subprocess.CompletedProcess([], 0, b'partial output', b'')
        with self.assertRaisesRegex(RuntimeError, '退出状态'):
            self.service.shell(self.device, ['echo', 'hello'])

    def test_lease_conflict_is_atomic_across_workspaces_and_purposes(self):
        def acquire(index):
            try:
                return self.service.acquire(self.device, str(index), 'mirror' if index % 2 else 'profiler')
            except DeviceBusyError:
                return None
        with ThreadPoolExecutor(8) as executor:
            winners = [lease for lease in executor.map(acquire, range(20)) if lease]
        self.assertEqual(len(winners), 1)
        self.service.release(winners[0])
        self.assertEqual(self.service.leases(), [])
        self.assertIsNotNone(self.service.acquire(self.device, 'next', 'install'))

    def test_unspecified_hypium_serial_blocks_all_harmony_but_not_android(self):
        lease = self.service.acquire(DeviceRef('harmony', '*'), 'Hypium', 'hypium')
        with self.assertRaises(DeviceBusyError):
            self.service.acquire(self.device, 'project', 'mirror')
        other = self.service.acquire(DeviceRef('android', self.device.serial), 'project', 'mirror')
        self.service.release(lease)
        self.service.release(other)
        self.service.release(other)  # Idempotent old completion.
        self.assertEqual(self.service.leases(), [])

    def test_failed_commands_and_invalid_screenshot_are_not_reported_as_success(self):
        self.run.return_value = subprocess.CompletedProcess([], 2, b'', b'disconnected')
        with self.assertRaisesRegex(RuntimeError, 'disconnected'):
            self.service.shell(self.device, ['param', 'get', 'name'])
        self.run.return_value = subprocess.CompletedProcess([], 0, b'not png', b'')
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'image.png'
            with self.assertRaisesRegex(RuntimeError, 'PNG'):
                self.service.screenshot(DeviceRef('android', 'sn'), path)
            self.assertFalse(path.exists())

    def test_tool_path_roundtrip_and_stale_explicit_path_is_not_silently_ignored(self):
        with tempfile.TemporaryDirectory() as temp, \
                patch('core.devices.tools.system_environment', return_value={}), \
                patch('core.devices.tools.deveco_homes', return_value=[]), \
                patch('core.devices.tools.sdk_roots', return_value=[]), \
                patch('core.devices.tools.shutil.which', return_value=None):
            root = Path(temp)
            tool = root / 'a tool.exe'
            tool.write_bytes(b'fake')
            paths = ToolPaths(root / 'device-tools.json')
            paths.save({'hdc': str(tool)})
            self.assertEqual(ToolPaths(paths.path).resolve('harmony'), str(tool.resolve()))
            tool.unlink()
            with self.assertRaisesRegex(RuntimeError, '失效'):
                paths.resolve('hdc')

    def test_hypium_releases_lease_after_failed_connect_and_rejects_serial_switch(self):
        from core.ai_module.mcp.hypium_tool import driver_manager as dm
        manager = dm.DriverManager()
        driver = Mock(device_sn='one')
        fake_type = Mock()
        fake_type.connect.side_effect = [RuntimeError('connect failed'), driver]
        with tempfile.TemporaryDirectory() as temp, patch.object(dm, 'UiDriver', fake_type), \
                patch.object(dm, 'default_report_dir', return_value=temp), \
                patch('core.devices.get_device_service', return_value=self.service):
            with self.assertRaisesRegex(RuntimeError, 'connect failed'):
                manager.connect('one')
            self.assertEqual(self.service.leases(), [])
            self.assertIs(manager.connect('one'), driver)
            self.assertIs(manager.connect('one'), driver)
            with self.assertRaisesRegex(RuntimeError, '先关闭'):
                manager.connect('two')
            self.assertEqual(len(self.service.leases()), 1)
            manager.close()
            self.assertEqual(self.service.leases(), [])

    def test_close_owner_cancels_only_its_local_command(self):
        service = DeviceService(self.paths)
        errors = []
        def worker():
            try:
                with service.operation('closed-project'):
                    service.run([sys.executable, '-c', 'import time; time.sleep(20)'], timeout=25)
            except RuntimeError as exc:
                errors.append(str(exc))
        thread = threading.Thread(target=worker, daemon=True)
        thread.start()
        deadline = time.monotonic() + 3
        while not service._commands and time.monotonic() < deadline:
            time.sleep(.01)
        self.assertTrue(service._commands)
        service.cancel_owner('unrelated-project')
        self.assertTrue(thread.is_alive())
        service.cancel_owner('closed-project')
        thread.join(3)
        self.assertFalse(thread.is_alive())
        self.assertEqual(errors, ['设备操作已取消'])
        self.assertFalse(service._commands)


if __name__ == '__main__':
    unittest.main()
