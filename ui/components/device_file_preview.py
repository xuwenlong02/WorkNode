"""Download local copies; bounded internal previews own their copies until closed."""
from pathlib import Path
import tempfile

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QImageReader, QPixmap
from PyQt6.QtWidgets import QDialog, QVBoxLayout, QLabel, QPlainTextEdit, QDialogButtonBox, QScrollArea

from core.devices.files import local_name


def fetch_copy(files, device, entry, *, external=False):
    if entry.kind != 'file':
        raise ValueError('仅能打开普通文件；符号链接请在设备终端中处理')
    if not external and entry.size is not None and entry.size > 8 * 1024 * 1024:
        raise ValueError('内部预览上限为 8 MiB，请使用“打开”交给系统应用')
    # An external app may still read/edit the file after WorkNode exits. Keep
    # successful opens in the OS temp directory; failed/stale requests clean up.
    temporary = tempfile.TemporaryDirectory(prefix='worknode-device-open-', delete=not external)
    try:
        path = Path(temporary.name) / local_name(entry.name)
        files.download(device, entry.path, path)
        if not external and path.stat().st_size > 8 * 1024 * 1024:
            raise ValueError('内部预览上限为 8 MiB，请使用“打开”交给系统应用')
        return dict(temporary=temporary, path=path)
    except Exception:
        temporary.cleanup()
        raise


class DeviceFilePreview(QDialog):
    def __init__(self, copy, device, entry, parent=None, scope=''):
        super().__init__(parent)
        self.copy = copy
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.setWindowTitle('设备文件 · ' + entry.name.replace('\n', '\\n'))
        self.resize(850, 620)
        layout = QVBoxLayout(self)
        identity = device.key + (' / ' + scope if scope else '')
        hint = '本地副本，只读；媒体文件请通过设备相册修改。' if entry.read_only else '本地副本，只读；修改设备文件请使用上传。'
        path = QLabel(identity + '\n' + entry.path + '\n' + hint)
        path.setTextFormat(Qt.TextFormat.PlainText)
        path.setWordWrap(True)
        path.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(path)
        reader = QImageReader(str(copy['path']))
        size = reader.size()
        if reader.canRead() and size.isValid() and size.width() * size.height() <= 16000000:
            reader.setScaledSize(size.scaled(1600, 1200, Qt.AspectRatioMode.KeepAspectRatio))
            image = reader.read()
        else:
            image = None
        if image is not None and not image.isNull():
            label = QLabel()
            label.setPixmap(QPixmap.fromImage(image))
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            scroll = QScrollArea()
            scroll.setWidget(label)
            scroll.setWidgetResizable(True)
            layout.addWidget(scroll, 1)
        else:
            data = copy['path'].read_bytes()
            try:
                content = data.decode('utf-8-sig')
                if '\x00' in content:
                    raise UnicodeDecodeError('utf-8', data, 0, 1, 'binary')
            except UnicodeDecodeError:
                content = '二进制或非 UTF-8 文件，显示前 32 KiB 十六进制：\n\n' + data[:32768].hex(' ', 1)
            text = QPlainTextEdit()
            text.setReadOnly(True)
            text.setPlainText(content)
            layout.addWidget(text, 1)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.close)
        layout.addWidget(buttons)
        # A preview owns precisely its download directory until it is closed.
        self.destroyed.connect(lambda: copy['temporary'].cleanup())
