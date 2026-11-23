"""AI's lazy imports must also work with an already loaded task parser."""
from pathlib import Path
import subprocess
import sys
import textwrap
import unittest

from core.md_plugins import task_list, task_status


class TaskStatusTests(unittest.TestCase):
    def test_parser_keeps_the_public_status_api(self):
        for name in ('STATUS_PENDING', 'STATUS_IN_PROGRESS', 'STATUS_AI_DONE',
                     'STATUS_DONE', 'STATUS_BLOCKED', 'STATUS_ALL', 'AI_TASK_STATUSES'):
            self.assertIs(getattr(task_list, name), getattr(task_status, name), name)

    def test_lazy_ai_imports_with_a_cached_parser_missing_the_new_constant(self):
        result = subprocess.run(
            [sys.executable, '-X', 'utf8', '-c', textwrap.dedent(r'''
                import json
                import sys
                from core.md_plugins import PluginContext, task_list

                # Simulate the parser cached before AI_TASK_STATUSES was added.
                del task_list.AI_TASK_STATUSES
                assert 'core.ai_module.task_prompt' not in sys.modules
                assert 'core.ai_module.task_completion' not in sys.modules
                from core.ai_module.task_prompt import tasks_for_ai, render_tasks_for_ai
                from core.ai_module.task_completion import completion_request, completed_tasks
                from core.md_plugins.execution import compile_document

                source = ('```tasklist\n- [] active\nrequired_work\n'
                          '- [!] blocked\nblocked_work\n- [x] done\nfinished_work\n```')
                tasks = tasks_for_ai(source)
                assert [t.title for t in tasks] == ['active'], tasks
                receipts, _ = completion_request(source, render_tasks_for_ai(tasks))
                assert [t.title for t in receipts.values()] == ['active'], receipts
                plan = compile_document(source, PluginContext())
                assert [body for _, body in plan['steps']] == ['active\nrequired_work'], plan
                receipt = '<!-- WB_TASK_RESULT\n' + json.dumps(dict(
                    id=next(iter(receipts)), status='ai_done', conclusion='Verified.')) + '\n-->'
                assert [t.title for t, _ in completed_tasks(receipt, receipts)] == ['active']
            ''')],
            cwd=Path(__file__).resolve().parents[1],
            capture_output=True, text=True, encoding='utf-8', timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == '__main__':
    unittest.main()
