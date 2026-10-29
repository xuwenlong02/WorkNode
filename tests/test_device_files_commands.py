"""File boundaries and real owned-client subprocesses; no physical devices."""
from pathlib import Path
import struct
import sys
import tempfile
import threading
import unittest
from unittest.mock import Mock

from core.devices import DeviceRef
from core.devices.files import DeviceFiles, DeviceFile, remote_path
from core.devices.commands import DeviceCommand
from core.devices.recording import AndroidRecording, validate_mp4


class DeviceFileTests(unittest.TestCase):
    def setUp(self):
        self.service = Mock()
        self.device = DeviceRef('harmony', 'sn')
        self.files = DeviceFiles(self.service)

    def test_hex_encoded_names_keep_spaces_newlines_and_shell_punctuation(self):
        name = "name ; ' $()\nfile.txt"
        self.service.shell.return_value = 'file\t42\t1700000000\t' + name.encode().hex() + '\n' + 'directory\t0\t1700000001\t' + '目录'.encode().hex() + '\n'
        result = self.files.list(self.device, '/data/local/tmp')
        self.assertEqual(result['entries'][0].kind, 'directory')
        self.assertEqual(result['entries'][1].name, name)
        self.assertEqual(result['entries'][1].size, 42)
        argv = self.service.shell.call_args.args[1]
        self.assertEqual(argv[-2:], ['/data/local/tmp', '500'])
        self.assertIn('stat', argv[2])

    def test_listing_limit_and_invalid_device_records(self):
        self.service.shell.return_value = 'file\t?\t?\t66696c65\n__WORKNODE_MORE__\n'
        result = self.files.list(self.device, '/', limit=1)
        self.assertTrue(result['truncated'])
        self.assertIsNone(result['entries'][0].size)
        self.service.shell.return_value = 'file\00\00\0../escape\0'
        with self.assertRaises(RuntimeError):
            self.files.list(self.device, '/')
        with self.assertRaises(ValueError):
            self.files.list(self.device, '/', limit=1001)

    def test_failed_download_does_not_destroy_existing_local_file(self):
        with tempfile.TemporaryDirectory() as temp:
            destination = Path(temp) / 'saved.txt'
            destination.write_text('old')
            with self.assertRaisesRegex(RuntimeError, '未传回'):
                self.files.download(self.device, '/data/file', destination)
            self.assertEqual(destination.read_text(), 'old')
            self.service.pull.side_effect = lambda device, remote, local: Path(local).write_bytes(b'new')
            self.files.download(self.device, '/data/file', destination)
            self.assertEqual(destination.read_bytes(), b'new')
            self.assertEqual(list(Path(temp).glob('*.part')), [])

    def test_upload_defaults_to_no_clobber_and_cleans_its_own_temporary(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "space ; ' file.txt"
            source.write_bytes(b'content')
            target = self.files.upload(self.device, source, '/data/local/tmp')
            calls = self.service.shell.call_args_list
            move = next(call for call in calls if call.args[1][0] == 'mv')
            self.assertEqual(move.args[1][0:2], ['mv', '-n'])
            self.assertEqual(move.args[1][-1], target)
            self.assertEqual(calls[-1].args[1][0:2], ['rm', '-f'])

    def test_upload_existing_file_is_typed_conflict_without_sending_or_overwriting(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / 'file.txt'
            source.write_bytes(b'new')
            self.service.shell.side_effect = RuntimeError('设备端命令失败（1）：目标已存在，未覆盖')
            with self.assertRaises(FileExistsError):
                self.files.upload(self.device, source, '/data/local/tmp')
            self.service.push.assert_not_called()
            args = self.service.shell.call_args.args[1]
            self.assertIn('[ ! -L "$1" ]', args[2])

    def test_upload_racing_file_is_not_overwritten_and_temporary_is_removed(self):
        def shell(device, args, **_):
            if args[:2] == ['sh', '-c'] and '目标已存在，未覆盖' in args[2] and args[-1].startswith('/data/local/tmp/.worknode-upload-'):
                raise RuntimeError('设备端命令失败（1）：目标已存在，未覆盖')
            return ''
        self.service.shell.side_effect = shell
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / 'file.txt'
            source.write_bytes(b'new')
            with self.assertRaises(FileExistsError):
                self.files.upload(self.device, source, '/data/local/tmp')
            self.assertTrue(any(c.args[1][:2] == ['mv', '-n'] for c in self.service.shell.call_args_list))
            self.assertEqual(self.service.shell.call_args.args[1][:2], ['rm', '-f'])

    def test_upload_permission_or_local_errors_are_not_misreported_as_name_conflicts(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / 'file.txt'
            source.write_bytes(b'new')
            for message in ('设备端命令失败（1）：Permission denied', '本机错误：目标已存在，未覆盖'):
                self.service.shell.side_effect = RuntimeError(message)
                with self.subTest(message=message), self.assertRaises(RuntimeError) as raised:
                    self.files.upload(self.device, source, '/data/local/tmp')
                self.assertEqual(str(raised.exception), message)

    def test_delete_root_and_mkdir_traversal_rejected_before_device_operation(self):
        self.assertEqual(remote_path('//'), '/')
        for name in ('..', '/', 'one/two', '\0'):
            with self.assertRaises(ValueError):
                self.files.mkdir(self.device, '/data/local/tmp', name)
        with self.assertRaises(ValueError):
            self.files.delete(self.device, DeviceFile('/', '//', 'directory', 0, None))
        self.service.shell.assert_not_called()


class DeviceCommandTests(unittest.TestCase):
    def run_command(self, script, timeout=2, cancel=False):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        path = Path(temporary.name) / 'fake-device-client.py'
        path.write_text(script, encoding='utf-8')
        service = Mock()
        service.argv.return_value = [sys.executable, str(path)]
        device = DeviceRef('harmony', 'serial')
        events, finished = [], threading.Event()
        def callback(value):
            events.append(value)
            if value['kind'] == 'finished':
                finished.set()
        command = DeviceCommand(service, device, 'user remote command', 'project-A', callback, timeout=timeout)
        command.start()
        if cancel:
            command.cancel()
        self.assertTrue(finished.wait(7), 'Owned command did not stop')
        self.assertTrue(command.done.is_set())
        service.release.assert_called_once()
        self.assertEqual(events[-1]['owner'], 'project-A')
        return events[-1]

    def test_real_remote_exit_code_is_not_the_host_exit_code(self):
        result = self.run_command("import re,sys\ns=re.search(r'__WN_COMMAND_[0-9a-f]+__',sys.argv[-1])[0]\nprint('real output')\nprint(s+'7')\n")
        self.assertEqual(result['exit_code'], 7)
        self.assertEqual(result['error'], '')
        self.assertIn('real output', result['output'])
        self.assertNotIn('__WN_COMMAND_', result['output'])

    def test_missing_completion_marker_is_not_success(self):
        result = self.run_command("print('connection dropped')")
        self.assertIsNone(result['exit_code'])
        self.assertIn('退出码', result['error'])

    def test_cancel_and_timeout_reap_only_the_owned_client(self):
        result = self.run_command('import time; time.sleep(30)', cancel=True)
        self.assertIn('取消', result['error'])
        result = self.run_command('import time; time.sleep(30)', timeout=.2)
        self.assertIn('时限', result['error'])

    def test_excessive_command_output_is_bounded_and_fails_explicitly(self):
        result = self.run_command("import sys\nsys.stdout.buffer.write(b'x'*(9*1024*1024))\nsys.stdout.flush()\n")
        self.assertIn('8 MiB', result['error'])
        self.assertLessEqual(len(result['output']), 65536)


class RecordingTests(unittest.TestCase):
    def test_movie_requires_finalized_boxes_and_nonempty_media(self):
        def box(kind, value):
            return struct.pack('>I4s', len(value) + 8, kind) + value
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'movie.mp4'
            for data in [b'bad', box(b'ftyp', b'isom0000') + box(b'mdat', b'video'),
                         box(b'ftyp', b'isom0000') + box(b'mdat', b'') + box(b'moov', b'meta')]:
                path.write_bytes(data)
                with self.assertRaises(RuntimeError):
                    validate_mp4(path)
            data = box(b'ftyp', b'isom0000') + box(b'mdat', b'video') + box(b'moov', b'meta')
            path.write_bytes(data)
            self.assertEqual(validate_mp4(path), len(data))

    def test_cancel_before_android_recording_does_not_launch_a_device_process(self):
        service, finished = Mock(), threading.Event()
        events = []
        with tempfile.TemporaryDirectory() as temp:
            recording = AndroidRecording(service, DeviceRef('android', 'serial'), 'project', Path(temp) / 'record.mp4',
                lambda value: (events.append(value), finished.set() if value['kind'] == 'finished' else None))
            recording.stop()
            recording.start()
            self.assertTrue(finished.wait(3))
            service.shell.assert_not_called()
            service.release.assert_called_once()
            self.assertIn('取消', events[-1]['error'])


if __name__ == '__main__':
    unittest.main()
