"""Keep wireless connection progress and its verified outcome in the dialog."""
import threading
import uuid

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QLabel, QComboBox, QLineEdit,
                             QDialogButtonBox, QProgressBar, QPlainTextEdit)

from core.devices import get_device_service
from core.devices.connection import connect_verified, recover_hdc_connection
from utils.async_worker import run_cpu


class DeviceConnectDialog(QDialog):
    connected = pyqtSignal(object)
    status_changed = pyqtSignal(str)
    operation_started = pyqtSignal()
    operation_finished = pyqtSignal()
    _progress = pyqtSignal(int, str)

    def __init__(self, parent=None, service=None, device=None):
        super().__init__(parent)
        self.service = service or get_device_service()
        self._owner = 'device-connection-' + uuid.uuid4().hex
        self._closed = False
        self._request = None
        self._revision = 0
        self._verified = False
        self.setWindowTitle('连接网络设备')
        self.resize(540, 430)
        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        layout.addWidget(QLabel('设备平台'))
        self.platform = QComboBox()
        self.platform.addItem('HarmonyOS / OpenHarmony', 'harmony')
        self.platform.addItem('Android', 'android')
        layout.addWidget(self.platform)
        layout.addWidget(QLabel('设备地址'))
        self.address = QLineEdit()
        self.address.setPlaceholderText('例如 192.168.1.100:33449')
        layout.addWidget(self.address)
        if device:
            self.platform.setCurrentIndex(self.platform.findData(device.platform))
            try:
                self.address.setText(self.service.endpoint(device.serial))
            except ValueError:
                pass
        note = QLabel('请先在设备上开启无线调试并完成配对/授权，填写设备显示的连接端口。连接后会验证设备命令是否可用。')
        note.setWordWrap(True)
        layout.addWidget(note)
        self.status = QPlainTextEdit('等待连接')
        self.status.setObjectName('deviceConnectionStatus')
        self.status.setReadOnly(True)
        self.status.setAccessibleName('设备连接状态')
        self.status.setFixedHeight(96)
        layout.addWidget(self.status)
        self.progress = QProgressBar()
        self.progress.setObjectName('deviceUploadProgress')
        self.progress.setRange(0, 0)
        self.progress.setTextVisible(False)
        self.progress.hide()
        layout.addWidget(self.progress)
        self.recovery_note = QLabel('重启 HDC 会断开本机所有 HarmonyOS 连接（包括其他工具）；请先停止投屏、终端、录屏及文件传输。仅点击恢复按钮时执行。')
        self.recovery_note.setWordWrap(True)
        layout.addWidget(self.recovery_note)
        self.buttons = QDialogButtonBox()
        self.recover_button = self.buttons.addButton('重启 HDC 并重连', QDialogButtonBox.ButtonRole.ActionRole)
        self.recover_button.setAutoDefault(False)
        self.connect_button = self.buttons.addButton('连接', QDialogButtonBox.ButtonRole.ActionRole)
        self.close_button = self.buttons.addButton('关闭', QDialogButtonBox.ButtonRole.RejectRole)
        self.connect_button.setDefault(True)
        self.connect_button.clicked.connect(lambda: self._start(False))
        self.recover_button.clicked.connect(lambda: self._start(True))
        self.buttons.rejected.connect(self.reject)
        layout.addWidget(self.buttons)
        self.address.textChanged.connect(self._edited)
        self.platform.currentIndexChanged.connect(self._edited)
        self.address.returnPressed.connect(self.connect_button.click)
        self._progress.connect(self._show_progress)
        self.finished.connect(lambda _: self.shutdown())
        self._update_actions()

    @property
    def busy(self):
        return self._request is not None

    def _edited(self, *_):
        self._verified = False
        self._set_status('等待连接', 'idle')
        self._update_actions()

    def _set_status(self, message, state):
        self.status.setPlainText(message)
        self.status.setProperty('state', state)
        self.status.style().unpolish(self.status)
        self.status.style().polish(self.status)
        if state != 'idle':
            self.status_changed.emit(message)

    def _update_actions(self):
        harmony = self.platform.currentData() == 'harmony'
        self.recover_button.setVisible(harmony)
        self.recovery_note.setVisible(harmony)
        self.platform.setEnabled(not self.busy)
        self.address.setEnabled(not self.busy)
        self.recover_button.setEnabled(not self.busy and not self._closed)
        self.connect_button.setEnabled(not self.busy and not self._closed and not self._verified)
        self.connect_button.setText('已连接' if self._verified else ('连接中…' if self.busy else '连接'))
        self.close_button.setText('取消' if self.busy else '关闭')
        self.progress.setVisible(self.busy)

    def _show_progress(self, revision, message):
        if not self._closed and self.busy and revision == self._revision:
            self._set_status(message, 'busy')

    def _start(self, recover):
        if self.busy or self._closed or (self._verified and not recover):
            return
        try:
            endpoint = self.service.endpoint(self.address.text().strip())
        except ValueError as exc:
            self._set_status(str(exc), 'error')
            self.address.setFocus()
            return
        platform = self.platform.currentData()
        if recover and platform != 'harmony':
            return
        self._revision += 1
        revision = self._revision
        request = dict(cancelled=threading.Event(), worker=None)
        self._request = request
        self._verified = False
        self._set_status('正在恢复本机 HDC 服务…' if recover else '正在连接：' + endpoint, 'busy')
        self._update_actions()
        self.operation_started.emit()

        def report(message):
            if not request['cancelled'].is_set():
                self._progress.emit(revision, message)

        def execute():
            with self.service.operation(self._owner):
                if request['cancelled'].is_set():
                    raise RuntimeError('设备连接已取消')
                if recover:
                    return recover_hdc_connection(self.service, endpoint, self._owner, report)
                return connect_verified(self.service, platform, endpoint, report)

        def finish(device=None, error=''):
            self._request = None
            self._revision += 1  # Ignore queued progress arriving after the result.
            if not self._closed:
                if error:
                    self._set_status(error, 'error')
                else:
                    self._verified = True
                    self.connected.emit(device)
                    transport = 'HDC' if device.platform == 'harmony' else 'ADB'
                    self._set_status('已连接：' + device.serial + ' · ' + transport + ' 命令通道正常', 'success')
                self._update_actions()
            elif request['cancelled'].is_set():
                self.status_changed.emit('连接操作已取消')
            self.operation_finished.emit()

        request['worker'] = run_cpu(execute, lambda device: finish(device), lambda error: finish(error=error))

    def shutdown(self):
        if not self._closed:
            self._closed = True
            self._revision += 1
            if self._request:
                self._request['cancelled'].set()
                self.service.cancel_owner(self._owner)
                self.status_changed.emit('已取消设备连接；正在结束本次操作…')
        return not self.busy
