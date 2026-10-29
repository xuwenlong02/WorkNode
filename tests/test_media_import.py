"""Photo ingestion uses its original filename and confirms the assigned asset."""
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import Mock, patch

from core.devices import DeviceRef, DeviceService
from core.devices.files import DeviceFiles
from core.devices.file_transfer import check_hdc_transfer
from core.devices.media_import import PHOTO_IMPORT_ROOT, import_photo


def query(*paths):
    return 'find ' + str(len(paths)) + ' result\n' + ('path\n' + '\n'.join(paths) if paths else '')


class MediaImportTests(unittest.TestCase):
    def setUp(self):
        self.service = Mock()
        self.device = DeviceRef('harmony', 'fixture-device')
        self.files = DeviceFiles(self.service)
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.source = Path(temporary.name) / '中文 fixture.png'
        self.source.write_bytes(b'fixture')
        self.old = '/storage/cloud/100/files/Photo/4/IMG_old.png'
        self.new = '/storage/cloud/100/files/Photo/9/IMG_new.png'
        self.assigned = PHOTO_IMPORT_ROOT + '/' + self.source.name

    def test_fuse_root_upload_sends_original_file_and_returns_new_assigned_path(self):
        self.service.shell.side_effect = [query(), query(self.new), str(self.source.stat().st_size)]
        result = self.files.upload(self.device, self.source, PHOTO_IMPORT_ROOT)
        self.assertEqual(result, self.assigned)
        self.service.push.assert_called_once_with(self.device, self.source, PHOTO_IMPORT_ROOT)
        args = [c.args[1] for c in self.service.shell.call_args_list]
        self.assertEqual(args[0], ['mediatool', 'query', self.source.name, '-p'])
        self.assertEqual(args[-1], ['stat', '-c', '%s', self.assigned])
        self.assertFalse(any(c[0] in ('mv', 'rm') for c in args))
        self.assertFalse(any('.worknode-upload-' in str(c) for c in args))

    def test_initial_zero_result_and_delayed_indexing_are_supported(self):
        self.service.shell.side_effect = [RuntimeError('设备端命令失败（255）：find 0 result'),
                                         query(), query(self.new), '7']
        with patch('core.devices.media_import.time.sleep') as sleep:
            self.assertEqual(import_photo(self.service, self.device, self.source), self.assigned)
        sleep.assert_called_once_with(.2)

    def test_failed_send_stops_before_querying_or_renaming_new_asset(self):
        self.service.shell.return_value = query()
        self.service.push.side_effect = RuntimeError('HDC 文件传输失败：[Fail] open failed')
        with self.assertRaisesRegex(RuntimeError, 'HDC 文件传输失败'):
            self.files.upload(self.device, self.source, PHOTO_IMPORT_ROOT)
        self.assertEqual(self.service.shell.call_count, 1)

    def test_invalid_query_permission_errors_and_unsupported_files_never_send(self):
        for output in ('unexpected output', query('/data/private/escape.png'),
                       query(PHOTO_IMPORT_ROOT + '/../escape.png')):
            self.service.shell.return_value = output
            with self.subTest(output=output), self.assertRaises(RuntimeError):
                self.files.upload(self.device, self.source, PHOTO_IMPORT_ROOT)
        self.service.shell.side_effect = RuntimeError('设备端命令失败（1）：Permission denied')
        with self.assertRaisesRegex(RuntimeError, 'Permission denied'):
            self.files.upload(self.device, self.source, PHOTO_IMPORT_ROOT)
        self.service.push.assert_not_called()
        text = self.source.with_suffix('.txt')
        text.write_bytes(b'fixture')
        with self.assertRaisesRegex(ValueError, '图片或视频'):
            self.files.upload(self.device, text, PHOTO_IMPORT_ROOT)

    def test_subdirectory_cannot_fall_back_to_normal_rename(self):
        with self.assertRaises(ValueError):
            self.files.upload(self.device, self.source, PHOTO_IMPORT_ROOT + '/9')
        self.service.shell.assert_not_called()
        self.service.push.assert_not_called()

    def test_same_name_is_not_sent_until_overwrite_is_confirmed(self):
        self.service.shell.side_effect = [query(self.old)]
        with self.assertRaises(FileExistsError):
            self.files.upload(self.device, self.source, PHOTO_IMPORT_ROOT)
        self.service.push.assert_not_called()
        self.service.shell.side_effect = [query(self.old), query(self.old), '7']
        self.assertEqual(self.files.upload(self.device, self.source, PHOTO_IMPORT_ROOT, overwrite=True), self.assigned)
        self.service.push.assert_called_once_with(self.device, self.source, PHOTO_IMPORT_ROOT)
        self.service.reset_mock()
        self.service.shell.side_effect = [query(self.old, self.new)]
        with self.assertRaisesRegex(ValueError, '多个同名'):
            self.files.upload(self.device, self.source, PHOTO_IMPORT_ROOT, overwrite=True)
        self.service.push.assert_not_called()

    def test_incomplete_ambiguous_or_unconfirmed_import_is_not_success(self):
        cases = [[query(), query(self.new), '1'], [query(), query(self.new, self.old)],
                 [query()] * 7]
        for responses in cases:
            self.service.shell.side_effect = responses
            with self.subTest(responses=responses), patch('core.devices.media_import.time.sleep'), self.assertRaises(RuntimeError):
                self.files.upload(self.device, self.source, PHOTO_IMPORT_ROOT)


class HdcTransferTests(unittest.TestCase):
    def test_false_host_success_and_incomplete_reports_are_rejected(self):
        for output in ('[Fail]Error opening file: permission denied', '', 'connection closed',
                       'FileTransfer finish, Size:7, File count = 0, time:1ms',
                       'FileTransfer finish, Size:2, File count = 1, time:1ms'):
            with self.subTest(output=output), self.assertRaises(RuntimeError):
                check_hdc_transfer(output, 7)
        output = 'FileTransfer finish, Size:7, File count = 1, time:1ms'
        self.assertEqual(check_hdc_transfer(output, 7), output)

    def test_actual_service_rejects_hdc_send_and_receive_failure_with_exit_zero(self):
        paths = Mock()
        paths.resolve.return_value = 'hdc'
        runner = Mock(return_value=subprocess.CompletedProcess([], 0, b'[Fail]Error opening file: denied', b''))
        service = DeviceService(paths, runner=runner)
        with tempfile.TemporaryDirectory() as temporary:
            source = Path(temporary) / 'fixture.txt'
            source.write_bytes(b'fixture')
            for operation in (lambda: service.push(DeviceRef('harmony', 'one'), source, '/device/file'),
                              lambda: service.pull(DeviceRef('harmony', 'one'), '/device/file', source)):
                with self.assertRaisesRegex(RuntimeError, 'HDC 文件传输失败'):
                    operation()

    def test_android_transfer_output_keeps_its_own_protocol(self):
        paths = Mock()
        paths.resolve.return_value = 'adb'
        runner = Mock(return_value=subprocess.CompletedProcess([], 0, b'1 file pushed', b''))
        service = DeviceService(paths, runner=runner)
        with tempfile.TemporaryDirectory() as temporary:
            source = Path(temporary) / 'fixture.txt'
            source.write_bytes(b'fixture')
            self.assertEqual(service.push(DeviceRef('android', 'one'), source, '/device/file'), '1 file pushed')


if __name__ == '__main__':
    unittest.main()
