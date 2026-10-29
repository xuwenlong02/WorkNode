"""Restricted-parent navigation is not a privilege grant or a fake filesystem read."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock

from core.devices import DeviceRef
from core.devices.files import DeviceFile, DeviceFiles


DENIED = '设备端命令失败（1）：没有权限浏览该目录'


def bulk(records, more=False, status=0):
    names = b''.join(path.encode('utf-8') + b'\0' for path, meta in records)
    metadata = ''.join(meta + '\n' for path, meta in records).encode('ascii')
    data = b'WNFILES2\0' + str(len(records)).encode() + b'\0' + str(int(more)).encode() + b'\0'
    data += names + metadata + b'\0' + str(status).encode() + b'\0'
    return data.hex(' ')


class FileAccessTests(unittest.TestCase):
    def setUp(self):
        self.service = Mock()
        self.files = DeviceFiles(self.service)
        self.device = DeviceRef('harmony', 'navigation')

    def test_denied_data_parent_exposes_only_the_deveco_navigation_paths(self):
        self.service.shell.side_effect = RuntimeError(DENIED)
        result = self.files.list(self.device, '/data')
        self.assertTrue(result['navigation'])
        self.assertEqual([e.path for e in result['entries']], ['/data/app', '/data/local', '/data/log'])
        self.assertTrue(all(e.virtual for e in result['entries']))
        self.assertIn('实际权限', result['notice'])
        self.assertEqual(self.service.shell.call_count, 1)

    def test_navigation_reaches_real_tmp_without_claiming_its_permissions(self):
        self.service.shell.side_effect = [RuntimeError(DENIED), bulk([('/data/local/tmp/file.txt', '81a4 5 1700000000 -rw-r--r--')])]
        result = self.files.list(self.device, '/data/local')
        child = result['entries'][0]
        self.assertEqual(child.path, '/data/local/tmp')
        self.assertFalse(child.virtual)
        listing = self.files.list(self.device, child.path)
        self.assertNotIn('navigation', listing)
        self.assertEqual(listing['entries'][0].name, 'file.txt')

    def test_application_names_are_queried_only_when_the_application_base_is_opened(self):
        self.service.shell.side_effect = [RuntimeError(DENIED), 'ID: 3\n\tcom.example.debug\nnot a package\n../../escape\ncom.example.debug\norg.example.application\n']
        result = self.files.list(self.device, '/data/app/el2/100/base')
        self.assertTrue(result['navigation'])
        self.assertEqual([e.name for e in result['entries']], ['com.example.debug', 'org.example.application'])
        self.assertEqual(self.service.shell.call_args.args[1], ['bm', 'dump', '-a'])
        self.assertFalse(any(e.virtual for e in result['entries']))

    def test_accessible_parent_returns_real_entries_instead_of_synthetic_paths(self):
        self.service.shell.return_value = bulk([('/data/actual', '41ed 4096 1700000000 drwxr-xr-x')])
        result = self.files.list(self.device, '/data')
        self.assertEqual([e.name for e in result['entries']], ['actual'])
        self.assertNotIn('navigation', result)

    def test_network_cancellation_or_local_tool_permission_failure_is_never_hidden(self):
        for message in ('设备命令超时', '设备操作已取消', '设备端命令没有返回完整退出状态', '无法运行 hdc：Permission denied'):
            with self.subTest(message=message):
                self.service.shell.side_effect = RuntimeError(message)
                with self.assertRaisesRegex(RuntimeError, message):
                    self.files.list(self.device, '/data')

    def test_android_and_unknown_protected_paths_do_not_get_harmony_navigation(self):
        self.service.shell.side_effect = RuntimeError(DENIED)
        for device, path in [(DeviceRef('android', 'one'), '/data'), (self.device, '/data/private'), (self.device, '/data/storage/el2/base')]:
            with self.subTest(path=path, platform=device.platform):
                with self.assertRaises(RuntimeError):
                    self.files.list(device, path)

    def test_favorite_stat_can_resolve_a_navigation_parent_but_not_a_denied_leaf(self):
        self.service.shell.side_effect = RuntimeError('设备端命令失败（1）：文件不存在或不可访问')
        entry = self.files.stat(self.device, '/data')
        self.assertTrue(entry.virtual)
        self.assertEqual(entry.kind, 'directory')
        with self.assertRaises(RuntimeError):
            self.files.stat(self.device, '/data/local/tmp')

    def test_navigation_cannot_be_deleted_or_downloaded_as_an_actual_directory(self):
        entry = DeviceFile('data', '/data', 'directory', None, None, virtual=True)
        with self.assertRaisesRegex(ValueError, '导航目录'):
            self.files.delete(self.device, entry)
        self.service.shell.assert_not_called()
        self.service.shell.side_effect = RuntimeError(DENIED)
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / 'data'
            with self.assertRaisesRegex(PermissionError, '仅提供导航'):
                self.files.download_directory(self.device, '/data', target)
            self.assertFalse(target.exists())

    def test_bulk_listing_preserves_unicode_newlines_quotes_links_and_truncation(self):
        name = "中文 ; ' $()\nfile.txt"
        self.service.shell.return_value = bulk([
            ('/tmp/' + name, '81a4 42 1700000000 -rw-r--r--'),
            ('/tmp/folder', '41ed 4096 1700000001 drwxr-xr-x'),
            ('/tmp/link', 'a1ff 10 1700000002 lrwxrwxrwx')], more=True)
        result = self.files.list(self.device, '/tmp')
        self.assertTrue(result['truncated'])
        self.assertEqual(result['entries'][0].name, 'folder')
        file = next(e for e in result['entries'] if e.kind == 'file')
        self.assertEqual(file.name, name)
        self.assertEqual(file.size, 42)
        self.assertEqual(file.permissions, '-rw-r--r--')
        self.assertEqual(next(e for e in result['entries'] if e.kind == 'link').path, '/tmp/link')

    def test_empty_bulk_listing_is_distinct_from_an_error(self):
        self.service.shell.return_value = bulk([])
        self.assertEqual(self.files.list(self.device, '/')['entries'], [])
        self.service.shell.return_value = bulk([], status=1)
        with self.assertRaisesRegex(RuntimeError, '属性读取失败'):
            self.files.list(self.device, '/')

    def test_bad_batch_metadata_cannot_be_assigned_to_the_wrong_file(self):
        variants = [
            bulk([('/tmp/a', '81a4 42 1700000000 -rw-r--r--')], status=1),
            bulk([('/outside/a', '81a4 42 1700000000 -rw-r--r--')]),
            bulk([('/tmp/../a', '81a4 42 1700000000 -rw-r--r--')]),
            bulk([('/tmp/a', '81a4 -42 1700000000 -rw-r--r--')]),
            bulk([('/tmp/a', '81a4 42 1700000000 -rw-r--r--'), ('/tmp/a', '81a4 42 1700000000 -rw-r--r--')])]
        for output in variants:
            with self.subTest(output=output[:40]):
                self.service.shell.return_value = output
                with self.assertRaises(RuntimeError):
                    self.files.list(self.device, '/tmp')
