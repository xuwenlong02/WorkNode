"""Lazy device terminal sessions, isolated by project and selected transport."""
from ui.i18n import tr
from PyQt6.QtCore import Qt
from ui.widgets.qt import QWidget,QVBoxLayout,QHBoxLayout,QPushButton,QLabel,QStackedWidget


def _terminal(service,device,owner,parent):
    # Importing a feature home does not construct WebEngine or a PTY.
    from ui.components.device_terminal_widget import DeviceTerminalWidget
    return DeviceTerminalWidget(service,device,owner,parent)


class DeviceTerminalPanel(QWidget):
    def __init__(self,service,parent=None,factory=None):
        super().__init__(parent)
        self.service = service
        self.factory = factory or _terminal
        self.device = None
        self.owner = 'device-manager'
        self._closed = False
        self.terminals = {}
        self._states = {}
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4,4,4,4)
        row = QHBoxLayout()
        self.toggle = QPushButton(tr('连接终端'))
        self.toggle.clicked.connect(self.toggle_terminal)
        row.addWidget(self.toggle)
        clear = QPushButton(tr('清屏'))
        clear.clicked.connect(self.clear)
        row.addWidget(clear)
        layout.addLayout(row)
        self.stack = QStackedWidget()
        self.empty = QLabel(tr('选择已授权设备后连接终端。支持持续 shell、历史、补全和 Ctrl+C。'))
        self.empty.setWordWrap(True)
        self.stack.addWidget(self.empty)
        layout.addWidget(self.stack,1)
        self.status = QLabel(tr('终端会话按项目和设备分别保留。'))
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.status)
        self._update()

    @property
    def key(self):
        return (self.owner,self.device.key) if self.device else None

    def set_context(self,device,owner):
        self.device,self.owner = device,str(owner or 'device-manager')
        terminal = self.terminals.get(self.key)
        self.stack.setCurrentWidget(terminal or self.empty)
        self.status.setText(('设备：'+device.serial+' · '+self.owner) if device else tr('请选择已授权设备'))
        self._update()

    def _update(self):
        state = self._states.get(self.key,'stopped')
        self.toggle.setText(tr('断开终端') if state in ('connecting','connected') else tr('连接终端'))
        self.toggle.setEnabled(not self._closed and bool(self.device and self.device.state == 'device'))

    def _state_changed(self,key,state):
        self._states[key] = state
        if not self._closed and key == self.key:
            self._update()

    def toggle_terminal(self):
        if self._closed or not self.device or self.device.state != 'device':
            return
        key = self.key
        terminal = self.terminals.get(key)
        if terminal is not None and self._states.get(key) in ('connecting','connected'):
            terminal.stop()
            self._state_changed(key,'stopped')
            return
        if terminal is None:
            try:
                terminal = self.factory(self.service,self.device,self.owner,self.stack)
                self.terminals[key] = terminal
                self.stack.addWidget(terminal)
                terminal.connection_changed.connect(lambda state,k=key:self._state_changed(k,state))
                self._state_changed(key,'connecting')
            except Exception as exc:
                self.status.setText('设备终端启动失败：'+str(exc))
                return
        else:
            self._state_changed(key,'connecting')
            terminal.start()
        self.stack.setCurrentWidget(terminal)

    def clear(self):
        terminal = self.terminals.get(self.key)
        if terminal:
            terminal.clear()

    def device_disconnected(self, device_key):
        for key, terminal in self.terminals.items():
            if key[1] == device_key and self._states.get(key) in ('connecting', 'connected'):
                terminal.stop()
                self._states[key] = 'stopped'
        self._update()

    def close_workspace(self,path):
        for (owner,key),terminal in self.terminals.items():
            if owner == str(path):
                terminal.stop()
                self._states[(owner,key)] = 'stopped'
        self._update()

    def shutdown(self):
        self._closed = True
        self.toggle.setEnabled(False)
        ready = [terminal.shutdown() for terminal in self.terminals.values()]
        return all(ready)
