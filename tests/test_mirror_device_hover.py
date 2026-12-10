"""Native mouse hover packets and Qt routing, without contacting a device."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import struct
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

from PyQt6.QtCore import QEvent, QPointF, Qt
from PyQt6.QtGui import QMouseEvent
from PyQt6.QtTest import QSignalSpy
from PyQt6.QtWidgets import QApplication

from core.devices import DeviceRef
from core.devices.mirroring import Frame, MirrorOptions, MirrorError
from core.devices.mirroring.android import control_packet
from core.devices.mirroring.manager import MirrorSession
from ui.components.mirror_canvas import MirrorCanvas
from ui.components.mirror_interaction import MirrorInteraction
from ui.components.device_compare_page import DeviceComparePage
from tests.test_device_comparison import session


class NativeHoverTests(unittest.TestCase):
    def test_android_uses_real_mouse_hover_not_a_finger_or_button_press(self):
        packet = control_packet(dict(type='mouse_hover', x=120, y=240), (300, 600))
        decoded = struct.unpack('>BBQiiHHHII', packet)
        self.assertEqual(decoded, (2, 7, (1 << 64)-1, 120, 240, 300, 600, 0xffff, 0, 0))
        finger = control_packet(dict(type='touch_move', x=120, y=240), (300, 600))
        self.assertNotEqual(packet, finger)

    def test_validation_coalesces_hover_without_reordering_clicks_keys_or_barriers(self):
        for platform in ('android', 'harmony'):
            with self.subTest(platform=platform):
                current = MirrorSession(SimpleNamespace(service=Mock()), DeviceRef(platform, 'QA'),
                    'QA', MirrorOptions(android_embedded=True), None)
                current.state = 'streaming'
                current.latest_frame = Frame(100, 200, 300, b'\x80'*60000)
                for point in ((-1, 0), (100, 0), (0, 200), (True, 1), (1.5, 2)):
                    with self.assertRaises(MirrorError):
                        current.send_input('mouse_hover', x=point[0], y=point[1])
                for i in range(2000):
                    current.send_input('mouse_hover', x=i%100, y=i%200)
                self.assertEqual(len(current._input), 1)
                self.assertEqual(current._input[0], dict(type='mouse_hover', x=99, y=199))
                current.send_input('touch_down', x=10, y=20)
                current.send_input('touch_up', x=10, y=20)
                current.send_input('key', key='home')
                current.send_input('mouse_hover', x=30, y=40)
                current.send_input('barrier', request_id='a'*32)
                self.assertEqual([c['type'] for c in current._input],
                    ['mouse_hover', 'touch_down', 'touch_up', 'key', 'mouse_hover', 'barrier'])
                current.state = 'stopped'
                with self.assertRaises(MirrorError):
                    current.send_input('mouse_hover', x=1, y=2)


class HoverUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.canvas = MirrorCanvas()
        self.canvas.resize(600, 600)
        self.canvas.set_frame(Frame(100, 200, 300, b'\x80'*60000))
        self.current = session('harmony', 'QA')
        self.current.inspect_controls = Mock()
        self.interaction = MirrorInteraction(self.canvas)
        self.interaction.bind(self.current)
        self.addCleanup(self.canvas.deleteLater)
        self.addCleanup(self.interaction.shutdown)

    def enable(self):
        self.canvas.device_hover_action.setChecked(True)
        self.canvas.cancel_device_hover()

    def move(self, point=None):
        point = point or self.canvas.image_rect().center()
        self.canvas.mouseMoveEvent(QMouseEvent(QEvent.Type.MouseMove, point, point,
            Qt.MouseButton.NoButton, Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier))

    def test_default_off_then_rate_limited_latest_coordinate_reaches_device(self):
        self.move()
        self.canvas._flush_device_hover()
        self.current.send_input.assert_not_called()
        self.assertFalse(self.canvas.hasMouseTracking())
        self.enable()
        spy = QSignalSpy(self.canvas.device_hover_requested)
        for i in range(20):
            self.move(QPointF(300+i, 300+i))
        self.assertTrue(self.canvas.hasMouseTracking())
        self.current.send_input.assert_not_called()
        self.assertTrue(spy.wait(500), 'Native hover timer did not emit')
        point = self.canvas.device_point(QPointF(319, 319))
        self.current.send_input.assert_called_once_with('mouse_hover', x=point[0], y=point[1])
        self.move(QPointF(319, 319))
        self.canvas._flush_device_hover()
        self.assertEqual(self.current.send_input.call_count, 1)
        self.current.inspect_controls.assert_not_called()

    def test_mapping_and_real_hover_have_independent_switches(self):
        self.enable()
        self.canvas.mapping_action.setChecked(True)
        self.canvas.mapping_action.setChecked(False)
        self.assertTrue(self.canvas.hasMouseTracking())
        self.assertTrue(self.canvas.device_hover_enabled)
        self.canvas.mapping_action.setChecked(True)
        self.canvas.device_hover_action.setChecked(False)
        self.assertTrue(self.canvas.hasMouseTracking())
        self.move()
        self.canvas._flush_device_hover()
        self.current.send_input.assert_not_called()
        self.canvas.mapping_action.setChecked(False)
        self.assertFalse(self.canvas.hasMouseTracking())

    def test_pending_moves_are_discarded_on_leave_letterbox_rotation_rebind_and_pause(self):
        for change in ('leave', 'letterbox', 'rotation', 'rebind', 'pause', 'clear'):
            with self.subTest(change=change):
                self.canvas.set_frame(Frame(100, 200, 300, b'\x80'*60000))
                self.interaction.bind(self.current)
                self.enable()
                self.current.send_input.reset_mock()
                self.move()
                if change == 'leave':
                    self.canvas.leaveEvent(QEvent(QEvent.Type.Leave))
                elif change == 'letterbox':
                    self.move(QPointF(10, 10))
                elif change == 'rotation':
                    self.canvas.set_frame(Frame(200, 100, 600, b'\x80'*60000))
                elif change == 'rebind':
                    other = session('android', 'OTHER')
                    self.interaction.bind(other)
                elif change == 'pause':
                    self.interaction.pause()
                else:
                    self.canvas.clear()
                self.canvas._flush_device_hover()
                self.current.send_input.assert_not_called()
                if change == 'rebind':
                    other.send_input.assert_not_called()

    def test_touch_press_cancels_hover_then_release_resumes_without_fake_clicks(self):
        self.enable()
        actions = []
        self.canvas.input_requested.connect(lambda kind, payload: actions.append(kind))
        pos = self.canvas.image_rect().center()
        self.move(pos)
        press = QMouseEvent(QEvent.Type.MouseButtonPress, pos, pos, Qt.MouseButton.LeftButton,
                            Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
        self.canvas.mousePressEvent(press)
        self.canvas._flush_device_hover()
        self.current.send_input.assert_not_called()
        self.move(pos+QPointF(10, 10))
        release = QMouseEvent(QEvent.Type.MouseButtonRelease, pos, pos, Qt.MouseButton.LeftButton,
                              Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier)
        self.canvas.mouseReleaseEvent(release)
        self.canvas._flush_device_hover()
        self.assertEqual(actions, ['touch_down', 'touch_move', 'touch_up'])
        self.current.send_input.assert_called_once_with('mouse_hover', x=50, y=100)

    def test_input_failure_switches_hover_off_without_repeated_sends(self):
        self.enable()
        self.current.send_input.side_effect = RuntimeError('fixture unavailable')
        messages = []
        self.interaction.message.connect(messages.append)
        self.move()
        self.canvas._flush_device_hover()
        self.assertFalse(self.canvas.device_hover_enabled)
        self.assertIn('fixture unavailable', messages[-1])
        self.move()
        self.canvas._flush_device_hover()
        self.assertEqual(self.current.send_input.call_count, 1)

    def test_comparison_hover_is_local_and_script_pause_cancels_pending_move(self):
        a, b = session('harmony', 'A'), session('android', 'B')
        manager = Mock()
        manager.subscribe.return_value = lambda: None
        manager.sessions.return_value = [a, b]
        page = DeviceComparePage(Mock(), manager, [a.device, b.device], 'project')
        self.addCleanup(page.deleteLater)
        self.addCleanup(page.shutdown)
        page.add_device(a.device)
        page.add_device(b.device)
        page.sync.setChecked(True)
        canvas = page.tiles[a.device.key][1]
        canvas.device_hover_action.setChecked(True)
        canvas.cancel_device_hover()
        canvas._queue_device_hover((20, 30))
        canvas._flush_device_hover()
        a.send_input.assert_called_once_with('mouse_hover', x=20, y=30)
        b.send_input.assert_not_called()
        self.assertTrue(page.router.enabled)
        a.send_input.reset_mock()
        canvas._queue_device_hover((30, 40))
        page._script_busy(True)
        canvas._flush_device_hover()
        a.send_input.assert_not_called()
        page._script_busy(False)


if __name__ == '__main__':
    unittest.main()
