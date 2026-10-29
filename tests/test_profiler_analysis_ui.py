"""Profiler navigation through real parsed fixtures using native Qt event loops."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import json
from pathlib import Path
import tempfile
import unittest

from PyQt6.QtCore import QEventLoop, QTimer, QPoint, QPointF, Qt
from PyQt6.QtGui import QWheelEvent
from PyQt6.QtTest import QSignalSpy, QTest
from PyQt6.QtWidgets import QApplication

from core.profiling import ProfilerService
from ui.components.profiler_panel import ProfilerPanel
from ui.components.profiler_timeline import ProfilerTimeline
from tests.test_heap_snapshot import json_heap
from tests.test_profiler_expanded import TSAN
from tests.test_profiling import FakeDevices


class AnalysisUITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.devices = FakeDevices()
        self.service = ProfilerService(self.root, self.devices)
        self.panel = ProfilerPanel(device_service=self.devices)
        self.panel.set_workspace(str(self.root))
        self.addCleanup(self.dispose)

    def dispose(self):
        self.panel.shutdown()
        for job in list(self.panel._jobs.values()):
            job['thread'].join(3)
        self.panel.deleteLater()

    def wait(self, predicate):
        if not predicate():
            loop, timer = QEventLoop(), QTimer()
            timer.timeout.connect(lambda: loop.quit() if predicate() else None)
            timer.start(10)
            QTimer.singleShot(5000, loop.quit)
            loop.exec()
            timer.stop()
        self.assertTrue(predicate())

    def heap(self, name, extra=False):
        source = self.root / (name + '.heapsnapshot')
        source.write_text(json.dumps(json_heap(extra)), encoding='utf8')
        return self.service.import_trace(source)

    def test_heap_baseline_compare_and_gc_path_are_connected_to_workers(self):
        before, after = self.heap('before'), self.heap('after', True)
        self.panel.refresh_records(after['id'])
        view = self.panel.visual_analysis
        self.assertTrue(view.compare_button.isEnabled())
        self.assertEqual(view.baseline.currentData(), before['id'])
        view.compare_button.click()
        self.wait(lambda: not self.panel._jobs)
        self.assertEqual(view.heap_picker.currentData()[0], 'heap_comparison')
        self.assertEqual(view.heap_table.item(0, 0).text(), 'Entry')
        view.object_id.setText('5')
        view.root_button.click()
        self.wait(lambda: not self.panel._jobs)
        self.assertEqual(view.heap_picker.currentData()[0], 'path')
        self.assertEqual(view.heap_table.rowCount(), 3)
        self.assertIn('找到', view.heap_note.text())
        self.assertEqual(self.panel.ai_analysis.record['id'], after['id'])
        self.assertIn('heap_comparison', self.panel.ai_analysis.record['summary'])
        self.assertTrue(self.panel.ai_analysis.record['summary']['heap_reference_path']['found'])

    def test_tsan_conflicting_stacks_and_source_navigation_keep_actual_line(self):
        source = self.root / 'report.log'
        source.write_text(TSAN, encoding='utf8')
        record = self.service.import_trace(source)
        self.panel.refresh_records(record['id'])
        view = self.panel.visual_analysis
        view._finding_selected(0, 0)
        self.assertIn('ThreadSanitizer', view.evidence.toPlainText())
        index = view.diagnostic_picker.findText('检测器调用栈 / 引用链')
        view.diagnostic_picker.setCurrentIndex(index)
        spy = QSignalSpy(self.panel.location_requested)
        view._source_selected(0, 0)
        self.assertEqual(list(spy[0]), ['src/cache.cpp', 12, 1])
        self.assertEqual(view.stack_tree.topLevelItemCount(), 1)
        issue = view.stack_tree.topLevelItem(0)
        self.assertEqual(issue.childCount(), 2)
        view._stack_source_selected(issue.child(1).child(0), 0)
        self.assertEqual(list(spy[1]), ['src/cache.cpp', 22, 1])
        self.assertEqual(self.devices.calls, [])

    def test_project_clear_clears_diagnostics_heap_and_ai(self):
        record = self.heap('heap')
        self.panel.refresh_records(record['id'])
        self.assertTrue(self.panel.visual_analysis.root_button.isEnabled())
        self.panel.set_workspace('')
        self.assertIsNone(self.panel.ai_analysis.record)
        self.assertIsNone(self.panel.visual_analysis.record)
        self.assertFalse(self.panel.visual_analysis.root_button.isEnabled())

    def test_stale_heap_query_cannot_display_under_a_different_record(self):
        before, after = self.heap('before'), self.heap('after')
        self.panel.refresh_records(after['id'])
        self.panel._jobs[str(self.root)] = dict(kind='heap_path', token='test', session_id=before['id'])
        self.panel._completed(str(self.root), 'test', {'found': True, 'rows': [], 'columns': []}, '')
        self.assertNotEqual((self.panel.visual_analysis.heap_picker.currentData() or ('',))[0], 'path')
        self.assertEqual(self.panel._selected_id, after['id'])

    def test_timeline_draw_click_zoom_and_reset_preserve_actual_time(self):
        timeline = ProfilerTimeline()
        self.addCleanup(timeline.deleteLater)
        timeline.resize(900, 280)
        event = dict(start_ns=1000000000, duration_ns=100000000, name='actual frame', track='thread 12', source='slice')
        timeline.set_data(events=[event])
        spy = QSignalSpy(timeline.event_selected)
        image = timeline.grab()
        self.assertFalse(image.isNull())
        rect = timeline._hits[0][0]
        QTest.mouseClick(timeline, Qt.MouseButton.LeftButton, pos=rect.center().toPoint())
        self.assertEqual(spy[0][0]['start_ns'], 1000000000)
        wheel = QWheelEvent(QPointF(400, 80), QPointF(400, 80),
                            QPoint(), QPoint(0, 120),
                            Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier,
                            Qt.ScrollPhase.ScrollUpdate, False)
        timeline.wheelEvent(wheel)
        self.assertLess(timeline.window[1] - timeline.window[0], timeline.end - timeline.start)
        timeline.reset_view()
        self.assertIsNone(timeline.window)


if __name__ == '__main__':
    unittest.main()
