"""Notification geometry after asynchronous rendering; fake WebEngine only."""
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import ui.components.card_notification as notification
from PyQt6.QtCore import QObject, QRect, QSizeF, pyqtSignal
from PyQt6.QtWidgets import QApplication, QVBoxLayout, QWidget


class FakePage(QObject):
    contentsSizeChanged = pyqtSignal(QSizeF)

    def __init__(self, parent):
        super().__init__(parent)
        self.callbacks = []

    def runJavaScript(self, script, callback):
        self.callbacks.append(callback)


class FakeWeb(QWidget):
    loadFinished = pyqtSignal(bool)

    def __init__(self, parent):
        super().__init__(parent)
        self._page = FakePage(self)

    def page(self):
        return self._page


class FakePreview(QWidget):
    ask_user_answered = pyqtSignal(str, str)
    permission_answered = pyqtSignal(str, str)

    def __init__(self, parent):
        super().__init__(parent)
        self._page_ready = True
        self.calls = []
        self.web = FakeWeb(self)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.web)

    def append_ask_user(self, card_id, payload):
        self.calls.append(("ask", card_id, payload))

    def append_permission(self, card_id, payload):
        self.calls.append(("permission", card_id, payload))


class NotificationSizeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        with patch.object(notification, "MarkdownPreview", FakePreview):
            self.window = notification.CardNotificationWindow()
        self.addCleanup(self.window.close)
        self.screen = QRect(100, 200, 1200, 900)
        self.window._screen_rect = lambda: self.screen
        self.window.show_ask_user("one", {"questions": [{"question": "Question"}]})
        self.window.layout().activate()
        self.window._shell.layout().activate()
        self.window._preview.layout().activate()
        self.page = self.window._preview.web.page()

    def measure(self, height):
        self.window._resize_timer.stop()
        self.window._measure_content()
        self.page.callbacks.pop()(height)

    def assert_inside_screen(self):
        self.assertTrue(self.screen.contains(self.window.geometry()))
        self.assertEqual(self.window.pos(), notification.bottom_right_position(
            self.screen, self.window.size(), notification._MARGIN))

    def test_multiple_questions_grow_after_rendering(self):
        initial_height = self.window.height()
        payload = {"questions": [{"question": f"Question {i}"} for i in range(3)]}
        self.window.show_ask_user("three", payload)
        self.assertEqual(self.window._preview.calls[-1], ("ask", "three", payload))
        self.assertTrue(self.window._resize_timer.isActive())
        self.measure(700)
        self.assertGreater(self.window.height(), initial_height)
        self.assertGreaterEqual(self.window.height(), 700)
        self.assertEqual(self.window.width(), 640)
        self.assert_inside_screen()

    def test_long_content_clamped_to_screen(self):
        self.measure(5000)
        self.assertEqual(self.window.height(), self.screen.height() - 28)
        self.assert_inside_screen()

    def test_small_screen_clamps_width_and_height(self):
        self.screen = QRect(-500, 100, 500, 260)
        self.measure(800)
        self.assertEqual(self.window.width(), 472)
        self.assertEqual(self.window.height(), 232)
        self.assert_inside_screen()

    def test_page_events_trigger_measurement_without_reloading(self):
        self.window._resize_timer.stop()
        self.window._preview._page_ready = False
        self.window._measure_content()
        self.assertFalse(self.page.callbacks)
        self.window._preview._page_ready = True
        self.window._preview.web.loadFinished.emit(True)
        self.assertTrue(self.window._resize_timer.isActive())
        self.measure(500)
        self.window._resize_timer.stop()
        self.page.contentsSizeChanged.emit(QSizeF(600, 900))
        self.assertTrue(self.window._resize_timer.isActive())
        self.measure(900)
        self.assertEqual(len(self.window._preview.calls), 1)
        self.assert_inside_screen()

    def test_stale_and_hidden_measurements_ignored(self):
        self.window._resize_timer.stop()
        self.window._measure_content()
        stale = self.page.callbacks.pop()
        self.window.show_ask_user("two", {"questions": []})
        before = self.window.size()
        stale(1000)
        self.assertEqual(self.window.size(), before)
        self.window._resize_timer.stop()
        self.window._measure_content()
        hidden = self.page.callbacks.pop()
        self.window.hide()
        self.assertFalse(self.window._resize_timer.isActive())
        hidden(1000)
        self.assertEqual(self.window.size(), before)

    def test_short_content_and_invalid_measurements(self):
        self.measure(80)
        self.assertEqual(self.window.height(), 320)
        before = self.window.size()
        for height in (None, "500", 0, -1, float("nan"), float("inf")):
            self.measure(height)
            self.assertEqual(self.window.size(), before)

    def test_answer_forwarding_and_permission_sizing(self):
        answers = []
        self.window.connect_answers(lambda *args: answers.append(args),
                                    lambda *args: answers.append(args))
        self.window._preview.ask_user_answered.emit("one", "answer")
        self.window._preview.permission_answered.emit("permission", "allow")
        self.assertEqual(answers, [("one", "answer"), ("permission", "allow")])
        self.window.show_permission("permission", {"tool_name": "Bash"})
        self.measure(600)
        self.assertGreaterEqual(self.window.height(), 600)
        self.assert_inside_screen()


if __name__ == "__main__":
    unittest.main()
