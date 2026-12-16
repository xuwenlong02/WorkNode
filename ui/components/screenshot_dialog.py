"""A frozen screenshot preview; viewing never changes the saved/copied resolution."""
from ui.i18n import tr
from pathlib import Path

from PyQt6.QtCore import QIODevice, QSaveFile, Qt, pyqtSignal
from PyQt6.QtGui import QAction, QKeySequence, QPixmap
from ui.widgets.qt import (QApplication, QDialog, QDialogButtonBox, QFileDialog,
                            QLabel, QMenu, QMessageBox, QSizePolicy, QVBoxLayout)

from ui.settings_store import app_settings

# 截图保存目录记忆（跨对话框、跨会话；主程序与独立投屏进程共享同一存储）：
# 保存成功 → 记住所选目录，下次截屏的保存对话框默认打开该目录（文件名仍用新时间戳）；
# 取消或保存失败 → 记忆保持不变。
_CAPTURE_SETTINGS_NAME = 'DeviceCapture'
_LAST_SAVE_DIR_KEY = 'last_save_dir'


def _capture_settings():
    """截图目录记忆的 QSettings 存储（测试注入点）。"""
    return app_settings(_CAPTURE_SETTINGS_NAME)


def remembered_capture_dir() -> str:
    """返回上次成功保存截图的目录；没有记忆或目录已不存在时返回 ''。"""
    try:
        value = str(_capture_settings().value(_LAST_SAVE_DIR_KEY, '', type=str) or '').strip()
    except Exception:
        return ''
    return value if Path(value).is_dir() else ''


def remember_capture_dir(path: str) -> None:
    """记住一次成功保存的目录（best-effort，绝不影响保存流程）。"""
    directory = str(Path(path).absolute().parent)
    try:
        settings = _capture_settings()
        settings.setValue(_LAST_SAVE_DIR_KEY, directory)
        settings.sync()
    except Exception:
        pass


class _ImagePreview(QLabel):
    def __init__(self, image, parent):
        super().__init__(parent)
        self._original = QPixmap.fromImage(image)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
        self.setMinimumSize(240, 200)
        self.setAccessibleName(tr('截图预览'))

    def resizeEvent(self, event):
        ratio = self.devicePixelRatioF()
        pixmap = self._original.scaled(self.size() * ratio, Qt.AspectRatioMode.KeepAspectRatio,
                                       Qt.TransformationMode.SmoothTransformation)
        pixmap.setDevicePixelRatio(ratio)
        self.setPixmap(pixmap)
        super().resizeEvent(event)


class ScreenshotDialog(QDialog):
    saved = pyqtSignal(str)

    def __init__(self, image, device_label, initial_path, parent=None):
        super().__init__(parent)
        if image.isNull():
            raise ValueError('设备未返回有效截图')
        self.image = image.copy()
        self._save_path = str(initial_path)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.setWindowTitle(tr('设备截图'))
        available = self.screen().availableGeometry()
        self.resize(min(820, available.width() - 60), min(720, available.height() - 60))
        layout = QVBoxLayout(self)
        identity = QLabel(f'{device_label} · {self.image.width()} × {self.image.height()}')
        identity.setTextFormat(Qt.TextFormat.PlainText)
        identity.setWordWrap(True)
        layout.addWidget(identity)
        self.preview = _ImagePreview(self.image, self)
        layout.addWidget(self.preview, 1)
        self.status = QLabel(tr('预览自动适应窗口；保存和复制均使用原始分辨率。'))
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.copy_action = QAction(tr('复制图片'), self)
        self.copy_action.setShortcut(QKeySequence.StandardKey.Copy)
        self.copy_action.triggered.connect(self.copy_image)
        self.save_action = QAction(tr('保存图片…'), self)
        self.save_action.setShortcut(QKeySequence.StandardKey.Save)
        self.save_action.triggered.connect(self.save_image)
        self.addActions([self.copy_action, self.save_action])
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.button(QDialogButtonBox.StandardButton.Close).setText(tr('关闭'))
        buttons.addButton(tr('保存图片…'), QDialogButtonBox.ButtonRole.ActionRole).clicked.connect(self.save_image)
        buttons.addButton(tr('复制图片'), QDialogButtonBox.ButtonRole.ActionRole).clicked.connect(self.copy_image)
        buttons.rejected.connect(self.close)
        layout.addWidget(buttons)

    def copy_image(self):
        QApplication.clipboard().setImage(self.image)
        self.status.setText(tr('图片已复制，可粘贴到聊天、文档或图片编辑器。'))

    def _initial_picker_path(self) -> str:
        """保存对话框的起始路径：优先上次成功保存的目录 + 当前默认文件名。"""
        remembered = remembered_capture_dir()
        if remembered:
            name = Path(self._save_path).name if self._save_path else ''
            return str(Path(remembered) / name) if name else remembered
        return self._save_path

    def save_image(self):
        picker = QFileDialog(self, '保存设备截图', self._initial_picker_path(), 'PNG (*.png)')
        picker.setAcceptMode(QFileDialog.AcceptMode.AcceptSave)
        picker.setDefaultSuffix('png')
        if picker.exec() != QDialog.DialogCode.Accepted:
            picker.deleteLater()
            return
        path = picker.selectedFiles()[0]
        picker.deleteLater()
        output = QSaveFile(path)
        if not output.open(QIODevice.OpenModeFlag.WriteOnly):
            QMessageBox.warning(self, tr('截图未保存'), output.errorString())
            return
        if not self.image.save(output, 'PNG'):
            output.cancelWriting()
            output.commit()  # Close and discard the temporary file immediately.
            QMessageBox.warning(self, tr('截图未保存'), tr('图片编码失败，请重试或选择其他目录。'))
            return
        if not output.commit():
            QMessageBox.warning(self, tr('截图未保存'), output.errorString())
            return
        self._save_path = path
        remember_capture_dir(path)
        self.status.setText('截图已保存：' + str(Path(path)))
        self.saved.emit(path)

    def contextMenuEvent(self, event):
        menu = QMenu(self)
        menu.addActions([self.copy_action, self.save_action])
        menu.exec(event.globalPos())
        menu.deleteLater()
