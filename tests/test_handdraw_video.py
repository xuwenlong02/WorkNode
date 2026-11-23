"""Video requests and reported billing remain scoped to their original production job."""
import hashlib
import json
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

from core.handdraw import jobs, runtime


class HanddrawTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.project = Path(self.temporary.name)

    def job(self, **kwargs):
        return jobs.create_job(str(self.project), '登录功能', '解释从输入到身份验证的过程', **kwargs)

    def test_jobs_are_unique_durable_and_project_scoped(self):
        first, second = self.job(), self.job()
        self.assertNotEqual(first, second)
        jobs.save_job(first, status='failed', error='没有图像生成能力')
        records = dict(jobs.list_jobs(str(self.project)))
        self.assertEqual(records[first]['status'], 'failed')
        self.assertEqual(records[first]['error'], '没有图像生成能力')
        other = self.project / 'other'
        other.mkdir()
        self.assertEqual(jobs.list_jobs(str(other)), [])
        (jobs.jobs_dir(str(self.project)) / 'broken').mkdir()
        (jobs.jobs_dir(str(self.project)) / 'broken/request.json').write_text('bad', encoding='utf-8')
        self.assertEqual(len(jobs.list_jobs(str(self.project))), 2)

    def test_feature_context_comes_from_the_current_project_schedule(self):
        directory = self.project / '.worknode'
        directory.mkdir()
        (directory / 'schedule.md').write_text('# 用户管理\n## 登录\n验证密码与二次认证。\n## 退出\n清除会话。', encoding='utf-8')
        choices = dict(jobs.feature_choices(str(self.project)))
        self.assertEqual(choices['用户管理 / 登录'], '验证密码与二次认证。')
        self.assertNotIn('退出', choices['用户管理 / 登录'])

    def test_usage_aggregates_coordinator_and_image_calls_without_inventing_costs(self):
        root = self.job()
        jobs.append_usage(root, dict(input_tokens=100, output_tokens=20, cache_read_tokens=30,
                                    cache_creation_tokens=10, cost_usd=.1, model='script-model'))
        jobs.append_usage(root, dict(input_tokens=40, output_tokens=15, cache_read_tokens=5,
                                    model='image-model'), source='image')
        result = jobs.usage_summary(jobs.read_usage(root))
        self.assertEqual(result['total_tokens'], 220)
        self.assertEqual(result['image_reports'], 1)
        self.assertAlmostEqual(result['cost_usd'], .1)
        self.assertFalse(result['cost_complete'])
        self.assertIsNone(jobs.usage_summary([])['cost_usd'])
        self.assertEqual(jobs.usage_summary([dict(input_tokens=-20, cost_usd=float('nan'))])['total_tokens'], 0)

    def test_reported_usage_survives_failure_and_bad_lines(self):
        root = self.job()
        jobs.append_usage(root, dict(input_tokens=42))
        with (root / 'usage.jsonl').open('a', encoding='utf-8') as stream:
            stream.write('bad\n[]\n')
        jobs.save_job(root, status='stopped')
        self.assertEqual(jobs.usage_summary(jobs.read_usage(root))['input_tokens'], 42)

    def test_invalid_or_absent_provider_counters_are_not_recorded_as_free_usage(self):
        root = self.job()
        jobs.append_usage(root, dict(input_tokens=-1, output_tokens=True, cost_usd=float('nan'), model='unknown'))
        record = jobs.read_usage(root)[0]
        self.assertNotIn('input_tokens', record)
        self.assertNotIn('output_tokens', record)
        self.assertNotIn('cost_usd', record)

    def test_prompt_uses_upstream_and_an_isolated_destination_with_usage_capture(self):
        root = self.job(seconds=45)
        prompt = runtime.generation_prompt(root, jobs.save_job(root))
        for text in (str(root), 'SKILL.md', 'ai-module', '45', 'outputs', 'film.mp4', 'verify', 'Windows'):
            self.assertIn(text, prompt)
        self.assertIn('不得以纯文字幻灯片', prompt)

    def test_video_completion_requires_upstream_verification_and_current_hash(self):
        root = self.job()
        path = runtime.video_path(root)
        path.parent.mkdir()
        path.write_bytes(b'fixture' * 200)
        (root / 'work').mkdir()
        (root / 'job.json').write_text('{}', encoding='utf-8')
        report = root / 'work/verification.json'
        report.write_text(json.dumps(dict(status='engineering_passed_review_required',
                                         video_sha256=hashlib.sha256(path.read_bytes()).hexdigest())), encoding='utf-8')
        probe = json.dumps(dict(streams=[dict(codec_type='audio'), dict(codec_type='video')], format=dict(duration='8.5')))
        with patch.object(runtime, 'run', return_value=probe):
            self.assertEqual(runtime.validate_video(root), path)
            path.write_bytes(b'changed' * 200)
            with self.assertRaisesRegex(ValueError, '修改'):
                runtime.validate_video(root)
        (root / 'job.json').write_text('{"runtime_fixture":true}', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, '夹具'):
            runtime.validate_video(root)

    def test_missing_or_invalid_requests_are_rejected(self):
        with self.assertRaises(ValueError):
            jobs.create_job(str(self.project), '', '')
        with self.assertRaises(ValueError):
            self.job(seconds=0)
        with self.assertRaisesRegex(ValueError, '成片'):
            runtime.validate_video(self.job())

    def test_renderer_cannot_launch_a_separate_ai_client(self):
        from tools import handdraw_video as launcher
        for arguments in (['codex_image.py', 'prompt.txt', 'image.png'], ['art_pipeline.py', 'job', 'gen']):
            with (patch.object(launcher.sys, 'argv', ['wrapper', '--engine', str(self.project), 'upstream', *arguments]),
                  patch.object(launcher, 'prepare'), patch.object(launcher, 'adapt_subprocesses'),
                  patch.object(launcher.runpy, 'run_path') as execute):
                with self.assertRaisesRegex(ValueError, 'ai-module'):
                    launcher.main()
                execute.assert_not_called()

    def test_upstream_flags_are_forwarded_without_overwriting_wrapper_options(self):
        from tools import handdraw_video as launcher
        argv = ['wrapper', '--engine', str(self.project),
                'upstream', 'voice_studio.py', 'job', '--engine', 'tts-engine']
        with (patch.object(launcher.sys, 'argv', argv), patch.object(launcher, 'prepare'),
              patch.object(launcher, 'adapt_subprocesses'), patch.object(launcher.runpy, 'run_path') as execute):
            launcher.main()
            self.assertEqual(execute.call_args.args[0], str(self.project / 'scripts/voice_studio.py'))
            self.assertEqual(launcher.sys.argv[-2:], ['--engine', 'tts-engine'])


if __name__ == '__main__':
    unittest.main()
