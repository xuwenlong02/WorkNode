"""Device terminal panel and delayed startup; native fake renderer only."""
import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import Mock,patch
from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QApplication,QWidget
# Import the WebEngine module before QApplication, but replace its UI factory.
from ui.components.device_terminal_widget import DeviceTerminalWidget
from ui.components.device_terminal_panel import DeviceTerminalPanel
from core.devices import DeviceRef


class FakeTerminal(QWidget):
    connection_changed = pyqtSignal(str)
    def __init__(self,service,device,owner,parent):
        super().__init__(parent)
        self.device,self.owner = device,owner
        self.stops = 0
        self.ready = True
    def start(self): self.connection_changed.emit('connecting')
    def stop(self):
        self.stops += 1
        self.connection_changed.emit('stopped')
    def clear(self): self.cleared = True
    def shutdown(self):
        self.stop()
        return self.ready


class TerminalUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_device_and_project_switches_keep_separate_native_terminals(self):
        panel = DeviceTerminalPanel(Mock(),factory=FakeTerminal)
        self.addCleanup(panel.deleteLater)
        self.addCleanup(panel.shutdown)
        a,b = DeviceRef('harmony','A'),DeviceRef('android','B')
        panel.set_context(a,'project')
        self.assertEqual(panel.terminals,{})
        panel.toggle_terminal()
        first = panel.terminals[('project',a.key)]
        first.connection_changed.emit('connected')
        self.assertEqual(panel.toggle.text(),'断开终端')
        panel.set_context(b,'project')
        self.assertIs(panel.stack.currentWidget(),panel.empty)
        self.assertEqual(first.stops,0)
        panel.toggle_terminal()
        panel.set_context(a,'project')
        self.assertIs(panel.stack.currentWidget(),first)
        panel.set_context(a,'other-project')
        panel.toggle_terminal()
        self.assertEqual(len(panel.terminals),3)
        panel.close_workspace('project')
        self.assertEqual(first.stops,1)
        other = panel.terminals[('other-project',a.key)]
        self.assertEqual(other.stops,0)
        other.ready = False
        self.assertFalse(panel.shutdown())
        other.ready = True
        self.assertTrue(panel.shutdown())

    def test_disconnected_transport_stops_its_terminal_without_touching_other_device(self):
        panel = DeviceTerminalPanel(Mock(),factory=FakeTerminal)
        self.addCleanup(panel.deleteLater)
        self.addCleanup(panel.shutdown)
        a,b = DeviceRef('harmony','A'),DeviceRef('android','B')
        panel.set_context(a,'project')
        panel.toggle_terminal()
        first = panel.terminals[('project',a.key)]
        first.connection_changed.emit('connected')
        panel.set_context(b,'project')
        panel.toggle_terminal()
        second = panel.terminals[('project',b.key)]
        panel.device_disconnected(a.key)
        self.assertEqual(first.stops,1)
        self.assertEqual(second.stops,0)
        panel.set_context(DeviceRef('harmony','A',state='offline'),'project')
        self.assertEqual(panel.toggle.text(),'连接终端')
        self.assertFalse(panel.toggle.isEnabled())

    def test_late_pty_start_after_stop_is_closed_and_never_attached(self):
        jobs = []
        pty = Mock()
        pty.done = threading.Event()
        pty.close.side_effect = pty.done.set
        def fake_ui(widget):
            widget._bridge = SimpleNamespace(writeData=Mock(),resetTerminal=Mock(),terminalOptions=Mock())
        with patch('ui.terminal_widget.TerminalWidget._init_ui',fake_ui),patch(
                'ui.remote_terminal.run_cpu',side_effect=lambda fn,ok,fail:jobs.append((fn,ok,fail)) or object()),patch(
                'ui.components.device_terminal_widget.DevicePty',return_value=pty):
            widget = DeviceTerminalWidget(Mock(),DeviceRef('harmony','A'),'project')
            self.addCleanup(widget.deleteLater)
            widget.start()
            self.assertFalse(widget.shutdown())
            opened = jobs[0][0]()
            jobs[0][1](opened)
            self.assertIsNone(widget._pty)
            self.assertTrue(widget.shutdown())
            self.assertTrue(pty.done.is_set())


if __name__ == '__main__':
    unittest.main()
