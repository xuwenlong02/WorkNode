"""Hidden output is retained without parsing, and watchdogs probe the current DOM first."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QWidget
from ui.preview_loading import PreviewRenderScheduler


class Preview(QWidget):
    def __init__(self):
        super().__init__()
        self._page_ready = False
        self._last_render_token = 0
        self._load_count = 0
        self.model = ''
        self.rendered = []
        self._recover_render = Mock()
        self.page = SimpleNamespace(runJavaScript=Mock())
        self.web = SimpleNamespace(page=lambda: self.page)

    def _render_now(self):
        self._last_render_token += 1
        self.rendered.append(self.model)

    def _on_web_load_finished(self, ok):
        self._page_ready = ok


class PreviewLoadingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.preview = Preview()
        self.scheduler = PreviewRenderScheduler(self.preview)
        self.addCleanup(self.preview.close)

    def test_hidden_large_output_never_renders_and_show_coalesces_the_latest_model(self):
        self.preview.model = 'x' * 8_930_013
        self.scheduler.request()
        QTest.qWait(10)
        self.assertEqual(self.preview.rendered, [])
        self.assertTrue(self.scheduler.pending)
        self.preview.model += '\nlatest result'
        self.assertTrue(self.scheduler.defer_append())
        self.preview.show()
        self.scheduler.shown()
        self.scheduler.request()
        QTest.qWait(10)
        self.assertEqual(self.preview.rendered, [self.preview.model])
        self.assertFalse(self.scheduler.pending)

    def test_clear_cancels_a_queued_render(self):
        self.preview.show()
        self.scheduler.request()
        self.scheduler.cancel()
        QTest.qWait(10)
        self.assertEqual(self.preview.rendered, [])

    def test_hidden_timeout_does_not_restart_or_report_a_failed_page(self):
        self.preview._last_render_token = 1
        self.scheduler.watchdog(1)
        self.preview.page.runJavaScript.assert_not_called()
        self.preview._recover_render.assert_not_called()
        self.assertTrue(self.scheduler.pending)

    def test_ready_current_document_does_not_reload_for_slow_external_resources(self):
        self.preview.show()
        self.preview._last_render_token = 7
        self.preview._load_count = 2
        self.scheduler.watchdog(7)
        script, callback = self.preview.page.runJavaScript.call_args.args
        self.assertIn('worknode-render-token', script)
        self.assertIn('content="7"', script)
        callback(True)
        self.assertTrue(self.preview._page_ready)
        self.assertEqual(self.preview._load_count, 0)
        self.preview._recover_render.assert_not_called()

    def test_old_probe_cannot_recover_a_new_navigation(self):
        self.preview.show()
        self.preview._last_render_token = 7
        self.scheduler.watchdog(7)
        callback = self.preview.page.runJavaScript.call_args.args[1]
        self.preview._last_render_token = 8
        callback(False)
        self.preview._recover_render.assert_not_called()

    def test_unresponsive_browser_recovers_after_probe_deadline(self):
        self.preview.show()
        self.preview._last_render_token = 7
        self.scheduler.PROBE_TIMEOUT_MS = 10
        self.scheduler.watchdog(7)
        QTest.qWait(30)
        self.preview._recover_render.assert_called_once()
