"""Device status polling, snapshot ordering and per-platform discovery failures."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from contextlib import nullcontext
import unittest
from unittest.mock import Mock

from PyQt6.QtWidgets import QApplication, QWidget
from core.devices import DeviceRef
from ui.components.device_presence import DevicePresence, reconcile_devices


class PresenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.host = QWidget()
        self.addCleanup(self.host.deleteLater)
        self.service = Mock()
        self.service.operation.side_effect = lambda owner: nullcontext()
        self.service.discovery_errors = {}
        self.device = DeviceRef('harmony', 'one', '测试设备')
        self.service.discover.return_value = [self.device]
        self.jobs, self.results = [], []
        def submit(fn, ok, fail):
            self.jobs.append((fn, ok, fail))
            return object()
        self.presence = DevicePresence(self.service, submit, self.host)
        self.addCleanup(self.presence.shutdown)
        self.presence.changed.connect(lambda *args: self.results.append(args))

    def complete(self):
        fn, ok, fail = self.jobs.pop(0)
        try:
            value = fn()
        except Exception as exc:
            fail(str(exc))
        else:
            ok(value)

    def test_polling_is_lazy_background_and_deduplicated(self):
        self.assertFalse(self.presence.timer.isActive())
        self.assertEqual(self.jobs, [])
        self.presence.start()
        self.assertTrue(self.presence.timer.isActive())
        self.assertEqual(self.presence.timer.interval(), 2000)
        for _ in range(10):
            self.presence.timer.timeout.emit()
        self.assertEqual(len(self.jobs), 1)
        self.service.discover.assert_not_called()
        self.complete()
        self.assertEqual(self.results, [((self.device,), {}, False)])
        self.assertEqual(self.jobs, [])
        self.presence.stop()
        self.assertFalse(self.presence.timer.isActive())

    def test_manual_refresh_while_busy_requests_only_one_fresh_snapshot(self):
        self.presence.refresh(False)
        for _ in range(5):
            self.presence.refresh()
        self.complete()
        self.assertEqual(len(self.jobs), 1)
        self.complete()
        self.assertEqual(len(self.results), 2)
        self.assertTrue(self.results[-1][-1])
        self.assertEqual(self.jobs, [])

    def test_connection_change_discards_stale_query_before_refreshing(self):
        self.presence.refresh(False)
        fn, ok, _ = self.jobs.pop(0)
        old_snapshot = fn()
        self.presence.invalidate()
        self.service.discover.return_value = []
        self.presence.refresh(False)
        ok(old_snapshot)
        self.assertEqual(self.results, [])
        self.assertEqual(len(self.jobs), 1)
        self.complete()
        self.assertEqual(self.results, [((), {}, False)])

    def test_shutdown_cancels_only_its_own_discovery_and_ignores_result(self):
        self.presence.refresh()
        fn, ok, _ = self.jobs.pop()
        snapshot = fn()
        self.assertFalse(self.presence.shutdown())
        self.service.cancel_owner.assert_called_once_with(self.presence._owner)
        ok(snapshot)
        self.assertEqual(self.results, [])
        self.assertTrue(self.presence.shutdown())
        self.presence.refresh()
        self.assertEqual(self.jobs, [])

    def test_failed_query_can_be_retried(self):
        errors = []
        self.presence.failed.connect(errors.append)
        self.service.discover.side_effect = RuntimeError('HDC timeout')
        self.presence.refresh()
        self.complete()
        self.assertEqual(errors, ['HDC timeout'])
        self.service.discover.side_effect = None
        self.presence.refresh()
        self.complete()
        self.assertEqual(len(self.results), 1)

    def test_connection_suspends_polling_and_stale_query_does_not_restart_it(self):
        self.presence.refresh(False)
        fn, ok, _ = self.jobs.pop()
        old = fn()
        self.presence.suspend()
        ok(old)
        self.presence.refresh()
        self.assertEqual(self.results, [])
        self.assertEqual(self.jobs, [])
        self.presence.resume()
        self.presence.refresh(False)
        self.complete()
        self.assertEqual(len(self.results), 1)

    def test_missing_devices_become_offline_but_discovery_errors_preserve_unknown_states(self):
        android = DeviceRef('android', 'one')
        result = reconcile_devices([self.device, android], [], {'harmony': 'HDC timeout'})
        self.assertEqual([(d.key, d.state) for d in result], [('harmony:one', 'device'), ('android:one', 'offline')])
        result = reconcile_devices([self.device, android], [], {})
        self.assertTrue(all(d.state == 'offline' for d in result))

    def test_reconnection_keeps_identity_name_and_read_details(self):
        old = DeviceRef('harmony', 'one', '测试设备', 'offline', {'model': 'phone', 'api': '21'})
        result = reconcile_devices([old], [DeviceRef('harmony', 'one', 'one')], {})
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].state, 'device')
        self.assertEqual(result[0].name, '测试设备')
        self.assertEqual(result[0].properties, old.properties)


if __name__ == '__main__':
    unittest.main()
