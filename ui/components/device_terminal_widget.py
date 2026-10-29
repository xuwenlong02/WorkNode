"""The application's xterm front end connected directly to an owned device shell."""
import threading
import os
import sys
from PyQt6.QtCore import pyqtSignal
from ui.remote_terminal import RemoteTerminalWidget
from core.devices.terminal import DevicePty


class DeviceTerminalWidget(RemoteTerminalWidget):
    connection_changed = pyqtSignal(str)

    def __init__(self,service,device,owner,parent=None):
        self.service,self.device,self.owner = service,device,str(owner)
        self._device_ptys = []
        self._device_lock = threading.Lock()
        super().__init__(None,parent)
        self.name = '设备终端 · '+device.serial

    def _open_pty(self):
        pty = DevicePty(self.service,self.device,self.owner,*self._terminal_size)
        with self._device_lock:
            self._device_ptys = [item for item in self._device_ptys if not item.done.is_set()]
            self._device_ptys.append(pty)
        return pty

    def _notify_connection(self,state):
        self.connection_changed.emit(state)

    def clear(self):
        self._bridge.clearTerminal.emit()

    def get_terminal_metadata(self):
        backend = None
        build = None
        if os.name == 'nt':
            build = sys.getwindowsversion().build
            backend = 'winpty' if build < 17763 else 'conpty'
        if self.device.platform == 'harmony':
            backend = 'hdc-pty'
        return {'backend':backend,'buildNumber':build,'family':self.family}

    def _on_session_ended(self,generation,pty,error):
        super()._on_session_ended(generation,pty,error)
        if generation == self._session_generation:
            self._accept_pty_start = False
            self.connection_changed.emit('ended')

    def shutdown(self):
        self.stop()
        with self._device_lock:
            for pty in self._device_ptys:
                pty.close()
            return not self._connection_requests and all(pty.done.is_set() for pty in self._device_ptys)
