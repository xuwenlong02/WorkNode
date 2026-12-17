"""Prompt → real Work Products page → local encode, without a live model."""
import json
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import Mock, patch

import av
from PyQt6.QtGui import QImage
from PyQt6.QtWidgets import QApplication, QWidget
from core import video_jobs as jobs
from core.promo import story
from core.promo.render import render
from ui.work_products.promo_page import PromoPage


def storyboard():
    return json.dumps(dict(brand='Example', scenes=[
        dict(title='Inbox', line='One click', items=['Review', 'Send'], visual='demo', image='../../private.png'),
        dict(title='Delivered', line='Ready for Monday', visual='result')]))


class PromoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.project = Path(temp.name).resolve()

    def test_storyboard_is_data_only_and_images_are_local_and_ordered(self):
        plan = story.parse('```json\n'+storyboard()+'\n```', 'Our brand')
        self.assertEqual(plan['brand'], 'Our brand')
        self.assertNotIn('image', plan['scenes'][0])
        story.assign_images(plan, 2)
        self.assertEqual([s['image'] for s in plan['scenes']], [0, 1])
        for content in ('bad', '[]', '{}', '{"scenes":[{},{}]}'):
            with self.assertRaises(ValueError):
                story.parse(content)
        with self.assertRaises(ValueError):
            story.assign_images(plan, 3)

    def test_decode_real_vertical_mp4_with_audio_and_screenshot(self):
        picture = QImage(100, 100, QImage.Format.Format_RGB32)
        picture.fill(0xffff0000)
        self.assertTrue(picture.save(str(self.project/'image-0.png')))
        plan = story.assign_images(story.parse(storyboard()), 1)
        progress = []
        render(self.project, plan, dict(landscape=False, seconds=2, voice='music'),
               threading.Event(), progress.append)
        path = self.project / story.MOVIE
        with av.open(str(path)) as out:
            self.assertEqual(out.streams.video[0].codec_context.name, 'h264')
            self.assertEqual(out.streams.audio[0].codec_context.name, 'aac')
            self.assertEqual((out.streams.video[0].width, out.streams.video[0].height), (720, 1280))
            self.assertEqual(sum(1 for _ in out.decode(video=0)), 48)
        with av.open(str(path)) as out:
            self.assertGreater(sum(frame.samples for frame in out.decode(audio=0)), 46000)
        self.assertEqual(progress, sorted(progress))
        self.assertFalse((self.project/'rendering.mp4').exists())

    def test_cancel_mid_encode_leaves_no_published_or_partial_movie(self):
        cancel = threading.Event()
        with self.assertRaises(InterruptedError):
            render(self.project, story.direct_copy('A｜Hello\nB｜World', 'Brand'),
                   dict(landscape=True, seconds=2, voice='mute'), cancel,
                   lambda n: cancel.set() if n > 15 else None)
        self.assertFalse(list(self.project.glob('*.mp4')))

    def page(self):
        host = Mock()
        host.run_ai.return_value = 'promo-run'
        page = PromoPage(host)
        self.addCleanup(page.deleteLater)
        page.set_project(str(self.project))
        page.prompt.setPlainText('Show how to submit a weekly report')
        output = QWidget()
        page.tabs.addTab(output, 'AI')
        page._ensure_ai_output = lambda: output
        return page, host

    def test_one_click_runs_readonly_ai_then_renders_and_isolates_project_changes(self):
        page, host = self.page()
        page.provider.setCurrentIndex(page.provider.findData('chatgpt'))
        page.generate_button.click()
        args = host.run_ai.call_args.kwargs
        self.assertTrue(args['readonly_task'])
        self.assertFalse(args['resume'])
        self.assertIn(page.prompt.toPlainText(), args['user_prompt'])
        self.assertEqual(args['provider'], 'chatgpt')
        directory = page._selected_job
        args['on_usage'](dict(input_tokens=42))
        other = self.project/'other'
        other.mkdir()
        page.set_project(str(other))
        self.assertFalse(page.stop_button.isEnabled())
        args['on_result'](storyboard())
        with patch('ui.work_products.promo_page.run_cpu') as worker:
            args['on_finished'](0, '')
            with patch('ui.work_products.promo_page.render', return_value=30) as encode:
                job, done, _ = worker.call_args.args
                done(job())
                self.assertEqual(encode.call_args.args[0], directory)
        self.assertEqual(page.job_list.count(), 0)
        self.assertEqual(jobs.read_usage(directory)[0]['input_tokens'], 42)
        self.assertEqual(jobs.list_jobs(story.jobs_dir(self.project))[0][1]['status'], 'completed')
        page.set_project(str(self.project))
        self.assertEqual(page._selected_job, directory)
        self.assertTrue(page.generate_button.isEnabled())

    def test_missing_prompt_and_invalid_response_never_render(self):
        page, host = self.page()
        page.prompt.clear()
        page.generate_button.click()
        host.run_ai.assert_not_called()
        self.assertFalse(story.jobs_dir(self.project).exists())
        page.prompt.setPlainText('promote me')
        with patch('ui.work_products.promo_page.run_cpu') as worker:
            page.generate_button.click()
            args = host.run_ai.call_args.kwargs
            args['on_result']('not a storyboard')
            args['on_finished'](0, '')
            worker.assert_not_called()
        self.assertEqual(jobs.list_jobs(story.jobs_dir(self.project))[0][1]['status'], 'failed')
        self.assertTrue(page.generate_button.isEnabled())

    def test_local_copy_and_stop_are_independent_of_provider(self):
        page, host = self.page()
        page.provider.setCurrentIndex(page.provider.findData('local'))
        with patch('ui.work_products.promo_page.run_cpu') as worker:
            page.generate_button.click()
            host.run_ai.assert_not_called()
            self.assertFalse(page.generate_button.isEnabled())
            page.stop_button.click()
            job, _, failed = worker.call_args.args
            with self.assertRaises(InterruptedError):
                job()
            failed('interrupted')
        self.assertEqual(jobs.list_jobs(story.jobs_dir(self.project))[0][1]['status'], 'stopped')
        self.assertTrue(page.generate_button.isEnabled())
