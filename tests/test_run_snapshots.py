"""Reserved snapshot helpers and regression coverage for their disconnected runtime."""
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from core.ai_module.ai_config import AIProjectConfig, save_config
from core.ai_module.config import AIConfig
from core.ai_module.project_context import build_project_context
from core.ai_module.run_snapshots import RunSnapshots
from core.ai_module.git_baseline import GitBaseline, git
from core.ai_module.runtime import ThreadedAIClient


class SnapshotClient(ThreadedAIClient):
    def __init__(self, action):
        self._thread = None
        self.action = action

    def is_running(self):
        return bool(self._thread and self._thread.is_alive())

    def _request_user_stop(self):
        self._cancelled = True

    async def _run_with_sdk(self, emit_output, emit_error, **kwargs):
        await self.action(self, emit_output, emit_error)


class RunSnapshotTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        (self.root/'src').mkdir()
        self.source = self.root/'src/main.py'
        self.source.write_bytes(b'original\r\n')

    def snapshots(self, roots=None):
        return RunSnapshots(build_project_context(self.root, {'code_roots': roots or ['src']}, ''))

    def report(self, snapshots):
        return json.loads((snapshots.run/'report.json').read_text(encoding='utf-8'))

    def test_actual_changes_add_delete_empty_binary_encoding_and_overlapping_external_roots(self):
        with tempfile.TemporaryDirectory() as external:
            dependency = Path(external)/'helper.py'
            dependency.write_bytes(b'outside original\n')
            deleted = self.root/'src/deleted.py'
            deleted.write_text('removed\n', encoding='utf-8')
            (self.root/'src/unchanged.py').write_text('user edits present before AI\n', encoding='utf-8')
            (self.root/'src/.worknode').mkdir()
            snapshots = self.snapshots(['src', 'src/.', external])
            snapshots.start()
            self.source.write_text('updated\n', encoding='utf-8')
            deleted.unlink()
            (self.root/'src/new.py').write_text('new\n', encoding='utf-8')
            (self.root/'src/empty.txt').touch()
            (self.root/'src/image.bin').write_bytes(b'\x00\xff\x11')
            (self.root/'src/中文.txt').write_bytes('中文内容\n'.encode('utf-16'))
            (self.root/'outside.py').write_text('outside focus\n', encoding='utf-8')
            (self.root/'src/.worknode/log.txt').write_text('internal data\n', encoding='utf-8')
            dependency.write_text('outside changed\n', encoding='utf-8')
            rendered = snapshots.finish()
            report = self.report(snapshots)
            rows = {row['path']: row for row in report['changes']}
            self.assertEqual(len(rows), 7)
            self.assertEqual(rows['src/deleted.py']['status'], '删除')
            self.assertEqual(rows['src/empty.txt']['status'], '新增')
            self.assertIn('Git 对象指纹', rows['src/image.bin']['note'])
            self.assertIn('+中文内容', rows['src/中文.txt']['diff'])
            self.assertIn(dependency.as_posix(), rows)
            self.assertNotIn('src/unchanged.py', rows)
            self.assertNotIn('outside.py', rows)
            self.assertNotIn('src/.worknode/log.txt', rows)
            old = rows['src/main.py']['before']
            self.assertEqual((snapshots.objects/old['sha256']).read_bytes(), b'original\r\n')
            self.assertEqual(rendered.count('<summary class="chg-file-head">'), 7)
            self.assertNotIn('<details class="change-file" open', rendered)
            self.assertTrue(snapshots.run.is_relative_to(self.root/'.worknode/ai_work'))

    def test_unchanged_and_reverted_files_are_not_modifications(self):
        snapshots = self.snapshots()
        snapshots.start()
        self.source.write_text('temporary\n', encoding='utf-8')
        self.source.write_bytes(b'original\r\n')
        rendered = snapshots.finish()
        self.assertFalse(self.report(snapshots)['changes'])
        self.assertIn('没有文件变化', rendered)
        self.assertEqual(len(list(snapshots.objects.iterdir())), 0)

    def test_concurrent_runs_publish_complete_shared_objects_without_replacing_them(self):
        runs = [self.snapshots() for _ in range(4)]
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(lambda run: run.start(), runs))
            self.source.write_text('new state\n', encoding='utf-8')
            list(pool.map(lambda run: run.finish(), runs))
        self.assertEqual(len(list(runs[0].objects.iterdir())), 2)
        for run in runs:
            report = self.report(run)
            self.assertFalse(report['warnings'])
            self.assertEqual(len(report['changes']), 1)

    def test_long_diff_has_accurate_counts_and_a_complete_patch_without_html_injection(self):
        snapshots = self.snapshots()
        snapshots.start()
        self.source.write_text('\n'.join(f'<script>line_{i}</script>' for i in range(950)), encoding='utf-8')
        rendered = snapshots.finish()
        row = self.report(snapshots)['changes'][0]
        self.assertTrue(row['truncated'])
        self.assertEqual((row['added'], row['removed']), (950, 1))
        self.assertIn('line_949', Path(row['patch_path']).read_text(encoding='utf-8'))
        self.assertNotIn('<script>line_', rendered)
        self.assertIn('&lt;script&gt;line_', rendered)
        self.assertIn('打开完整差异', rendered)

    def test_unreadable_before_is_reported_without_inventing_an_addition(self):
        snapshots = self.snapshots()
        original = GitBaseline.capture
        def unreadable(backend, phase):
            if phase == 'before':
                raise OSError('fixture unreadable')
            return original(backend, phase)
        with patch.object(GitBaseline, 'capture', autospec=True, side_effect=unreadable):
            snapshots.start()
        self.source.write_text('changed\n', encoding='utf-8')
        rendered = snapshots.finish()
        self.assertFalse(self.report(snapshots)['changes'])
        self.assertIn('fixture unreadable', rendered)
        self.assertIn('未完整捕获', rendered)

    def run_client(self, provider, action):
        save_config(str(self.root), AIProjectConfig(project_context={'code_roots': ['src']}))
        events = []
        client = SnapshotClient(action)
        client.run('Task', AIConfig(cwd=str(self.root), provider=provider),
                   on_output=lambda text, kind: events.append((kind, text)),
                   on_error=lambda error: events.append(('error', error)),
                   on_finished=lambda code: events.append(('finished', code)))
        client._thread.join(10)
        self.assertFalse(client.is_running())
        return events

    def test_all_services_run_without_snapshots_or_deferred_summaries(self):
        for provider in ('claude', 'chatgpt', 'opencode'):
            with self.subTest(provider=provider):
                async def action(client, output, done):
                    self.source.write_text('AI change\n', encoding='utf-8')
                    output('AI summary', 'success')
                    output('Native cleanup', 'system:info')
                    done('')
                with patch('core.ai_module.run_snapshots.RunSnapshots', side_effect=AssertionError('Snapshots are disabled')) as snapshots:
                    events = self.run_client(provider, action)
                snapshots.assert_not_called()
                kinds = [kind for kind, _ in events]
                self.assertNotIn('code_changes', kinds)
                self.assertLess(events.index(('success', 'AI summary')), events.index(('system:info', 'Native cleanup')))
                self.assertLess(kinds.index('success'), kinds.index('finished'))
                self.assertEqual(kinds.count('finished'), 1)
                self.assertEqual(events[-1], ('finished', 0))
                self.assertFalse((self.root/'.worknode/ai_work/code_snapshots').exists())

    def test_failed_and_stopped_runs_do_not_trigger_snapshots(self):
        for stopped in (False, True):
            with self.subTest(stopped=stopped):
                self.source.write_text('baseline\n', encoding='utf-8')
                async def action(client, output, done):
                    self.source.write_text('partial changes\n', encoding='utf-8')
                    if stopped:
                        client._request_user_stop()
                        done('')
                    else:
                        raise RuntimeError('fixture failed')
                with patch('core.ai_module.run_snapshots.RunSnapshots', side_effect=AssertionError('Snapshots are disabled')) as snapshots:
                    events = self.run_client('claude', action)
                snapshots.assert_not_called()
                self.assertNotIn('code_changes', [kind for kind, _ in events])
                self.assertEqual(self.source.read_text(encoding='utf-8'), 'partial changes\n')
                self.assertFalse(any(kind == 'success' for kind, _ in events))
                self.assertEqual(events[-1], ('finished', 0 if stopped else 1))
                self.assertFalse((self.root/'.worknode/ai_work/code_snapshots').exists())

    def test_missing_native_completion_finishes_once_without_snapshot_io(self):
        async def action(client, output, done):
            output('AI summary', 'success')
        with patch.object(RunSnapshots, 'start', side_effect=OSError('fixture disk full')) as start, \
             patch.object(RunSnapshots, 'finish', side_effect=OSError('fixture disk full')) as finish:
            events = self.run_client('chatgpt', action)
        start.assert_not_called()
        finish.assert_not_called()
        self.assertEqual([event for event in events if event[0] in ('success', 'error', 'finished')],
                         [('success', 'AI summary'), ('error', ''), ('finished', 0)])
        self.assertEqual(events[-1], ('finished', 0))

    def initialize_git(self, root=None):
        root = root or self.root
        git(root, ['init', '--quiet'])
        git(root, ['config', 'core.autocrlf', 'false'])
        git(root, ['add', '--all'])
        git(root, ['-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid',
                   '-c', 'commit.gpgsign=false', 'commit', '--quiet', '-m', 'Fixture baseline'])

    def test_git_baseline_preserves_user_index_head_objects_and_prior_staged_and_unstaged_changes(self):
        (self.root/'outside.py').write_text('outside\n', encoding='utf-8')
        self.initialize_git()
        self.source.write_text('staged before AI\n', encoding='utf-8')
        git(self.root, ['add', 'src/main.py'])
        self.source.write_text('unstaged before AI\n', encoding='utf-8')
        index = self.root/'.git/index'
        index_before, timestamp = index.read_bytes(), index.stat().st_mtime_ns
        head = (self.root/'.git/HEAD').read_bytes()
        objects = sorted(str(path) for path in (self.root/'.git/objects').rglob('*') if path.is_file())
        snapshots = self.snapshots()
        snapshots.start()
        self.assertFalse(list(snapshots.objects.iterdir()), 'The baseline must not copy working files')
        self.source.write_text('AI change only\n', encoding='utf-8')
        (self.root/'outside.py').write_text('outside changed during AI\n', encoding='utf-8')
        snapshots.finish()
        rows = self.report(snapshots)['changes']
        self.assertEqual([row['path'] for row in rows], ['src/main.py'])
        self.assertIn('-unstaged before AI', rows[0]['diff'])
        self.assertNotIn('-staged before AI', rows[0]['diff'])
        self.assertEqual((index.read_bytes(), index.stat().st_mtime_ns), (index_before, timestamp))
        self.assertEqual((self.root/'.git/HEAD').read_bytes(), head)
        self.assertEqual(sorted(str(path) for path in (self.root/'.git/objects').rglob('*') if path.is_file()), objects)

    def test_unchanged_git_repository_does_not_export_any_file_copies_and_honors_ignore_rules(self):
        (self.root/'.gitignore').write_text('.worknode/\nignored/\n', encoding='utf-8')
        self.initialize_git()
        (self.root/'ignored').mkdir()
        (self.root/'ignored/asset.bin').write_bytes(b'\x00'*1024*1024)
        snapshots = self.snapshots(['.'])
        snapshots.start()
        snapshots.finish()
        self.assertFalse(self.report(snapshots)['changes'])
        self.assertFalse(list(snapshots.objects.iterdir()))
        self.assertFalse(self.report(snapshots)['warnings'])

    def test_embedded_and_registered_git_repositories_are_tracked_recursively(self):
        self.initialize_git()
        child = self.root/'src/dependency'
        child.mkdir()
        child_source = child/'helper.py'
        child_source.write_text('before\n', encoding='utf-8')
        self.initialize_git(child)
        for registered in (False, True):
            with self.subTest(registered=registered):
                if registered:
                    git(self.root, ['add', 'src/dependency'])
                snapshots = self.snapshots()
                snapshots.start()
                child_source.write_text('registered\n' if registered else 'embedded\n', encoding='utf-8')
                snapshots.finish()
                rows = self.report(snapshots)['changes']
                self.assertEqual([row['path'] for row in rows], ['src/dependency/helper.py'],
                                 dict(before=snapshots.before, report=self.report(snapshots)))
                self.assertFalse(self.report(snapshots)['warnings'])

    def test_filters_and_index_hooks_are_not_executed(self):
        self.initialize_git()
        marker = self.root/'must-not-run.txt'
        git(self.root, ['config', 'filter.fixture.clean', 'echo forbidden > "'+marker.as_posix()+'"'])
        git(self.root, ['config', 'filter.fixture.required', 'true'])
        (self.root/'src/.gitattributes').write_text('*.py filter=fixture\n', encoding='utf-8')
        hook = self.root/'.git/hooks/post-index-change'
        hook.write_text('#!/bin/sh\necho forbidden > "'+marker.as_posix()+'"\n', encoding='utf-8')
        snapshots = self.snapshots()
        snapshots.start()
        self.source.write_text('changed\n', encoding='utf-8')
        snapshots.finish()
        self.assertFalse(marker.exists())
        self.assertFalse(self.report(snapshots)['warnings'])
        self.assertIn('+changed', self.report(snapshots)['changes'][0]['diff'])
