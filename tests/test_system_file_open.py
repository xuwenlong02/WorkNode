"""Windows association dispatch and native app-choice wiring without launching apps."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from utils.system_file_open import open_local_file, _windows_open_with


class SystemFileOpenTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.path = Path(temporary.name) / '中文 报表 # & % 1.pdf'
        self.path.write_bytes(b'fixture')

    def test_windows_uses_associated_app_and_literal_unicode_path(self):
        with patch('utils.system_file_open.sys.platform', 'win32'), \
                patch('utils.system_file_open.os.startfile', create=True) as start, \
                patch('utils.system_file_open._windows_open_with') as choose:
            self.assertTrue(open_local_file(self.path))
        start.assert_called_once_with(str(self.path.resolve()), 'open')
        choose.assert_not_called()

    def test_missing_association_opens_native_picker_and_cancel_is_reported(self):
        error = OSError('No associated application')
        error.winerror = 1155
        for accepted in (True, False):
            with self.subTest(accepted=accepted), patch('utils.system_file_open.sys.platform', 'win32'), \
                    patch('utils.system_file_open.os.startfile', side_effect=error, create=True), \
                    patch('utils.system_file_open._windows_open_with', return_value=accepted) as choose:
                self.assertEqual(open_local_file(self.path), accepted)
                choose.assert_called_once_with(self.path.resolve())

    def test_explicit_open_with_always_chooses_app_even_when_a_default_exists(self):
        for accepted in (True, False):
            with self.subTest(accepted=accepted), patch('utils.system_file_open.sys.platform', 'win32'), \
                    patch('utils.system_file_open.os.startfile', create=True) as start, \
                    patch('utils.system_file_open._windows_open_with', return_value=accepted) as choose:
                self.assertEqual(open_local_file(self.path, choose_app=True), accepted)
                choose.assert_called_once_with(self.path.resolve())
                start.assert_not_called()

    def test_permission_errors_do_not_show_an_unrelated_app_picker(self):
        error = OSError('Access denied')
        error.winerror = 5
        with patch('utils.system_file_open.sys.platform', 'win32'), \
                patch('utils.system_file_open.os.startfile', side_effect=error, create=True), \
                patch('utils.system_file_open._windows_open_with') as choose:
            with self.assertRaisesRegex(OSError, 'Access denied'):
                open_local_file(self.path)
        choose.assert_not_called()

    def test_missing_file_is_rejected_before_invoking_the_os(self):
        with patch('utils.system_file_open.os.startfile', create=True) as start:
            with self.assertRaises(FileNotFoundError):
                open_local_file(self.path.with_name('missing.pdf'))
        start.assert_not_called()

    def test_native_picker_gets_unicode_file_and_execute_flag_without_shell_parsing(self):
        def show(parent, pointer):
            self.assertIsNone(parent)
            self.assertEqual(pointer._obj.file, str(self.path))
            self.assertIsNone(pointer._obj.file_class)
            self.assertEqual(pointer._obj.flags, 4)
            return 0
        shell = Mock()
        shell.SHOpenWithDialog.side_effect = show
        with patch('utils.system_file_open.ctypes.WinDLL', return_value=shell, create=True):
            self.assertTrue(_windows_open_with(self.path))

    def test_native_picker_cancel_and_failure_hresult_are_distinct(self):
        shell = Mock()
        with patch('utils.system_file_open.ctypes.WinDLL', return_value=shell, create=True):
            shell.SHOpenWithDialog.return_value = -2147023673  # 0x800704C7
            self.assertFalse(_windows_open_with(self.path))
            shell.SHOpenWithDialog.return_value = -2147467259  # E_FAIL
            with self.assertRaisesRegex(OSError, '80004005'):
                _windows_open_with(self.path)


if __name__ == '__main__':
    unittest.main()
