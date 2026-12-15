"""Optional executable overrides shared by device and profiling services."""
from ui.i18n import tr
from ui.widgets.qt import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
                             QPushButton, QDialogButtonBox, QFileDialog, QMessageBox, QScrollArea, QWidget)
from PyQt6.QtCore import QTimer


class DeviceToolsDialog(QDialog):
    LABELS = {'adb': 'Android ADB', 'hdc': 'HarmonyOS HDC', 'scrcpy': 'Android scrcpy',
              'deveco_home': 'DevEco Studio 安装目录', 'java': 'Java',
              'trace_processor': 'Perfetto Trace Processor CLI', 'trace_streamer': 'Harmony Trace Streamer',
              'hiperf': 'Hiperf 主机分析器（可选）'}

    def __init__(self, paths, parent=None):
        super().__init__(parent)
        self.paths = paths
        self.setWindowTitle(tr('自动发现设备与性能工具'))
        self.resize(800, 650)
        layout = QVBoxLayout(self)
        note = QLabel(tr('自动读取最新系统环境变量、PATH、SDK 和已安装工具。下方可查看发现结果，备用路径仅在自动发现失败时使用。'))
        note.setWordWrap(True)
        layout.addWidget(note)
        discover = QPushButton(tr('重新从系统环境变量发现'))
        discover.clicked.connect(self.discover)
        layout.addWidget(discover)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        fields_layout = QVBoxLayout(content)
        scroll.setWidget(content)
        layout.addWidget(scroll, 1)
        self.fields = {}
        self.detected = {}
        self._pending = []
        self._timer = QTimer(self)
        self._timer.setInterval(10)
        self._timer.timeout.connect(self._discover_next)
        self._closed = False
        self._generation = 0
        self.finished.connect(self._finish)
        values = paths.overrides()
        for key, label in self.LABELS.items():
            fields_layout.addWidget(QLabel(label))
            found = QLabel(tr('正在自动发现…'))
            found.setWordWrap(True)
            fields_layout.addWidget(found)
            self.detected[key] = found
            row = QHBoxLayout()
            edit = QLineEdit(values.get(key, ''))
            edit.setPlaceholderText(tr('备用路径（通常无需填写）'))
            browse = QPushButton(tr('浏览…'))
            browse.clicked.connect(lambda _=False, k=key: self._browse(k))
            row.addWidget(edit, 1)
            row.addWidget(browse)
            fields_layout.addLayout(row)
            self.fields[key] = edit
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self._save)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.discover()

    def discover(self):
        self._generation += 1
        self._pending = list(self.LABELS)
        self._timer.start()

    def _discover_next(self):
        if self._closed or not self._pending:
            self._timer.stop()
            return
        key = self._pending.pop(0)
        try:
            value = self.paths.resolve(key)
        except RuntimeError as exc:
            value = str(exc)
        self.detected[key].setText(value)
        if not self._pending:
            self._timer.stop()

    def _finish(self, _result):
        self._closed = True
        self._timer.stop()

    def _browse(self, key):
        if key == 'deveco_home':
            selected = QFileDialog.getExistingDirectory(self, self.LABELS[key], self.fields[key].text())
        else:
            selected, _ = QFileDialog.getOpenFileName(self, self.LABELS[key], self.fields[key].text())
        if selected:
            self.fields[key].setText(selected)

    def _save(self):
        try:
            self.paths.save({key: field.text() for key, field in self.fields.items()})
        except (ValueError, OSError) as exc:
            QMessageBox.warning(self, tr('无法保存工具路径'), str(exc))
            return
        self.accept()
