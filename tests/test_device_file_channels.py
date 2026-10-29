"""Debug mount and media contracts, including actual HDC argument placement."""
import base64
from pathlib import Path
import re
import shlex
import subprocess
import tempfile
import unittest
from unittest.mock import Mock

from core.devices import DeviceRef, DeviceService
from core.devices.files import DeviceFiles, DeviceFile
from core.devices.media_files import list_media
from core.devices.sandbox_files import SandboxFileService
from tests.test_device_file_access import bulk, DENIED


class SandboxTests(unittest.TestCase):
    def setUp(self):
        self.device = DeviceRef('harmony', 'sandbox-device')
        self.bundle = 'com.example.debug'
        self.base = Mock()

    def decode(self, args):
        payload = re.search(r'printf %s ([A-Za-z0-9+/=]+)\|', args[2])[1]
        return shlex.split(base64.b64decode(payload).decode('utf-8'))

    def test_bundle_option_is_a_separate_host_argument_and_remote_exit_is_checked(self):
        paths = Mock()
        paths.resolve.return_value = 'hdc'
        def run(argv, **_):
            marker = re.search(r'__WORKNODE_EXIT_[0-9a-f]+__', argv[-1])[0]
            return subprocess.CompletedProcess(argv, 0, ('sandbox denied\n' + marker + '7\n').encode(), b'')
        runner = Mock(side_effect=run)
        service = DeviceService(paths, runner=runner)
        with self.assertRaisesRegex(RuntimeError, 'sandbox denied'):
            service.shell(self.device, ['pwd'], bundle=self.bundle)
        self.assertEqual(runner.call_args.args[0][:6], ['hdc', '-t', self.device.serial, 'shell', '-b', self.bundle])
        with tempfile.TemporaryDirectory() as temporary:
            source = Path(temporary) / 'source.txt'
            source.write_bytes(b'hello')
            runner.return_value = subprocess.CompletedProcess([], 0, b'FileTransfer finish, Size:5, File count = 1, time:1ms rate:5kB/s', b'')
            runner.side_effect = None
            service.push(self.device, source, './data/file', bundle=self.bundle)
            self.assertEqual(runner.call_args.args[0][3:7], ['file', 'send', '-b', self.bundle])
            service.pull(self.device, './data/file', Path(temporary) / 'saved', bundle=self.bundle)
            self.assertEqual(runner.call_args.args[0][3:7], ['file', 'recv', '-b', self.bundle])

    def test_sandbox_argv_encoding_retains_unicode_and_shell_punctuation_inside_mount(self):
        service = SandboxFileService(self.base, self.bundle)
        name = "/data/storage/el2/base/中文 ; ' $().txt"
        service.shell(self.device, ['stat', '-c', '%s %Y %A', name])
        self.assertEqual(self.decode(self.base.shell.call_args.args[1]), ['stat', '-c', '%s %Y %A', '.' + name])
        self.assertEqual(self.base.shell.call_args.kwargs['bundle'], self.bundle)
        self.assertNotIn('中文', self.base.shell.call_args.args[1][2])

    def test_bundle_validation_cannot_inject_host_or_shell_options(self):
        for bundle in ('com.example;id', '../escape', '-b', '', 'com.example\nother'):
            with self.subTest(bundle=bundle), self.assertRaises(ValueError):
                SandboxFileService(self.base, bundle).shell(self.device, ['pwd'])
        with self.assertRaises(ValueError):
            SandboxFileService(self.base, self.bundle).shell(DeviceRef('android', 'one'), ['pwd'])
        self.base.shell.assert_not_called()

    def test_relative_batch_records_are_mapped_to_display_paths_without_global_navigation(self):
        files = DeviceFiles(self.base, self.bundle)
        self.base.shell.return_value = bulk([('./data/storage/el2/base/file.txt', '81a4 5 1700000000 -rw-r--r--')])
        result = files.list(self.device, '/data/storage/el2/base')
        self.assertEqual(result['entries'][0].path, '/data/storage/el2/base/file.txt')
        self.base.shell.side_effect = RuntimeError(DENIED)
        result = files.list(self.device, '/data/storage/el2')
        self.assertEqual([e.name for e in result['entries']], ['base', 'cloud', 'database'])
        with self.assertRaises(RuntimeError):
            files.list(self.device, '/data/app')

    def test_debug_mount_that_rejects_rename_can_still_upload_and_detect_partial_transfer(self):
        files = DeviceFiles(self.base, self.bundle)
        def shell(device, args, **_):
            decoded = self.decode(args)
            if decoded[0] == 'mv':
                raise RuntimeError('rename denied by debug mount')
            return ''
        self.base.shell.side_effect = shell
        files.new_file = Mock()
        files.stat = Mock(return_value=DeviceFile('file', '/data/file', 'file', 5, None))
        with tempfile.TemporaryDirectory() as temporary:
            source = Path(temporary) / 'file'
            source.write_bytes(b'hello')
            files.upload(self.device, source, '/data')
            files.new_file.assert_called_once_with(self.device, '/data', 'file')
            self.base.push.assert_called_once_with(self.device, source, './data/file', timeout=120, bundle=self.bundle)
            files.new_file.reset_mock()
            files.upload(self.device, source, '/data', overwrite=True)
            files.new_file.assert_not_called()
            files.stat.return_value = DeviceFile('file', '/data/file', 'file', 1, None)
            with self.assertRaisesRegex(RuntimeError, '不完整文件'):
                files.upload(self.device, source, '/data', overwrite=True)

    def test_debug_list_is_filtered_and_unsupported_devices_are_not_silently_empty(self):
        files = DeviceFiles(self.base)
        self.base.shell.return_value = 'ID: 2\ncom.example.debug\n../../other\nheader: value\n'
        self.assertEqual(files.debug_apps(self.device), ['com.example.debug'])
        self.base.shell.return_value = 'error: unknown option -g'
        with self.assertRaisesRegex(RuntimeError, '不支持查询'):
            files.debug_apps(self.device)

    def test_sandbox_new_name_collision_does_not_start_direct_transfer(self):
        files = DeviceFiles(self.base, self.bundle)
        files.new_file = Mock(side_effect=RuntimeError('设备端命令失败（1）：名称已存在，未覆盖'))
        with tempfile.TemporaryDirectory() as temporary:
            source = Path(temporary) / 'file.txt'
            source.write_bytes(b'new')
            with self.assertRaises(FileExistsError):
                files.upload(self.device, source, '/data/storage/el2/base')
        self.base.push.assert_not_called()


class MediaTests(unittest.TestCase):
    def setUp(self):
        self.service = Mock()
        self.device = DeviceRef('harmony', 'media-device')
        self.root = '/storage/media/100/local/files/Photo'
        self.files = DeviceFiles(self.service)

    def test_media_listing_preserves_spaces_and_marks_entries_read_only(self):
        self.service.shell.return_value = ('drwxrwx--x 2 user group 3440 2026-10-08 16:28 16\n'
            '-rw-rw---- 1 user group 42 2026-10-08 16:28:12  中文 空格.jpg \n')
        result = self.files.list(self.device, self.root)
        self.assertTrue(result['read_only'])
        self.assertEqual(result['entries'][0].kind, 'directory')
        self.assertEqual(result['entries'][1].name, ' 中文 空格.jpg ')
        self.assertTrue(all(e.read_only for e in result['entries']))
        self.assertEqual(self.service.shell.call_args.args[1], ['mediatool', 'ls', '-l', self.root])

    def test_partial_or_unrecognized_media_output_is_not_success(self):
        for output in ('[FAIL] path invalid', '-rw-rw---- 1 user group 5 2026-10-08 16:28 a\nb.jpg',
                       '-rw-rw---- 1 user group 5 2026-10-08 16:28 ../escape'):
            self.service.shell.return_value = output
            with self.subTest(output=output), self.assertRaises(RuntimeError):
                self.files.list(self.device, self.root)

    def test_media_alias_keeps_the_directory_listing_within_its_limit(self):
        parent = '/storage/media/100/local/files'
        self.service.shell.return_value = bulk([(parent + '/Docs', '41ed 4096 1700000000 drwxr-xr-x')])
        result = self.files.list(self.device, parent, limit=1)
        self.assertEqual(len(result['entries']), 1)
        self.assertTrue(result['truncated'])

    def test_photo_root_is_exposed_alongside_docs_and_downloads_do_not_mutate_library(self):
        self.service.shell.side_effect = RuntimeError(DENIED)
        listing = self.files.list(self.device, '/storage/media/100/local/files')
        self.assertEqual([e.name for e in listing['entries']], ['Docs', 'Photo'])
        self.assertTrue(listing['entries'][1].read_only)
        self.service.shell.reset_mock()
        self.service.shell.side_effect = None
        self.service.pull.side_effect = lambda device, remote, local: Path(local).write_bytes(b'fixture image')
        with tempfile.TemporaryDirectory() as temporary:
            destination = Path(temporary) / 'image.jpg'
            self.files.download(self.device, self.root + '/16/image.jpg', destination)
            self.assertEqual(destination.read_bytes(), b'fixture image')
        calls = [c.args[1] for c in self.service.shell.call_args_list]
        self.assertTrue(any(c[:2] == ['mediatool', 'recv'] for c in calls))
        receive = next(c for c in calls if c[:2] == ['mediatool', 'recv'])
        self.assertTrue(receive[-1].endswith('/asset.jpg'))
        cleanup = calls[-1]
        self.assertEqual(cleanup[:3], ['rm', '-rf', '--'])
        self.assertTrue(cleanup[-1].startswith('/data/local/tmp/worknode-media-'))
        self.assertFalse(any(c[:2] == ['mediatool', 'delete'] for c in calls))

    def test_read_only_media_rejects_mutation_before_any_device_command(self):
        for operation in (lambda: self.files.mkdir(self.device, self.root, 'folder'),
                          lambda: self.files.new_file(self.device, self.root, 'file'),
                          lambda: self.files.delete(self.device, DeviceFile('image', self.root + '/image', 'file', 5, None))):
            with self.assertRaisesRegex(ValueError, '媒体服务'):
                operation()
        self.service.shell.assert_not_called()

    def test_media_failure_cleans_owned_copy_without_publishing_a_download(self):
        def shell(device, args, **_):
            if args[:2] == ['mediatool', 'recv']:
                raise RuntimeError('device disconnected')
            return ''
        self.service.shell.side_effect = shell
        with tempfile.TemporaryDirectory() as temporary:
            destination = Path(temporary) / 'image'
            with self.assertRaisesRegex(RuntimeError, 'disconnected'):
                self.files.download(self.device, self.root + '/image', destination)
            self.assertFalse(destination.exists())
        self.assertEqual(self.service.shell.call_args.args[1][:3], ['rm', '-rf', '--'])


if __name__ == '__main__':
    unittest.main()
