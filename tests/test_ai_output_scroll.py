"""Opening AI output requests the tail even when its page is still loading."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from PyQt6.QtWidgets import QApplication
from ui.components.ai_output_tabs import AIOutputTabs, _AIOutputPreview
from ui.widgets.markdown_preview import MarkdownPreview


class AIOutputScrollTests(unittest.TestCase):
    def setUp(self):
        self.preview = _AIOutputPreview.__new__(_AIOutputPreview)
        self.preview._page_ready = True
        self.preview._page_initialized = True
        self.preview._restore_scroll_y = None
        self.page = Mock()
        self.preview.web = SimpleNamespace(page=lambda: self.page)

    def test_each_show_requests_the_end_of_the_current_output(self):
        with patch.object(MarkdownPreview, 'showEvent'):
            self.preview.showEvent(None)
            self.preview.showEvent(None)
        self.assertEqual(self.page.runJavaScript.call_count, 2)
        self.assertIn('scrollHeight', self.page.runJavaScript.call_args.args[0])
        self.assertIsNone(self.preview._restore_scroll_y)

    def test_show_during_load_defers_scroll_until_the_page_is_ready(self):
        self.preview._page_ready = False
        with patch.object(MarkdownPreview, 'showEvent'):
            self.preview.showEvent(None)
        self.page.runJavaScript.assert_not_called()
        self.assertEqual(self.preview._restore_scroll_y, {'bottom': True})
        self.preview._page_ready = True
        self.preview._apply_pending_scroll()
        self.assertIn('scrollHeight', self.page.runJavaScript.call_args.args[0])
        self.assertIsNone(self.preview._restore_scroll_y)

    def test_opening_overrides_a_previous_saved_scroll_position(self):
        self.preview._restore_scroll_y = {'idx': '3', 'top': 120, 'y': 400}
        with patch.object(MarkdownPreview, 'showEvent'):
            self.preview.showEvent(None)
        script = self.page.runJavaScript.call_args.args[0]
        self.assertIn('if (true)', script)
        self.assertIn('requestAnimationFrame', script)

    def test_existing_document_anchor_still_restores_its_original_position(self):
        self.preview._restore_scroll_y = {'idx': '3', 'top': 120, 'y': 400}
        self.preview._apply_pending_scroll()
        script = self.page.runJavaScript.call_args.args[0]
        self.assertIn('if (false)', script)
        self.assertIn('window.scrollBy', script)
        self.assertIn('window.scrollTo(0, 400)', script)

    def test_output_tabs_use_the_output_preview_by_default(self):
        app = QApplication.instance() or QApplication([])
        tabs = AIOutputTabs()
        self.assertIs(tabs._factory, _AIOutputPreview)
        tabs.deleteLater()


if __name__ == '__main__':
    unittest.main()
