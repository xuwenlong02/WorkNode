"""Keep wireless connection progress and its verified outcome in the dialog."""
from ui.i18n import tr
import threading
import uuid

from PyQt6.QtCore import QSignalBlocker, pyqtSignal
from ui.widgets.combo_box import ChoiceBox
from ui.widgets.qt import (QDialog, QVBoxLayout, QLabel, QLineEdit,
                             QDialogButtonBox, QProgressBar, QPlainTextEdit, QWidget, QFormLayout)

from core.devices import get_device_service
from core.devices.connection import connect_verified, recover_hdc_connection
from core.devices.pairing import (PairingResult, pairing_code, connection_address,
                                 connect_paired, pair_device, pair_qr)
from ui.components.device_pairing_widget import DevicePairingWidget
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
        self._paired_endpoint = ''
        self.setWindowTitle(tr('连接与配对设备'))
        self.resize(560, 620)
        layout = QVBoxLayout(self)
        layout.setSpacing(8)
        layout.addWidget(QLabel(tr('设备平台')))
        self.platform = ChoiceBox()
        self.platform.addItem('HarmonyOS / OpenHarmony', 'harmony')
        self.platform.addItem('Android', 'android')
        layout.addWidget(self.platform)
        self.address = QLineEdit()
        self.address.setPlaceholderText(tr('例如 192.168.1.100:33449'))
        self.pairing = DevicePairingWidget(self.address)
        layout.addWidget(self.pairing)
        self.connect_address_row = QWidget()
        form = QFormLayout(self.connect_address_row)
        form.setContentsMargins(0, 0, 0, 0)
        self.connect_address = QLineEdit()
        self.connect_address.setPlaceholderText(tr('可留空，配对后自动发现；或填写无线调试主页的 IP:端口'))
        self.connect_address.setAccessibleName(tr('配对后的连接地址'))
        form.addRow(tr('连接地址（可选）'), self.connect_address)
        layout.addWidget(self.connect_address_row)
        if device:
            self.platform.setCurrentIndex(self.platform.findData(device.platform))
            try:
                self.address.setText(self.service.endpoint(device.serial))
            except ValueError:
                pass
        self.note = QLabel()
        self.note.setWordWrap(True)
        layout.addWidget(self.note)
        self.status = QPlainTextEdit('等待连接')
        self.status.setObjectName('deviceConnectionStatus')
        self.status.setReadOnly(True)
        self.status.setAccessibleName(tr('设备连接状态'))
        self.status.setFixedHeight(80)
        layout.addWidget(self.status)
        self.progress = QProgressBar()
        self.progress.setObjectName('deviceUploadProgress')
        self.progress.setRange(0, 0)
        self.progress.setTextVisible(False)
        self.progress.hide()
        layout.addWidget(self.progress)
        self.recovery_note = QLabel(tr('重启 HDC 会断开本机所有 HarmonyOS 连接（包括其他工具）；请先停止投屏、终端、录屏及文件传输。仅点击恢复按钮时执行。'))
        self.recovery_note.setWordWrap(True)
        layout.addWidget(self.recovery_note)
        self.buttons = QDialogButtonBox()
        self.recover_button = self.buttons.addButton(tr('重启 HDC 并重连'), QDialogButtonBox.ButtonRole.ActionRole)
        self.recover_button.setAutoDefault(False)
        self.connect_button = self.buttons.addButton(tr('连接'), QDialogButtonBox.ButtonRole.ActionRole)
        self.connect_button.setMinimumWidth(self.fontMetrics().horizontalAdvance('连接已配对设备') + 32)
        self.close_button = self.buttons.addButton(tr('关闭'), QDialogButtonBox.ButtonRole.RejectRole)
        self.connect_button.setDefault(True)
        self.connect_button.clicked.connect(lambda: self._start(False))
        self.recover_button.clicked.connect(lambda: self._start(True))
        self.buttons.rejected.connect(self.reject)
        layout.addWidget(self.buttons)
        self.address.textChanged.connect(self._edited)
        self.platform.currentIndexChanged.connect(self._edited)
        self.pairing.currentChanged.connect(self._edited)
        self.pairing.pair_address.textChanged.connect(self._edited)
        self.pairing.code.textChanged.connect(self._edited)
        self.connect_address.textChanged.connect(self._connection_edited)
        self.address.returnPressed.connect(self.connect_button.click)
        self.pairing.code.returnPressed.connect(self.connect_button.click)
        self.connect_address.returnPressed.connect(self.connect_button.click)
        self._progress.connect(self._show_progress)
        self.finished.connect(lambda _: self.shutdown())
        self._update_actions()

    @property
    def busy(self):
        return self._request is not None

    def _edited(self, *_):
        self._verified = False
        self._paired_endpoint = ''
        self._set_status('等待连接', 'idle')
        self._update_actions()

    def _connection_edited(self, *_):
        self._verified = False
        self._set_status('设备已配对，可填写连接地址后继续连接' if self._paired_endpoint else '等待配对', 'idle')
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
        self.pairing.set_platform(self.platform.currentData())
        pairing = not harmony and self.pairing.currentIndex() != 0
        self.connect_address_row.setVisible(pairing)
        self.note.setText(tr('请在设备上开启无线调试，并完成设备端授权。当前 HDC 使用地址连接。')
                          if harmony else ('配对后自动连接，连接成功后可启动投屏（Android 11+）。' if pairing else
                                           '已配对设备填写连接地址；Android 11+ 也可切换到扫码或验证码配对。'))
        self.recover_button.setVisible(harmony)
        self.recovery_note.setVisible(harmony)
        self.platform.setEnabled(not self.busy)
        self.address.setEnabled(not self.busy)
        self.pairing.tabBar().setEnabled(not self.busy)
        self.pairing.pair_address.setEnabled(not self.busy)
        self.pairing.code.setEnabled(not self.busy)
        self.connect_address.setEnabled(not self.busy)
        self.recover_button.setEnabled(not self.busy and not self._closed)
        self.connect_button.setEnabled(not self.busy and not self._closed and not self._verified)
        label = ('连接已配对设备' if self._paired_endpoint else
                 '生成二维码' if self.pairing.currentIndex() == 1 else '配对并连接') if pairing else '连接'
        self.connect_button.setText(tr('已连接') if self._verified else ('正在处理…' if self.busy else label))
        self.close_button.setText(tr('取消') if self.busy else tr('关闭'))
        self.progress.setVisible(self.busy)
        self.pairing.fit_current()
        self.layout().activate()
        self.resize(self.width(), self.sizeHint().height())

    def _show_progress(self, revision, message):
        if not self._closed and self.busy and revision == self._revision:
            self._set_status(message, 'busy')

    def _start(self, recover):
        if self.busy or self._closed or (self._verified and not recover):
            return
        if not recover and self.platform.currentData() == 'android' and self.pairing.currentIndex() != 0:
            self._start_pairing()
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

        def action(cancelled, report):
            if recover:
                return recover_hdc_connection(self.service, endpoint, self._owner, report)
            return connect_verified(self.service, platform, endpoint, report)

        self._run(action, '正在恢复本机 HDC 服务…' if recover else '正在连接：' + endpoint)

    def _start_pairing(self):
        connect_endpoint = self.connect_address.text().strip()
        try:
            if connect_endpoint:
                connect_endpoint = self.service.endpoint(connect_endpoint)
            if self._paired_endpoint:
                endpoint = self._paired_endpoint
                if connect_endpoint:
                    connection_address(self.service, endpoint, connect_endpoint)
                action = lambda cancelled, report: connect_paired(self.service, endpoint, cancelled, report, connect_endpoint)
            elif self.pairing.currentIndex() == 1:
                credentials = self.pairing.show_qr()
                action = lambda cancelled, report: pair_qr(self.service, credentials, cancelled, report, connect_endpoint=connect_endpoint)
            else:
                endpoint = self.service.endpoint(self.pairing.pair_address.text().strip())
                code = pairing_code(self.pairing.code.text())
                if connect_endpoint:
                    connection_address(self.service, endpoint, connect_endpoint)
                action = lambda cancelled, report: pair_device(self.service, endpoint, code, cancelled, report, connect_endpoint)
        except ImportError:
            self._set_status('缺少二维码组件，请更新 WorkNode 运行依赖后重试。', 'error')
            return
        except ValueError as exc:
            self._set_status('无法开始配对：' + str(exc), 'error')
            return
        self._run(action, '正在准备设备配对…' if not self._paired_endpoint else '正在连接已配对设备…')

    def _run(self, action, message):
        """One owned worker and completion path for connect, pair and HDC recovery."""
        self._revision += 1
        revision = self._revision
        request = dict(cancelled=threading.Event(), worker=None)
        self._request = request
        self._verified = False
        self._set_status(message, 'busy')
        self._update_actions()
        self.operation_started.emit()

        def report(message):
            if not request['cancelled'].is_set():
                self._progress.emit(revision, message)

        def execute():
            with self.service.operation(self._owner):
                if request['cancelled'].is_set():
                    raise RuntimeError('设备连接已取消')
                return action(request['cancelled'], report)

        def finish(device=None, error=''):
            self._request = None
            self._revision += 1  # Ignore queued progress arriving after the result.
            if not self._closed:
                if error:
                    self._set_status(error, 'error')
                    if self.pairing.currentIndex() == 1:
                        self.pairing.clear_credentials()
                else:
                    if isinstance(device, PairingResult):
                        self._paired_endpoint = device.endpoint
                        self.pairing.clear_credentials()
                        if device.device is None:
                            self._set_status(device.message + '\n可补充连接地址后继续，无需重复配对。', 'warning')
                        device = device.device
                    if device is not None:
                        with QSignalBlocker(self.address):
                            self.address.setText(device.serial)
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
            self.pairing.clear_credentials()
            if self._request:
                self._request['cancelled'].set()
                self.service.cancel_owner(self._owner)
                self.status_changed.emit('已取消设备连接；正在结束本次操作…')
        return not self.busy
