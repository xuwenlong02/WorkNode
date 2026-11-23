"""Real script scheduling, native gesture packets and gapless frame composition."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from pathlib import Path
import json
import struct
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from PyQt6.QtGui import QImage, QColor
from PyQt6.QtWidgets import QApplication, QDialog

from core.devices import DeviceRef
from core.devices.controls import Control
from core.devices.action_script import parse_script, run_script, gesture_paths, find_target
from core.devices.mirroring import Frame
from core.devices.mirroring.android import control_packet
from core.devices.mirroring.gestures import android_gesture, harmony_gesture
from ui.components.comparison_recording import compose_frames, composition_sizes, ComparisonRecording
from ui.components.device_script_dialog import DeviceScriptDialog, EXAMPLE
from tests.test_device_comparison import session


def script(*steps):
    return dict(version=1, name='QA', steps=list(steps))


class ScriptTests(unittest.TestCase):
    def test_validation_rejects_unknown_commands_and_unbounded_or_invalid_values(self):
        self.assertEqual(parse_script(json.dumps(EXAMPLE)), EXAMPLE)
        for step in (dict(action='shell', command='anything'), dict(action='key', key='power'),
                     dict(action='tap', point=[True, .5]), dict(action='wait', ms=float('nan')),
                     dict(action='pinch', center=[.5, .5], start=.5, end=.5),
                     dict(action='tap', target={'text': ''}), dict(action='wait', ms=60001),
                     dict(action='tap', point=[.5, .5], target={'id': 'x'}),
                     dict(action='text', point=[.5, .5], text='x\0y')):
            with self.subTest(step=step), self.assertRaises(ValueError):
                parse_script(json.dumps(script(step)))
        invalid = script(dict(action='wait', ms=0))
        invalid['version'] = True
        with self.assertRaises(ValueError):
            parse_script(json.dumps(invalid))

    def test_devices_execute_same_step_concurrently_with_a_barrier_before_next(self):
        a, b = session('android', 'A'), session('harmony', 'B', 200, 400)
        barrier = threading.Barrier(2, timeout=3)
        done, seen, lock = set(), [], threading.Lock()
        def execute(key, action, cancel):
            if action['title'] == 'first':
                barrier.wait()  # Sequential execution fails this test.
                if key == 'B':
                    time.sleep(.03)
                with lock:
                    done.add(key)
            else:
                with lock:
                    self.assertEqual(done, {'A', 'B'})
            seen.append((key, action['title'], action['size']))
        a.execute_script_action = lambda action, cancel: execute('A', action, cancel)
        b.execute_script_action = lambda action, cancel: execute('B', action, cancel)
        result = run_script(script(dict(action='tap', point=[.5, .5], title='first'),
                                   dict(action='key', key='back', title='second')),
                            {'A': a, 'B': b}, threading.Event())
        self.assertEqual(len(seen), 4)
        self.assertIn(('B', 'first', (200, 400)), seen)
        self.assertIn('2', result)

    def test_missing_ambiguous_target_or_outside_pinch_prevents_the_whole_step(self):
        a, b = session('android', 'A'), session('harmony', 'B')
        good = Control((10, 20, 40, 60), 'Button', False, label='Go')
        a.inspect_controls = Mock(return_value=[good])
        b.inspect_controls = Mock(return_value=[])
        a.execute_script_action, b.execute_script_action = Mock(), Mock()
        for step in (dict(action='tap', target={'text': 'Go'}),
                     dict(action='pinch', center=[0, 0], start=.6, end=.2)):
            with self.subTest(step=step), self.assertRaises(RuntimeError):
                run_script(script(step), {'A': a, 'B': b}, threading.Event())
            a.execute_script_action.assert_not_called()
            b.execute_script_action.assert_not_called()
        with self.assertRaises(ValueError):
            find_target([good, Control((10, 100, 40, 160), 'Button', False, label='Go')], {'text': 'Go'})

    def test_each_device_resolves_its_own_control_and_failure_stops_later_steps(self):
        a, b = session('android', 'A'), session('harmony', 'B', 200, 400)
        a.inspect_controls = Mock(return_value=[Control((10, 20, 40, 60), 'Button', False, label='Go')])
        b.inspect_controls = Mock(return_value=[Control((80, 120, 120, 160), 'Button', False, label='Go')])
        a.execute_script_action = Mock()
        b.execute_script_action = Mock()
        run_script(script(dict(action='tap', target={'text': 'Go'})), {'A': a, 'B': b}, threading.Event())
        ap = gesture_paths(a.execute_script_action.call_args.args[0])[0]
        bp = gesture_paths(b.execute_script_action.call_args.args[0])[0]
        self.assertEqual(ap[0][0], [25, 40])
        self.assertEqual(bp[0][0], [100, 140])
        a.execute_script_action.reset_mock()
        b.execute_script_action.reset_mock()
        b.execute_script_action.side_effect = RuntimeError('injected failure')
        with self.assertRaisesRegex(RuntimeError, 'injected failure'):
            run_script(script(dict(action='key', key='back'), dict(action='key', key='home')),
                       {'A': a, 'B': b}, threading.Event())
        self.assertLessEqual(a.execute_script_action.call_count, 1)
        self.assertEqual(b.execute_script_action.call_count, 1)

    def test_cancel_interrupts_wait_and_never_starts_next_action(self):
        a = session('android', 'A')
        a.execute_script_action = Mock()
        cancel = threading.Event()
        timer = threading.Timer(.02, cancel.set)
        timer.start()
        try:
            with self.assertRaisesRegex(RuntimeError, '停止'):
                run_script(script(dict(action='wait', ms=5000), dict(action='key', key='back')), {'A': a}, cancel)
        finally:
            timer.join()
        a.execute_script_action.assert_not_called()


class NativeGestureTests(unittest.TestCase):
    def test_input_barrier_waits_for_the_previous_touch_up(self):
        from core.devices.mirroring.manager import MirrorSession
        from core.devices.mirroring.models import MirrorOptions
        instance = MirrorSession(SimpleNamespace(service=Mock()), DeviceRef('android', 'QA'),
                                 'QA', MirrorOptions(android_embedded=True), Mock())
        instance.state = 'streaming'
        instance.latest_frame = Frame(100, 200, 300, b'\x80'*60000)
        entered, release, finished = threading.Event(), threading.Event(), threading.Event()
        def send(command):
            self.assertEqual(command['type'], 'touch_up')
            entered.set()
            self.assertTrue(release.wait(3))
        instance._android = SimpleNamespace(send=send)
        worker = threading.Thread(target=instance._input_loop)
        worker.start()
        waiter = None
        try:
            instance.send_input('touch_up', x=20, y=30)
            self.assertTrue(entered.wait(3))
            def flush():
                instance.flush_inputs(threading.Event())
                finished.set()
            waiter = threading.Thread(target=flush)
            waiter.start()
            self.assertFalse(finished.wait(.02))
            release.set()
            self.assertTrue(finished.wait(3))
        finally:
            release.set()
            instance._cancelled.set()
            instance._input_ready.set()
            worker.join(3)
            if waiter:
                waiter.join(3)

    def test_scrcpy_pinch_has_two_down_fingers_and_releases_both_on_cancel(self):
        packets, cancel = [], threading.Event()
        def send(kind, finger, point):
            packets.append(control_packet(dict(type=kind, finger=finger, x=point[0], y=point[1]), (200, 400)))
            if kind == 'touch_move':
                cancel.set()
        with self.assertRaisesRegex(RuntimeError, '停止'):
            android_gesture(send, [[[20, 200], [80, 200]], [[180, 200], [120, 200]]],
                            500, cancel, lambda: None)
        decoded = [struct.unpack('>BBQiiHHHII', value) for value in packets]
        self.assertEqual([p[1] for p in decoded[:2]], [0, 0])
        self.assertEqual([p[2] for p in decoded[:2]], [(1 << 64)-2, (1 << 64)-3])
        self.assertEqual([p[1] for p in decoded[-2:]], [1, 1])
        self.assertEqual({p[2] for p in decoded[-2:]}, {(1 << 64)-2, (1 << 64)-3})

    def test_harmony_builds_native_two_finger_matrix_and_releases_handle(self):
        rpc = Mock()
        def call(api, args, caller):
            return {'x': 400, 'y': 800} if api == 'Driver.getDisplaySize' else (
                'PointerMatrix#42' if api == 'PointerMatrix.create' else True)
        rpc.call.side_effect = call
        paths = [[[20, 200], [80, 200]], [[180, 200], [120, 200]]]
        harmony_gesture(rpc, paths, 600, (200, 400))
        rpc.call.assert_any_call('PointerMatrix.create', [2, 20], '')
        points = [c.args for c in rpc.call.call_args_list if c.args[0] == 'PointerMatrix.setPoint']
        self.assertEqual(len(points), 40)
        self.assertEqual({c[1][0] for c in points}, {0, 1})
        self.assertEqual(points[0][1], [0, 0, {'x': 40, 'y': 401}])
        rpc.release.assert_called_once_with(['PointerMatrix#42'])
        rpc.call.side_effect = lambda api, args, caller: {'x': 800, 'y': 400} if api == 'Driver.getDisplaySize' else True
        with self.assertRaisesRegex(RuntimeError, '方向'):
            harmony_gesture(rpc, paths, 600, (200, 400))

    def test_mirror_session_uses_existing_android_stream_and_harmony_rpc(self):
        from core.devices.mirroring.manager import MirrorSession
        from core.devices.mirroring.models import MirrorOptions
        for platform in ('android', 'harmony'):
            manager = SimpleNamespace(service=Mock())
            instance = MirrorSession(manager, DeviceRef(platform, 'QA'), 'QA', MirrorOptions(android_embedded=True), Mock())
            instance.state = 'streaming'
            instance.latest_frame = Frame(100, 200, 300, b'\x80'*60000)
            action = dict(action='pinch', size=(100, 200), center=[.5, .5], start=.6, end=.2, duration_ms=100)
            if platform == 'android':
                control = Mock()
                instance._android = SimpleNamespace(_lock=threading.RLock(), control=control)
                instance.execute_script_action(action, threading.Event())
                packets = [struct.unpack('>BBQiiHHHII', c.args[0]) for c in control.sendall.call_args_list]
                self.assertEqual([p[1] for p in packets[:2]], [0, 0])
                self.assertEqual([p[1] for p in packets[-2:]], [1, 1])
            else:
                instance._resources = {'forwards': [{'remote': 'localabstract:uitest_socket', 'local': 'tcp:12345'}]}
                with patch('core.devices.hypium_text.HypiumRpc') as rpc_type, \
                     patch('core.devices.mirroring.gestures.harmony_gesture') as gesture:
                    instance.execute_script_action(action, threading.Event())
                    self.assertEqual(rpc_type.call_args.args[:2], ('127.0.0.1', 12345))
                    gesture.assert_called_once()
            instance.service.shell.assert_not_called()


class ComparisonVideoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    @staticmethod
    def image(width, height, color):
        result = QImage(width, height, QImage.Format.Format_RGB888)
        result.fill(QColor(color))
        return result

    def test_composition_has_no_gap_preserves_both_complete_images_and_bounds(self):
        a, b = self.image(100, 200, '#ff0000'), self.image(200, 300, '#0000ff')
        a.setPixelColor(0, 0, QColor('#00ff00'))
        sizes = composition_sizes([a, b])
        combined = compose_frames([a, b], sizes)
        self.assertEqual(combined.height(), 300)
        self.assertEqual(combined.width(), sum(w for w, _ in sizes))
        seam = sizes[0][0]
        self.assertEqual(combined.pixelColor(seam-1, 150).name(), '#ff0000')
        self.assertEqual(combined.pixelColor(seam, 150).name(), '#0000ff')
        self.assertEqual(combined.pixelColor(0, 0).name(), '#00ff00')
        for width, height in composition_sizes([self.image(1000, 100, '#fff')]*4):
            self.assertEqual(width % 2, 0)
            self.assertEqual(height % 2, 0)
            self.assertLessEqual(width*4, 3840)

    def test_session_change_stops_video_without_stopping_borrowed_mirrors(self):
        entries = [(('A', 'one'), self.image(100, 200, '#f00')), (('B', 'two'), self.image(200, 400, '#00f'))]
        recording = ComparisonRecording(lambda: entries)
        self.addCleanup(recording.deleteLater)
        with patch.object(recording.recorder, 'start'), patch.object(recording.recorder, 'stop') as stop:
            recording.start('unused.mp4')
            entries[0] = (('A', 'new'), entries[0][1])
            recording.update()
            stop.assert_called_once()
            self.assertIn('变化', recording.reason)
            self.assertFalse(recording.timer.isActive())

    def test_dialog_preview_editor_and_close_cancel_running_job(self):
        dialog = DeviceScriptDialog('QA', {'A': session('android', 'A')})
        self.addCleanup(dialog.deleteLater)
        dialog.set_script(EXAMPLE)
        self.assertEqual(dialog.steps.topLevelItemCount(), 4)
        self.assertTrue(dialog.execute.isEnabled())
        dialog.source.setPlainText('{"invalid":1}')
        self.assertFalse(dialog.execute.isEnabled())
        with patch('utils.async_worker.run_cpu', return_value=Mock()) as worker:
            dialog.set_script(EXAMPLE)
            dialog.execute_script()
            self.assertIsNotNone(dialog.job)
            self.assertFalse(dialog.source.isEnabled())
            dialog.reject()
            self.assertTrue(dialog.cancel.is_set())
            self.assertIsNotNone(dialog.job)
            worker.call_args.args[1]('Stopped')
            self.assertIsNone(dialog.job)
            self.assertEqual(dialog.result(), QDialog.DialogCode.Rejected)

    def test_ai_generation_populates_preview_without_executing_a_device(self):
        device = session('android', 'A')
        device.execute_script_action = Mock()
        dialog = DeviceScriptDialog('QA', {'A': device})
        self.addCleanup(dialog.deleteLater)
        dialog.requirements.setPlainText('Swipe up, pinch in and out')
        draft = Mock(generated=EXAMPLE)
        draft.exec.return_value = QDialog.DialogCode.Accepted
        with patch('core.ai_module.ai_config.load_config', return_value=Mock()), \
             patch('ui.components.device_script_dialog.AIDraftDialog', return_value=draft) as factory:
            dialog.generate_script()
        self.assertEqual(dialog.steps.topLevelItemCount(), 4)
        self.assertIsNone(dialog.job)
        self.assertIn('pinch', factory.call_args.kwargs['system_prompt'])
        device.execute_script_action.assert_not_called()

    def test_page_opens_current_targets_and_recording_keeps_borrowed_sessions(self):
        from ui.components.device_compare_page import DeviceComparePage
        with tempfile.TemporaryDirectory() as project:
            a, b = session('android', 'A', owner=project), session('harmony', 'B', owner=project)
            manager = Mock()
            manager.subscribe.return_value = lambda: None
            manager.sessions.return_value = [a, b]
            page = DeviceComparePage(Mock(), manager, [a.device, b.device], project)
            self.addCleanup(page.deleteLater)
            for current in (a, b):
                page.add_device(current.device)
            with patch('ui.components.device_compare_page.QFileDialog.getSaveFileName',
                       return_value=(str(Path(project)/'comparison.mp4'), '')), \
                 patch.object(page.recording.recorder, 'start') as start:
                page.toggle_recording()
                self.assertEqual(start.call_count, 1)
                encoded_image = start.call_args.args[1]
                self.assertEqual((encoded_image.width(), encoded_image.height()), (200, 200))
                page.recording.timer.stop()
            page.open_script()
            self.assertEqual(set(page.script_dialog.sessions), {a.device.key, b.device.key})
            page._script_busy(True)
            page._input(a.device.key, 'key', {'key': 'home'})
            a.send_input.assert_not_called()
            page._script_busy(False)
            page.set_workspace('other')
            self.assertIsNone(page.script_dialog)
            a.stop.assert_not_called()
            b.stop.assert_not_called()
            page.shutdown()


if __name__ == '__main__':
    unittest.main()
