"""Wireless pairing never connects another host or treats a saved key as a live device."""
import threading
import unittest
from unittest.mock import Mock

from core.devices import DeviceService
from core.devices.pairing import (QrCredentials, pairing_code, connection_address,
                                 mdns_services, pair_device, pair_qr, connect_paired)


class PairingTests(unittest.TestCase):
    def setUp(self):
        self.service = Mock()
        self.service.endpoint.side_effect = DeviceService.endpoint
        self.service.tool.return_value = 'adb.exe'
        self.service.shell.side_effect = lambda device, args, **_: args[1]
        self.cancelled = threading.Event()
        self.progress = Mock()
        self.pair = '192.168.0.7:37001'
        self.connect = '192.168.0.7:42001'

    def mdns(self, name='my-device'):
        return f'{name} _adb-tls-connect._tcp {self.connect}\nother _adb-tls-connect._tcp 192.168.0.8:42002'

    def test_qr_uses_android_protocol_and_unique_unlogged_credentials(self):
        first, second = QrCredentials(), QrCredentials()
        self.assertNotEqual(first.name, second.name)
        self.assertNotEqual(first.password, second.password)
        self.assertEqual(first.payload, f'WIFI:T:ADB;S:{first.name};P:{first.password};;')
        self.assertNotIn(first.password, repr(first))

    def test_code_and_connect_port_are_validated_before_any_command(self):
        self.assertEqual(pairing_code('012345'), '012345')
        for value in ('12345', '1234567', '１２３４５６', '123;45'):
            with self.assertRaises(ValueError):
                pairing_code(value)
        for address in (self.pair, '192.168.0.8:42001', 'invalid'):
            with self.assertRaises(ValueError):
                pair_device(self.service, self.pair, '012345', self.cancelled, self.progress, address)
        self.service.run.assert_not_called()
        self.assertEqual(connection_address(self.service, '[2001:db8::7]:37001', '[2001:db8:0:0::7]:42001'),
                         '[2001:db8:0:0::7]:42001')
        with self.assertRaises(ValueError):
            connection_address(self.service, '[2001:db8::7]:37001', '[2001:db8:0:0::7]:37001')

    def test_mdns_handles_fully_qualified_names_and_rejects_bad_entries(self):
        self.service.run.return_value = ('List of discovered mdns services\n'
            f'studio-example._adb-tls-pairing._tcp.local. _adb-tls-pairing._tcp. {self.pair}\n'
            'bad _adb-tls-connect._tcp -malicious\nnormal _adb._tcp 192.168.0.8:5555')
        self.assertEqual(mdns_services(self.service), [('studio-example', '_adb-tls-pairing._tcp', self.pair)])

    def test_qr_matches_its_own_scan_and_connects_only_the_paired_host(self):
        credentials = QrCredentials()
        mdns_count = 0
        def respond(argv, **kwargs):
            nonlocal mdns_count
            if argv[1] == 'pair':
                return 'Successfully paired to ' + self.pair
            mdns_count += 1
            if mdns_count == 1:
                return 'studio-other _adb-tls-pairing._tcp 192.168.0.8:37000'
            return f'{credentials.name} _adb-tls-pairing._tcp {self.pair}\n' + self.mdns()
        self.service.run.side_effect = respond
        self.cancelled.wait = Mock(return_value=False)
        result = pair_qr(self.service, credentials, self.cancelled, self.progress)
        self.assertEqual(result.device.serial, self.connect)
        self.service.connect.assert_called_once_with('android', self.connect)
        commands = [call.args[0] for call in self.service.run.call_args_list]
        self.assertEqual([cmd for cmd in commands if cmd[1] == 'pair'],
                         [['adb.exe', 'pair', self.pair, credentials.password]])
        self.assertNotIn(credentials.password, str(self.progress.call_args_list))
        self.service.restart_hdc.assert_not_called()

    def test_failed_pairing_with_zero_exit_does_not_connect_or_expose_code(self):
        self.service.run.return_value = 'Failed: incorrect code 012345'
        with self.assertRaises(RuntimeError) as caught:
            pair_device(self.service, self.pair, '012345', self.cancelled, self.progress)
        self.assertNotIn('012345', str(caught.exception))
        self.service.connect.assert_not_called()

    def test_missing_mdns_or_unverified_shell_is_paired_but_not_connected(self):
        self.service.run.return_value = self.mdns()
        self.service.shell.side_effect = RuntimeError('shell unavailable')
        result = connect_paired(self.service, self.pair, self.cancelled, self.progress, timeout=0)
        self.assertIsNone(result.device)
        self.assertIn('尚未连接', result.message)
        self.service.run.return_value = ''
        result = connect_paired(self.service, self.pair, self.cancelled, self.progress, timeout=0)
        self.assertIsNone(result.device)
        self.assertIn('配对已成功', result.message)

    def test_ambiguous_connect_services_require_explicit_port(self):
        self.service.run.return_value = self.mdns() + '\nsecond _adb-tls-connect._tcp 192.168.0.7:42003'
        result = connect_paired(self.service, self.pair, self.cancelled, self.progress)
        self.assertIsNone(result.device)
        self.assertIn('多个连接端口', result.message)
        self.service.connect.assert_not_called()
        result = connect_paired(self.service, self.pair, self.cancelled, self.progress, self.connect)
        self.assertEqual(result.device.serial, self.connect)

    def test_cancel_before_scan_and_expired_qr_never_pair(self):
        self.cancelled.set()
        with self.assertRaisesRegex(RuntimeError, '已取消'):
            pair_qr(self.service, QrCredentials(), self.cancelled, self.progress)
        self.service.run.assert_not_called()
        self.cancelled.clear()
        with self.assertRaisesRegex(RuntimeError, '已超时'):
            pair_qr(self.service, QrCredentials(), self.cancelled, self.progress, timeout=0)
        self.service.run.assert_not_called()

    def test_cancel_during_scan_never_pairs_the_discovered_endpoint(self):
        credentials = QrCredentials()
        def respond(*args, **kwargs):
            self.cancelled.set()
            return f'{credentials.name} _adb-tls-pairing._tcp {self.pair}'
        self.service.run.side_effect = respond
        with self.assertRaisesRegex(RuntimeError, '已取消'):
            pair_qr(self.service, credentials, self.cancelled, self.progress)
        self.assertEqual(len(self.service.run.call_args_list), 1)


if __name__ == '__main__':
    unittest.main()
