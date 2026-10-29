"""Native multi-device comparison; one latest-frame mailbox per session."""
from datetime import datetime
from pathlib import Path
import json
import threading

from PyQt6.QtCore import QObject, Qt, QTimer, pyqtSignal
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QSplitter, QScrollArea, QGroupBox, QLabel, QPushButton, QTreeWidget,
    QTreeWidgetItem, QCheckBox, QComboBox, QFileDialog)

from core.devices.comparison import ComparisonInput
from ui.components.mirror_canvas import MirrorCanvas
from ui.components.mirror_interaction import MirrorInteraction
from ui.components.device_presence import DevicePresence, reconcile_devices, presence_notice
from ui.components.device_status import DeviceStatusLabel


class _Events(QObject):
    changed = pyqtSignal(object)


class DeviceComparePage(QWidget):
    status_changed = pyqtSignal(str)
    MAX_DEVICES = 4

    def __init__(self, service, manager, devices, owner, options=None, parent=None, submit=None):
        super().__init__(parent)
        self.service, self.manager, self.owner = service, manager, str(owner)
        from ui.components.device_operations import DeviceOperations
        self.operations = DeviceOperations(service, lambda: self.owner, self)
        self.submit = submit or self.operations.submit
        self.options = dict(options or {}, android_embedded=True)
        self.router = ComparisonInput()
        self.tiles = {}
        self._interactions = {}
        self._retired_interactions = []
        self._owned = set()
        self._frames = {}
        self._lock = threading.Lock()
        self._closed = False
        self.events = _Events(self)
        self.events.changed.connect(self._event)
        self._unsubscribe = manager.subscribe(self._receive)
        layout = QVBoxLayout(self)
        splitter = QSplitter(Qt.Orientation.Horizontal)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        self.wall = QWidget()
        self.wall.setObjectName('deviceComparisonWall')
        self.wall.setStyleSheet('QWidget#deviceComparisonWall {background:#ffffff;} '
            'QGroupBox {background:#ffffff; color:#1f2937;} '
            'QLabel, QCheckBox {background:#ffffff; color:#1f2937;}')
        self.grid = QGridLayout(self.wall)
        scroll.setWidget(self.wall)
        splitter.addWidget(scroll)
        panel = QWidget()
        panel.setMinimumWidth(300)
        panel.setMaximumWidth(380)
        controls = QVBoxLayout(panel)
        self.project_label = QLabel('所属项目：' + self.owner)
        self.project_label.setTextFormat(Qt.TextFormat.PlainText)
        self.project_label.setWordWrap(True)
        controls.addWidget(self.project_label)
        note = QLabel('勾选设备并添加，最多同时显示 4 台。仅在主控画面操作时向勾选的目标同步。')
        note.setWordWrap(True)
        controls.addWidget(note)
        self.devices = QTreeWidget()
        self.devices.setHeaderLabels(['设备', '平台'])
        self.devices.setRootIsDecorated(False)
        self.devices.setMaximumHeight(180)
        self.set_devices(devices)
        controls.addWidget(self.devices)
        self.refresh = QPushButton('刷新设备')
        self.refresh.clicked.connect(self.refresh_devices)
        controls.addWidget(self.refresh)
        add = QPushButton('添加勾选设备')
        add.clicked.connect(self.add_checked)
        controls.addWidget(add)
        controls.addWidget(QLabel('主控设备'))
        self.master = QComboBox()
        self.master.currentIndexChanged.connect(self._master_changed)
        controls.addWidget(self.master)
        self.sync = QCheckBox('同步点按、滑动和按键')
        self.sync.toggled.connect(self._sync_changed)
        controls.addWidget(self.sync)
        warning = QLabel('按画面比例同步，适合同布局对比。不同布局需按控件分别定位；当前不自动匹配控件。任何设备输入失败时暂停同步。')
        warning.setWordWrap(True)
        controls.addWidget(warning)
        keys = QGridLayout()
        for index, (label, key) in enumerate([('主页', 'home'), ('返回', 'back'), ('电源', 'power'), ('音量＋', 'volume_up'), ('音量－', 'volume_down')]):
            button = QPushButton(label)
            button.clicked.connect(lambda _=False, name=key: self._key(name))
            keys.addWidget(button, index // 3, index % 3)
        controls.addLayout(keys)
        actions = QHBoxLayout()
        capture = QPushButton('保存对比…')
        capture.setToolTip('保存全部设备的最新 PNG 与设备对应信息')
        capture.clicked.connect(self.capture)
        actions.addWidget(capture)
        stop = QPushButton('停止本页投屏')
        stop.setToolTip('仅停止本页创建的会话，复用的投屏保留')
        stop.clicked.connect(self.stop_owned)
        actions.addWidget(stop)
        controls.addLayout(actions)
        self.status = DeviceStatusLabel('同步已关闭；每个画面可单独操作。已有投屏只在同一项目中复用。')
        self.status.changed.connect(self.status_changed)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        controls.addWidget(self.status)
        controls.addStretch()
        splitter.addWidget(panel)
        splitter.setStretchFactor(0, 1)
        splitter.setSizes([940, 320])
        layout.addWidget(splitter)
        self.timer = QTimer(self)
        self.timer.setInterval(33)
        self.timer.timeout.connect(self.paint_frames)
        self.timer.start()
        self.presence = DevicePresence(self.service, lambda fn, ok, fail: self.submit(fn, ok, fail), self)
        self.presence.changed.connect(self._devices_changed)
        self.presence.refreshing.connect(lambda busy: self.refresh.setEnabled(not busy))
        self.presence.failed.connect(self.status.setText)

    def set_workspace(self, path):
        owner = str(path or 'device-manager')
        if owner == self.owner:
            return
        self.operations.close_owner(self.owner)
        self.refresh.setEnabled(True)
        for key in tuple(self.tiles):
            self.remove_device(key)
        self.owner = owner
        self.project_label.setText('所属项目：' + self.owner)

    def on_show(self):
        self.presence.start()
        if not self.devices.topLevelItemCount() and self.refresh.isEnabled():
            self.refresh_devices()

    def on_leave(self):
        self.presence.stop()
        self._pause()
        for interaction in self._interactions.values():
            interaction.pause()

    def close_workspace(self, path):
        self.operations.close_owner(str(path))
        if self.owner == str(path):
            for key in tuple(self.tiles):
                self.remove_device(key)
            self.set_workspace('')

    def set_devices(self, devices):
        checked = {self.devices.topLevelItem(i).data(0, Qt.ItemDataRole.UserRole).key
                   for i in range(self.devices.topLevelItemCount())
                   if self.devices.topLevelItem(i).checkState(0) == Qt.CheckState.Checked}
        self.devices.clear()
        for device in devices:
            item = QTreeWidgetItem([device.name or device.serial, device.platform])
            item.setData(0, Qt.ItemDataRole.UserRole, device)
            item.setToolTip(0, device.serial + ' · ' + device.state)
            item.setCheckState(0, Qt.CheckState.Checked if device.key in checked else Qt.CheckState.Unchecked)
            if device.state != 'device':
                item.setDisabled(True)
            self.devices.addTopLevelItem(item)

    def refresh_devices(self):
        if not self.submit or self._closed:
            return
        self.presence.refresh()

    def _devices_changed(self, discovered, errors, manual):
        previous = tuple(self.devices.topLevelItem(i).data(0, Qt.ItemDataRole.UserRole)
                         for i in range(self.devices.topLevelItemCount()))
        devices = reconcile_devices(previous, discovered, errors)
        notice = presence_notice(previous, devices, errors)
        if devices != previous or manual:
            self.set_devices(devices)
        offline = {device.key for device in devices if device.state != 'device'}
        for key in tuple(self.tiles):
            if key in offline:
                self.remove_device(key)
        if manual or (notice and (devices != previous or errors != getattr(self, '_discovery_errors', {}))):
            self.status.setText(notice or '设备列表已更新。')
        self._discovery_errors = errors

    def add_checked(self):
        errors = []
        for index in range(self.devices.topLevelItemCount()):
            item = self.devices.topLevelItem(index)
            if item.isDisabled() or item.checkState(0) != Qt.CheckState.Checked:
                continue
            device = item.data(0, Qt.ItemDataRole.UserRole)
            try:
                self.add_device(device)
                item.setCheckState(0, Qt.CheckState.Unchecked)
            except Exception as exc:
                errors.append(device.serial + '：' + str(exc))
        if errors:
            self.status.setText('\n'.join(errors))

    def add_device(self, device):
        if self._closed or device.state != 'device':
            raise RuntimeError('设备未连接或未授权')
        if device.key in self.tiles:
            return
        if len(self.tiles) >= self.MAX_DEVICES:
            raise RuntimeError('最多同时对比 4 台，请先移除一台')
        existing = next((session for session in self.manager.sessions() if session.device.key == device.key), None)
        if existing:
            if existing.owner != self.owner or existing.mode != 'embedded':
                raise RuntimeError('设备已有其他项目或独立窗口投屏，请先停止该会话')
            if existing.state in ('failed', 'stopping', 'stopped'):
                raise RuntimeError('设备正在结束上一会话，请稍后重试')
            session = existing
        else:
            session = self.manager.start(device, self.owner, self.options)
            self._owned.add(session.id)
        self.router.sessions[device.key] = session
        group = QGroupBox((device.name or device.serial) + ' · ' + device.platform)
        group.setToolTip(device.serial)
        column = QVBoxLayout(group)
        canvas = MirrorCanvas()
        canvas.input_requested.connect(lambda kind, payload, key=device.key: self._input(key, kind, payload))
        interaction = MirrorInteraction(canvas,self)
        interaction.message.connect(self.status.setText)
        interaction.bind(session)
        self._interactions[device.key] = interaction
        column.addWidget(canvas, 1)
        state = QLabel(session.message or '正在连接…')
        state.setWordWrap(True)
        state.setTextFormat(Qt.TextFormat.PlainText)
        column.addWidget(state)
        row = QHBoxLayout()
        target = QCheckBox('接收同步操作')
        target.setChecked(True)
        target.toggled.connect(lambda checked, key=device.key: self._target_changed(key, checked))
        self.router.targets.add(device.key)
        row.addWidget(target)
        remove = QPushButton('移除')
        remove.clicked.connect(lambda _=False, key=device.key: self.remove_device(key))
        row.addWidget(remove)
        column.addLayout(row)
        self.tiles[device.key] = (group, canvas, state, target)
        self.master.addItem((device.name or device.serial) + ' · ' + device.platform, device.key)
        if session.latest_frame:
            canvas.set_frame(session.latest_frame)
        self._relayout()

    def _relayout(self):
        for index, tile in enumerate(self.tiles.values()):
            self.grid.addWidget(tile[0], index // 2, index % 2)

    def _pause(self):
        errors = self.router.pause()
        self.sync.setChecked(False)
        if errors:
            self.status.setText('\n'.join(key + '：' + error for key, error in errors.items()))

    def _master_changed(self):
        self._pause()
        self.router.master = self.master.currentData() or ''

    def _target_changed(self, key, checked):
        self._pause()
        if checked:
            self.router.targets.add(key)
        else:
            self.router.targets.discard(key)

    def _sync_changed(self, checked):
        if checked:
            if len(self.tiles) < 2 or not (self.router.targets - {self.router.master}):
                self.status.setText('请添加至少两台设备，并勾选同步目标。')
                self.sync.setChecked(False)
                return
            for session in self.router.sessions.values():
                if session.device.key in self.router.targets | {self.router.master}:
                    try:
                        self.router._size(session)
                    except Exception:
                        self.status.setText('请等待所有同步设备收到投屏画面。')
                        self.sync.setChecked(False)
                        return
            self.router.enabled = True
            self.status.setText('同步已开启：只复制主控画面的操作，坐标按各设备画面比例转换。')
        else:
            self.router.pause()

    def _input(self, key, kind, payload):
        if self._closed or key not in self.tiles:
            return
        image = self.tiles[key][1].image
        errors = self.router.dispatch(key, kind, payload, (image.width(), image.height()))
        if errors:
            self._pause()
            self.status.setText('\n'.join(name + '：' + error for name, error in errors.items()))

    def _key(self, key):
        source = self.master.currentData()
        if source:
            self._input(source, 'key', {'key': key})

    def _receive(self, event):
        if self._closed:
            return
        if event.kind == 'frame':
            session = self.router.sessions.get(event.device_key)
            if not session or session.id != event.session_id:
                return
            with self._lock:
                if not self._closed:
                    self._frames[event.device_key] = (event.session_id, event.frame)
        else:
            try:
                self.events.changed.emit(event)
            except RuntimeError:
                pass

    def _event(self, event):
        session = self.router.sessions.get(event.device_key)
        if self._closed or not session or session.id != event.session_id:
            return
        tile = self.tiles[event.device_key]
        self._interactions[event.device_key].bind(session if event.state not in ('stopped','failed') else None)
        tile[2].setText(event.message or event.state)
        if event.kind == 'error' or event.state in ('stopping', 'failed', 'stopped'):
            self._pause()
            if event.state in ('failed', 'stopped'):
                tile[1].clear(event.message or '投屏已结束，请移除后重新添加')
            self.status.setText(event.device_key + '：' + (event.message or event.state))

    def paint_frames(self):
        if self._closed:
            return
        with self._lock:
            frames, self._frames = self._frames, {}
        for key, (identity, frame) in frames.items():
            session = self.router.sessions.get(key)
            if session and session.id == identity and session.state == 'streaming':
                try:
                    self._interactions[key].bind(session)
                    self.tiles[key][1].set_frame(frame)
                except Exception as exc:
                    self._pause()
                    self.tiles[key][2].setText(str(exc))

    def remove_device(self, key):
        self._pause()
        interaction = self._interactions.pop(key,None)
        if interaction:
            interaction.shutdown()
            self._retired_interactions.append(interaction)
        session = self.router.sessions.pop(key, None)
        self.router.targets.discard(key)
        if session and session.id in self._owned:
            session.stop()
        tile = self.tiles.pop(key, None)
        if tile:
            self.grid.removeWidget(tile[0])
            tile[0].deleteLater()
        index = self.master.findData(key)
        if index >= 0:
            self.master.removeItem(index)
        self._relayout()

    def capture(self):
        if not self.tiles or any(tile[1].image.isNull() for tile in self.tiles.values()):
            self.status.setText('请等待所有设备收到画面后保存。')
            return
        folder = QFileDialog.getExistingDirectory(self, '选择对比结果保存目录')
        if not folder:
            return
        destination = Path(folder) / ('comparison-' + datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
        try:
            destination.mkdir()
            entries = []
            for index, (key, (_, canvas, _, _)) in enumerate(self.tiles.items()):
                path = destination / f'{index + 1}.png'
                if not canvas.image.save(str(path), 'PNG'):
                    raise RuntimeError('无法保存：' + str(path))
                session = self.router.sessions[key]
                entries.append(dict(platform=session.device.platform, serial=session.device.serial,
                                    name=session.device.name, image=path.name))
            (destination / 'comparison.json').write_text(json.dumps(dict(
                captured_at=datetime.now().astimezone().isoformat(), devices=entries,
                note='各设备最新画面，非硬件同步抓帧'), ensure_ascii=False, indent=2), encoding='utf-8')
            self.status.setText('对比画面已保存：' + str(destination))
        except Exception as exc:
            self.status.setText(str(exc))

    def stop_owned(self):
        self._pause()
        for session in self.router.sessions.values():
            if session.id in self._owned:
                session.stop()

    def shutdown(self):
        interactions = [item.shutdown() for item in (*self._interactions.values(),*self._retired_interactions)]
        presence_done = self.presence.shutdown()
        if self._closed:
            return self.operations.shutdown() and all(interactions) and presence_done
        self.stop_owned()
        self._closed = True
        self.timer.stop()
        self._unsubscribe()
        with self._lock:
            self._frames.clear()
        return self.operations.shutdown() and all(interactions) and presence_done

    def closeEvent(self, event):
        self.shutdown()
        super().closeEvent(event)
