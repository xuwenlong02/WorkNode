"""Frozen screenshot data, lossless clipboard/save, and non-destructive failures."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PyQt6.QtGui import QColor, QImage
from PyQt6.QtWidgets import QApplication, QDialog, QFileDialog

from ui.components.screenshot_dialog import ScreenshotDialog, remembered_capture_dir


class ScreenshotDialogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication(['screenshot-dialog-tests'])

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        state = tempfile.TemporaryDirectory()
        self.addCleanup(state.cleanup)
        # 隔离目录记忆存储：app_settings 在 WORKNODE_DATA_DIR 下落 ini，绝不碰真实注册表；
        # 状态目录与截图目录分开，保持「保存流程只写 capture.png」的既有断言成立
        previous = os.environ.pop('WORKNODE_DATA_DIR', None)
        def restore_data_dir():
            if previous is None:
                os.environ.pop('WORKNODE_DATA_DIR', None)
            else:
                os.environ['WORKNODE_DATA_DIR'] = previous
        self.addCleanup(restore_data_dir)
        os.environ['WORKNODE_DATA_DIR'] = state.name
        self.root = temporary.name
        self.path = Path(temporary.name) / 'capture.png'
        self.image = QImage(1080, 1920, QImage.Format.Format_RGB32)
        self.image.fill(QColor('red'))
        self.dialog = ScreenshotDialog(self.image, '测试设备', self.path)
        self.addCleanup(self.dialog.close)

    def test_preview_copy_and_save_keep_frozen_original_pixels_and_stay_open(self):
        self.dialog.show()
        self.dialog.resize(420, 360)
        self.image.fill(QColor('blue'))
        self.dialog.copy_action.trigger()
        copied = self.app.clipboard().image()
        self.assertEqual(copied.size(), self.image.size())
        self.assertEqual(copied.pixelColor(0, 0), QColor('red'))
        saved = []
        self.dialog.saved.connect(saved.append)
        with patch.object(QFileDialog, 'exec', return_value=QDialog.DialogCode.Accepted), \
                patch.object(QFileDialog, 'selectedFiles', return_value=[str(self.path)]):
            self.dialog.save_action.trigger()
        stored = QImage(str(self.path))
        self.assertEqual(stored.size(), self.image.size())
        self.assertEqual(stored.pixelColor(0, 0), QColor('red'))
        self.assertEqual(saved, [str(self.path)])
        self.assertTrue(self.dialog.isVisible())

    def test_cancel_does_not_write_and_failed_encoding_preserves_existing_file(self):
        with patch.object(QFileDialog, 'exec', return_value=QDialog.DialogCode.Rejected), \
                patch('ui.components.screenshot_dialog.QSaveFile') as output:
            self.dialog.save_image()
        output.assert_not_called()
        self.assertFalse(self.path.exists())
        self.image.save(str(self.path), 'PNG')
        original = self.path.read_bytes()
        with patch.object(QFileDialog, 'exec', return_value=QDialog.DialogCode.Accepted), \
                patch.object(QFileDialog, 'selectedFiles', return_value=[str(self.path)]), \
                patch.object(QImage, 'save', return_value=False), \
                patch('ui.components.screenshot_dialog.QMessageBox.warning') as warning:
            self.dialog.save_image()
        warning.assert_called_once()
        self.assertEqual(self.path.read_bytes(), original)
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])

    def test_invalid_image_is_rejected(self):
        with self.assertRaisesRegex(ValueError, '有效截图'):
            ScreenshotDialog(QImage(), '设备', self.path)

    def _save_through_dialog(self, dialog, target):
        with patch.object(QFileDialog, 'exec', return_value=QDialog.DialogCode.Accepted), \
                patch.object(QFileDialog, 'selectedFiles', return_value=[str(target)]):
            dialog.save_image()

    def test_save_remembers_directory_for_next_capture(self):
        self.assertEqual(remembered_capture_dir(), '')
        self.assertEqual(self.dialog._initial_picker_path(), str(self.path))
        saved_dir = Path(self.root) / 'exports'
        saved_dir.mkdir()
        target = saved_dir / 'device-20261113-101500.png'
        self._save_through_dialog(self.dialog, target)
        self.assertTrue(target.exists())
        self.assertEqual(Path(remembered_capture_dir()), saved_dir)
        # 下次截屏：默认打开上次目录，但文件名沿用本次时间戳
        fresh = Path(self.root) / 'device-20261113-102000.png'
        dialog = ScreenshotDialog(self.image, '测试设备', fresh)
        self.addCleanup(dialog.close)
        self.assertEqual(dialog._initial_picker_path(), str(saved_dir / 'device-20261113-102000.png'))

    def test_cancel_and_failed_save_keep_previous_memory(self):
        first_dir = Path(self.root) / 'first'
        first_dir.mkdir()
        self._save_through_dialog(self.dialog, first_dir / 'a.png')
        self.assertEqual(Path(remembered_capture_dir()), first_dir)
        fresh = Path(self.root) / 'device-20261113-103000.png'
        dialog = ScreenshotDialog(self.image, '测试设备', fresh)
        self.addCleanup(dialog.close)
        # 取消：记忆保持上次目录
        with patch.object(QFileDialog, 'exec', return_value=QDialog.DialogCode.Rejected):
            dialog.save_image()
        self.assertEqual(Path(remembered_capture_dir()), first_dir)
        self.assertEqual(dialog._initial_picker_path(), str(first_dir / 'device-20261113-103000.png'))
        # 保存失败（编码失败）：记忆同样保持
        failed_dir = Path(self.root) / 'failed'
        failed_dir.mkdir()
        with patch.object(QFileDialog, 'exec', return_value=QDialog.DialogCode.Accepted), \
                patch.object(QFileDialog, 'selectedFiles', return_value=[str(failed_dir / 'b.png')]), \
                patch.object(QImage, 'save', return_value=False), \
                patch('ui.components.screenshot_dialog.QMessageBox.warning'):
            dialog.save_image()
        self.assertEqual(Path(remembered_capture_dir()), first_dir)
        # 成功保存到新目录后记忆更新
        self._save_through_dialog(dialog, failed_dir / 'b.png')
        self.assertEqual(Path(remembered_capture_dir()), failed_dir)

    def test_remembered_directory_that_disappears_is_ignored(self):
        gone = Path(self.root) / 'gone'
        gone.mkdir()
        self._save_through_dialog(self.dialog, gone / 'c.png')
        self.assertEqual(Path(remembered_capture_dir()), gone)
        shutil.rmtree(gone)
        self.assertEqual(remembered_capture_dir(), '')
        fresh = Path(self.root) / 'device-20261113-104000.png'
        dialog = ScreenshotDialog(self.image, '测试设备', fresh)
        self.addCleanup(dialog.close)
        self.assertEqual(dialog._initial_picker_path(), str(fresh))


if __name__ == '__main__':
    unittest.main()
