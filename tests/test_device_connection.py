"""Confirmed network connections and explicit shared HDC recovery; no SDK calls."""
import re
import subprocess
import unittest
from unittest.mock import Mock, patch

from core.devices import DeviceService, DeviceRef, DeviceBusyError
from core.devices.connection import connect_verified, recover_hdc_connection


class ConnectionTests(unittest.TestCase):
    def setUp(self):
        paths = Mock()
        paths.resolve.side_effect = lambda platform: {'harmony': 'hdc.exe', 'android': 'adb.exe'}[platform]
        self.runner = Mock(side_effect=self.respond)
        self.service = DeviceService(paths, runner=self.runner)
        self.endpoint = '10.20.199.131:33449'

    @staticmethod
    def respond(argv, **kwargs):
        if 'shell' in argv:
            marker = re.search(r'__WORKNODE_EXIT_[0-9a-f]+__', argv[-1])[0]
            echo = re.search(r'worknode-connection-[0-9a-f]+', argv[-1])[0]
            output = echo + '\n' + marker + '0\n'
        elif 'list' in argv:
            output = '[Empty]'
        else:
            output = '[Info]Target is connected, repeat operation'
        return subprocess.CompletedProcess(argv, 0, output.encode(), b'')

    def test_both_platforms_require_a_real_bounded_command_response(self):
        for platform in ('harmony', 'android'):
            with self.subTest(platform=platform):
                stages = []
                device = connect_verified(self.service, platform, self.endpoint, stages.append)
                self.assertEqual(device, DeviceRef(platform, self.endpoint, self.endpoint))
                self.assertIn('正在验证', stages[-1])
                self.assertIn('shell', self.runner.call_args.args[0])
                self.assertEqual(self.runner.call_args.kwargs['timeout'], 8)
        self.assertFalse(self.service.leases())

    def test_connected_transport_with_stuck_shell_is_failure_and_never_auto_restarts(self):
        def respond(argv, **kwargs):
            if 'shell' in argv:
                raise subprocess.TimeoutExpired(argv, kwargs['timeout'])
            return self.respond(argv, **kwargs)
        self.runner.side_effect = respond
        with self.assertRaisesRegex(RuntimeError, '连接尚未确认.*HDC 服务或设备命令通道可能卡住'):
            connect_verified(self.service, 'harmony', self.endpoint)
        self.assertEqual(len(self.runner.call_args_list), 2)
        self.assertFalse(any(call.args[0][1] in ('kill', 'start') for call in self.runner.call_args_list))

    def test_wrong_or_incomplete_echo_does_not_count_as_connected(self):
        self.service.shell = Mock(return_value='unrelated response')
        with self.assertRaisesRegex(RuntimeError, '没有返回预期'):
            connect_verified(self.service, 'android', self.endpoint)

    def test_failed_transport_does_not_probe_shell(self):
        self.runner.return_value = subprocess.CompletedProcess([], 0, b'[Fail] refused', b'')
        self.runner.side_effect = None
        with self.assertRaisesRegex(RuntimeError, '连接失败'):
            connect_verified(self.service, 'harmony', self.endpoint)
        self.runner.assert_called_once()

    def test_explicit_recovery_restarts_then_reconnects_and_verifies(self):
        stages = []
        result = recover_hdc_connection(self.service, self.endpoint, 'recovery', stages.append)
        commands = [call.args[0][1:] for call in self.runner.call_args_list]
        self.assertEqual(commands[:4], [['kill'], ['start'], ['list', 'targets'], ['tconn', self.endpoint]])
        self.assertIn('shell', commands[4])
        self.assertEqual(result.key, 'harmony:' + self.endpoint)
        self.assertIn('已重启', stages[1])
        self.assertFalse(self.service.leases())

    def test_invalid_endpoint_never_restarts_hdc(self):
        with self.assertRaises(ValueError):
            recover_hdc_connection(self.service, 'bad', 'recovery')
        self.runner.assert_not_called()

    def test_active_harmony_tasks_block_recovery_without_any_hdc_call(self):
        lease = self.service.acquire(DeviceRef('harmony', 'other'), 'other-project', '文件上传')
        with self.assertRaisesRegex(DeviceBusyError, 'other-project.*文件上传'):
            recover_hdc_connection(self.service, self.endpoint, 'recovery')
        self.runner.assert_not_called()
        self.assertEqual(self.service.leases(), [lease])

    def test_recovery_blocks_new_harmony_leases_but_allows_android(self):
        def respond(argv, **kwargs):
            with self.assertRaises(DeviceBusyError):
                self.service.acquire(DeviceRef('harmony', 'new'), 'new-project', 'mirror')
            lease = self.service.acquire(DeviceRef('android', 'new'), 'new-project', 'mirror')
            self.service.release(lease)
            return self.respond(argv, **kwargs)
        self.runner.side_effect = respond
        self.service.restart_hdc('recovery')
        self.assertFalse(self.service.leases())

    def test_kill_timeout_escalates_to_taskkill_and_completes_recovery(self):
        """真机事故：hdc 服务端卡死时 kill 永远等不到回应。升级 taskkill 强杀后必须走完 start+验证。"""
        self.runner.side_effect = [subprocess.TimeoutExpired('hdc.exe', 8),
                                   self.respond(['taskkill', '/F', '/IM', 'hdc.exe']),
                                   self.respond(['hdc.exe', 'start']),
                                   self.respond(['hdc.exe', 'list'])]
        result = self.service.restart_hdc('recovery')
        self.assertIn('已重启', result)
        self.assertIn('已强制结束本机 hdc 进程', result)
        self.assertEqual([call.args[0] for call in self.runner.call_args_list],
                         [['hdc.exe', 'kill'], ['taskkill', '/F', '/IM', 'hdc.exe'],
                          ['hdc.exe', 'start'], ['hdc.exe', 'list', 'targets']])
        self.assertFalse(self.service.leases())

    def test_kill_rejection_keeps_old_semantics_without_escalation(self):
        rejected = subprocess.CompletedProcess([], 0, b'[Fail]Command not allowed', b'')
        self.runner.side_effect = [rejected, self.respond(['hdc.exe', 'start'])]
        with self.assertRaisesRegex(RuntimeError, 'HDC 恢复未完成.*HDC 服务停止失败'):
            self.service.restart_hdc('recovery')
        self.assertEqual([call.args[0] for call in self.runner.call_args_list],
                         [['hdc.exe', 'kill'], ['hdc.exe', 'start']])
        self.assertFalse(self.service.leases())

    def test_target_verification_retries_transient_list_failures(self):
        self.runner.side_effect = [self.respond(['hdc.exe', 'kill']), self.respond(['hdc.exe', 'start']),
                                   subprocess.TimeoutExpired('hdc.exe', 5), self.respond(['hdc.exe', 'list'])]
        with patch('core.devices.service.time.sleep') as sleep:
            result = self.service.restart_hdc('recovery')
        self.assertEqual(result, '本机 HDC 服务已重启')
        self.assertEqual([call.args[0][1:] for call in self.runner.call_args_list],
                         [['kill'], ['start'], ['list', 'targets'], ['list', 'targets']])
        self.assertEqual(sleep.call_count, 1)
        self.assertFalse(self.service.leases())

    def test_cancel_during_restart_finishes_start_and_preserves_outer_cancellation(self):
        def respond(argv, **kwargs):
            if argv[1] == 'kill':
                self.service.cancel_owner('dialog')
            operation = self.service._local.operation
            self.assertEqual(operation[0], 'dialog:hdc-restart')
            self.assertFalse(operation[2].is_set())
            return self.respond(argv, **kwargs)
        self.runner.side_effect = respond
        with self.service.operation('dialog') as cancelled:
            self.service.restart_hdc('dialog')
            self.assertTrue(cancelled.is_set())
        self.assertIn(['hdc.exe', 'start'], [call.args[0] for call in self.runner.call_args_list])
        self.assertFalse(self.service.leases())

    def test_recovery_distinguishes_server_restarted_from_device_reconnect_failure(self):
        self.service.connect = Mock(side_effect=RuntimeError('refused'))
        with self.assertRaisesRegex(RuntimeError, 'HDC 服务已重启，但设备重连未成功'):
            recover_hdc_connection(self.service, self.endpoint, 'recovery')
        self.assertFalse(self.service.leases())


if __name__ == '__main__':
    unittest.main()
