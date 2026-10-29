"""Native target controls with finite fake device requests and no WebEngine."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from contextlib import contextmanager
import threading
import unittest
from unittest.mock import patch

from PyQt6.QtCore import QEventLoop, QTimer, Qt
from PyQt6.QtWidgets import QApplication

from core.devices.models import DeviceRef
from ui.components.profiler_target_picker import ProfilerTargetPicker


TARGETS = dict(applications=[dict(application='com.example.app', debuggable=True,
                                processes=[dict(pid=31, name='com.example.app')]),
                            dict(application='com.example.other', debuggable=False, processes=[])],
               processes=[dict(pid=31, name='com.example.app'),
                          dict(pid=32, name='com.example.app:worker'),
                          dict(pid=70, name='com.example.other')], warnings=[])

# comm 截断场景：设备 ps 的 NAME 列最长 15 字符（TASK_COMM_LEN-1），长包名只剩前缀
TRUNCATED_TARGETS = dict(applications=[dict(application='com.example.myapplication', debuggable=True,
                                            processes=[dict(pid=41, name='com.example.mya')])],
                         processes=[dict(pid=41, name='com.example.mya'),
                                    dict(pid=42, name='com.example.multi'),
                                    dict(pid=90, name='system_server')], warnings=[])


class Devices:
    def __init__(self):
        self.operations = []
        self.cancelled = []

    @contextmanager
    def operation(self, owner):
        self.operations.append((owner, threading.get_ident()))
        yield threading.Event()

    def cancel_owner(self, owner):
        self.cancelled.append(owner)


class ProfilerTargetPickerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.devices = Devices()
        self.queued = []
        self.widget = ProfilerTargetPicker(self.devices, submit=self.queued.append)
        self.addCleanup(self.dispose)
        self.device = DeviceRef('harmony', 'target-one')
        self.read_patch = patch('ui.components.profiler_target_picker.list_targets', return_value=TARGETS)
        self.read = self.read_patch.start()
        self.addCleanup(self.read_patch.stop)
        self.launch_patch = patch('ui.components.profiler_target_picker.launch_application', return_value='started')
        self.launch = self.launch_patch.start()
        self.addCleanup(self.launch_patch.stop)

    def dispose(self):
        self.widget.shutdown()
        self.widget.deleteLater()

    def load(self):
        self.widget.set_device(self.device)
        self.queued.pop(0)()

    def test_initialization_does_not_query_and_online_device_refreshes_only_in_worker(self):
        self.read.assert_not_called()
        self.assertEqual(self.queued, [])
        self.assertFalse(self.widget.refresh_button.isEnabled())
        self.widget.set_device(self.device)
        self.read.assert_not_called()
        self.assertEqual(len(self.queued), 1)
        self.assertFalse(self.widget.refresh_button.isEnabled())
        self.queued.pop()()
        self.read.assert_called_once_with(self.devices, self.device)
        self.assertEqual(self.widget.application.count(), 2)
        self.assertTrue(self.widget.refresh_button.isEnabled())
        self.assertTrue(self.devices.operations[0][0].startswith('profiler-targets:'))

    def test_package_text_remains_pure_and_debug_status_is_tooltip_only(self):
        self.load()
        self.assertEqual(self.widget.application.itemText(0), 'com.example.app')
        self.assertIn('可调试', self.widget.application.itemData(0, Qt.ItemDataRole.ToolTipRole))
        self.widget.application.setCurrentIndex(0)
        self.assertEqual(self.widget.application.currentText(), 'com.example.app')
        self.assertTrue(self.widget.launch_button.isEnabled())

    def test_process_choices_filter_application_and_explicit_choice_sets_pid(self):
        self.load()
        self.widget.application.setCurrentText('com.example.app')
        self.assertEqual(self.widget.process_picker.count(), 3)
        self.widget._process_selected(2)
        self.assertEqual(self.widget.pid.value(), 32)
        self.assertEqual(self.widget.application.currentText(), 'com.example.app')
        self.widget.application.setCurrentText('com.example.other')
        # 唯一运行进程（pid 70）被自动识别填入，不再停留在 0
        self.assertEqual(self.widget.pid.value(), 70)
        self.assertEqual(self.widget.process_picker.count(), 2)
        self.widget.pid.setValue(70)
        self.assertEqual(self.widget.process_picker.currentIndex(), 1)

    def test_truncated_process_name_matches_and_auto_recognizes_unique_pid(self):
        self.read.return_value = TRUNCATED_TARGETS
        self.load()
        self.widget.application.setCurrentText('com.example.myapplication')
        self.assertEqual(self.widget.process_picker.count(), 2)  # 占位项 + 截断名进程
        self.assertEqual(self.widget.pid.value(), 41)
        self.assertEqual(self.widget.process_picker.currentIndex(), 1)
        self.assertIn('已自动识别唯一运行进程 PID 41', self.widget.status.text())
        self.assertIn('com.example.mya', self.widget.status.text())

    def test_multiple_matches_keep_zero_pid_and_hint_selection(self):
        self.load()
        self.widget.application.setCurrentText('com.example.app')
        self.assertEqual(self.widget.pid.value(), 0)
        self.assertIn('2 个运行进程', self.widget.status.text())
        self.assertIn('下拉框', self.widget.status.text())

    def test_no_running_process_hint_suggests_launch_or_manual_pid(self):
        self.load()
        self.widget.application.setCurrentText('com.not.running')
        self.assertEqual(self.widget.process_picker.count(), 1)
        self.assertEqual(self.widget.pid.value(), 0)
        self.assertIn('没有运行进程', self.widget.status.text())
        self.assertIn('启动应用', self.widget.status.text())

    def test_refresh_status_composes_counts_and_recognition_hint(self):
        self.read.return_value = TRUNCATED_TARGETS
        self.load()
        self.widget.application.setCurrentText('com.example.myapplication')
        self.widget.refresh()
        self.queued.pop()()
        self.assertIn('1 个应用', self.widget.status.text())
        self.assertIn('；', self.widget.status.text())
        self.assertIn('已自动识别唯一运行进程 PID 41', self.widget.status.text())

    def test_choosing_process_with_no_application_fills_its_package_without_suffix(self):
        self.load()
        self.assertEqual(self.widget.application.currentText(), '')
        self.widget._process_selected(2)
        self.assertEqual(self.widget.application.currentText(), 'com.example.app')
        self.assertEqual(self.widget.pid.value(), 32)

    def test_unknown_application_and_manual_pid_survive_refresh(self):
        self.load()
        self.widget.application.setCurrentText('com.private.debug')
        self.widget.pid.setValue(4242)
        self.widget.refresh()
        self.queued.pop()()
        self.assertEqual(self.widget.application.currentText(), 'com.private.debug')
        self.assertEqual(self.widget.pid.value(), 4242)

    def test_device_switch_cancels_only_previous_owner_and_stale_results_are_ignored(self):
        self.widget.set_device(self.device)
        old = self.widget._request.copy()
        second = DeviceRef('android', 'target-two')
        self.widget.set_device(second)
        self.assertEqual(self.devices.cancelled, [old['owner']])
        self.queued.pop(0)()
        self.read.assert_not_called()
        self.widget._events.completed.emit(old['token'], 'refresh', TARGETS, '')
        self.assertEqual(self.widget.application.count(), 0)
        self.queued.pop(0)()
        self.read.assert_called_once_with(self.devices, second)

    def test_launch_is_explicit_and_refreshes_after_background_start(self):
        self.load()
        self.widget.application.setCurrentText('com.example.app')
        self.launch.assert_not_called()
        self.widget.launch()
        self.launch.assert_not_called()
        self.queued.pop(0)()
        self.launch.assert_called_once_with(self.devices, self.device, 'com.example.app')
        self.assertEqual(len(self.queued), 1)
        self.queued.pop(0)()
        self.assertEqual(self.read.call_count, 2)
        self.assertEqual(self.widget.application.currentText(), 'com.example.app')

    def test_permissions_error_keeps_manual_entry_usable_and_no_automatic_launch(self):
        self.read.side_effect = RuntimeError('Permission denied')
        self.widget.set_device(self.device)
        self.queued.pop()()
        self.assertIn('Permission denied', self.widget.status.text())
        self.widget.application.setCurrentText('com.manual.app')
        self.widget.pid.setValue(50)
        self.assertTrue(self.widget.application.isEnabled())
        self.assertTrue(self.widget.pid.isEnabled())
        self.assertTrue(self.widget.launch_button.isEnabled())
        self.launch.assert_not_called()

    def test_offline_and_shutdown_do_not_dispatch_or_apply_late_work(self):
        self.widget.set_device(DeviceRef('harmony', 'offline', state='offline'))
        self.assertEqual(self.queued, [])
        self.widget.refresh()
        self.assertEqual(self.queued, [])
        self.widget.set_device(self.device)
        request = self.widget._request.copy()
        self.widget.shutdown()
        self.queued.pop()()
        self.widget._events.completed.emit(request['token'], 'refresh', TARGETS, '')
        self.assertEqual(self.widget.application.count(), 0)
        self.assertFalse(self.widget.refresh_button.isEnabled())

    def test_real_thread_work_is_marshaled_to_native_gui_without_process_events(self):
        self.widget.shutdown()
        self.widget.deleteLater()
        self.widget = ProfilerTargetPicker(self.devices)
        seen_threads = []
        gui_thread = threading.get_ident()
        self.read.side_effect = lambda *_: (seen_threads.append(threading.get_ident()) or TARGETS)
        loop = QEventLoop()
        self.widget._events.completed.connect(lambda *_: loop.quit())
        self.widget.set_device(self.device)
        QTimer.singleShot(2000, loop.quit)
        loop.exec()
        self.assertEqual(self.widget.application.count(), 2)
        self.assertNotEqual(seen_threads, [gui_thread])
        self.assertEqual(len(seen_threads), 1)
        self.assertEqual(self.devices.operations[-1][1], seen_threads[0])


    def test_typing_filters_application_choices_as_you_type(self):
        self.load()
        completer = self.widget.application.completer()
        self.assertIs(completer, self.widget._app_completer)
        self.assertEqual(completer.filterMode(), Qt.MatchFlag.MatchContains)
        self.assertEqual(completer.caseSensitivity(), Qt.CaseSensitivity.CaseInsensitive)
        completer.setCompletionPrefix('other')
        self.assertEqual(completer.completionCount(), 1)
        self.assertEqual(completer.currentCompletion(), 'com.example.other')
        completer.setCompletionPrefix('EXAMPLE')
        self.assertEqual(completer.completionCount(), 2)
        completer.setCompletionPrefix('nomatch')
        self.assertEqual(completer.completionCount(), 0)

    def test_completer_choices_follow_refresh_and_device_clear(self):
        self.load()
        self.assertEqual(self.widget._app_model.stringList(),
                         ['com.example.app', 'com.example.other'])
        self.widget.set_device(DeviceRef('harmony', 'switched', state='offline'))
        self.assertEqual(self.widget._app_model.stringList(), [])


if __name__ == '__main__':
    unittest.main()
