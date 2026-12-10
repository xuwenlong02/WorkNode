"""Cross-platform gestures and native comparison widgets, without device input."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from pathlib import Path
import tempfile
from contextlib import nullcontext
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication
from core.devices import DeviceRef
from core.devices.comparison import ComparisonInput
from core.devices.mirroring import Frame, MirrorEvent
from ui.components.device_compare_page import DeviceComparePage


def session(platform, serial, width=100, height=200, owner='project'):
    return SimpleNamespace(device=DeviceRef(platform, serial), id=platform+serial,
        latest_frame=Frame(width, height, width*3, b'\x80'*width*height*3),
        mode='embedded', state='streaming', owner=owner, message='ready',
        send_input=Mock(), stop=Mock(), flush_inputs=Mock())


class GestureTests(unittest.TestCase):
    def setUp(self):
        self.a = session('harmony', 'A', 101, 201)
        self.b = session('android', 'B', 201, 401)
        self.router = ComparisonInput()
        self.router.sessions = {self.a.device.key: self.a, self.b.device.key: self.b}
        self.router.master = self.a.device.key
        self.router.targets = set(self.router.sessions)

    def send(self, kind, x=50, y=100, source=None):
        return self.router.dispatch(source or self.a.device.key, kind, dict(x=x, y=y))

    def test_default_is_independent_then_scaled_down_move_up_reaches_both_platforms(self):
        self.assertFalse(self.router.enabled)
        self.send('touch_down'); self.send('touch_up')
        self.b.send_input.assert_not_called()
        self.router.enabled = True
        self.assertFalse(self.send('touch_down'))
        self.b.send_input.assert_called_with('touch_down', x=100, y=200)
        self.send('touch_move', 100, 200)
        self.b.send_input.assert_called_with('touch_move', x=200, y=400)
        self.send('touch_up', -30, 900)
        self.b.send_input.assert_called_with('touch_up', x=0, y=400)
        self.assertFalse(self.router._gestures)

    def test_follower_is_local_and_unchecked_target_never_receives_input(self):
        self.router.enabled = True
        self.send('touch_down', source=self.b.device.key)
        self.a.send_input.assert_not_called()
        self.router.targets.clear()
        self.send('touch_down')
        self.assertEqual(self.b.send_input.call_count, 1)

    def test_pause_finishes_pressed_gestures_before_changing_targets(self):
        self.router.enabled = True
        self.send('touch_down')
        self.router.targets.clear()
        self.router.pause()
        self.b.send_input.assert_called_with('touch_up', x=100, y=200)
        self.assertFalse(self.router._gestures)
        self.assertFalse(self.router.enabled)

    def test_rotated_target_released_and_sync_disabled(self):
        self.router.enabled = True
        self.send('touch_down')
        self.b.latest_frame = Frame(401, 201, 1203, b'\0'*401*201*3)
        errors = self.send('touch_move')
        self.assertIn(self.b.device.key, errors)
        self.assertFalse(self.router.enabled)
        self.b.send_input.assert_called_with('touch_up', x=100, y=200)

    def test_queue_error_pauses_and_unready_target_prevents_partial_down(self):
        self.router.enabled = True
        self.b.latest_frame = None
        self.assertTrue(self.send('touch_down'))
        self.a.send_input.assert_not_called()
        self.b.latest_frame = Frame(1, 1, 3, b'\0'*3)
        self.router.enabled = True
        self.b.send_input.side_effect = RuntimeError('queue full')
        errors = self.router.dispatch(self.a.device.key, 'key', {'key': 'back'})
        self.assertEqual(errors[self.b.device.key], 'queue full')
        self.assertFalse(self.router.enabled)

    def test_named_keys_keep_platform_mapping_and_raw_codes_rejected(self):
        self.router.enabled = True
        self.router.dispatch(self.a.device.key, 'key', {'key': 'home'})
        for item in (self.a, self.b):
            item.send_input.assert_called_with('key', key='home')
        self.assertTrue(self.router.dispatch(self.a.device.key, 'key', {'key_code': 1}))
        self.assertEqual(self.b.send_input.call_count, 1)

    def test_stale_source_picture_after_rotation_does_not_inject_wrong_coordinate(self):
        self.router.enabled = True
        errors = self.router.dispatch(self.a.device.key, 'touch_down', {'x':50,'y':100}, (201,101))
        self.assertTrue(errors)
        self.a.send_input.assert_not_called()
        self.b.send_input.assert_not_called()


class CompareWidgetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.a = session('harmony', 'A')
        self.b = session('android', 'B')
        self.manager = Mock()
        self.manager.sessions.return_value = (self.a,)
        self.manager.start.return_value = self.b
        self.unsubscribe = Mock()
        self.manager.subscribe.return_value = self.unsubscribe
        self.dialog = DeviceComparePage(Mock(), self.manager,
            [self.a.device, self.b.device, DeviceRef('android','offline',state='unauthorized')], 'project')
        self.addCleanup(self.dialog.deleteLater)
        self.addCleanup(self.dialog.shutdown)

    def test_reuse_same_project_and_new_android_embedded_without_duplicate_lease(self):
        self.dialog.add_device(self.a.device)
        self.manager.start.assert_not_called()
        self.dialog.add_device(self.b.device)
        self.assertTrue(self.manager.start.call_args.args[2]['android_embedded'])
        self.assertEqual(len(self.dialog.tiles), 2)
        self.assertFalse(self.dialog.sync.isChecked())
        self.assertTrue(self.dialog.devices.topLevelItem(2).isDisabled())
        self.dialog.shutdown()
        self.a.stop.assert_not_called()
        self.b.stop.assert_called_once()
        self.unsubscribe.assert_called_once()

    def test_other_project_external_or_stopping_session_is_not_taken_over(self):
        self.a.owner = 'someone-else'
        with self.assertRaisesRegex(RuntimeError, '其他项目'):
            self.dialog.add_device(self.a.device)
        self.a.owner = 'project'
        self.a.mode = 'external_window'
        with self.assertRaisesRegex(RuntimeError, '独立窗口'):
            self.dialog.add_device(self.a.device)
        self.manager.start.assert_not_called()

    def test_frames_are_independent_bounded_and_stale_event_is_ignored(self):
        for item in (self.a, self.b):
            self.dialog.add_device(item.device)
        first = Frame(2, 1, 6, b'\x11'*6)
        second = Frame(3, 1, 9, b'\x22'*9)
        for _ in range(100):
            self.dialog._receive(MirrorEvent('frame', self.a.id, self.a.device.key, frame=first))
            self.dialog._receive(MirrorEvent('frame', self.b.id, self.b.device.key, frame=second))
        self.assertEqual(len(self.dialog._frames), 2)
        self.dialog._receive(MirrorEvent('frame', 'stale', self.a.device.key, frame=second))
        self.dialog.paint_frames()
        self.assertEqual(self.dialog.tiles[self.a.device.key][1].image.width(), 2)
        self.assertEqual(self.dialog.tiles[self.b.device.key][1].image.width(), 3)

    def test_master_change_and_input_error_pause_sync_and_remove_stops_only_owned(self):
        for item in (self.a, self.b):
            self.dialog.add_device(item.device)
        self.dialog.sync.setChecked(True)
        self.assertTrue(self.dialog.router.enabled)
        self.b.send_input.side_effect = RuntimeError('disconnected')
        self.dialog._key('back')
        self.assertFalse(self.dialog.sync.isChecked())
        self.assertIn('disconnected', self.dialog.status.text())
        self.b.send_input.side_effect = None
        self.dialog.sync.setChecked(True)
        self.dialog.master.setCurrentIndex(1)
        self.assertFalse(self.dialog.router.enabled)
        self.dialog.remove_device(self.a.device.key)
        self.a.stop.assert_not_called()
        self.dialog.remove_device(self.b.device.key)
        self.b.stop.assert_called_once()

    def test_comparison_capture_exports_distinct_images_and_device_manifest(self):
        import json
        for item in (self.a, self.b):
            self.dialog.add_device(item.device)
        with tempfile.TemporaryDirectory() as folder, patch(
                'ui.components.device_compare_page.QFileDialog.getExistingDirectory', return_value=folder):
            self.dialog.capture()
            destination = next(Path(folder).iterdir())
            data = json.loads((destination/'comparison.json').read_text(encoding='utf-8'))
            self.assertEqual([d['platform'] for d in data['devices']], ['harmony', 'android'])
            self.assertTrue((destination/'1.png').read_bytes().startswith(b'\x89PNG'))
            self.assertTrue((destination/'2.png').is_file())

    def test_device_limit_and_removed_device_do_not_retain_frame_mailboxes(self):
        extra = [session('android',str(i)) for i in range(4)]
        self.manager.sessions.return_value = (self.a,*extra)
        self.dialog.add_device(self.a.device)
        for item in extra[:3]:
            self.dialog.add_device(item.device)
        with self.assertRaisesRegex(RuntimeError, '最多'):
            self.dialog.add_device(extra[3].device)
        self.dialog.remove_device(extra[0].device.key)
        self.dialog._receive(MirrorEvent('frame',extra[0].id,extra[0].device.key,frame=extra[0].latest_frame))
        self.assertNotIn(extra[0].device.key, self.dialog._frames)

    def test_refresh_is_async_and_closed_window_ignores_result(self):
        jobs = []
        self.dialog.submit = lambda fn, ok, fail: jobs.append((fn,ok,fail))
        self.dialog.refresh_devices()
        self.assertFalse(self.dialog.refresh.isEnabled())
        self.dialog.shutdown()
        jobs[0][1]([])
        self.assertEqual(self.dialog.devices.topLevelItemCount(), 3)

    def test_background_disconnection_removes_dead_tile_and_pauses_sync(self):
        self.dialog.service.discovery_errors = {}
        self.dialog.service.operation.side_effect = lambda owner: nullcontext()
        self.dialog.add_device(self.a.device)
        self.dialog.add_device(self.b.device)
        self.dialog.router.enabled = True
        jobs = []
        self.dialog.submit = lambda fn, ok, fail: jobs.append((fn, ok, fail))
        self.dialog.service.discover.return_value = [self.a.device]
        self.dialog.on_show()
        self.dialog.presence.timer.timeout.emit()
        fn, ok, _ = jobs.pop()
        ok(fn())
        self.assertNotIn(self.b.device.key, self.dialog.tiles)
        self.assertIn(self.a.device.key, self.dialog.tiles)
        self.assertFalse(self.dialog.router.enabled)
        self.a.stop.assert_not_called()
        self.b.stop.assert_called_once()
        self.dialog.on_leave()
        self.assertFalse(self.dialog.presence.timer.isActive())

    def test_project_switch_clears_comparison_tiles_and_keeps_borrowed_session(self):
        for item in (self.a,self.b):
            self.dialog.add_device(item.device)
        self.dialog.router.enabled = True
        self.dialog.set_workspace('other-project')
        self.assertEqual(self.dialog.tiles,{})
        self.assertEqual(self.dialog.owner,'other-project')
        self.assertFalse(self.dialog.router.enabled)
        self.a.stop.assert_not_called()
        self.b.stop.assert_called_once()

    def test_keyboard_text_is_not_broadcast_to_synchronized_followers(self):
        for item in (self.a,self.b): self.dialog.add_device(item.device)
        self.dialog.sync.setChecked(True)
        self.dialog.tiles[self.b.device.key][1].keyboard_requested.emit('text',{'text':'只给当前设备'})
        self.b.send_input.assert_called_once_with('text',text='只给当前设备')
        self.a.send_input.assert_not_called()


if __name__ == '__main__':
    unittest.main()
