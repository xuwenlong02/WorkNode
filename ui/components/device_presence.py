"""Serialized background device discovery and reconciliation of known transports."""
from dataclasses import replace
import threading
import uuid

from PyQt6.QtCore import QObject, QTimer, pyqtSignal


def reconcile_devices(previous, discovered, errors):
    known = {device.key: device for device in previous}
    result = []
    for device in discovered:
        old = known.pop(device.key, None)
        if old:
            device = replace(device,
                name=old.name if device.name in ('', device.serial) else device.name,
                properties=dict(old.properties, **device.properties))
        result.append(device)
    # Keep the selection and its identity when unplugged. A failed discovery is
    # not evidence of disconnection, so retain that platform's last known state.
    result.extend(device if device.platform in errors else replace(device, state='offline')
                  for device in known.values())
    return tuple(result)


def presence_notice(previous, current, errors):
    old = {device.key: device.state for device in previous}
    lost = [device.serial for device in current if old.get(device.key) == 'device' and device.state != 'device']
    restored = [device.serial for device in current if device.key in old and old[device.key] != 'device' and device.state == 'device']
    notices = []
    if lost:
        notices.append('设备已断开：' + '、'.join(lost))
    if restored:
        notices.append('设备已重新连接：' + '、'.join(restored))
    if errors:
        notices.append('设备状态检查失败：' + '；'.join(errors.values()))
    return '\n'.join(notices)


class DevicePresence(QObject):
    changed = pyqtSignal(object, object, bool)
    refreshing = pyqtSignal(bool)
    failed = pyqtSignal(str)

    def __init__(self, service, submit, parent):
        super().__init__(parent)
        self.service, self.submit = service, submit
        self._owner = 'device-presence-' + uuid.uuid4().hex
        self._closed = False
        self._revision = 0
        self._request = None
        self._pending = None
        self._suspended = False
        self.timer = QTimer(self)
        self.timer.setInterval(2000)
        self.timer.timeout.connect(lambda: self.refresh(False))

    def start(self):
        if not self._closed:
            self.timer.start()

    def stop(self):
        self.timer.stop()
        self._pending = None

    def invalidate(self):
        self._revision += 1

    def suspend(self):
        self._suspended = True
        self.invalidate()
        self.stop()

    def resume(self):
        self._suspended = False

    def refresh(self, manual=True):
        if self._closed or self._suspended:
            return
        if self._request is not None:
            # Timer ticks coalesce; an explicit refresh or connection operation
            # requests one fresh snapshot after the current query completes.
            if manual:
                self._pending = True
            return
        revision = self._revision
        request = dict(cancelled=threading.Event(), worker=None)
        self._request = request
        self.refreshing.emit(True)
        def execute():
            with self.service.operation(self._owner):
                if request['cancelled'].is_set():
                    raise RuntimeError('设备状态检查已取消')
                devices = self.service.discover()
                errors = self.service.discovery_errors
                return tuple(devices), dict(errors) if isinstance(errors, dict) else {}
        def finish(value, failed=False):
            self._request = None
            if self._closed:
                return
            self.refreshing.emit(False)
            if revision == self._revision:
                if failed:
                    self.failed.emit(str(value))
                else:
                    self.changed.emit(value[0], value[1], manual)
            elif self._pending is None:
                self._pending = False
            pending, self._pending = self._pending, None
            if pending is not None:
                self.refresh(pending)
        try:
            request['worker'] = self.submit(execute, finish, lambda error: finish(error, True))
        except Exception as exc:
            finish(str(exc), True)

    def shutdown(self):
        self._closed = True
        self.stop()
        if self._request is not None:
            self._request['cancelled'].set()
            self.service.cancel_owner(self._owner)
        return self._request is None
