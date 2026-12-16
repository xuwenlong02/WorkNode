"""Installation instructions stay separate from the saved MCP launch configuration."""
from ui.i18n import tr
from PyQt6.QtCore import Qt
from ui.widgets.qt import QApplication, QGroupBox, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout


class McpInstallHint(QGroupBox):
    def __init__(self, parent=None):
        super().__init__('先在终端安装', parent)
        layout = QVBoxLayout(self)
        row = QHBoxLayout()
        self.command = QLineEdit()
        self.command.setObjectName('mcpInstallCommand')
        self.command.setReadOnly(True)
        row.addWidget(self.command, 1)
        self.copy_button = QPushButton(tr('复制命令'))
        self.copy_button.setAutoDefault(False)
        self.copy_button.clicked.connect(self.copy_command)
        row.addWidget(self.copy_button)
        layout.addLayout(row)
        hint = QLabel(tr('已安装可跳过。下方填写安装后提供的启动程序和参数。\nWindows 找不到程序时，可填写对应 .cmd 文件的完整路径。'))
        hint.setTextFormat(Qt.TextFormat.PlainText)
        hint.setWordWrap(True)
        hint.setObjectName('mutedText')
        layout.addWidget(hint)
        self.hide()

    def set_command(self, command):
        self.command.setText(command)
        self.command.setToolTip(command)
        self.setVisible(bool(command))

    def copy_command(self):
        QApplication.clipboard().setText(self.command.text())
