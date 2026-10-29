"""Native Markdown UI with fake SDK callbacks; no live models or WebEngine."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import hashlib
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import Mock, patch

from PyQt6.QtCore import QEventLoop, QTimer, QUrl
from PyQt6.QtWidgets import QApplication

from core.ai_module.ai_config import AIProjectConfig
from core.profiling.store import ArtifactStore
from ui.components.profiler_ai_panel import ProfilerAIWidget


class ProfilerAIUITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.workspace = Path(self.temp.name)
        self.store = ArtifactStore(self.workspace)
        self.record = self.store.create(application='com.example.app')
        self.directory = self.store.directory(self.record['id'])
        raw = b'\x00private trace'
        (self.directory / 'raw.trace').write_bytes(raw)
        self.record = self.store.update(self.record['id'], raw_file='raw.trace',
                                        sha256=hashlib.sha256(raw).hexdigest(), size=len(raw),
                                        summary={'top_threads': {'columns': ['tid', 'ns'], 'rows': [[42, 9000]]}})
        self.queued = []
        self.runner = Mock()
        self.stopped = []
        self.stop_event = threading.Event()
        self.loader = Mock(return_value=AIProjectConfig(model='fake-no-call'))

        def stop(key):
            self.stopped.append(key)
            self.stop_event.set()
        self.widget = ProfilerAIWidget(runner=self.runner, stopper=stop,
                                       config_loader=self.loader, submit=self.queued.append)
        self.widget.set_record(str(self.workspace), self.record)
        self.addCleanup(self.dispose)

    def dispose(self):
        self.widget.shutdown()
        self.widget.deleteLater()

    def start(self):
        self.widget.analyze()
        self.assertEqual(len(self.queued), 1)
        self.queued.pop()()
        self.assertEqual(self.runner.call_count, 1)
        return self.runner.call_args.kwargs

    def test_no_automatic_ai_calls_and_explicit_run_has_isolated_key(self):
        self.runner.assert_not_called()
        self.loader.assert_not_called()
        self.assertTrue(self.widget.analyze_button.isEnabled())
        call = self.start()
        self.assertIn('profiler:', call['client_key'])
        self.assertIn(self.record['id'], call['client_key'])
        self.assertEqual(call['config'].allowed_tools, [])
        self.assertFalse(call['config'].enable_history)
        self.assertNotIn('private trace', call['user_prompt'])
        self.assertFalse(self.widget.analyze_button.isEnabled())
        self.assertTrue(self.widget.stop_button.isEnabled())

    def test_only_assistant_content_renders_and_complete_success_is_not_duplicated(self):
        call = self.start()
        call['on_output']('SDK status never in report', 'system:init')
        call['on_output']('private thought', 'thinking')
        call['on_output']('# 初稿', 'assistant')
        call['on_output']('# 性能分析\n\n- TID 42，证据 E00001。', 'success')
        call['on_finished'](0, '')
        text = self.widget.viewer.toPlainText()
        self.assertIn('性能分析', text)
        self.assertNotIn('初稿', text)
        self.assertNotIn('SDK status', text)
        self.assertNotIn('private thought', text)
        self.assertTrue((self.directory / 'ai-report.md').is_file())
        self.assertTrue((self.directory / 'evidence.json').is_file())
        self.assertTrue(self.widget.analyze_button.isEnabled())
        self.assertFalse(self.widget.stop_button.isEnabled())
        self.widget.set_record('', None)
        self.widget.set_record(str(self.workspace), self.record)
        self.assertIn('性能分析', self.widget.viewer.toPlainText())
        self.assertEqual(self.runner.call_count, 1)

    def test_cancel_uses_only_own_client_and_late_callbacks_never_save(self):
        call = self.start()
        call['on_output']('# partial', 'assistant')
        self.widget.cancel()
        self.assertTrue(self.stop_event.wait(timeout=2))
        self.assertEqual(self.stopped, [call['client_key']])
        call['on_output']('late', 'success')
        call['on_finished'](0, '')
        self.assertNotIn('late', self.widget.viewer.toPlainText())
        self.assertFalse((self.directory / 'ai-report.md').exists())
        self.assertTrue(self.widget.analyze_button.isEnabled())

    def test_record_switch_during_prepare_prevents_model_start(self):
        self.widget.analyze()
        second = self.store.create(application='com.example.other')
        self.widget.set_record(str(self.workspace), second)
        self.queued.pop()()
        self.runner.assert_not_called()
        self.assertFalse((self.directory / 'ai-report.md').exists())

    def test_project_switch_ignores_old_run_without_writing_new_record(self):
        call = self.start()
        second_workspace = self.workspace / 'other'
        second_workspace.mkdir()
        second_store = ArtifactStore(second_workspace)
        second = second_store.create()
        self.widget.set_record(str(second_workspace), second)
        call['on_output']('# old record', 'success')
        call['on_finished'](0, '')
        self.assertEqual(self.widget.viewer.toPlainText(), '')
        self.assertFalse((second_store.directory(second['id']) / 'ai-report.md').exists())
        self.assertFalse((self.directory / 'ai-report.md').exists())

    def test_failure_shows_error_and_never_marks_report_complete(self):
        call = self.start()
        call['on_error']('fake network failure')
        call['on_finished'](1, '')
        self.assertIn('fake network failure', self.widget.status.text())
        self.assertFalse((self.directory / 'ai-report.md').exists())
        self.assertTrue(self.widget.analyze_button.isEnabled())

    def test_a_failed_new_run_does_not_open_a_previous_report_as_its_result(self):
        call = self.start()
        call['on_output']('# previous successful report', 'success')
        call['on_finished'](0, '')
        self.assertTrue(self.widget.open_button.isEnabled())
        self.widget.analyze()
        self.queued.pop()()
        new_call = self.runner.call_args.kwargs
        new_call['on_output']('# new partial output', 'assistant')
        new_call['on_finished'](1, 'failed')
        self.assertTrue(self.widget.export_button.isEnabled())
        self.assertFalse(self.widget.open_button.isEnabled())
        with patch('ui.components.profiler_ai_panel.QDesktopServices.openUrl') as open_url:
            self.widget.open_report()
            open_url.assert_not_called()

    def test_native_worker_callbacks_are_marshaled_to_gui_thread(self):
        call = self.start()
        observed = []
        gui_thread = threading.get_ident()
        original_render = self.widget._render

        def observed_render():
            observed.append(threading.get_ident())
            original_render()
        with patch.object(self.widget, '_render', observed_render):
            worker = threading.Thread(target=lambda: (call['on_output']('# threaded report', 'success'),
                                                       call['on_finished'](0, '')))
            worker.start()
            worker.join(timeout=2)
            loop = QEventLoop()
            QTimer.singleShot(100, loop.quit)
            loop.exec()
        self.assertEqual(observed, [gui_thread])
        self.assertIn('threaded report', self.widget.viewer.toPlainText())

    def test_resource_and_links_do_not_auto_open_local_content(self):
        self.assertIsNone(self.widget.viewer.loadResource(2, QUrl.fromLocalFile('C:/secret.png')))
        self.assertFalse(self.widget.viewer.openLinks())
        self.assertFalse(self.widget.viewer.openExternalLinks())
        with patch('ui.components.profiler_ai_panel.QDesktopServices.openUrl') as open_url:
            self.widget._open_link(QUrl('file:///C:/danger.exe'))
            self.widget._open_link(QUrl('https://example.org/evidence'))
            self.assertEqual(open_url.call_count, 1)

    def test_export_uses_markdown_and_close_workspace_cancels_scope(self):
        call = self.start()
        call['on_output']('# 导出内容', 'success')
        call['on_finished'](0, '')
        exported = self.workspace / 'result.md'
        with patch('ui.components.profiler_ai_panel.QFileDialog.getSaveFileName',
                   return_value=(str(exported), 'Markdown (*.md)')):
            self.widget.export_report()
        self.assertEqual(exported.read_text(encoding='utf8'), '# 导出内容')
        self.widget.close_workspace(str(self.workspace / 'unrelated'))
        self.assertIsNotNone(self.widget.record)
        self.widget.close_workspace(str(self.workspace))
        self.assertIsNone(self.widget.record)
        self.assertFalse(self.widget.analyze_button.isEnabled())

    def test_same_record_refresh_does_not_interrupt_active_run_and_shutdown_invalidates_it(self):
        call = self.start()
        self.widget.set_record(str(self.workspace), dict(self.record, status='ready'))
        self.assertIsNotNone(self.widget._run)
        self.assertFalse(self.stopped)
        self.widget.shutdown()
        call['on_output']('late after closed', 'success')
        call['on_finished'](0, '')
        self.assertFalse((self.directory / 'ai-report.md').exists())


if __name__ == '__main__':
    unittest.main()
