"""A directory override with an explicit return to automatic discovery."""
from ui.i18n import tr
from pathlib import Path

from PyQt6.QtCore import pyqtSignal
from ui.widgets.qt import QFileDialog, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget


class ToolDirectoryPicker(QWidget):
    textChanged = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        row = QHBoxLayout()
        self.edit = QLineEdit()
        self.edit.setMinimumWidth(0)
        self.edit.setPlaceholderText(tr('自动定位，无需填写'))
        self.edit.textChanged.connect(self.textChanged.emit)
        self.browse = QPushButton(tr('选择目录…'))
        self.browse.clicked.connect(self.choose_directory)
        self.reset = QPushButton(tr('恢复自动'))
        self.reset.clicked.connect(lambda: self.setText(''))
        row.addWidget(self.edit, 1)
        row.addWidget(self.browse)
        row.addWidget(self.reset)
        layout.addLayout(row)
        self.status = QLabel()
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.setDirectoryMode(True)

    def text(self):
        return self.edit.text()

    def setText(self, value):
        self.edit.setText(value)

    def setPlaceholderText(self, value):
        self.edit.setPlaceholderText(value)

    def setDirectoryMode(self, enabled):
        self.edit.setReadOnly(enabled)
        self.browse.setVisible(enabled)
        self.reset.setVisible(enabled)
        self.status.setVisible(enabled)

    def show_detection(self, result):
        path = result.get('path', '')
        self.status.setText((result.get('source', '自动定位') + '：' + path) if path
                            else result.get('error') or '未检测到；可选择安装目录。')
        self.status.setToolTip(self.status.text())

    def choose_directory(self):
        current = Path(self.text()).expanduser() if self.text() else Path.home()
        initial = current if current.is_dir() else current.parent
        directory = QFileDialog.getExistingDirectory(self, tr('选择工具安装目录'), str(initial))
        if directory:
            self.setText(directory)
