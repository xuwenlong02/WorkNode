"""Device management page; discovery and all device I/O run outside the GUI thread."""
from ui.i18n import tr
from datetime import datetime
from dataclasses import replace
from pathlib import Path
import sys
import tempfile
import threading
import time

from PyQt6.QtCore import QObject, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QImage
from ui.widgets.qt import (QWidget, QVBoxLayout, QHBoxLayout, QSplitter, QComboBox,
    QPushButton, QLabel, QPlainTextEdit, QFileDialog, QGroupBox,
    QGridLayout, QMessageBox, QTabWidget, QSizePolicy, QToolButton)

from core.devices import get_device_service
from core.devices.mirroring.models import REASON_UITEST_OCCUPIED
from core.devices.mirroring.ownership import (
    WORKNODE_EXTENSION_PREFIX, is_uitest_occupied_message, list_uitest_daemons, stop_uitest_daemons,
)
from utils.async_worker import run_cpu
from ui.components.device_tools_dialog import DeviceToolsDialog
from ui.components.device_connect_dialog import DeviceConnectDialog
from ui.components.mirror_canvas import MirrorCanvas
from ui.components.device_terminal_panel import DeviceTerminalPanel
from ui.components.mirror_interaction import MirrorInteraction
from ui.components.mirror_text_panel import MirrorTextPanel
from core.devices.recording import AndroidRecording
from ui.widgets.menu_icons import menu_icon
from ui.components.device_picker import DevicePicker
from ui.components.device_presence import DevicePresence, reconcile_devices, presence_notice
from ui.components.device_status import DeviceStatusLabel
from ui.components.screenshot_dialog import ScreenshotDialog


class _DeviceEvents(QObject):
    changed = pyqtSignal(object)
    operation = pyqtSignal(object)


#: 强制释放后自动重试的投屏在这段时间内又被占用拦下，不再连着弹第二个确认框
_UITEST_REPROMPT_SECONDS = 30


def hypium_session():
    """本进程的 hypium 会话管理器；这个进程没装载过 hypium 工具（独立投屏窗口）时是 None。

    驱动只可能存在于装载过它的进程里，所以这里不去 import——投屏窗口为一个「有没有
    连接」的判断把整套 AI 模块拉起来不值当。
    """
    module = sys.modules.get('core.ai_module.mcp.hypium_tool.driver_manager')
    return module.get_driver_manager() if module is not None else None


def free_device_uitest(service, device, daemons):
    """后台线程里执行：先让本进程的 AI 测试（hypium）让出设备，再结束设备上这些进程。

    AI 运行正在使用设备时不动手（返回给界面一句可读的原因）；独立投屏窗口是另一个
    进程，那边有没有 AI 运行这里看不到，确认框里已经提示过「正在进行的测试会被中断」。
    """
    session = hypium_session()
    if session is not None and not session.release():
        raise RuntimeError('AI 运行正在通过 hypium 使用这台设备：等它结束或先停止 AI 运行，再强制释放')
    return stop_uitest_daemons(service, device, daemons)


class DeviceMirrorPanel(QWidget):
    """Keep concurrent sessions while displaying only the selected device."""
    status_changed = pyqtSignal(str)

    def __init__(self, parent=None, service=None, manager=None, selector_layout=None):
        super().__init__(parent)
        self.service = service or get_device_service()
        self._workspace = ''
        self._closed = False
        self._generation = 0
        self._jobs = []
        self._requests = []
        self._connect_dialog = None
        self._last_connection = None
        self._connection_polling = False
        self._session = None
        self._sessions = {}
        self._owns_manager = manager is None
        self._selector_layout = selector_layout
        self._recording = None
        self._record_owner = ''
        self._record_id = ''
        self._record_session_id = ''
        self._record_device_key = ''
        self._record_stopping = False
        self._frame_lock = threading.Lock()
        self._frames = {}
        self._uitest_retried_at = 0.0
        self.events = _DeviceEvents(self)
        self.events.changed.connect(self._mirror_event)
        self.events.operation.connect(self._operation_event)
        if manager is None:
            from core.devices.mirroring import MirrorManager
            manager = MirrorManager(service=self.service)
        self.manager = manager
        self._unsubscribe = manager.subscribe(self._from_mirror)
        self._build_ui()
        self.presence = DevicePresence(self.service, lambda fn, ok, fail: run_cpu(fn, ok, fail), self)
        self.presence.changed.connect(self._devices_changed)
        self.presence.refreshing.connect(lambda busy: self.refresh_button.setEnabled(not busy))
        self.presence.failed.connect(self.status.setText)
        self.frame_timer = QTimer(self)
        self.frame_timer.setInterval(33)
        self.frame_timer.timeout.connect(self._paint_frame)
        self.frame_timer.start()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        self.device_selector = QWidget(self)
        self.device_selector.setObjectName('deviceSelector')
        selector = QHBoxLayout(self.device_selector)
        selector.setContentsMargins(0, 0, 0, 0)
        selector.setSpacing(8)
        label = QLabel(tr('当前设备'))
        label.setObjectName('deviceSelectorLabel')
        selector.addWidget(label)
        self.devices = DevicePicker()
        self.devices.setObjectName('devicePicker')
        self.devices.setAccessibleName(tr('当前投屏设备'))
        self.devices.setPlaceholderText(tr('暂无设备，请刷新'))
        self.devices.setMinimumContentsLength(24)
        self.devices.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.devices.setMinimumWidth(260)
        self.devices.setMaximumWidth(380)
        self.devices.setMinimumHeight(36)
        self.devices.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.devices.setMaxVisibleItems(10)
        self.devices.currentIndexChanged.connect(self._selected)
        label.setBuddy(self.devices)
        selector.addWidget(self.devices, 1)
        self.refresh_button = QPushButton()
        self.refresh_button.setObjectName('deviceRefresh')
        self.refresh_button.setIcon(menu_icon('refresh'))
        self.refresh_button.setToolTip(tr('刷新设备'))
        self.refresh_button.setAccessibleName(tr('刷新设备'))
        self.refresh_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.refresh_button.setFixedSize(36, 36)
        self.refresh_button.clicked.connect(self.refresh_devices)
        selector.addWidget(self.refresh_button)
        if self._selector_layout is not None:
            self._selector_layout.addWidget(self.device_selector)
            self.device_selector.hide()
        else:
            layout.addWidget(self.device_selector)
        self.project_label = QLabel(tr('当前项目：未选择；设备操作仍可使用'))
        self.project_label.setTextFormat(Qt.TextFormat.PlainText)
        self.project_label.setWordWrap(True)
        layout.addWidget(self.project_label)
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.mirror_group = QGroupBox(tr('设备投屏'))
        preview = QVBoxLayout(self.mirror_group)
        self.canvas = MirrorCanvas()
        self.canvas.input_requested.connect(self._input)
        self.interaction = MirrorInteraction(self.canvas,self)
        self.interaction.message.connect(lambda message:self.status.setText(message))
        self.input_panel = MirrorTextPanel(self.mirror_group, preview=self.canvas)
        self.input_panel.message.connect(lambda message:self.status.setText(message))
        preview.addWidget(self.input_panel, 1)
        self.mirror_status = QLabel(tr('可同时投屏多台设备；此处只显示选中的设备。'))
        self.mirror_status.setWordWrap(True)
        self.mirror_status.setTextFormat(Qt.TextFormat.PlainText)
        preview.addWidget(self.mirror_status)
        self.splitter.addWidget(self.mirror_group)
        self.controls_panel = QWidget()
        self.controls_panel.setMinimumWidth(340)
        controls_layout = QVBoxLayout(self.controls_panel)
        controls_layout.setContentsMargins(0, 0, 0, 0)
        row = QGridLayout()
        connect = QPushButton(tr('连接 / 配对设备…'))
        connect.clicked.connect(self.connect_device)
        row.addWidget(connect, 0, 0)
        self.disconnect_button = QPushButton(tr('断开网络设备'))
        self.disconnect_button.clicked.connect(self.disconnect_device)
        row.addWidget(self.disconnect_button, 0, 1)
        tools = QPushButton(tr('自动发现工具…'))
        tools.clicked.connect(self.configure_tools)
        row.addWidget(tools, 1, 0)
        self.hdc_recover_button = QPushButton(tr('HDC 恢复…'))
        self.hdc_recover_button.setToolTip(tr('打开连接弹窗，手动重启本机 HDC 服务并重新连接'))
        self.hdc_recover_button.clicked.connect(lambda: self.connect_device(recovery=True))
        row.addWidget(self.hdc_recover_button, 1, 1)
        self.uitest_release_button = QPushButton(tr('强制释放设备…'))
        self.uitest_release_button.setToolTip(
            tr('结束设备上占用 UITest 的进程（上一次 AI 测试或 DevEco 留下的 uitest、别的投屏会话），'
            '之后就能启动投屏；正在进行的 UI 测试或 DevEco 投屏会被中断'))
        self.uitest_release_button.clicked.connect(self.release_uitest)
        row.addWidget(self.uitest_release_button, 2, 0, 1, 2)
        controls_layout.addLayout(row)
        self.action_tabs = QTabWidget()
        functions = QWidget()
        functions_layout = QVBoxLayout(functions)
        grid = QGridLayout()
        self.mirror_button = QPushButton(tr('启动投屏'))
        self.mirror_button.clicked.connect(self.toggle_mirror)
        # 独立投屏窗口的工具栏同步副本（mirror_button 永远留在侧栏——被工具栏
        # 抢走会在「更多操作」网格里留一个空位，2026-11-21 用户报的空白洞）
        self.mirror_button_extra = None
        self.home = QPushButton(tr('主页'))
        self.back = QPushButton(tr('返回'))
        self.home.clicked.connect(lambda: self._input('key', {'key': 'home'}))
        self.back.clicked.connect(lambda: self._input('key', {'key': 'back'}))
        self.wake_button = QPushButton(tr('唤醒解锁'))
        self.wake_button.setToolTip(tr('手机锁屏时主页键无效：唤醒屏幕并上滑解除锁屏（无密码锁屏）；设了密码时请在手机上解锁'))
        self.wake_button.clicked.connect(self.wake_unlock)
        self.capture_button = QPushButton(tr('截屏…'))
        self.capture_button.clicked.connect(self.capture)
        self.record_button = QPushButton(tr('开始录屏…'))
        self.record_button.clicked.connect(self.toggle_recording)
        self.install_button = QPushButton(tr('安装 APK / HAP…'))
        self.install_button.clicked.connect(self.install_package)
        for index, button in enumerate((self.mirror_button, self.record_button, self.capture_button,
                                        self.install_button, self.home, self.back)):
            grid.addWidget(button, index // 2, index % 2)
        grid.addWidget(self.wake_button, 3, 0, 1, 2)
        self.hover_button = QToolButton()
        self.hover_button.setObjectName('deviceHoverMode')
        self.hover_button.setDefaultAction(self.canvas.device_hover_action)
        grid.addWidget(self.hover_button, 4, 0, 1, 2)
        functions_layout.addLayout(grid)
        self.record_status = QLabel(tr('录屏保存无声 MP4；投屏中录制设备画面，Android 也可独立录屏。'))
        self.record_status.setWordWrap(True)
        self.record_status.setTextFormat(Qt.TextFormat.PlainText)
        functions_layout.addWidget(self.record_status)
        self.read_info = QPushButton(tr('读取设备详情'))
        self.read_info.clicked.connect(self.read_details)
        functions_layout.addWidget(self.read_info)
        self.details = QPlainTextEdit()
        self.details.setReadOnly(True)
        self.details.setMaximumBlockCount(150)
        self.details.setPlaceholderText(tr('选中设备查看传输标识、连接状态和会话占用'))
        functions_layout.addWidget(self.details, 1)
        self.action_tabs.addTab(functions, tr('功能'))
        self.terminal = DeviceTerminalPanel(self.service,self)
        self.action_tabs.addTab(self.terminal, tr('终端'))
        controls_layout.addWidget(self.action_tabs, 1)
        self.splitter.addWidget(self.controls_panel)
        self.splitter.setStretchFactor(0, 1)
        self.splitter.setStretchFactor(1, 0)
        self.splitter.setSizes([840, 340])
        layout.addWidget(self.splitter, 1)
        self.status = DeviceStatusLabel('点击刷新，发现已通过 USB / HDC / ADB 连接并授权的本机设备。')
        self.status.changed.connect(self.status_changed)
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(self.status)
        self._update_actions()

    def set_workspace(self, path):
        self._workspace = str(path or '')
        self.project_label.setText('当前项目：' + (self._workspace or '未选择；设备操作仍可使用'))
        self._selected()

    def on_show(self):
        if self._closed:
            return
        self.presence.start()
        self.device_selector.show()
        self._restore_sessions()
        self.input_panel.resume()
        if not self.devices.count() and self.refresh_button.isEnabled():
            self.refresh_devices()

    def on_leave(self):
        self._connection_polling = False
        self.presence.stop()
        if self._selector_layout is not None:
            self.device_selector.hide()
        self.interaction.pause()
        self.input_panel.pause()

    def current_device(self):
        return self.devices.currentData()

    def available_devices(self):
        return tuple(self.devices.itemData(i) for i in range(self.devices.count()))

    def _live_sessions(self):
        # Ownership controls lifetime (project close), not which stream this
        # global device page can display. Prefer the manager over cached entries.
        sessions = {session.device.key:session for session in self._sessions.values()
                    if session.state not in ('stopped','failed')}
        sessions.update((session.device.key,session) for session in self.manager.sessions()
                        if session.state not in ('stopped','failed'))
        return tuple(sessions.values())

    def _restore_sessions(self):
        devices = list(self.available_devices())
        known = {device.key for device in devices}
        for session in self._live_sessions():
            if session.device.key not in known:
                devices.append(session.device)
                known.add(session.device.key)
        if len(devices) != self.devices.count():
            self._set_devices(devices)
        else:
            self._selected()

    def _device_text(self, device):
        platform = 'HarmonyOS' if device.platform == 'harmony' else 'Android'
        state = {'device':'已连接', 'unauthorized':'未授权', 'offline':'离线'}.get(device.state, device.state)
        if self._find_session(device):
            state = '投屏中'
        return f'{device.name or device.serial} · {platform} · {state}'

    def _job(self, function, callback, failure=None):
        if self._closed:
            return
        owner = self._workspace or 'device-manager'
        request = (owner, threading.Event())
        self._requests.append(request)
        def success(value):
            if not self._closed and not request[1].is_set():
                callback(value)
            if signals in self._jobs:
                self._jobs.remove(signals)
            if not self._closed:
                self._update_actions()
            if request in self._requests:
                self._requests.remove(request)
        def failed(message):
            if not self._closed and not request[1].is_set():
                self.status.setText(message)
                if failure:
                    failure()
            if signals in self._jobs:
                self._jobs.remove(signals)
            if not self._closed:
                self._update_actions()
            if request in self._requests:
                self._requests.remove(request)
        def execute():
            with self.service.operation(owner):
                if request[1].is_set():
                    raise RuntimeError('设备操作已取消')
                return function()
        signals = run_cpu(execute, success, failed)
        self._jobs.append(signals)
        self._update_actions()

    def refresh_devices(self):
        if self._closed:
            return
        self.status.setText(tr('正在发现设备…'))
        self.presence.refresh()

    def _devices_changed(self, discovered, errors, manual):
        previous = self.available_devices()
        devices = reconcile_devices(previous, discovered, errors)
        notice = presence_notice(previous, devices, errors)
        if devices != previous or manual:
            self._set_devices(devices)
        if manual:
            online = sum(device.state == 'device' for device in devices)
            self.status.setText(notice or f'发现 {online} 台已连接设备。')
        elif notice and (devices != previous or errors != getattr(self, '_discovery_errors', {})):
            self.status.setText(notice)
        self._discovery_errors = errors

    def _set_devices(self, devices):
        previous = self.available_devices()
        selected = self.current_device()
        connected = {device.key for device in devices if device.state == 'device'}
        if self._record_device_key and self._record_device_key not in connected:
            self.stop_recording()
        for key, session in tuple(self._sessions.items()):
            if key not in connected:
                self._sessions.pop(key, None)
                if session.id == self._record_session_id:
                    self.stop_recording()
                session.stop()
        for device in previous:
            if device.state == 'device' and device.key not in connected:
                self.terminal.device_disconnected(device.key)
        self.devices.blockSignals(True)
        self.devices.clear()
        for device in devices:
            self.devices.addItem(self._device_text(device), device)
            self.devices.setItemData(self.devices.count()-1, device.serial, Qt.ItemDataRole.ToolTipRole)
            if selected and selected.key == device.key:
                self.devices.setCurrentIndex(self.devices.count()-1)
        if self.devices.currentIndex() < 0 and self.devices.count():
            self.devices.setCurrentIndex(0)
        self.devices.blockSignals(False)
        self._selected()

    def _selected(self, *_):
        device = self.current_device()
        self._session = self._find_session(device)
        self.terminal.set_context(device,self._workspace)
        self.interaction.bind(self._session)
        if self._session:
            self.mirror_group.setTitle('设备投屏 · ' + device.serial)
            self.mirror_status.setText(getattr(self._session, 'message', '') or '投屏会话：' + getattr(self._session, 'state', 'starting'))
            with self._frame_lock:
                if self._session.id != self._record_session_id:
                    self._frames.pop(self._session.id,None)
            frame = getattr(self._session, 'latest_frame', None)
            if self._session.mode == 'external_window':
                self.canvas.clear('Android 投屏已在独立 scrcpy 窗口打开。请在该窗口操作设备；停止按钮会关闭本会话。')
            elif frame is not None:
                self.canvas.set_frame(frame)
            else:
                self.canvas.clear('正在等待该设备画面…')
        else:
            self.mirror_group.setTitle('设备投屏' + (' · ' + device.serial if device else ''))
            offline = bool(device and device.state != 'device')
            self.canvas.clear('设备已断开或未授权，请重新连接' if offline else
                              ('选择设备后启动投屏' if device else '请选择设备'))
            self.mirror_status.setText(tr('当前设备不可操作，请重新连接或完成授权。') if offline else
                                      tr('已启动的其他设备仍在投屏；选择设备即可切换画面。'))
        if device:
            leases = self.service.leases(device)
            text = [f'名称：{device.name}', f'传输标识：{device.serial}', f'平台：{device.platform}', f'状态：{device.state}']
            text += [f'{key}：{value}' for key, value in device.properties.items()]
            text += ['会话：' + ', '.join(f'{lease.purpose} / {lease.owner}' for lease in leases)] if leases else ['会话：空闲']
            self.details.setPlainText('\n'.join(text))
        else:
            self.details.clear()
        self._update_actions()

    def _update_actions(self):
        device = self.current_device()
        self.devices.setEnabled(bool(self.devices.count()) and not self._closed)
        self.devices.setToolTip((self._device_text(device) + '\n' + device.serial)
            if device else tr('请刷新并选择已连接的设备'))
        usable = bool(device and device.state == 'device')
        busy = bool(self._session)
        state = getattr(self._session, 'state', 'starting') if busy else ''
        text = '正在停止…' if state == 'stopping' else ('停止投屏' if busy else '启动投屏')
        enabled = (usable or busy) and state != 'stopping'
        self.mirror_button.setText(text)
        self.mirror_button.setEnabled(enabled)
        if self.mirror_button_extra is not None:
            self.mirror_button_extra.setText(text)
            self.mirror_button_extra.setEnabled(enabled)
        for button in (self.read_info, self.install_button, self.capture_button):
            button.setEnabled(usable and not self._jobs)
        embedded = bool(busy and getattr(self._session, 'mode', '') == 'embedded' and state == 'streaming')
        self.input_panel.bind(self._session if embedded else None)
        self.home.setEnabled(embedded)
        self.back.setEnabled(embedded)
        self.wake_button.setEnabled(embedded and not self._jobs)
        try:
            network = bool(device and self.service.endpoint(device.serial))
        except ValueError:
            network = False
        self.disconnect_button.setEnabled(usable and network and not busy and not self._jobs)
        self.uitest_release_button.setEnabled(
            bool(usable and device.platform == 'harmony' and not busy and not self._jobs))
        recording = self._recording is not None
        self.record_button.setText(tr('正在保存…') if self._record_stopping else ('停止录屏' if recording else '开始录屏…'))
        self.record_button.setEnabled(not self._record_stopping and (recording or
            (usable and ((device.platform == 'android' and (not busy or self._session.mode != 'embedded'))
                         or (embedded and not self.canvas.image.isNull())))))
        self.record_button.setToolTip(tr('停止当前录屏') if recording else tr('保存当前选中设备的无声 MP4'))
        self.disconnect_button.setEnabled(self.disconnect_button.isEnabled() and not recording)
        for index, reference in enumerate(self.available_devices()):
            self.devices.setItemText(index, self._device_text(reference))

    def _find_session(self, device):
        if device is None or device.state != 'device':
            return None
        for session in self._live_sessions():
            if session.device.key == device.key:
                self._sessions[device.key] = session
                return session
        return None

    def configure_tools(self):
        if DeviceToolsDialog(self.service.paths, self).exec():
            self.refresh_devices()

    def connect_device(self, recovery=False):
        if self._closed:
            return
        if self._connect_dialog and self._connect_dialog.busy:
            self.status.setText(tr('正在取消上次连接，请稍候…'))
            return
        device = self.current_device() or self._last_connection
        if recovery and (device is None or device.platform != 'harmony'):
            device = next((current for current in (self._last_connection, *self.available_devices())
                           if current and current.platform == 'harmony'), None)
        dialog = DeviceConnectDialog(self, service=self.service, device=device)
        self._connect_dialog = dialog
        dialog.status_changed.connect(self.status.setText)
        dialog.connected.connect(self._connection_changed)
        dialog.operation_started.connect(self._connection_started)
        dialog.operation_finished.connect(self._connection_finished)
        if recovery:
            dialog.recover_button.setFocus()
        dialog.exec()
        try:
            from core.devices import DeviceRef
            endpoint = self.service.endpoint(dialog.address.text().strip())
            self._last_connection = DeviceRef(dialog.platform.currentData(), endpoint)
        except ValueError:
            pass

    def _connection_started(self):
        self._connection_polling = self.presence.timer.isActive()
        self.presence.suspend()

    def _connection_finished(self):
        if not self._closed:
            self.presence.invalidate()
            self.presence.resume()
            if self._connection_polling:
                self.presence.start()
            self.presence.refresh(False)

    def _connection_changed(self, device):
        self.presence.invalidate()
        devices = list(self.available_devices())
        index = next((i for i, current in enumerate(devices) if current.key == device.key), len(devices))
        if index == len(devices):
            devices.append(device)
        else:
            device = replace(devices[index], state='device')
            devices[index] = device
        self._set_devices(devices)
        self.devices.setCurrentIndex(index)

    def disconnect_device(self):
        device = self.current_device()
        if device and device.state == 'device':
            owner = self._workspace or 'device-manager'
            self.presence.invalidate()
            self.status.setText('正在断开设备：' + device.serial)
            def disconnected(_message):
                self.presence.invalidate()
                self._set_devices(tuple(replace(current, state='offline') if current.key == device.key else current
                                        for current in self.available_devices()))
                self.status.setText('设备已断开：' + device.serial)
                self.presence.refresh(False)
            self._job(lambda: self.service.disconnect(device, owner), disconnected)

    def read_details(self):
        device = self.current_device()
        if not device:
            return
        def apply(updated):
            current = self.current_device()
            if current and current.key == device.key:
                self.devices.setItemData(self.devices.currentIndex(), updated)
                self._selected()
            self.status.setText(tr('设备详情已更新'))
        self._job(lambda: self.service.details(device), apply)

    def start_mirror(self):
        device = self.current_device()
        if not device or device.state != 'device':
            return
        if self._find_session(device):
            self._selected()
            return
        self._generation += 1
        self.canvas.clear('正在启动投屏…')
        options = self._mirror_options()
        try:
            self._session = self.manager.start(device, self._workspace or 'device-manager', options)
            self._sessions[device.key] = self._session
            self.interaction.bind(self._session)
            self.mirror_group.setTitle('设备投屏 · ' + device.serial)
            self.mirror_status.setText(f'{device.serial}：正在启动')
        except Exception as exc:
            # Another view can create this device's session between lookup and
            # start. Reattach it instead of leaving an empty duplicate warning.
            if self._find_session(device):
                self._selected()
            else:
                self.canvas.clear('投屏未启动')
                self.status.setText(str(exc))
        self._update_actions()

    def _mirror_options(self):
        from ui.components.device_mirror_options import mirror_options
        return mirror_options(self.service)

    def toggle_mirror(self):
        if self._session:
            self.stop_mirror()
        else:
            self.start_mirror()

    def toggle_recording(self):
        if self._recording:
            self.stop_recording()
        else:
            self.start_recording()

    def stop_mirror(self):
        session = self._session
        if session:
            if self._record_session_id == session.id:
                self.stop_recording()
            session.stop()
            self.mirror_button.setEnabled(False)
            self.mirror_button.setText(tr('正在停止…'))
            self.mirror_status.setText(tr('正在停止并清理本会话…'))

    def _from_mirror(self, event):
        if self._closed:
            return
        if event.kind == 'frame':
            selected = self._session.id if self._session else ''
            if event.session_id not in (selected, self._record_session_id):
                return
            with self._frame_lock:
                self._frames[event.session_id] = event.frame
        else:
            try:
                self.events.changed.emit(event)
            except RuntimeError:
                pass

    def _mirror_event(self, event):
        if self._closed:
            return
        if event.state in ('stopped', 'failed'):
            if self._record_session_id == event.session_id:
                self.stop_recording()
            for key, session in tuple(self._sessions.items()):
                if session.id == event.session_id:
                    self._sessions.pop(key, None)
        if not self._session or event.session_id != self._session.id:
            # A comparison page may have started the selected device.
            if self.current_device() and event.device_key == self.current_device().key:
                self._selected()
            return
        self.mirror_status.setText(event.message or event.state)
        if event.kind != 'frame':
            self.status.setText((event.message or event.state) + ' · ' + self._session.device.serial)
        self.interaction.bind(self._session)
        if event.kind == 'error':
            self.status.setText(event.message)
        if event.state in ('stopped', 'failed'):
            self._session = None
            self.interaction.bind(None)
            self.canvas.clear(event.message or '投屏已停止')
        elif event.state == 'external_window':
            self.canvas.clear('Android 投屏已在独立 scrcpy 窗口打开。请在该窗口操作设备；停止按钮会关闭本会话。')
        self._update_actions()
        # 失败是随 state 事件送到的（随后的 error 事件到达时会话已摘），在这里接
        if event.state == 'failed' and (getattr(event, 'reason', '') == REASON_UITEST_OCCUPIED
                                        or is_uitest_occupied_message(event.message)):
            self._offer_uitest_release(event)

    def _paint_frame(self):
        with self._frame_lock:
            entries, self._frames = self._frames, {}
        for identity, frame in entries.items():
            try:
                if self._session and identity == self._session.id:
                    self.canvas.set_frame(frame)
                if (identity == self._record_session_id and self._recording is not None
                        and hasattr(self._recording, 'update_frame')):
                    image = QImage(frame.rgb, frame.width, frame.height, frame.stride, QImage.Format.Format_RGB888).copy()
                    self._recording.update_frame(image)
                self._update_actions()
            except ValueError as exc:
                self.status.setText(str(exc))

    def _input(self, kind, payload):
        device = self.current_device()
        if self._session and device and self._session.device.key == device.key:
            try:
                self._session.send_input(kind, **payload)
                self.input_panel.device_input(kind,payload)
            except Exception as exc:
                self.status.setText(str(exc))

    def _offer_uitest_release(self, event):
        """投屏因为设备 UITest 被占用没起来：问一次要不要强制结束后重试。

        刚强制释放过、自动重试还是被拦（占用方立刻又把进程起回来了）就不再连着弹
        第二个确认框——状态栏的报错文字里已经有「强制释放设备」的指引。
        """
        if time.monotonic() - self._uitest_retried_at < _UITEST_REPROMPT_SECONDS:
            return
        self.release_uitest(retry=True)
        self.status.setText(event.message)  # 报错文字留着：取消确认后它还指得出「强制释放设备」

    def release_uitest(self, *, retry=False):
        """结束设备上占用 UITest 的进程；``retry`` 为真时结束后接着启动投屏。

        投屏与 AI 测试（hypium）、DevEco 的投屏 / Profiler、应用的自动化测试不能同时
        使用设备的 uitest，而这些进程不会自己退出（宿主关了，设备上的还在）。占用导致
        启动失败时自动走一遍；也可以随时手动点「强制释放设备…」。
        """
        device = self.current_device()
        if (self._closed or not device or device.state != 'device' or device.platform != 'harmony'
                or self._session or self._jobs):
            return
        self.status.setText('正在检查设备 UITest 占用：' + device.serial)

        def checked(daemons):
            if daemons and self._confirm_uitest_release(device, daemons, retry=retry):
                self._stop_uitest(device, daemons, retry=retry)
            elif not daemons:
                if retry:
                    self.start_mirror()
                else:
                    self.status.setText('设备上没有占用 UITest 的进程：' + device.serial)

        self._job(lambda: list_uitest_daemons(self.service, device), checked)

    def _confirm_uitest_release(self, device, daemons, *, retry):
        """列出占用进程请用户确认：强制结束会中断正在跑的测试或别的投屏。"""
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Icon.Warning)
        box.setWindowTitle(tr('设备 UITest 被占用'))
        box.setText(f'{device.serial} 上的 UITest 正被这些进程占用，投屏与它们不能同时运行：')
        box.setInformativeText(
            '\n'.join('• ' + daemon.description for daemon in daemons[:8])
            + ('\n…' if len(daemons) > 8 else '')
            + ('\n\n以 ' + WORKNODE_EXTENSION_PREFIX + '… 开头的，是 WorkNode 自己上一次投屏没退干净留下的。'
               if any(daemon.extension.startswith(WORKNODE_EXTENSION_PREFIX) for daemon in daemons) else '')
            + '\n\n这些进程不会自己退出（上一次 AI 测试或 DevEco 留下的会一直占着）。'
            + ('强制结束后启动投屏？' if retry else '强制结束这些进程？')
            + '正在进行的 UI 测试或 DevEco 投屏会被中断。')
        accept = box.addButton(tr('强制结束并启动投屏') if retry else tr('强制结束'),
                               QMessageBox.ButtonRole.AcceptRole)
        box.addButton(tr('取消'), QMessageBox.ButtonRole.RejectRole)
        box.exec()
        return box.clickedButton() is accept

    def _stop_uitest(self, device, daemons, *, retry):
        self.status.setText('正在结束设备上的 UITest 进程：' + device.serial)

        def stopped(result):
            if result.remaining:
                self.status.setText('没能全部结束，设备上还占着：'
                                    + '；'.join(daemon.description for daemon in result.remaining))
                return
            self.status.setText(f'已结束 {len(result.stopped)} 个占用 UITest 的进程（'
                                + '、'.join(daemon.description for daemon in result.stopped) + '）'
                                + ('，正在启动投屏' if retry else ''))
            if retry:
                self._uitest_retried_at = time.monotonic()
                self.start_mirror()

        self._job(lambda: free_device_uitest(self.service, device, daemons), stopped)

    def wake_unlock(self):
        session, device = self._session, self.current_device()
        if not (session and device and session.device.key == device.key):
            return
        self.status.setText('正在唤醒并解锁：' + device.serial)
        self._job(session.wake_unlock, lambda message: self.status.setText(message + ' · ' + device.serial))

    def capture(self):
        device = self.current_device()
        if not device:
            return
        initial = Path(self._workspace or str(Path.home())) / ('device-' + datetime.now().strftime('%Y%m%d-%H%M%S') + '.png')
        session = self._session
        owner = self._workspace or 'device-manager'
        def capture():
            with tempfile.TemporaryDirectory(prefix='worknode-screenshot-') as temporary:
                path = str(Path(temporary) / 'screenshot.png')
                if session and session.device.key == device.key:
                    session.screenshot(path)
                else:
                    lease = self.service.acquire(device, owner, 'screenshot')
                    try:
                        self.service.screenshot(device, path)
                    finally:
                        self.service.release(lease)
                image = QImage(path)
                if image.isNull():
                    raise ValueError('设备未返回有效截图')
                return image
        def show(image):
            dialog = ScreenshotDialog(image, device.name or device.serial, initial, self)
            dialog.saved.connect(lambda path: self.status.setText('截图已保存：' + path))
            dialog.show()
            self.status.setText(tr('截图已就绪，可在预览窗口保存或复制。'))
        self.status.setText(tr('正在截取设备画面…'))
        self._job(capture, show)

    def start_recording(self):
        device = self.current_device()
        if not device or self._recording:
            return
        initial = Path(self._workspace or str(Path.home())) / ('record-' + datetime.now().strftime('%Y%m%d-%H%M%S') + '.mp4')
        path, _ = QFileDialog.getSaveFileName(self, tr('保存录屏（无声 MP4）'), str(initial), 'MP4 (*.mp4)')
        if not path:
            return
        if Path(path).suffix.lower() != '.mp4':
            path += '.mp4'
        self._record_owner = self._workspace or 'device-manager'
        self._record_device_key = device.key
        self._record_id = ''
        self._record_stopping = False
        self._record_session_id = ''
        try:
            if device.platform == 'android' and not (self._session and self._session.mode == 'embedded'):
                recording = AndroidRecording(self.service, device, self._record_owner, path,
                    lambda event: self._relay_operation('record', event), self._session)
                self._recording, self._record_id = recording, recording.id
                recording.start()
            else:
                if not self._session or self._session.device.key != device.key or self.canvas.image.isNull():
                    raise RuntimeError('请先启动该设备投屏，收到画面后再录屏')
                from ui.components.mirror_recorder import MirrorRecorder
                recording = MirrorRecorder(self)
                recording.state_changed.connect(self.record_status.setText)
                recording.finished.connect(self._record_finished)
                self._recording = recording
                self._record_session_id = self._session.id
                recording.start(path, self.canvas.image)
            self.record_status.setText('正在启动录屏 · ' + device.serial)
        except Exception as exc:
            recording = self._recording
            self._recording = None
            self._record_session_id = ''
            self._record_device_key = ''
            if recording and hasattr(recording, 'deleteLater'):
                recording.deleteLater()
            self.status.setText(str(exc))
        self._update_actions()

    def stop_recording(self):
        if self._recording and not self._record_stopping:
            self._record_stopping = True
            self._recording.stop()
            if not self._closed:
                self.record_status.setText(tr('正在完成录屏文件…'))
                self._update_actions()

    def _record_finished(self, path, error):
        recording, self._recording = self._recording, None
        self._record_session_id = ''
        self._record_device_key = ''
        self._record_stopping = False
        if recording and hasattr(recording, 'deleteLater'):
            recording.deleteLater()
        if not self._closed:
            self.record_status.setText(('已保存：' + path + ('\n' + error if error else '')) if path else ('录屏失败：' + error))
            self._update_actions()

    def _relay_operation(self, channel, event):
        try:
            self.events.operation.emit(dict(channel=channel, **event))
        except RuntimeError:
            pass

    def _operation_event(self, event):
        if event['channel'] == 'record':
            if event['id'] != self._record_id:
                return
            if event['kind'] == 'finished':
                self._record_finished(event.get('path', ''), event.get('error', ''))
            elif not self._closed:
                self.record_status.setText(event.get('message', ''))
            return
    def install_package(self):
        device = self.current_device()
        if not device:
            return
        suffix = '*.apk' if device.platform == 'android' else '*.hap'
        path, _ = QFileDialog.getOpenFileName(self, tr('选择安装包'), self._workspace, '安装包 (' + suffix + ')')
        if not path:
            return
        self.status.setText('正在安装：' + path)
        def install():
            lease = self.service.acquire(device, self._workspace or 'device-manager', 'install')
            try:
                return self.service.install(device, path)
            finally:
                self.service.release(lease)
        self._job(install, lambda result: self.status.setText('安装完成：' + result))

    def close_workspace(self, path):
        if self._record_owner == str(path):
            self.stop_recording()
        self.terminal.close_workspace(path)
        for owner, cancelled in self._requests:
            if owner == str(path):
                cancelled.set()
        self.service.cancel_owner(str(path))
        if self._owns_manager:
            self.manager.stop_owner(str(path))
        else:
            for session in self._sessions.values():
                if session.owner == str(path):
                    session.stop()
        if self._workspace == str(path):
            self.set_workspace('')

    def shutdown(self):
        if not self._closed:
            self._unsubscribe()
        self._closed = True
        self.device_selector.setEnabled(False)
        if self._selector_layout is not None:
            self.device_selector.hide()
        self.controls_panel.setEnabled(False)
        self.frame_timer.stop()
        presence_done = self.presence.shutdown()
        connection_done = self._connect_dialog.shutdown() if self._connect_dialog else True
        for owner, cancelled in self._requests:
            cancelled.set()
            self.service.cancel_owner(owner)
        self.stop_recording()
        terminal_done = self.terminal.shutdown()
        interaction_done = self.interaction.shutdown()
        text_done = self.input_panel.shutdown()
        if self._owns_manager:
            self.manager.shutdown()
        else:
            for session in self._sessions.values():
                session.stop()
        recording_done = self._recording is None or (
            not self._recording.active if hasattr(self._recording, 'active') else self._recording.done.is_set())
        return (recording_done and terminal_done and interaction_done and text_done and presence_done and connection_done
                and not self.manager.sessions() and not self._requests)
