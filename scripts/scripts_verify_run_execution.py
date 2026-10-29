"""Execution rules, repeat control and explicit stop: no model/network calls."""
import asyncio
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from core.ai_module.execution_contract import attach_execution_contract, EXECUTION_RULES
from core.ai_module.progress_guard import ProgressGuard, attach_progress_guard
from core.ai_module.shell_changes import is_read_only_command, ShellChangeTracker
from core.bridge.ask_user import AskUserBridge
from core.bridge.stop_intent import is_stop_answer
from claude_agent_sdk import ClaudeAgentOptions


class RulesTests(unittest.TestCase):
    def test_contract_idempotent_and_does_not_invent_identity_or_refs(self):
        for prompt in ('existing', {'type': 'preset', 'preset': 'claude_code', 'append': 'existing'}):
            options = ClaudeAgentOptions(system_prompt=prompt, cwd=str(Path.cwd()))
            attach_execution_contract(options)
            attach_execution_contract(options)
            text = options.system_prompt if isinstance(options.system_prompt, str) else options.system_prompt['append']
            self.assertEqual(text.count(EXECUTION_RULES), 1)
            self.assertIn('existing', text)
            self.assertEqual(options._worknode_execution_contract['working_directory'], str(Path.cwd().resolve()))
            self.assertNotIn('br_3.22', text)
            self.assertNotIn('城meto', text)

    def test_read_only_commands_are_conservative(self):
        for command in ('git -C "E:/second/rename" status --short', 'git ls-remote gitcode',
                        'git log -1 --format="%an <%ae>"',
                        'git diff --stat && git log -1', 'cat "a file.txt" | head -5',
                        'Get-Content a.py | Select-Object -First 20', 'git worktree list --porcelain',
                        'rg -n error src', 'cd repo && git branch -vv'):
            self.assertTrue(is_read_only_command(command), command)
        for command in ('git commit --amend', 'git log > report.txt', 'git diff --output=patch',
                        'git reflog expire --all', 'git branch -D tmp', 'python fix.py',
                        'cat a.txt && rm b.txt', 'rg --pre=processor.py x', 'git -c alias.x=echo x',
                        'echo "$(touch x)"', 'cat a.txt | tee copied.txt', 'git push gitcode main',
                        'git worktree remove tmp', 'Set-Content a.txt hi'):
            self.assertFalse(is_read_only_command(command), command)

    def test_explicit_stop_is_not_an_app_test_instruction(self):
        self.assertTrue(is_stop_answer({'responses': [{'answers': ['退出不要再动了']}]}))
        self.assertTrue(is_stop_answer({'answered': True, 'text': '停止执行。'}))
        self.assertTrue(is_stop_answer({'responses': None, 'text': '退出，不要再动了！'}))
        self.assertTrue(is_stop_answer({'stop_requested': True}))
        for text in ('不要停止执行', '退出应用后继续测试', '停止按钮不见了', '不通过', '停止音乐播放'):
            self.assertFalse(is_stop_answer({'text': text}), text)
        self.assertFalse(is_stop_answer({'answered': False, 'text': '停止执行'}))


class GuardTests(unittest.IsolatedAsyncioTestCase):
    async def test_failures_and_changed_evidence(self):
        guard = ProgressGuard(lambda: False)
        data = dict(tool_name='Bash', tool_input={'command': 'git ls-remote origin', 'description': 'first'},
                    hook_event_name='PostToolUseFailure', error='network down')
        for i in range(3):
            self.assertEqual(await guard.before(data), {})
            await guard.after(data)
        changed_description = {**data, 'tool_input': {**data['tool_input'], 'description': 'retry'}}
        self.assertEqual((await guard.before(changed_description))['hookSpecificOutput']['permissionDecision'], 'deny')
        await guard.after({**data, 'error': 'new evidence'})
        self.assertEqual(await guard.before(data), {})
        await guard.after(dict(tool_name='Edit', tool_input={'file_path': 'a'}, hook_event_name='PostToolUse', tool_response={'ok': True}))
        self.assertFalse(guard.repeats)

    async def test_identical_reads_warn_then_block_but_do_not_limit_new_queries(self):
        guard = ProgressGuard(lambda: False)
        read = dict(tool_name='Read', tool_input={'file_path': 'a.py'}, hook_event_name='PostToolUse', tool_response='same')
        results = [await guard.after(read) for _ in range(5)]
        self.assertIn('additionalContext', results[2]['hookSpecificOutput'])
        self.assertIn('permissionDecision', (await guard.before(read))['hookSpecificOutput'])
        self.assertEqual(await guard.before({**read, 'tool_input': {'file_path': 'b.py'}}), {})
        await guard.after({**read, 'tool_response': 'changed file'})
        self.assertEqual(await guard.before(read), {})

    async def test_cancel_blocks_every_tool_and_is_run_local(self):
        state = {'cancelled': False}
        options = ClaudeAgentOptions()
        guard = attach_progress_guard(options, lambda: state['cancelled'])
        self.assertIs(attach_progress_guard(options, lambda: True), guard)
        other = ProgressGuard(lambda: False)
        state['cancelled'] = True
        for tool in ('Write', 'Edit', 'Bash', 'TaskUpdate', 'mcp__user__call'):
            data = dict(tool_name=tool, tool_input={})
            self.assertEqual((await guard.before(data))['hookSpecificOutput']['permissionDecision'], 'deny')
            self.assertEqual(await other.before(data), {})

    async def test_reads_do_not_scan_or_write_snapshots(self):
        with tempfile.TemporaryDirectory() as directory:
            tracker = ShellChangeTracker(directory, lambda _: None)
            with patch('core.ai_module.shell_changes.inventory', side_effect=AssertionError('must not scan')):
                for command in ('git status --short', 'git log -1', 'cat a.py'):
                    data = dict(tool_name='Bash', tool_input={'command': command})
                    await tracker.before(data, command)
                    await tracker.after(data, command)
            self.assertFalse(tracker.pending)
            self.assertFalse((Path(directory)/'.worknode').exists())

    async def test_stop_answer_cancels_only_own_bridge_before_agent_resumes(self):
        bridge, other = AskUserBridge(), AskUserBridge()
        state = {'stopped': False}
        bridge.configure(lambda q, _: bridge.resolve(q, {'responses': [{'answers': ['退出不要再动了']}]}),
                         on_stop=lambda: state.update(stopped=True))
        answer = await bridge.ask({'_question_id': 'q'})
        self.assertTrue(state['stopped'])
        self.assertTrue(is_stop_answer(answer))
        self.assertFalse(other._pending)

    async def test_stop_also_skips_later_shell_snapshot_hooks(self):
        with tempfile.TemporaryDirectory() as directory:
            tracker = ShellChangeTracker(directory, lambda _: None, lambda: True)
            with patch('core.ai_module.shell_changes.inventory', side_effect=AssertionError('must not scan')):
                data = dict(tool_name='Bash', tool_input={'command': 'python fix.py'})
                await tracker.before(data, 'cancelled')
                await tracker.after(data, 'cancelled')
            self.assertFalse(tracker.pending)

    async def test_sdk_cancellation_finishes_as_stopped_without_post_stop_actions(self):
        from core.ai_module.client import ClaudeAIClient
        owner = ClaudeAIClient()
        bridge = AskUserBridge()
        bridge.configure(lambda q, _: bridge.resolve(q, {'text': '停止执行'}), on_stop=owner._request_user_stop)
        errors = []
        class FakeSDK:
            def __init__(self, options): self.options = options
            async def __aenter__(self): return self
            async def __aexit__(self, *_): return False
            async def query(self, _): await bridge.ask({'_question_id': 'stop-q'})
            async def interrupt(self): return None
            async def receive_messages(self):
                yield SimpleNamespace(content=[], subtype='')
                raise AssertionError('must stop before another message')
        options = ClaudeAgentOptions(system_prompt='existing', setting_sources=[])
        with patch('core.ai_module.claude.client.ClaudeSDKClient', FakeSDK), \
             patch('core.ai_module.project_memory.configure_project_memory'):
            await ClaudeAIClient._run_query.__wrapped__(owner, 'request', options, lambda *_: None, errors.append)
            await asyncio.sleep(0)
        self.assertTrue(owner.is_cancelled)
        self.assertEqual(errors, ['用户已停止本次任务'])


if __name__ == '__main__':
    unittest.main()
