"""Ark CDP stream tests with an owned forwarding table; no live device needed."""
import hashlib
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

from core.devices.models import DeviceRef
from core.profiling.ark_heap_capture import capture_ark_heap, _forwards
from core.profiling.models import ProfilingError, OperationCancelled


class FakeService:
    def __init__(self):
        self.forwards = []
        self.calls = []
        self.registered = '123\n'
        self.cmdline = 'com.example.debug\x00'

    def argv(self, device):
        return ['hdc', '-t', device.serial]

    def run(self, argv, timeout):
        args = argv[3:]
        self.calls.append(args)
        if args == ['fport', 'ls']:
            return '\n'.join(f'{serial} {local} {remote} [Forward]' for serial, local, remote in self.forwards) or '[Empty]'
        if args == ['jpid']:
            return self.registered
        if args[:2] == ['fport', 'rm']:
            self.forwards.remove(('device', args[2], args[3]))
            return 'Remove forward ruler success'
        if args[0] == 'fport':
            self.forwards.append(('device', args[1], args[2]))
            return 'Forwardport result:OK'
        raise AssertionError(args)

    def shell(self, device, args, timeout):
        self.calls.append(args)
        return self.cmdline


class FakeSocket:
    def __init__(self, messages):
        self.messages, self.sent = list(messages), []
        self.closed = False

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.closed = True

    def send(self, value):
        self.sent.append(json.loads(value))

    def recv(self, timeout):
        if not self.messages:
            raise ConnectionError('fixture stream ended')
        item = self.messages.pop(0)
        if isinstance(item, Exception):
            raise item
        return item if isinstance(item, (str, bytes)) else json.dumps(item)


def messages(chunks=(' {"snapshot": {},', '"nodes":[]}\n')):
    return [{'id': 1, 'result': {}}, {'id': 2, 'result': {'protocols': []}}] + [
        {'method': 'HeapProfiler.addHeapSnapshotChunk', 'params': {'chunk': chunk}} for chunk in chunks
    ] + [{'id': 3, 'result': {}}]


class ArkCaptureTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.output = Path(self.temp.name) / 'app.heapsnapshot'
        self.device = DeviceRef('harmony', 'device', 'Fixture')
        self.service = FakeService()

    def capture(self, ws=None, **kwargs):
        ws = ws or FakeSocket(messages())
        with patch('core.profiling.ark_heap_capture._available_port', return_value=34567), \
                patch('core.profiling.ark_heap_capture._connect', return_value=ws):
            result = capture_ark_heap(self.service, self.device, 123, self.output, **kwargs)
        return result, ws

    def assert_clean(self):
        self.assertEqual(self.service.forwards, [])
        self.assertFalse(list(Path(self.temp.name).glob('.ark-heap-*')))

    def test_stream_atomic_file_digest_and_only_two_heap_commands(self):
        result, ws = self.capture(application='com.example.debug')
        data = self.output.read_bytes()
        self.assertEqual(result['bytes'], len(data))
        self.assertEqual(result['sha256'], hashlib.sha256(data).hexdigest())
        self.assertEqual(result['chunks'], 2)
        self.assertEqual([item['method'] for item in ws.sent], ['Runtime.enable', 'HeapProfiler.enable', 'HeapProfiler.takeHeapSnapshot'])
        self.assertTrue(ws.closed)
        self.assertIn(['fport', 'rm', 'tcp:34567', 'ark:123@Debugger'], self.service.calls)
        self.assert_clean()

    def test_failed_add_never_removes_a_concurrently_created_forward(self):
        service = self.service
        original = service.run
        def raced(argv, timeout):
            args = argv[3:]
            if args[:2] == ['fport', 'tcp:34567']:
                service.forwards.append(('device', 'tcp:34567', 'ark:123@Debugger'))
                return '[Fail] another client created the forwarding tuple'
            return original(argv, timeout)
        service.run = raced
        with self.assertRaises(ProfilingError):
            self.capture()
        self.assertEqual(service.forwards, [('device', 'tcp:34567', 'ark:123@Debugger')])
        self.assertFalse(any(args[:2] == ['fport', 'rm'] for args in service.calls))

    def test_existing_ark_legacy_or_jdwp_forward_rejected_before_connect(self):
        for remote in ('ark:123@Debugger', 'ark:123@com.example.debug', 'ark:123@456@Debugger',
                       'localabstract:123PandaDebugger', 'localabstract:123com.example.debug', 'jdwp:123'):
            with self.subTest(remote=remote):
                self.service.forwards = [('device', 'tcp:22222', remote)]
                with patch('core.profiling.ark_heap_capture._connect') as connection:
                    with self.assertRaisesRegex(ProfilingError, '已有'):
                        self.capture()
                    connection.assert_not_called()
                self.assertEqual(len(self.service.forwards), 1)
        self.service.forwards = []

    def test_other_process_and_device_forwards_are_preserved(self):
        existing = [('device', 'tcp:22222', 'ark:1234@Debugger'), ('other', 'tcp:22223', 'ark:123@Debugger')]
        self.service.forwards = existing.copy()
        self.capture()
        self.assertEqual(self.service.forwards, existing)

    def test_unregistered_process_and_changed_application_identity_rejected(self):
        self.service.registered = '124'
        with self.assertRaisesRegex(ProfilingError, '未注册'):
            self.capture()
        self.service.registered = '123'
        self.service.cmdline = 'com.example.other\x00'
        with self.assertRaisesRegex(ProfilingError, '不属于'):
            self.capture(application='com.example.debug')
        self.assert_clean()

    def test_failed_or_truncated_stream_preserves_previous_file(self):
        self.output.write_bytes(b'previous')
        cases = [messages(('not json',)), messages()[:-1],
                 [{'id': 1, 'error': {'code': -1, 'message': 'not supported'}}],
                 [{'id': 1, 'result': {}}, {'id': 2, 'error': {'code': -2, 'message': 'failed'}}],
                 [{'id': 1, 'result': {}}, {'id': 2, 'result': {}}],
                 [{'id': 1, 'result': {}}, {'method': 'HeapProfiler.addHeapSnapshotChunk', 'params': {'chunk': None}}]]
        for items in cases:
            with self.subTest(items=items):
                with self.assertRaises(ProfilingError):
                    self.capture(FakeSocket(items))
                self.assertEqual(self.output.read_bytes(), b'previous')
                self.assert_clean()

    def test_cancelled_before_any_command_and_mid_stream_cleanup(self):
        cancel = threading.Event(); cancel.set()
        with self.assertRaises(OperationCancelled):
            self.capture(cancel=cancel)
        self.assertEqual(self.service.calls, [])
        cancel.clear()
        class CancelSocket(FakeSocket):
            def recv(inner, timeout):
                value = super().recv(timeout)
                if 'addHeapSnapshotChunk' in value:
                    cancel.set()
                return value
        with self.assertRaises(OperationCancelled):
            self.capture(CancelSocket(messages()), cancel=cancel)
        self.assertFalse(self.output.exists())
        self.assert_clean()

    def test_total_stream_and_message_limits_and_bad_json(self):
        with patch('core.profiling.ark_heap_capture.MAX_SNAPSHOT_BYTES', 3):
            with self.assertRaisesRegex(ProfilingError, '采集上限'):
                self.capture()
        for item in ('{bad', '[]', b'binary'):
            with self.assertRaises(ProfilingError):
                self.capture(FakeSocket([item]))
        self.assert_clean()

    def test_receive_timeouts_can_poll_without_losing_partial_data(self):
        items = messages()
        items.insert(0, TimeoutError())
        items.insert(3, TimeoutError())
        result, _ = self.capture(FakeSocket(items))
        self.assertEqual(result['chunks'], 2)
        self.assert_clean()

    def test_forward_list_parser_fails_closed_for_unknown_output(self):
        with self.assertRaises(ProfilingError):
            _forwards('Error obtaining forwarding list')
        self.assertEqual(_forwards('[Empty]'), [])

    def test_input_validation_never_mutates_device(self):
        for pid in (0, -1, True, 2**32):
            with self.assertRaises(ProfilingError):
                capture_ark_heap(self.service, self.device, pid, self.output)
        with self.assertRaises(ProfilingError):
            capture_ark_heap(self.service, DeviceRef('android', 'other', 'Other'), 123, self.output)
        self.assertEqual(self.service.calls, [])


if __name__ == '__main__':
    unittest.main()
