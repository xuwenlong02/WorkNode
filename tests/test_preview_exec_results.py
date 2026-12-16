"""Preview navigation, result deletion and reruns keep execution state coherent."""
import os
import unittest
from types import SimpleNamespace
from unittest.mock import Mock

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from ui.widgets.markdown_preview import MarkdownPreview
from ui.preview_exec_results import PreviewExecutionResults


SCOPE = ('project', 'schedule.md', 'step one')
BLOCKS = [dict(terminal='powershell', code='Write-Output hello')]


class FakeRunner:
    def __init__(self):
        self.calls = []

    def run(self, terminal, command):
        if not command.strip() or terminal not in ('powershell', 'gitbash', 'wsl'):
            return ''
        self.calls.append((terminal, command))
        return f'job-{len(self.calls)}'

    def current_job_id(self):
        return 'job-1'


class ExecutionResultTests(unittest.TestCase):
    def setUp(self):
        self.runner, self.changed, self.removed = FakeRunner(), Mock(), Mock()
        self.results = PreviewExecutionResults(self.runner, self.changed, self.removed)

    def run_command(self, scope=SCOPE, blocks=BLOCKS, index=0, command='Write-Output hello', callback=None):
        return self.results.run(scope, blocks, 'powershell', command, index, callback)

    def test_finished_output_survives_navigation_and_source_index_changes(self):
        self.assertTrue(self.run_command())
        self.results.output('job-1', 'hello\n<unsafe>&中文')
        self.results.finish('job-1', 0, 'exec-output.log')
        self.assertEqual(self.results.replay(('project', 'other.md', 'step one'), BLOCKS), [])
        self.assertEqual(self.results.replay(('project', 'schedule.md', 'step two'), BLOCKS), [])
        shifted = [dict(terminal='gitbash', code='echo another'), *BLOCKS]
        payload = self.results.replay(SCOPE, shifted)[0]
        self.assertEqual(payload[1:4], ['exec-ok', '✅ exit 0', 'hello\n<unsafe>&中文'])
        self.assertEqual(payload[5], 1)
        self.assertEqual(self.results.replay(SCOPE, []), [])
        self.assertEqual(self.results.replay(SCOPE, [dict(terminal='powershell', code='other')]), [])

    def test_repeated_click_does_not_start_or_queue_another_process(self):
        callback, second = Mock(), Mock()
        self.run_command(callback=callback)
        result_id = self.results.replay(SCOPE, BLOCKS)[0][0]
        self.results.output('job-1', 'first output')
        self.run_command(callback=second)
        self.assertEqual(len(self.runner.calls), 1)
        self.assertEqual(self.results.replay(SCOPE, BLOCKS)[0][3], 'first output')
        self.results.finish('job-1', 0, 'first.log')
        callback.assert_called_once_with(0, 'first.log')
        second.assert_called_once_with(0, 'first.log')
        self.run_command()
        self.assertEqual(len(self.runner.calls), 2)
        payload = self.results.replay(SCOPE, BLOCKS)
        self.assertEqual(len(payload), 1)
        self.assertEqual(payload[0][0], result_id)
        self.assertEqual(payload[0][3:5], ['', ''])
        self.results.output('job-1', 'stale output')
        self.results.finish('job-1', 7, 'stale.log')
        self.assertEqual(self.results.replay(SCOPE, BLOCKS)[0][6], 'job-2')

    def test_identical_fences_and_other_scopes_remain_independent(self):
        blocks = BLOCKS * 2
        self.run_command(blocks=blocks)
        self.run_command(blocks=blocks, index=1)
        other = ('other-project', 'schedule.md', 'step one')
        self.run_command(scope=other)
        self.assertEqual(len(self.runner.calls), 3)
        self.assertEqual([p[5] for p in self.results.replay(SCOPE, blocks)], [0, 1])
        self.assertEqual(len(self.results.replay(other, blocks)), 1)

    def test_tagged_lessons_share_one_parent_output_and_rerenders_keep_only_the_latest(self):
        blocks = [dict(BLOCKS[0], tag='检查', lesson_owner='lesson-first'),
                  dict(terminal='powershell', code='Write-Output second', tag='编译', lesson_owner='lesson-second'),
                  dict(terminal='powershell', code='Write-Output untagged', lesson_owner='lesson-first')]
        self.run_command(blocks=blocks)
        self.results.output('job-1', 'old output')
        self.results.finish('job-1', 0, 'old.log')
        result_id = self.results.replay(SCOPE, blocks)[0][0]
        self.run_command(blocks=blocks, index=1, command=blocks[1]['code'])
        payload = self.results.replay(SCOPE, blocks)
        self.assertEqual(len(payload), 1)
        self.assertEqual(payload[0][0], result_id)
        self.assertEqual(payload[0][3:6], ['', '', 1])
        self.results.output('job-2', 'new output')
        self.results.finish('job-2', 2, 'new.log')
        rerendered = [dict(block, lesson_owner='fresh-' + block['lesson_owner']) for block in blocks]
        latest = self.results.replay(SCOPE, rerendered)
        self.assertEqual(latest[0][1:4], ['exec-err', '❌ exit 2', 'new output'])
        self.assertEqual(len(latest), 1)
        self.assertNotIn('old output', str(latest))
        self.run_command(blocks=blocks, index=2, command=blocks[2]['code'])
        self.assertEqual(len(self.results.replay(SCOPE, blocks)), 2)  # Untagged commands stay separate.
        self.run_command(scope=('other-page',), blocks=blocks)
        self.assertEqual(len(self.results.replay(('other-page',), blocks)), 1)
        self.assertEqual(len(self.results.replay(SCOPE, blocks)), 2)
        self.assertTrue(self.results.delete(result_id, SCOPE))
        self.assertEqual(len(self.results.replay(SCOPE, blocks)), 1)

    def test_replaced_lesson_jobs_keep_callbacks_but_cannot_overwrite_latest_output(self):
        blocks = [dict(BLOCKS[0], tag='检查', lesson_owner='lesson'),
                  dict(terminal='powershell', code='Write-Output second', tag='编译', lesson_owner='lesson')]
        first, second = Mock(), Mock()
        self.run_command(blocks=blocks, callback=first)
        self.results.output('job-1', 'earlier')
        self.run_command(blocks=blocks, index=1, command=blocks[1]['code'], callback=second)
        self.assertEqual(len(self.runner.calls), 2)
        self.run_command(blocks=blocks)
        self.assertEqual(self.results.replay(SCOPE, blocks)[0][3], 'earlier')
        self.run_command(blocks=blocks, index=1, command=blocks[1]['code'])
        self.assertEqual(len(self.runner.calls), 2)  # Re-selecting a hidden live job also reuses it.
        self.changed.reset_mock()
        self.results.output('job-1', 'late output')
        self.results.finish('job-1', 0, 'first.log')
        first.assert_called_once_with(0, 'first.log')
        self.changed.assert_not_called()
        self.assertEqual(self.results.replay(SCOPE, blocks)[0][3], '')
        self.results.output('job-2', 'latest')
        self.run_command(blocks=blocks, index=1, command=blocks[1]['code'])
        self.assertEqual(len(self.runner.calls), 2)  # Repeat clicks still share the active process.
        self.assertEqual(self.results.replay(SCOPE, blocks)[0][3], 'latest')
        self.results.finish('job-2', 0, 'second.log')
        second.assert_called_once_with(0, 'second.log')
        self.assertEqual(self.results.replay(SCOPE, blocks)[0][3], 'latest')

    def test_delete_is_permanent_for_replay_and_does_not_affect_a_running_command(self):
        self.run_command()
        result_id = self.results.replay(SCOPE, BLOCKS)[0][0]
        self.assertFalse(self.results.delete(result_id, SCOPE))
        self.results.finish('job-1', -1, '')
        self.assertEqual(self.results.replay(SCOPE, BLOCKS)[0][1], 'exec-stopped')
        self.assertFalse(self.results.delete(result_id, ('wrong-scope',)))
        self.assertTrue(self.results.delete(result_id, SCOPE))
        self.removed.assert_called_once_with(result_id)
        self.assertEqual(self.results.replay(SCOPE, BLOCKS), [])
        self.results.output('job-1', 'late signal')
        self.assertEqual(self.results.replay(SCOPE, BLOCKS), [])
        self.run_command()
        self.assertNotEqual(self.results.replay(SCOPE, BLOCKS)[0][0], result_id)

    def test_background_finish_updates_original_scope_and_callbacks(self):
        done = Mock()
        self.run_command(callback=done)
        self.results.output('job-1', 'background')
        self.results.finish('job-1', 2, 'failed.log')
        done.assert_called_once_with(2, 'failed.log')
        self.assertEqual(self.results.replay(('unrelated',), BLOCKS), [])
        self.assertEqual(self.results.replay(SCOPE, BLOCKS)[0][1], 'exec-err')
        self.assertFalse(self.run_command(command=''))
        self.assertEqual(len(self.results.replay(SCOPE, BLOCKS)), 1)

    def test_task_chain_commands_reuse_result_and_run_callbacks_on_each_execution(self):
        first, second = Mock(), Mock()
        self.run_command(index=None, callback=first)
        self.results.finish('job-1', 0, '')
        self.run_command(index=None, callback=second)
        self.results.finish('job-2', 0, '')
        self.assertEqual(len(self.results.replay(SCOPE, BLOCKS)), 1)
        self.assertIsNone(self.results.replay(SCOPE, BLOCKS)[0][5])
        first.assert_called_once_with(0, '')
        second.assert_called_once_with(0, '')

    def test_preview_keeps_hidden_output_until_page_is_ready(self):
        view = MarkdownPreview.__new__(MarkdownPreview)
        view._exec_runner = self.runner
        view._project_path, view._document_path, view._document_url = 'project', 'schedule.md', ''
        view._execution_scope = 'step one'
        view._code_blocks, view._page_ready, view._page_initialized = BLOCKS, True, True
        page = Mock()
        view.web = SimpleNamespace(page=lambda: page)
        view._exec_results = PreviewExecutionResults(self.runner, view._display_exec_result, view._remove_exec_result)
        self.assertTrue(view.run_exec_internal('powershell', 'Write-Output hello', source_index=0))
        view._page_ready = False
        page.reset_mock()
        view._on_exec_job_output('job-1', 'kept while loading')
        view._on_exec_job_finished('job-1', 0, 'output.log')
        page.runJavaScript.assert_not_called()
        view._page_ready = True
        view._restore_exec_results()
        self.assertIn('kept while loading', page.runJavaScript.call_args.args[0])
        view.set_execution_scope('step two')
        page.reset_mock()
        view._restore_exec_results()
        self.assertNotIn('kept while loading', page.runJavaScript.call_args.args[0])
        view.set_execution_scope('step one')
        view._restore_exec_results()
        self.assertIn('kept while loading', page.runJavaScript.call_args.args[0])
        context = view.execution_context()
        view.set_execution_scope('step two')
        page.reset_mock()
        view.run_exec_internal('powershell', 'next command', context=context)
        view._on_exec_job_output('job-2', 'task chain output')
        view._on_exec_job_finished('job-2', 0, '')
        page.runJavaScript.assert_not_called()
        view.set_execution_scope('step one')
        view._restore_exec_results()
        self.assertIn('task chain output', page.runJavaScript.call_args.args[0])


if __name__ == '__main__':
    unittest.main()
