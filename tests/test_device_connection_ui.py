"""Native connection dialog state, cancellation and permanent status integration."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from contextlib import nullcontext
import unittest
from unittest.mock import Mock, patch

from PyQt6.QtWidgets import QApplication, QMainWindow
from core.devices import DeviceRef, DeviceService
from core.devices.pairing import PairingResult
from ui.components.device_connect_dialog import DeviceConnectDialog
from ui.components.device_mirror_panel import DeviceMirrorPanel
from ui.components.device_status import DeviceStatusBar
from ui.device_manager import DeviceManagerPanel


class ConnectionUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.jobs = []
        def schedule(fn, ok, fail):
            self.jobs.append((fn, ok, fail))
            return object()
        self.schedule = schedule
        worker = patch('ui.components.device_connect_dialog.run_cpu', schedule)
        worker.start()
        self.addCleanup(worker.stop)
        self.service = Mock()
        self.service.endpoint.side_effect = DeviceService.endpoint
        self.service.operation.side_effect = lambda _: nullcontext()
        self.service.shell.side_effect = lambda device, args, **_: args[1]
        self.service.leases.return_value = []
        self.service.discovery_errors = {}
        self.device = DeviceRef('harmony', '10.20.199.131:33449', '手机')
        self.dialog = DeviceConnectDialog(service=self.service, device=self.device)
        self.addCleanup(self.dialog.deleteLater)
        self.addCleanup(self.dialog.shutdown)

    def complete(self):
        fn, ok, fail = self.jobs.pop(0)
        try:
            result = fn()
        except Exception as exc:
            fail(str(exc))
        else:
            ok(result)

    def test_verified_success_stays_open_with_visible_result_and_no_duplicate_submit(self):
        messages, results = [], []
        self.dialog.status_changed.connect(messages.append)
        self.dialog.connected.connect(results.append)
        self.dialog.show()
        self.dialog.connect_button.click()
        self.service.connect.assert_not_called()
        self.assertTrue(self.dialog.busy)
        self.assertFalse(self.dialog.address.isEnabled())
        self.assertFalse(self.dialog.recover_button.isEnabled())
        self.assertEqual(self.dialog.close_button.text(), '取消')
        self.dialog.connect_button.click()
        self.assertEqual(len(self.jobs), 1)
        self.complete()
        self.assertTrue(self.dialog.isVisible())
        self.assertEqual(self.dialog.status.property('state'), 'success')
        self.assertIn('已连接：' + self.device.serial, self.dialog.status.toPlainText())
        self.assertIn('HDC 命令通道正常', messages[-1])
        self.assertTrue(any('正在验证' in message for message in messages))
        self.assertEqual([device.key for device in results], [self.device.key])
        self.assertFalse(self.dialog.connect_button.isEnabled())
        self.assertTrue(self.dialog.address.isEnabled())
        self.assertEqual(self.dialog.close_button.text(), '关闭')
        self.dialog.address.setText('10.20.199.131:33450')
        self.assertTrue(self.dialog.connect_button.isEnabled())

    def test_failed_validation_can_retry_and_never_reports_connected(self):
        results = []
        self.dialog.connected.connect(results.append)
        self.service.shell.side_effect = RuntimeError('设备命令超时')
        self.dialog.connect_button.click()
        self.complete()
        self.assertEqual(results, [])
        self.assertEqual(self.dialog.status.property('state'), 'error')
        self.assertIn('连接尚未确认', self.dialog.status.toPlainText())
        self.assertTrue(self.dialog.connect_button.isEnabled())
        self.service.restart_hdc.assert_not_called()
        self.service.shell.side_effect = lambda device, args, **_: args[1]
        self.dialog.connect_button.click()
        self.complete()
        self.assertEqual(len(results), 1)

    def test_explicit_recovery_and_android_visibility(self):
        self.dialog.recover_button.click()
        self.service.restart_hdc.assert_not_called()
        self.complete()
        self.service.restart_hdc.assert_called_once_with(self.dialog._owner)
        self.assertIn('已连接', self.dialog.status.toPlainText())
        self.dialog.platform.setCurrentIndex(1)
        self.assertTrue(self.dialog.recover_button.isHidden())
        self.assertTrue(self.dialog.recovery_note.isHidden())
        self.dialog.connect_button.click()
        self.complete()
        self.assertIn('ADB 命令通道正常', self.dialog.status.toPlainText())

    def test_invalid_input_stays_in_dialog_without_job_or_popup(self):
        self.dialog.address.setText('invalid')
        self.dialog.connect_button.click()
        self.assertEqual(self.jobs, [])
        self.assertEqual(self.dialog.status.property('state'), 'error')
        self.assertIn('IP:端口', self.dialog.status.toPlainText())

    def test_cancel_only_owns_its_client_and_ignores_late_success_and_progress(self):
        results, messages = [], []
        self.dialog.connected.connect(results.append)
        self.dialog.status_changed.connect(messages.append)
        self.dialog.connect_button.click()
        revision = self.dialog._revision
        fn, ok, _ = self.jobs.pop()
        result = fn()
        self.dialog.reject()
        self.assertFalse(self.dialog.shutdown())
        self.service.cancel_owner.assert_called_once_with(self.dialog._owner)
        message = self.dialog.status.toPlainText()
        self.dialog._show_progress(revision, '过期更新')
        ok(result)
        self.assertEqual(results, [])
        self.assertEqual(self.dialog.status.toPlainText(), message)
        self.assertEqual(messages[-1], '连接操作已取消')
        self.assertTrue(self.dialog.shutdown())

    def test_queued_work_cancelled_before_start_never_connects(self):
        self.dialog.connect_button.click()
        self.dialog.reject()
        self.complete()
        self.service.connect.assert_not_called()
        self.assertTrue(self.dialog.shutdown())

    def test_finished_success_cannot_be_replaced_by_queued_stage(self):
        self.dialog.connect_button.click()
        revision = self.dialog._revision
        self.complete()
        self.dialog._show_progress(revision, '连接中')
        self.assertEqual(self.dialog.status.property('state'), 'success')

    def test_recovery_is_never_an_implicit_default_button(self):
        self.assertFalse(self.dialog.recover_button.autoDefault())
        self.assertFalse(self.dialog.recover_button.isDefault())

    def test_pairing_tabs_follow_platform_and_validate_code_without_starting_a_job(self):
        self.assertFalse(self.dialog.pairing.isTabEnabled(1))
        self.assertFalse(self.dialog.pairing.isTabEnabled(2))
        self.dialog.platform.setCurrentIndex(1)
        self.assertTrue(self.dialog.pairing.isTabEnabled(1))
        self.dialog.pairing.setCurrentIndex(2)
        self.dialog.pairing.pair_address.setText('192.168.0.7:37001')
        self.dialog.pairing.code.setText('123')
        self.dialog.connect_button.click()
        self.assertFalse(self.jobs)
        self.assertIn('6 位', self.dialog.status.toPlainText())
        self.dialog.platform.setCurrentIndex(0)
        self.assertEqual(self.dialog.pairing.currentIndex(), 0)

    def test_paired_without_connection_can_retry_without_reusing_expired_code(self):
        self.dialog.platform.setCurrentIndex(1)
        self.dialog.pairing.setCurrentIndex(2)
        self.dialog.pairing.pair_address.setText('192.168.0.7:37001')
        self.dialog.pairing.code.setText('012345')
        results = []
        self.dialog.connected.connect(results.append)
        partial = PairingResult('192.168.0.7:37001', message='配对已成功，尚未连接')
        with patch('ui.components.device_connect_dialog.pair_device', return_value=partial) as pair:
            self.dialog.connect_button.click()
            self.complete()
        pair.assert_called_once()
        self.assertFalse(results)
        self.assertEqual(self.dialog.status.property('state'), 'warning')
        self.assertEqual(self.dialog.pairing.code.text(), '')
        self.assertEqual(self.dialog.connect_button.text(), '连接已配对设备')
        self.dialog.connect_address.setText('192.168.0.7:42001')
        device = DeviceRef('android', '192.168.0.7:42001')
        with patch('ui.components.device_connect_dialog.connect_paired',
                   return_value=PairingResult(partial.endpoint, device)) as connect:
            self.dialog.connect_button.click()
            self.complete()
        connect.assert_called_once()
        self.assertEqual(results, [device])
        self.assertEqual(self.dialog.address.text(), device.serial)
        self.assertEqual(self.dialog.status.property('state'), 'success')

    def test_qr_is_readable_while_waiting_and_closing_cancels_only_its_own_job(self):
        self.dialog.platform.setCurrentIndex(1)
        self.dialog.pairing.setCurrentIndex(1)
        self.dialog.connect_button.click()
        self.assertTrue(self.dialog.busy)
        self.assertTrue(self.dialog.pairing.qr_image.isEnabled())
        self.assertIsNotNone(self.dialog.pairing.qr_image.pixmap())
        self.assertFalse(self.dialog.pairing.tabBar().isEnabled())
        self.dialog.reject()
        self.service.cancel_owner.assert_called_once_with(self.dialog._owner)
        with patch('ui.components.device_connect_dialog.pair_qr') as pair:
            self.complete()
        pair.assert_not_called()
        self.assertFalse(self.dialog.busy)
        self.service.restart_hdc.assert_not_called()

    def test_qr_failure_allows_regeneration_with_new_credentials(self):
        self.dialog.platform.setCurrentIndex(1)
        self.dialog.pairing.code.setText('012345')  # Switching from code pairing must not overwrite a later QR error.
        self.dialog.pairing.setCurrentIndex(1)
        with patch('ui.components.device_connect_dialog.pair_qr', side_effect=RuntimeError('等待扫码已超时')) as pair:
            self.dialog.connect_button.click()
            self.complete()
            first = pair.call_args.args[1]
            self.assertEqual(self.dialog.status.property('state'), 'error')
            self.assertIn('已超时', self.dialog.status.toPlainText())
            self.assertTrue(self.dialog.connect_button.isEnabled())
            self.dialog.connect_button.click()
            self.complete()
            second = pair.call_args.args[1]
        self.assertNotEqual(first.password, second.password)
        self.assertNotEqual(first.name, second.name)

    def test_page_shutdown_waits_for_its_connection_and_keeps_other_operations(self):
        manager = Mock()
        manager.sessions.return_value = ()
        page = DeviceMirrorPanel(service=self.service, manager=manager)
        self.addCleanup(page.deleteLater)
        self.addCleanup(page.shutdown)
        page._connect_dialog = self.dialog
        self.dialog.connect_button.click()
        self.assertFalse(page.shutdown())
        self.service.cancel_owner.assert_called_once_with(self.dialog._owner)
        self.complete()
        self.assertTrue(page.shutdown())

    def test_connection_updates_picker_and_both_status_bars_then_monitoring_resumes(self):
        manager = Mock()
        manager.sessions.return_value = ()
        host = DeviceManagerPanel(service=self.service, manager=manager)
        self.addCleanup(host.deleteLater)
        self.addCleanup(host.shutdown)
        window = QMainWindow()
        self.addCleanup(window.deleteLater)
        status = DeviceStatusBar(window)
        window.statusBar().addPermanentWidget(status)
        host.status_changed.connect(status.set_status)
        self.service.discover.return_value = [self.device]
        with patch('ui.components.device_mirror_panel.run_cpu', self.schedule), \
                patch.object(DeviceMirrorPanel, 'on_show'):
            page = host.open_mirroring()
        page.presence.start()
        def execute_dialog(dialog):
            dialog.address.setText(self.device.serial)
            dialog.connect_button.click()
            self.assertFalse(page.presence.timer.isActive())
            self.assertIn('正在连接', page.status.text())
            self.complete()
            self.assertIn('已连接', dialog.status.toPlainText())
            self.assertIn('已连接', page.status.text())
            self.assertIn('HDC 命令通道正常', status.toolTip())
            self.assertEqual(page.current_device().key, self.device.key)
            self.assertTrue(page.presence.timer.isActive())
            return 0
        with patch.object(DeviceConnectDialog, 'exec', execute_dialog), \
                patch('ui.components.device_mirror_panel.run_cpu', self.schedule):
            page.connect_device()
            self.complete()  # Unchanged discovery must preserve the verified success text.
        self.assertIn('HDC 命令通道正常', page.status.text())
        self.assertIn('HDC 命令通道正常', status.toolTip())
        page._devices_changed([], {}, False)
        self.assertIn('设备已断开', status.toolTip())
        self.assertFalse(page.mirror_button.isEnabled())


if __name__ == '__main__':
    unittest.main()
