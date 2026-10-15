"""真实临时文件验证 Shell hooks；不调用 AI、不修改工作区业务文件。"""
import asyncio
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from core.ai_module.shell_changes import ShellChangeTracker, attach_shell_change_hooks, command_paths
from core.ai_module.code_changes import apply_reject


class HookTests(unittest.IsolatedAsyncioTestCase):
    async def test_shell_script_modify_create_delete_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'a.py').write_text('old\n')
            (root / 'delete.txt').write_text('restore me')
            # 命令只引用脚本，真正被改的文件路径不在命令参数中。
            (root / 'worker.py').write_text(
                "from pathlib import Path\n"
                "Path('a.py').write_text('new\\n')\n"
                "Path('new file.txt').write_text('created')\n"
                "Path('delete.txt').unlink()\n"
                "raise SystemExit(1)\n")
            records = []
            tracker = ShellChangeTracker(directory, records.append)
            data = dict(tool_use_id='tool_1', tool_name='Bash', cwd=directory,
                        tool_input={'command': 'python worker.py'})
            self.assertEqual(await tracker.before(data), {})
            snapshots = root / '.worknode' / 'files' / 'snapshots'
            self.assertTrue(any(p.read_text() == 'old\n' for p in snapshots.rglob('*.txt')))
            result = subprocess.run([sys.executable, 'worker.py'], cwd=directory, capture_output=True)
            self.assertEqual(result.returncode, 1)
            await tracker.after(dict(data, hook_event_name='PostToolUseFailure'))
            self.assertEqual({Path(r['file_path']).name for r in records}, {'a.py', 'delete.txt', 'new file.txt'})
            self.assertEqual(len({r['change_id'] for r in records}), 3)
            for record in records:
                self.assertIn('python worker.py', record['reason'])
                for side in ('before', 'after'):
                    ref = record[side + '_snapshot']
                    if ref['exists']:
                        self.assertEqual(Path(ref['path']).read_bytes(), record[side].encode('utf-8'))
                self.assertEqual(apply_reject(record), 'reverted')
            self.assertEqual((root / 'a.py').read_text(), 'old\n')
            self.assertEqual((root / 'delete.txt').read_text(), 'restore me')
            self.assertFalse((root / 'new file.txt').exists())
            await tracker.after(data)
            self.assertEqual(len(records), 3)  # 重复回调不重复卡片

    async def test_read_only_and_existing_dirty_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory, 'a.txt')
            path.write_text('existing user changes')
            records = []
            tracker = ShellChangeTracker(directory, records.append)
            data = dict(tool_input={'command': 'cat a.txt'}, tool_name='Bash')
            await tracker.before(data, 'read')
            path.read_text()
            await tracker.after(data, 'read')
            self.assertFalse(records)
            data = dict(tool_input={'command': 'python worker.py'}, tool_name='Bash')
            await tracker.before(data, 'edit')
            path.write_text('updated')
            await tracker.after(data, 'edit')
            self.assertEqual(records[0]['before'], 'existing user changes')

    async def test_limits_do_not_invent_new_file(self):
        with tempfile.TemporaryDirectory() as directory:
            for i in range(4):
                Path(directory, f'{i}.txt').write_text('existing')
            records = []
            tracker = ShellChangeTracker(directory, records.append)
            data = dict(tool_input={'command': 'python script.py'})
            with patch('core.ai_module.shell_changes.MAX_FILES', 2):
                await tracker.before(data, 'limited')
                Path(directory, '0-new.txt').write_text('new')
                await tracker.after(data, 'limited')
            self.assertFalse(records)

    async def test_deleted_file_recreated_is_conflict(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory, 'a.txt')
            path.write_text('')
            record = dict(file_path=str(path), before='original', after='', existed_before=True, existed_after=False)
            self.assertEqual(apply_reject(record), 'conflict')
            self.assertEqual(path.read_text(), '')

    async def test_paths_and_hook_composition(self):
        with tempfile.TemporaryDirectory() as directory:
            paths = command_paths('python "new file.py" > output.txt; cat input.txt', directory)
            self.assertEqual({Path(p).name for p in paths}, {'new file.py', 'output.txt', 'input.txt'})
            existing = object()
            opts = SimpleNamespace(hooks={'PostToolUse': [existing]}, effort='xhigh', thinking={'type': 'adaptive'})
            cfg = SimpleNamespace(cwd=directory, on_code_change=lambda record: None)
            tracker = attach_shell_change_hooks(opts, cfg)
            self.assertIs(opts.hooks['PostToolUse'][0], existing)
            self.assertEqual(opts.effort, 'xhigh')
            self.assertEqual(opts.thinking, {'type': 'adaptive'})
            self.assertIn('PostToolUseFailure', opts.hooks)
            self.assertIs(opts.hooks['PreToolUse'][0].hooks[0].__self__, tracker)

    async def test_parallel_runs_report_ambiguous_attribution(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory, 'a.txt')
            path.write_text('old')
            records = []
            a = ShellChangeTracker(directory, records.append)
            b = ShellChangeTracker(directory, records.append)
            data = dict(tool_input={'command': 'script'})
            await a.before(data, 'a')
            await b.before(data, 'b')
            path.write_text('new')
            await a.after(data, 'a')
            await b.after(data, 'b')
            self.assertEqual(len(records), 2)
            self.assertTrue(all(r['attribution_uncertain'] for r in records))
            self.assertEqual(apply_reject(records[0]), 'conflict')
            self.assertEqual(path.read_text(), 'new')


if __name__ == '__main__':
    unittest.main(verbosity=2)
