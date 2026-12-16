"""Full-width device file workspace with independently owned workers."""
from ui.i18n import tr
import threading
import uuid

from PyQt6.QtCore import Qt, QSignalBlocker, pyqtSignal
from ui.widgets.qt import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QSizePolicy

from core.devices import get_device_service
from utils.async_worker import run_cpu
from .device_files_panel import DeviceFilesPanel
from ui.widgets.combo_box import ChoiceBox
from .device_presence import DevicePresence, reconcile_devices, presence_notice
from .device_status import DeviceStatusLabel


class DeviceFileBrowserPage(QWidget):
    status_changed = pyqtSignal(str)

    def __init__(self, parent=None, service=None, selector_layout=None):
        super().__init__(parent)
        self.service = service or get_device_service()
        self.workspace = ''
        self._owner_id = 'device-files:' + uuid.uuid4().hex
        self._closed = False
        self._active = False
        self._discovering = False
        self._jobs = {}
        self._selector_layout = selector_layout
        layout = QVBoxLayout(self)
        self.device_selector = QWidget(self)
        selector = QHBoxLayout(self.device_selector)
        selector.setContentsMargins(0, 0, 0, 0)
        label = QLabel(tr('当前设备'))
        label.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        selector.addWidget(label)
        self.devices = ChoiceBox()
        self.devices.setAccessibleName(tr('文件浏览设备'))
        self.devices.setPlaceholderText(tr('暂无设备，请刷新'))
        self.devices.setMinimumContentsLength(24)
        self.devices.setMinimumWidth(260)
        self.devices.setMaximumWidth(420)
        label.setBuddy(self.devices)
        selector.addWidget(self.devices, 1)
        self.refresh_button = QPushButton(tr('刷新设备'))
        self.refresh_button.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.refresh_button.clicked.connect(self.refresh_devices)
        selector.addWidget(self.refresh_button)
        selector.addStretch(1)
        if selector_layout is not None:
            selector_layout.addWidget(self.device_selector)
            self.device_selector.hide()
        else:
            layout.addWidget(self.device_selector)
        self.file_browser = DeviceFilesPanel(self.service, self._submit)
        self.file_browser.setMinimumWidth(360)
        layout.addWidget(self.file_browser, 1)
        self.status = DeviceStatusLabel('选择设备浏览文件')
        self.status.changed.connect(self.status_changed)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.devices.currentIndexChanged.connect(self._selected)
        self.presence = DevicePresence(self.service, lambda fn, ok, fail: run_cpu(fn, ok, fail), self)
        self.presence.changed.connect(self._devices_changed)
        self.presence.refreshing.connect(self._discovery_busy)
        self.presence.failed.connect(self.status.setText)

    def current_device(self):
        return self.devices.currentData()

    def set_workspace(self, path):
        self.workspace = str(path or '')
        self.file_browser.set_workspace(self.workspace)
        if self._active and self.workspace:
            self._selected()

    def on_show(self):
        if self._closed:
            return
        self._active = True
        self.presence.start()
        self.device_selector.show()
        if self.devices.count():
            self._selected()
        else:
            self.refresh_devices()

    def on_leave(self):
        self._active = False
        self.presence.stop()
        if self._selector_layout is not None:
            self.device_selector.hide()

    def _submit(self, function, callback, failure=None):
        if self._closed:
            return
        token = uuid.uuid4().hex
        workspace = self.workspace
        owner = self._owner_id + ':' + (workspace or 'device-manager')
        cancelled = threading.Event()
        request = dict(workspace=workspace, owner=owner, cancelled=cancelled, worker=None)
        self._jobs[token] = request

        def execute():
            with self.service.operation(owner):
                if cancelled.is_set():
                    raise RuntimeError('文件操作已取消')
                return function()

        def success(value):
            self._jobs.pop(token, None)
            # File-panel callbacks discard stale results and dispose temp downloads,
            # including after a project switch or shutdown.
            callback(value)

        def failed(message):
            self._jobs.pop(token, None)
            if failure:
                failure(message)
            else:
                callback(dict(error=str(message)))

        try:
            worker = run_cpu(execute, success, failed)
            if token in self._jobs:
                request['worker'] = worker
        except Exception as exc:
            failed(str(exc))

    def refresh_devices(self):
        if self._closed:
            return
        self.status.setText(tr('正在发现设备…'))
        self.presence.refresh()

    def _discovery_busy(self, busy):
        self._discovering = busy
        self.refresh_button.setEnabled(not busy)

    def _devices_changed(self, discovered, errors, manual):
        previous = tuple(self.devices.itemData(i) for i in range(self.devices.count()))
        devices = reconcile_devices(previous, discovered, errors)
        selected = self.current_device()
        notice = presence_notice(previous, devices, errors)
        if devices != previous or manual:
            with QSignalBlocker(self.devices):
                self.devices.clear()
                for device in devices:
                    platform = 'HarmonyOS' if device.platform == 'harmony' else 'Android'
                    state = {'device': '已连接', 'unauthorized': '未授权', 'offline': '离线'}.get(device.state, device.state)
                    self.devices.addItem(f'{device.name or device.serial} · {platform} · {state}', device)
                    self.devices.setItemData(self.devices.count() - 1, device.serial, Qt.ItemDataRole.ToolTipRole)
                    if selected and selected.key == device.key:
                        self.devices.setCurrentIndex(self.devices.count() - 1)
                if self.devices.currentIndex() < 0 and self.devices.count():
                    self.devices.setCurrentIndex(0)
            self._selected()
        if manual:
            self.status.setText(notice or f'发现 {sum(device.state == "device" for device in devices)} 台已连接设备')
        elif notice and (devices != previous or errors != getattr(self, '_discovery_errors', {})):
            self.status.setText(notice)
        self._discovery_errors = errors

    def _selected(self, *_):
        if self._closed:
            return
        device = self.current_device()
        self.file_browser.set_device(device)
        if self._active and device and device.state == 'device':
            self.file_browser.ensure_loaded()

    def _cancel_jobs(self, workspace=None):
        owners = set()
        for request in self._jobs.values():
            if workspace is None or request['workspace'] == workspace:
                request['cancelled'].set()
                owners.add(request['owner'])
        for owner in owners:
            self.service.cancel_owner(owner)

    def close_workspace(self, path):
        path = str(path)
        self._cancel_jobs(path)
        if path == self.workspace:
            self.set_workspace('')

    def shutdown(self):
        if not self._closed:
            self._closed = True
            self.on_leave()
            self.device_selector.setEnabled(False)
            self.file_browser.shutdown()
            self._cancel_jobs()
        return self.presence.shutdown() and not self._jobs
