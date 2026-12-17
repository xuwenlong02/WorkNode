"""The real work-products page binds videos and usage to the correct project."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import Mock, patch
from types import SimpleNamespace

from PyQt6.QtCore import QCoreApplication, QEvent, QObject, QPoint, Qt, pyqtSignal
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QPushButton, QWidget
from core.handdraw import jobs
from ui.work_products import animation_page as video
from ui.work_products.ai_runner import ProductsAIRunner


class Assistant(QWidget):
    window_opened = pyqtSignal()
    run_stop_requested = pyqtSignal()
    ai_output_signal = pyqtSignal(str)
    def set_scope(self, scope):
        self.scope = scope
    def request_execution(self, title, callback):
        self.callback = callback


class Runner(QObject):
    state_changed = pyqtSignal(bool)
    is_running = False
    cancelled = False
    output_widget = None
    def stop(self):
        self.cancelled = True


def immediate(work, done, failed):
    try:
        value = work()
    except Exception as error:
        failed(str(error))
    else:
        done(value)
    return Mock()


class AnimationUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication(['handdraw-ui-tests'])

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        # Finish deleteLater() for the page and its popups before a later
        # test starts another Qt event loop with a different window.
        self.addCleanup(QCoreApplication.sendPostedEvents, None, QEvent.Type.DeferredDelete)
        self.project = Path(folder.name)
        self.runner = Runner()
        with patch.object(video, 'AIAssistant', Assistant):
            self.page = video.AnimationPage(ai_runner=self.runner)
        self.addCleanup(self.page.deleteLater)
        self.page.set_project(str(self.project), 'project')
        self.page._environment_ready = True
        self.page._sync()

    def test_generation_uses_the_editable_feature_and_never_starts_without_content(self):
        self.page.generate()
        self.page.ai_assistant.callback('', 'acceptEdits', {})
        self.assertIn('填写', self.page.status.text())
        self.page.feature.setEditText('指定登录功能')
        self.page.generate()
        with patch.object(self.page, '_start_job') as start:
            self.page.ai_assistant.callback('面向新用户', 'acceptEdits', {})
            self.assertEqual(start.call_args.args[1], '指定登录功能')

    def test_usage_is_visible_and_remains_with_original_job_after_project_switch(self):
        callbacks = {}
        def launch(*args, **kwargs):
            callbacks.update(finished=args[6] if len(args) > 6 else args[5], **kwargs)
            return True
        # Keep the real request/controller; replace only the AI transport.
        with patch.object(video, 'run_document_ai', side_effect=launch):
            self.page._start_job(str(self.project), '登录', '解释登录过程',
                                 dict(seconds=30, landscape=True, voice='system'), 'acceptEdits', {})
        directory = self.page._selected_job
        callbacks['on_usage'](dict(input_tokens=123, output_tokens=45, model='test'))
        self.assertIn('168', self.page.usage_label.text())
        self.assertIn('费用未报告', self.page.usage_label.text())
        other = self.project / 'other'
        other.mkdir()
        self.page.set_project(str(other), 'other')
        callbacks['on_usage'](dict(input_tokens=10))
        self.assertIn('尚未报告', self.page.usage_label.text())
        self.assertEqual(jobs.usage_summary(jobs.read_usage(directory))['input_tokens'], 133)

    def test_failed_generation_preserves_usage_and_does_not_claim_a_video(self):
        calls = []
        with patch.object(video, 'run_document_ai', side_effect=lambda *a, **kw: calls.append((a, kw)) or True):
            self.page._start_job(str(self.project), '退出', '解释退出',
                                 dict(seconds=30, landscape=True, voice='system'), 'acceptEdits', {})
        args, kwargs = calls[0]
        kwargs['on_usage'](dict(input_tokens=50))
        args[5](1, '没有生图能力')
        record = jobs.list_jobs(str(self.project))[0][1]
        self.assertEqual(record['status'], 'failed')
        self.assertIn('没有生图能力', record['error'])
        self.assertIn('50', self.page.usage_label.text())
        self.assertFalse(self.page.video_player.play_button.isEnabled())

    def test_ai_composer_is_available_without_renderer_and_keeps_selected_options(self):
        self.page._environment_ready = False
        self.page._sync()
        self.page.feature.setEditText('登录')
        self.assertTrue(self.page.generate_button.isEnabled())
        QTest.mouseClick(self.page.generate_button, Qt.MouseButton.LeftButton)
        options = {'provider': 'chatgpt', 'model': 'project-model', 'effort': 'high'}
        with patch.object(self.page, 'prepare_environment') as prepare:
            self.page.ai_assistant.callback('讲解验证码', 'acceptEdits', options)
        prepare.assert_called_once()
        self.assertEqual(self.page._pending_job[-1], options)
        self.assertIn('讲解验证码', self.page._pending_job[2])
        self.page.set_project(str(self.project / 'other'))
        self.assertIsNone(self.page._pending_job)

    def test_environment_completion_submits_pending_job_and_stop_cancels_submission(self):
        self.page._environment_ready = False
        self.page.feature.setEditText('登录')
        self.page.generate()
        callbacks = []
        def background(action, done, failed):
            callbacks.append(done)
            return Mock()
        with patch.object(video, 'run_cpu', side_effect=background), patch.object(self.page, '_start_job') as start:
            self.page.ai_assistant.callback('', 'acceptEdits', {'model': 'chosen'})
            self.assertTrue(self.page._preparing)
            self.assertTrue(self.page.stop_button.isEnabled())
            callbacks.pop()({'ready': True, 'message': 'ready'})
            start.assert_called_once()
            self.assertEqual(start.call_args.args[-1], {'model': 'chosen'})
            self.page._environment_ready = False
            self.page.ai_assistant.callback('', 'acceptEdits', {})
            QTest.mouseClick(self.page.stop_button, Qt.MouseButton.LeftButton)
            callbacks.pop()({'ready': True, 'message': 'ready'})
            self.assertEqual(start.call_count, 1)

    def test_generation_routes_selected_ai_assistant_service_through_project_ai_module(self):
        host = Mock()
        host.run_ai.return_value = 'animation-run'
        self.page._ai_runner = ProductsAIRunner(host)
        output = QWidget()
        self.page.tabs.addTab(output, 'AI')
        with patch.object(self.page, '_ensure_ai_output', return_value=output):
            self.page._start_job(str(self.project), '登录', '解释验证码',
                                 dict(seconds=30, landscape=True, voice='system'), 'acceptEdits',
                                 dict(provider='chatgpt', model='selected-model', effort='high'))
        invocation = host.run_ai.call_args.kwargs
        self.assertEqual(invocation['provider'], 'chatgpt')
        self.assertEqual(invocation['model'], 'selected-model')
        self.assertEqual(invocation['effort'], 'high')
        self.assertEqual(invocation['cwd'], str(self.project))
        self.assertIn('ai-module', invocation['user_prompt'])
        invocation['on_usage'](dict(input_tokens=8, output_tokens=3, model='selected-model'))
        self.assertIn('11', self.page.usage_label.text())
        invocation['on_finished'](1, '测试结束')

    def test_controls_and_back_respond_during_background_environment_check(self):
        from ui.work_products.panel import WorkProductsPanel
        released = threading.Event()
        with (patch('ui.work_products.panel.load_settings', return_value=SimpleNamespace(workspace_dir='')),
              patch('ui.work_products.panel.project_entries', return_value=[]),
              patch.object(video, 'AIAssistant', Assistant),
              patch.object(video.runtime, 'environment_report', side_effect=lambda: (released.wait(5), {'ready': True, 'message': 'ready'})[1])):
            panel = WorkProductsPanel()
            self.addCleanup(panel.deleteLater)
            panel.resize(1280, 820)
            panel.set_workspace(str(self.project))
            panel._enter_page('animation')
            panel.show()
            page = panel._pages['animation']
            try:
                QTest.qWait(30)
                self.assertTrue(page._preparing)
                self.assertEqual(page.feature.currentIndex(), 0)
                self.assertTrue(page.generate_button.isEnabled())
                for combo in (page.feature, page.orientation, page.voice, panel.project_combo):
                    QTest.mouseClick(combo, Qt.MouseButton.LeftButton, pos=combo.rect().topRight() + QPoint(-8, 10))
                    QTest.qWait(10)
                    self.assertTrue(combo.view().isVisible())
                    QTest.keyClick(combo, Qt.Key.Key_Escape)
                slot = panel.stack.currentWidget()
                back = next(button for button in slot.header.findChildren(QPushButton) if '返回' in button.text())
                QTest.mouseClick(back, Qt.MouseButton.LeftButton)
                self.assertEqual(panel.stack.currentIndex(), 0)
            finally:
                released.set()
                QTest.qWait(100)
                panel.close()

    def test_no_usage_is_explicitly_unknown_not_zero_or_free(self):
        text = video.AnimationPage._usage_text('本次', [])
        self.assertIn('尚未报告', text)
        self.assertNotIn('$0', text)
        self.assertNotIn('0 tokens', video.AnimationPage._usage_text('本次', [dict(model='unknown')]))

    def test_shared_runner_forwards_provider_usage_to_the_video_job(self):
        usage = Mock()
        host = Mock()
        host.run_ai.return_value = 'run'
        runner = ProductsAIRunner(host)
        self.assertTrue(runner.run(prompt='video', cwd=str(self.project), run_label='video',
                                   output_widget=None, on_usage=usage))
        host.run_ai.call_args.kwargs['on_usage'](dict(input_tokens=77))
        usage.assert_called_once_with(dict(input_tokens=77))

    def test_work_products_has_a_lazy_animation_page_bound_to_the_current_project(self):
        from ui.work_products.panel import PAGE_DEFS, WorkProductsPanel
        with (patch('ui.work_products.panel.load_settings', return_value=SimpleNamespace(workspace_dir='')),
              patch('ui.work_products.panel.project_entries', return_value=[]),
              patch.object(video, 'AnimationPage') as factory):
            widget = QWidget()
            widget.set_project = Mock()
            widget.check_environment = Mock()
            factory.return_value = widget
            panel = WorkProductsPanel()
            self.addCleanup(panel.deleteLater)
            factory.assert_not_called()
            self.assertIn('animation', {row[0] for row in PAGE_DEFS})
            panel._current_project_dir, panel._current_project = str(self.project), 'project'
            panel._enter_page('animation')
            factory.assert_called_once()
            widget.set_project.assert_called_once_with(str(self.project), 'project')


if __name__ == '__main__':
    unittest.main()
