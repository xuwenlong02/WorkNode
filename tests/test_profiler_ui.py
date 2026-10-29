"""Native widgets and real offline operations; no WebEngine or actual devices."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from pathlib import Path
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
from unittest.mock import Mock

from PyQt6.QtWidgets import QApplication, QWidget
from PyQt6.QtCore import QEventLoop, QTimer, Qt, QPoint
from core.devices.models import DeviceRef
from ui.components.profiler_panel import ProfilerPanel
from ui.development_assistants import AssistantSpec, DevelopmentAssistantsPanel, register_assistant


class FakeDevices:
    discovery_errors = {}
    def __init__(self):
        self.discovery_threads = []
    def discover(self):
        self.discovery_threads.append(threading.get_ident())
        return [DeviceRef('harmony', 'one', 'Test')]
    def tool(self, _key):
        raise RuntimeError('tool missing')


class ProfilerUITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.devices = FakeDevices()
        self.panel = ProfilerPanel(device_service=self.devices)
        self.panel.set_workspace(str(self.root))
        self.addCleanup(self.dispose)

    def dispose(self):
        self.panel.shutdown()
        for job in self.panel._jobs.values():
            job['thread'].join(timeout=3)
        self.panel.deleteLater()

    def wait(self, predicate, timeout=5):
        if predicate():
            return
        loop, timer = QEventLoop(), QTimer()
        timer.setInterval(10)
        timer.timeout.connect(lambda: loop.quit() if predicate() else None)
        timer.start()
        QTimer.singleShot(int(timeout * 1000), loop.quit)
        loop.exec()
        timer.stop()
        self.assertTrue(predicate())

    def test_initialization_has_no_device_operations_and_refresh_is_background(self):
        self.assertEqual(self.devices.discovery_threads, [])
        self.panel.refresh_devices()
        self.wait(lambda: not self.panel._discovering)
        self.assertEqual(self.panel.device_picker.count(), 2)
        self.assertNotEqual(self.devices.discovery_threads[0], threading.get_ident())
        self.panel.device_picker.setCurrentIndex(1)
        self.assertEqual({self.panel.mode_picker.itemData(i) for i in range(self.panel.mode_picker.count())},
                         {'system', 'frames', 'native_cpu', 'cpu_usage', 'memory', 'io', 'heap_snapshot', 'native_heap', 'race_log'})
        self.assertTrue(self.panel.capture_button.isEnabled())

    def test_real_profile_import_graph_and_double_click_query(self):
        fixture = Path(__file__).parent / 'fixtures/profiling/small.cpuprofile'
        self.panel.import_trace(str(fixture))
        self.wait(lambda: not self.panel._jobs)
        self.assertEqual(self.panel.records.count(), 1)
        self.assertEqual(self.panel.hotspots.item(0, 0).text(), 'render')
        self.assertEqual(self.panel.metric_bars.values[0], ('render', 300, '0.300 ms'))
        self.panel._locate_hotspot(0, 0)
        self.wait(lambda: not self.panel._jobs)
        self.assertIn("function_name='render'", self.panel.sql.toPlainText())
        self.assertEqual(self.panel.results.rowCount(), 1)
        self.assertEqual(self.panel.results.item(0, 2).text(), 'src/main.ts')
        self.assertEqual(self.devices.discovery_threads, [])

    def test_analysis_fills_height_and_sidebar_remains_usable_when_resized(self):
        self.panel.project_picker.setCurrentText('E:/projects/' + 'long-project-name/' * 8)
        self.panel.application.setCurrentText('com.example.' + 'longapplication' * 12)
        for width, height in ((1440, 900), (1000, 640)):
            with self.subTest(size=(width, height)):
                self.panel.resize(width, height)
                self.panel.show()
                self.app.processEvents()
                self.assertEqual((self.panel.width(), self.panel.height()), (width, height))
                top = self.panel.tabs.mapTo(self.panel, QPoint(0, 0))
                self.assertLessEqual(top.y(), 8)
                self.assertGreaterEqual(self.panel.tabs.height(), height - 16)
                self.assertGreater(self.panel.tabs.width(), width * .5)
                self.assertGreater(top.x(), self.panel.sidebar.width())
                self.assertLessEqual(self.panel.settings_scroll.widget().width(),
                                     self.panel.settings_scroll.viewport().width())
                for control in (self.panel.project_picker, self.panel.device_picker, self.panel.target_picker,
                                self.panel.capture_button, self.panel.stop_button, self.panel.records,
                                self.panel.import_button, self.panel.analyze_button, self.panel.open_button):
                    self.assertTrue(self.panel.sidebar.isAncestorOf(control))
                self.assertTrue(self.panel.capture_button.isVisible())
                self.assertTrue(self.panel.records.isVisible())
        self.assertGreater(self.panel.settings_scroll.verticalScrollBar().maximum(), 0)
        previous = self.panel.tabs.width()
        sizes = self.panel.main_splitter.sizes()
        self.panel.main_splitter.setSizes([sizes[0] + 80, sizes[1] - 80])
        self.app.processEvents()
        self.assertLess(self.panel.tabs.width(), previous)
        self.assertGreaterEqual(self.panel.tabs.height(), 624)

    def test_capture_shows_live_item_updates_phase_and_selects_record_on_completion(self):
        started, finished = threading.Event(), threading.Event()
        holder = {}
        def capture(service, device, options, control, emit):
            holder['emit'] = emit
            started.set()
            finished.wait(timeout=4)
            return service.store.create(origin='device', mode='system', application='com.example.app')
        self.panel.device_picker.addItem('test', DeviceRef('harmony', 'one'))
        self.panel.device_picker.setCurrentIndex(1)
        with patch('ui.components.profiler_panel.ProfilerService.capture', capture):
            self.panel.start_capture()
            self.assertTrue(started.wait(timeout=2))
            # 采集中：records 顶部有「● 正在准备」实时条目并选中，不占 _selected_id
            self.wait(lambda: self.panel.records.count() == 1)
            item = self.panel.records.item(0)
            self.assertEqual(item.data(Qt.ItemDataRole.UserRole), {'id': '__live__'})
            self.assertTrue(item.text().startswith('● '))
            self.assertIn('正在准备', item.text())
            self.assertEqual(self.panel._selected_id, '')
            self.assertIn('正在采集', self.panel.summary.toPlainText())
            holder['emit'](dict(phase='starting', message='正在启动采集并确认设备进程'))
            self.wait(lambda: '启动采集' in self.panel.records.item(0).text())
            # PID 确认后的 phase 事件 → 实时条目文案切到「采集中」
            holder['emit'](dict(phase='recording', message='正在采集'))
            self.wait(lambda: '采集中' in self.panel.records.item(0).text())
            # 完成：哨兵消失，真实记录被选中
            finished.set()
            self.wait(lambda: not self.panel._jobs)
            self.assertEqual(self.panel.records.count(), 1)
            record = self.panel.records.item(0).data(Qt.ItemDataRole.UserRole)
            self.assertNotEqual(record.get('id'), '__live__')
            self.assertEqual(self.panel._selected_id, record['id'])

    def test_same_device_second_capture_in_other_project_is_blocked(self):
        started, finished = threading.Event(), threading.Event()
        def capture(service, device, options, control, emit):
            started.set()
            finished.wait(timeout=4)
            return dict(error='', id='')
        self.panel.device_picker.addItem('test', DeviceRef('harmony', 'one'))
        self.panel.device_picker.setCurrentIndex(1)
        with patch('ui.components.profiler_panel.ProfilerService.capture', capture):
            self.panel.start_capture()
            self.assertTrue(started.wait(timeout=2))
            other = self.root / 'blocked'
            other.mkdir()
            self.panel.set_workspace(str(other))
            self.assertFalse(self.panel.capture_button.isEnabled())
            self.panel.start_capture()
            self.assertEqual(len(self.panel._jobs), 1)
            self.assertIn('已有采集进行中', self.panel.status.text())
            self.assertFalse(self.panel.capture_button.isEnabled())
            finished.set()
            self.wait(lambda: not self.panel._jobs)

    def test_capture_failure_reports_stage_and_switches_to_summary_tab(self):
        started, finished = threading.Event(), threading.Event()
        holder = {}
        def capture(service, device, options, control, emit):
            holder['emit'] = emit
            started.set()
            finished.wait(timeout=4)
            record = service.store.create(origin='device', mode='system')
            return service.store.update(record['id'], status='failed', error='boom')
        self.panel.device_picker.addItem('test', DeviceRef('harmony', 'one'))
        self.panel.device_picker.setCurrentIndex(1)
        with patch('ui.components.profiler_panel.ProfilerService.capture', capture):
            self.panel.start_capture()
            self.assertTrue(started.wait(timeout=2))
            holder['emit'](dict(phase='recording', message='正在采集'))
            self.wait(lambda: '采集中' in self.panel.records.item(0).text())
            finished.set()
            self.wait(lambda: not self.panel._jobs)
            self.assertIn('采集失败', self.panel.status.text())
            self.assertIn('采集中阶段', self.panel.status.text())
            self.assertIn('boom', self.panel.status.text())
            self.assertIs(self.panel.tabs.currentWidget(), self.panel.summary)
            self.assertEqual(self.panel._selected_id, self.panel.records.item(0).data(Qt.ItemDataRole.UserRole)['id'])

    def test_project_switch_and_close_only_cancel_matching_owner(self):
        started, finished = threading.Event(), threading.Event()
        observed = {}
        def capture(service, device, options, control, emit):
            observed['workspace'] = str(service.store.workspace)
            observed['control'] = control
            observed['thread'] = threading.get_ident()
            started.set()
            finished.wait(timeout=4)
            return {'error': '', 'id': ''}
        self.panel.device_picker.addItem('test', DeviceRef('harmony', 'one'))
        self.panel.device_picker.setCurrentIndex(1)
        with patch('ui.components.profiler_panel.ProfilerService.capture', capture):
            self.panel.start_capture()
            self.assertTrue(started.wait(timeout=2))
            other = self.root / 'other'
            other.mkdir()
            self.panel.set_workspace(str(other))
            self.panel.close_workspace(str(other))
            self.assertFalse(observed['control'].cancel.is_set())
            self.assertEqual(observed['workspace'], str(self.root))
            self.assertNotEqual(observed['thread'], threading.get_ident())
            self.panel.close_workspace(str(self.root))
            self.assertTrue(observed['control'].cancel.is_set())
            finished.set()
            self.wait(lambda: not self.panel._jobs)

    def test_registry_is_lazy_extensible_and_preserves_workspace(self):
        created = []
        class Tool(QWidget):
            def set_workspace(self, workspace):
                self.workspace = workspace
            def close_workspace(self, workspace):
                self.closed_workspace = workspace
            def shutdown(self):
                self.stopped = True
                return True
        def factory(parent):
            created.append(Tool(parent))
            return created[-1]
        page = DevelopmentAssistantsPanel(specs=[AssistantSpec('first', 'First', 'Description', factory)])
        self.addCleanup(page.deleteLater)
        page.set_workspace(str(self.root))
        self.assertEqual(created, [])
        page.on_show()
        self.assertEqual(created, [])
        page.cards['first'].click()
        self.assertEqual(len(created), 1)
        self.assertEqual(created[0].workspace, str(self.root))
        page.register_assistant(AssistantSpec('second', 'Second', 'Future tool', factory))
        second = page.open_assistant('second')
        self.assertEqual(second.workspace, str(self.root))
        page.close_workspace(str(self.root))
        self.assertEqual(second.closed_workspace, str(self.root))
        self.assertTrue(page.shutdown())
        self.assertTrue(all(widget.stopped for widget in created))

    def test_duplicate_global_tool_and_invalid_identity_rejected(self):
        with self.assertRaises(ValueError):
            register_assistant(AssistantSpec('profiler', 'Duplicate', '', QWidget))
        with self.assertRaises(ValueError):
            register_assistant(AssistantSpec('../invalid', 'Bad', '', QWidget))

    def test_shutdown_waits_for_capture_thread_when_ai_widget_has_no_return_value(self):
        from core.profiling.capture import CaptureControl
        control = CaptureControl()
        self.panel._jobs[str(self.root)] = dict(control=control, thread=Mock(is_alive=lambda: True))
        self.assertIs(self.panel.shutdown(), False)
        self.assertTrue(control.cancel.is_set())
        self.panel._jobs.clear()


if __name__ == '__main__':
    unittest.main()
