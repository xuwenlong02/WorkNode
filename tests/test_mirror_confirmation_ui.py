"""Real Qt clicks, worker threads and the production field-write transaction."""
import os
import threading
import time
import unittest
from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import Mock

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PyQt6.QtCore import QPoint, Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication

from core.devices import DeviceRef
from core.devices.controls import Control
from core.devices.mirroring import Frame, MirrorOptions
from core.devices.mirroring.manager import MirrorSession
from ui.components.device_mirror_panel import DeviceMirrorPanel
from ui.components.mirror_canvas import MirrorCanvas
from ui.components.mirror_text_panel import MirrorTextPanel


class MirrorConfirmationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def wait_for(self, predicate, timeout=5):
        deadline = time.monotonic() + timeout
        while not predicate():
            if time.monotonic() >= deadline:
                self.fail('Qt confirmation workflow timed out')
            QTest.qWait(20)

    def test_canvas_click_then_virtual_input_and_confirm_without_any_focus_flag(self):
        session = MirrorSession(SimpleNamespace(service=None), DeviceRef('harmony', 'offline-fixture'),
                                'fixture', MirrorOptions(), None)
        session.mode, session.state = 'embedded', 'streaming'
        session.latest_frame = Frame(360, 720, 1080, b'\x60' * (360 * 720 * 3))
        target = Control((20, 160, 340, 280), 'TextInput', True, text='old',
            identifier='body', native_id='12345678901234', runtime_id='field-1',
            native_surface=True, window_id='0:141')
        other = replace(target, identifier='other', bounds=(20, 320, 340, 400),
                        native_id='12345678901235', runtime_id='field-2', text='other field')
        controls, inspectors = [(target, other)], []

        def inspect(**_):
            inspectors.append(threading.get_ident())
            return controls[0]

        def write(text):
            controls[0] = (replace(target, text=text), other)

        session.inspect_controls = inspect
        session.replace_focused_text = Mock(side_effect=write)
        session.replace_native_control_text = Mock()
        session.focus_text_at = Mock()
        session.send_input = Mock()
        canvas = MirrorCanvas()
        canvas.set_frame(session.latest_frame)
        canvas.keyboard_enabled = True
        panel = MirrorTextPanel(preview=canvas)
        host = SimpleNamespace(current_device=lambda: session.device, _session=session,
                               input_panel=panel, status=panel.status)
        canvas.input_requested.connect(lambda kind, payload: DeviceMirrorPanel._input(host, kind, payload))
        panel.bind(session)
        panel.resume()
        panel.resize(850, 780)
        panel.show()
        try:
            self.app.processEvents()
            rect = canvas.image_rect()
            point = QPoint(round(rect.left() + 50 * rect.width() / 360),
                           round(rect.top() + 200 * rect.height() / 720))
            QTest.mouseClick(canvas, Qt.MouseButton.LeftButton, pos=point)
            self.wait_for(lambda: bool(panel.phone.fields) and not panel._query_busy)
            self.assertIsNotNone(panel._clicked_focus)
            self.assertTrue(all(not control.focused for control in controls[0]))
            field = next(field for field in panel.phone.fields.values() if field.control.identifier == 'body')
            QTest.mouseClick(field.editor.viewport(), Qt.MouseButton.LeftButton)
            field.editor.setPlainText('中文🙂\n末尾')
            QTest.mouseClick(field.editor.confirm, Qt.MouseButton.LeftButton)
            self.wait_for(lambda: not panel._write_busy)
            self.assertIn('已回填到设备', panel.status.text())
            self.assertEqual(controls[0][0].text, '中文🙂\n末尾')
            self.assertEqual(controls[0][1], other)
            self.assertFalse(field.dirty)
            self.assertTrue(all(thread != threading.get_ident() for thread in inspectors))
            session.replace_focused_text.assert_called_once_with('中文🙂\n末尾')
            session.focus_text_at.assert_not_called()
            session.replace_native_control_text.assert_not_called()
            self.assertEqual([call.args[0] for call in session.send_input.call_args_list],
                             ['touch_down', 'touch_up'])
            panel.pause()
            panel.resume()
            self.assertEqual(panel.phone.fields, {})
        finally:
            session._cancelled.set()
            panel.shutdown()
            self.wait_for(lambda: not panel._jobs)
            panel.close()
            panel.deleteLater()


if __name__ == '__main__':
    unittest.main()
