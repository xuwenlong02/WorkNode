"""Cross-service conversation continuity through the real shared lifecycle, offline."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from core.ai_module.client import run_ai, remove_client
from core.ai_module.config import AIConfig
from core.ai_module.runtime import ThreadedAIClient
from core.ai_module.session_providers import record_session_provider, session_provider
from core.ai_module import session_maintenance as maintenance


class Backend(ThreadedAIClient):
    def __init__(self, calls, provider):
        self._thread = None
        self.calls, self.provider = calls, provider

    def is_running(self):
        return bool(self._thread and self._thread.is_alive())

    def _request_user_stop(self):
        self._cancelled = True

    def stop(self):
        self._request_user_stop()
        if self._thread:
            self._thread.join(3)

    async def _run_with_sdk(self, user_prompt, config, emit_output, emit_error, on_session_id=None,
                            ask_bridge=None, **kwargs):
        self.calls.append((user_prompt, config))
        sid = config.session_id if config.resume and not config.fork_session else f'{self.provider}-{len(self.calls)}'
        on_session_id(sid)
        if config.on_ask_user:
            await ask_bridge.ask({'questions': [{'question': 'Which ABI?'}]})
        if config.provider_options.get('stop_after_progress'):
            emit_output('Partial work; verification remains.', 'assistant_stream(progress)')
            emit_output('Local commit already created: fixture-sha.', 'tool_result(command)')
            config.on_code_change({'file_path': str(Path(config.cwd)/'src/main.py')})
            self._cancelled = True
            emit_error('用户已停止')
            return
        emit_output('private thinking', 'thinking')
        emit_output(f'{self.provider} completed step {len(self.calls)}', 'success')
        emit_error('')


class SharedConversationTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.project = Path(self.temporary.name)
        self.calls, self.clients = [], []
        def create(provider):
            client = Backend(self.calls, provider)
            self.clients.append(client)
            return client
        factory = patch('core.ai_module.client.create_client', side_effect=create)
        factory.start()
        self.addCleanup(factory.stop)
        self.addCleanup(lambda: remove_client(str(self.project)))
        self.sid = 'legacy-claude'
        self.native = self.project/'.worknode/sessions/native'/f'{self.sid}.jsonl'
        self.native.parent.mkdir(parents=True)
        rows = [dict(uuid='user-1', type='user', message={'content':[{'type':'text','text':'Keep the public API unchanged.'}]}),
                dict(uuid='assistant-1', type='assistant', message={'content':[
                    {'type':'thinking','thinking':'do not migrate hidden reasoning'},
                    {'type':'text','text':'The first fix is implemented; tests remain.'}]})]
        self.native.write_text('\n'.join(json.dumps(row) for row in rows), encoding='utf-8')
        record_session_provider(str(self.project), self.sid, 'claude')

    def run_service(self, provider, sid, prompt='Continue the task', **options):
        sessions, exits, errors = [], [], []
        config = AIConfig(provider=provider, cwd=str(self.project), project_root=str(self.project),
                          session_id=sid, resume=bool(sid), **options)
        run_ai(prompt, config, client_key=str(self.project), on_session_id=sessions.append,
               on_error=errors.append, on_finished=exits.append)
        if self.clients:
            self.clients[-1]._thread.join(5)
        self.assertEqual(exits, [0], errors)
        return sessions[-1]

    def test_claude_chatgpt_opencode_and_back_share_latest_requirements_and_progress(self):
        original = self.native.read_bytes()
        sid = self.sid
        for provider, task in [('chatgpt','Run the tests'), ('opencode','Review the tests'), ('claude','Finish the task')]:
            sid = self.run_service(provider, sid, task)
            prompt, config = self.calls[-1]
            self.assertIn('Keep the public API unchanged.', prompt)
            self.assertIn('The first fix is implemented; tests remain.', prompt)
            self.assertTrue(prompt.endswith(task))
            self.assertIsNone(config.session_id)
            self.assertFalse(config.resume)
            self.assertEqual(session_provider(str(self.project), sid), provider)
            self.assertNotIn('do not migrate hidden reasoning', prompt)
            self.assertNotIn('private thinking', prompt)
        self.assertIn('chatgpt completed step 1', self.calls[-1][0])
        self.assertIn('opencode completed step 2', self.calls[-1][0])
        self.assertEqual(self.native.read_bytes(), original)

    def test_same_service_resumes_without_duplicating_the_shared_history(self):
        sid = self.run_service('chatgpt', self.sid)
        new_sid = self.run_service('chatgpt', sid, 'Next requirement')
        self.assertEqual(new_sid, sid)
        self.assertEqual(self.calls[-1][0], 'Next requirement')
        self.assertTrue(self.calls[-1][1].resume)
        self.run_service('opencode', new_sid)
        self.assertEqual(self.calls[-1][0].count('Next requirement'), 1)

    def test_selecting_an_older_native_session_still_gets_the_latest_shared_progress(self):
        self.run_service('chatgpt', self.sid, 'Latest requirement')
        self.run_service('claude', self.sid)
        self.assertIn('Latest requirement', self.calls[-1][0])
        self.assertIn('chatgpt completed step 1', self.calls[-1][0])
        self.assertIsNone(self.calls[-1][1].session_id)

    def test_fork_new_session_and_other_projects_remain_isolated(self):
        sid = self.run_service('chatgpt', self.sid)
        self.run_service('chatgpt', sid, 'Branch-only requirement', fork_session=True)
        self.run_service('opencode', sid, 'Continue original')
        self.assertNotIn('Branch-only requirement', self.calls[-1][0])
        self.run_service('claude', None, 'New conversation')
        self.assertEqual(self.calls[-1][0], 'New conversation')
        with tempfile.TemporaryDirectory() as other:
            from core.ai_module.shared_conversations import prepare_conversation
            prompt, _, conversation = prepare_conversation('Unrelated project', AIConfig(
                provider='chatgpt', cwd=other, session_id=sid, resume=True))
            self.assertEqual(prompt, 'Unrelated project')
            self.assertIsNone(conversation)

    def test_history_survives_recreating_clients(self):
        sid = self.run_service('chatgpt', self.sid, 'Persist this requirement')
        remove_client(str(self.project))
        self.run_service('opencode', sid)
        self.assertIn('Persist this requirement', self.calls[-1][0])

    def test_user_question_answers_are_shared_with_the_next_service(self):
        async def answer(bridge, payload, blocking=True):
            return {'answer': 'Keep arm64 support'}
        with patch('core.bridge.specification.SpecificationBridge.ask', answer):
            sid = self.run_service('chatgpt', self.sid, on_ask_user=lambda *_: None)
        self.run_service('opencode', sid)
        self.assertIn('Keep arm64 support', self.calls[-1][0])

    def test_confirmation_tools_preserve_blocking_mode_in_shared_sessions(self):
        from core.ai_module.ask_user_tool import build_ask_user_mcp_server
        from core.ai_module.mcp.user_tool import build_user_mcp_server
        from core.ai_module.toolkit import tool_backend
        from core.bridge.ask_user import resolve_any

        cards, replies = [], []

        def on_ask(question_id, payload):
            cards.append(payload)
            if payload['_blocking']:
                self.assertTrue(resolve_any(question_id, {'answer': 'Keep arm64 support'}))

        async def run_tools(backend, user_prompt, config, emit_output, emit_error,
                            on_session_id=None, ask_bridge=None, **kwargs):
            on_session_id('chatgpt-confirmations')
            ask_bridge.configure(config.on_ask_user)
            with tool_backend('host'):
                describe_question, question = build_ask_user_mcp_server(ask_bridge)['instance'].tools
                describe_confirm, confirm = build_user_mcp_server(ask_bridge)['instance'].tools
            await describe_question.handler({'name': 'AskUserQuestion'})
            await describe_confirm.handler({'name': 'confirm'})
            for blocking in (True, False):
                result = await question.handler({'name': 'AskUserQuestion', 'arguments': {
                    'blocking': blocking, 'questions': [{'question': 'Which ABI?',
                    'options': [{'label': 'arm64'}, {'label': 'Other ABI'}]}]}})
                replies.append(json.loads(result['content'][0]['text']))
            result = await confirm.handler({'name': 'confirm', 'arguments': {
                'statement': 'Review the screenshot'}})
            replies.append(json.loads(result['content'][0]['text']))
            emit_error('')

        with patch.object(Backend, '_run_with_sdk', run_tools):
            sid = self.run_service('chatgpt', self.sid, on_ask_user=on_ask)
        self.assertEqual([card['_blocking'] for card in cards], [True, False, False])
        self.assertEqual(replies[0], {'answer': 'Keep arm64 support'})
        self.assertTrue(all(reply['pending'] for reply in replies[1:]))
        self.run_service('opencode', sid)
        history = self.calls[-1][0]
        self.assertIn('Keep arm64 support', history)
        self.assertNotIn('"pending": true', history)

    def test_confirmed_specifications_are_carried_to_the_next_service(self):
        async def approve(client, prompt, config, *args):
            return prompt+'\nConfirmed specification: do not change ABI.', config
        with patch('core.ai_module.specification.prepare_execution', approve):
            sid = self.run_service('chatgpt', self.sid, spec_review_enabled=True)
        self.run_service('opencode', sid)
        self.assertIn('Confirmed specification: do not change ABI.', self.calls[-1][0])

    def test_explicit_clear_never_reintroduces_old_shared_context(self):
        sid = self.run_service('chatgpt', self.sid)
        self.run_service('opencode', sid, 'Start over', clear=True)
        self.assertEqual(self.calls[-1][0], 'Start over')

    def test_switch_reads_the_source_execution_directory_when_loop_cwd_changes(self):
        from core.ai_module.local_transcripts import append_message
        item = self.project/'loop-item'
        item.mkdir()
        sid = 'codex-loop-source'
        record_session_provider(str(self.project), sid, 'chatgpt', cwd=str(item))
        append_message(str(item), sid, 'user', 'Requirement from the loop item', 'chatgpt')
        self.run_service('opencode', sid)
        self.assertIn('Requirement from the loop item', self.calls[-1][0])

    def test_disabled_storage_does_not_silently_drop_shared_context(self):
        errors, exits = [], []
        run_ai('Continue', AIConfig(provider='chatgpt', cwd=str(self.project), session_id=self.sid,
                                   resume=True, enable_session_store=False),
               client_key=str(self.project), on_error=errors.append, on_finished=exits.append)
        self.clients[-1]._thread.join(5)
        self.assertEqual(exits, [1])
        self.assertIn('本地会话记录', errors[-1])
        self.assertFalse(self.calls)

    def test_missing_history_blocks_before_calling_a_different_backend(self):
        self.native.unlink()
        errors, exits = [], []
        run_ai('Continue', AIConfig(provider='chatgpt', cwd=str(self.project), session_id=self.sid, resume=True),
               client_key=str(self.project), on_error=errors.append, on_finished=exits.append)
        self.clients[-1]._thread.join(5)
        self.assertEqual(exits, [1])
        self.assertIn('来源会话', errors[-1])
        self.assertFalse(self.calls)

    def test_switch_waits_for_an_active_source_session(self):
        token, _ = maintenance.begin_run(str(self.project), 'claude', self.sid)
        try:
            errors, exits = [], []
            run_ai('Continue', AIConfig(provider='chatgpt', cwd=str(self.project), session_id=self.sid, resume=True),
                   client_key=str(self.project), on_error=errors.append, on_finished=exits.append)
            self.assertEqual(exits, [1])
            self.assertIn('来源会话仍在执行', errors[-1])
            self.assertFalse(self.calls)
        finally:
            maintenance.finish_run(token)

    def test_missing_shared_journal_cannot_silently_be_recreated_as_empty(self):
        sid = self.run_service('chatgpt', self.sid)
        root = self.project/'.worknode/sessions/shared'
        index = json.loads((root/'index.json').read_text(encoding='utf-8'))
        (root/(index['chatgpt:'+sid]+'.jsonl')).unlink()
        errors, exits = [], []
        run_ai('Next step', AIConfig(provider='chatgpt', cwd=str(self.project), session_id=sid, resume=True),
               client_key=str(self.project), on_error=errors.append, on_finished=exits.append)
        self.clients[-1]._thread.join(5)
        self.assertEqual(exits, [1])
        self.assertIn('共享会话历史缺失', errors[-1])
        self.assertEqual(len(self.calls), 1)

    def test_stopped_runs_share_partial_progress_and_changed_paths_as_unverified(self):
        sessions, errors, exits = [], [], []
        run_ai('Continue', AIConfig(provider='opencode', cwd=str(self.project), session_id=self.sid,
                                   resume=True, provider_options={'stop_after_progress': True}),
               client_key=str(self.project), on_session_id=sessions.append,
               on_error=errors.append, on_finished=exits.append)
        self.clients[-1]._thread.join(5)
        self.assertEqual(exits, [1])
        self.run_service('chatgpt', sessions[-1])
        prompt = self.calls[-1][0]
        self.assertIn('Partial work; verification remains.', prompt)
        self.assertIn('Local commit already created: fixture-sha.', prompt)
        self.assertIn('src', prompt)
        self.assertIn('main.py', prompt)
        self.assertIn('用户已停止', prompt)


if __name__ == '__main__':
    unittest.main()
