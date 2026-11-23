"""Provider compatibility and real offline Codex subprocess protocol tests."""
import asyncio
from dataclasses import replace
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

from core.ai_module.config import AIConfig, ClaudeConfig
from core.ai_module.chatgpt.client import ChatGPTAIClient
from core.ai_module.chatgpt.events import EventMapper
from core.ai_module.chatgpt.options import thread_options
from core.ai_module.chatgpt.transport import AppServer
from core.ai_module.client import run_ai, run_claude, remove_client, is_ai_running, request_stop_ai, run_client_key

FIXTURE = Path(__file__).parent / 'fixtures/codex_app_server.py'


def fixture_config(folder, mode='success', **kwargs):
    return AIConfig(provider='chatgpt', cwd=folder, enable_actions=False, enable_hypium=False,
        enable_harmony_docs=False, enable_ask_user=False, enable_user_tool=False, enable_history=False,
        env_vars=[{'key': 'WORKNODE_CODEX_FIXTURE_MODE', 'value': mode},
                  {'key': 'WORKNODE_CODEX_FIXTURE_TRACE', 'value': str(Path(folder) / 'rpc.jsonl')}], **kwargs)


class ProviderTests(unittest.TestCase):
    def run_fixture(self, folder, mode='success', **kwargs):
        config = fixture_config(folder, mode, **kwargs)
        outputs, errors, exits, sessions, usages = [], [], [], [], []
        done = threading.Event()
        def finished(code):
            exits.append(code)
            done.set()
        with patch('core.ai_module.chatgpt.client.codex_command', return_value=[sys.executable, '-X', 'utf8', str(FIXTURE)]):
            run_claude('offline request', config, client_key=folder,
                on_output=lambda text, kind: outputs.append((text, kind)), on_error=errors.append,
                on_finished=finished, on_session_id=sessions.append, on_usage=usages.append)
            self.assertTrue(done.wait(8), (outputs, errors))
            remove_client(folder)
        self.assertEqual(len(exits), 1)
        self.assertFalse(is_ai_running(folder))
        return outputs, errors, exits, sessions, usages

    def trace(self, folder):
        return [json.loads(line) for line in (Path(folder) / 'rpc.jsonl').read_text(encoding='utf-8').splitlines()]

    def test_legacy_default_and_public_entry_point_contract(self):
        import inspect
        self.assertEqual(ClaudeConfig().model, 'glm-5.2')
        self.assertEqual(ClaudeConfig().provider, 'claude')
        self.assertIs(run_ai, run_claude)
        self.assertEqual(list(inspect.signature(run_claude).parameters),
            ['user_prompt', 'config', 'on_output', 'on_error', 'on_finished', 'on_session_id', 'on_status', 'on_usage', 'client_key'])

    def test_chatgpt_import_and_host_tools_do_not_import_claude_sdk(self):
        code = ('import sys; from core.ai_module import AIConfig,run_ai; '
                'from core.ai_module.chatgpt.client import ChatGPTAIClient; '
                'from core.ai_module.actions import get_action_registry; '
                'assert "claude_agent_sdk" not in sys.modules')
        process = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True)
        self.assertEqual(process.returncode, 0, process.stderr)

    def test_stream_output_session_usage_and_no_model_call(self):
        with tempfile.TemporaryDirectory() as folder:
            outputs, errors, exits, sessions, usages = self.run_fixture(folder)
            self.assertEqual(errors, [''])
            self.assertEqual(exits, [0])
            self.assertEqual(sessions, ['codex-fixture'])
            self.assertEqual([text for text, kind in outputs if kind == 'assistant'], ['你好 Codex'])
            self.assertEqual([text for text, kind in outputs if kind == 'success'], ['你好 Codex'])
            self.assertEqual(usages[0]['input_tokens'], 100)
            self.assertEqual(usages[0]['cache_read_tokens'], 20)
            self.assertEqual(usages[0]['output_tokens'], 15)
            self.assertNotIn('cost_usd', usages[0])
            self.assertEqual(usages[0]['model'], 'fixture-model')
            self.assertIn('thread/start', [item.get('method') for item in self.trace(folder)])
            from core.ai_module.session_context import extract_session_conclusions
            from core.ai_module.session_handoff import transcript_path
            self.assertIn('你好 Codex', extract_session_conclusions(sessions[0], folder))
            self.assertTrue(transcript_path(folder, sessions[0]).is_file())

    def test_external_protocol_instructions_reach_native_thread_without_a_usage_profile(self):
        with tempfile.TemporaryDirectory() as folder:
            entry = dict(name='new-inventory',type='stdio',command=sys.executable,
                args=['-X','utf8',str(FIXTURE.with_name('mcp_capabilities_server.py').resolve())])
            _, errors, exits, _, _ = self.run_fixture(folder,mcp_servers=[entry])
            self.assertEqual(errors,[''])
            self.assertEqual(exits,[0])
            request = next(item for item in self.trace(folder) if item.get('method')=='thread/start')
            self.assertIn('Use inventory_lookup to inspect sample inventory',request['params']['developerInstructions'])
            self.assertIn('new-inventory',request['params']['developerInstructions'])

    def test_failure_eof_and_malformed_protocol_do_not_report_success(self):
        for mode in ('failure', 'eof', 'malformed'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as folder:
                outputs, errors, exits, _, _ = self.run_fixture(folder, mode)
                self.assertEqual(exits, [1])
                self.assertTrue(errors[0])
                self.assertFalse(any(kind == 'success' for _, kind in outputs))
        with tempfile.TemporaryDirectory() as folder:
            _, errors, exits, _, _ = self.run_fixture(folder, 'timeout', codex_request_timeout=.1)
            self.assertEqual(exits, [1])
            self.assertIn('initialize', errors[0])

    def test_workspace_routing_failure_distinguishes_remote_workspace_and_keeps_session(self):
        with tempfile.TemporaryDirectory() as folder:
            outputs, errors, exits, sessions, _ = self.run_fixture(folder, 'workspace-routing-failure')
            self.assertEqual(exits, [1])
            self.assertEqual(sessions, ['codex-fixture'])
            self.assertEqual(len(errors), 1)
            self.assertIn('账号工作区路由查询失败', errors[0])
            self.assertIn('网络/代理', errors[0])
            self.assertIn('与本地项目目录配置无关', errors[0])
            self.assertNotIn('重新登录', errors[0])
            self.assertIn('workspace routing discovery failed', errors[0])
            self.assertFalse(any(kind == 'success' for _, kind in outputs))
            methods = [item.get('method') for item in self.trace(folder)]
            self.assertEqual(methods.count('turn/start'), 1)
            self.assertNotIn('thread/delete', methods)
            self.assertNotIn('account/logout', methods)

    def test_resume_fork_and_clear_keep_session_semantics(self):
        for extra, method in [({'resume': True, 'session_id': 'source'}, 'thread/resume'),
                              ({'fork_session': True, 'session_id': 'source'}, 'thread/fork'),
                              ({'resume': True, 'clear': True, 'session_id': 'source'}, 'thread/start')]:
            with self.subTest(method=method), tempfile.TemporaryDirectory() as folder:
                self.run_fixture(folder, **extra)
                self.assertIn(method, [item.get('method') for item in self.trace(folder)])
        with tempfile.TemporaryDirectory() as folder:
            _, errors, exits, _, _ = self.run_fixture(folder, 'resume-fail', resume=True, session_id='missing')
            self.assertEqual(exits, [1])
            self.assertIn('not found', errors[0])
            self.assertNotIn('thread/start', [item.get('method') for item in self.trace(folder)])
        with tempfile.TemporaryDirectory() as folder:
            self.run_fixture(folder, continue_conversation=True, compact=True)
            methods = [item.get('method') for item in self.trace(folder)]
            self.assertIn('thread/list', methods)
            self.assertIn('thread/resume', methods)
            self.assertLess(methods.index('thread/compact/start'), methods.index('turn/start'))

    def test_adding_current_project_scope_replaces_stale_native_contract_before_starting_turn(self):
        from core.ai_module.ai_config import AIProjectConfig, save_config
        from core.ai_module.project_context import build_project_context
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root/'delivery').mkdir()
            config = AIProjectConfig(project_context={'code_roots': ['delivery']})
            save_config(folder, config)
            previous = build_project_context(root)
            rows = [{'type': 'session_meta', 'payload': {'dynamic_tools': []}},
                    {'type': 'response_item', 'payload': {'type': 'message', 'role': 'developer',
                        'content': [{'type': 'input_text', 'text': previous['text']}]}},
                    {'type': 'response_item', 'payload': {'type': 'message', 'role': 'user',
                        'content': [{'type': 'input_text', 'text': 'Keep the previous release requirements.'}]}}]
            native = root/'native-source.jsonl'
            native.write_text('\n'.join(json.dumps(row) for row in rows), encoding='utf-8')
            original = native.read_bytes()
            config.project_context['code_roots'].append('.')
            save_config(folder, config)
            current = build_project_context(root)
            outputs, errors, exits, _, _ = self.run_fixture(folder, resume=True, session_id='source')
            self.assertEqual(errors, [''])
            self.assertEqual(exits, [0])
            trace = self.trace(folder)
            self.assertNotIn('thread/resume', [item.get('method') for item in trace])
            request = next(item for item in trace if item.get('method') == 'thread/start')
            self.assertIn(current['text'], request['params']['developerInstructions'])
            self.assertIn(str(root), current['code_roots'])
            turn = next(item for item in trace if item.get('method') == 'turn/start')
            self.assertIn('Keep the previous release requirements.', turn['params']['input'][0]['text'])
            self.assertTrue(any('项目约束已变化' in text for text, _ in outputs))
            self.assertEqual(native.read_bytes(), original)

    def test_compressed_native_history_resumes_and_forks_through_the_offline_adapter(self):
        for operation, method in [('resume', 'thread/resume'), ('fork_session', 'thread/fork')]:
            with self.subTest(operation=operation), tempfile.TemporaryDirectory() as folder:
                _, errors, exits, sessions, _ = self.run_fixture(
                    folder, 'compressed', session_id='source', **{operation: True})
                self.assertEqual(errors, [''])
                self.assertEqual(exits, [0])
                self.assertEqual(sessions, ['codex-fixture'])
                methods = [item.get('method') for item in self.trace(folder)]
                self.assertIn(method, methods)
                self.assertNotIn('thread/start', methods)
                self.assertEqual(methods.count('turn/start'), 1)
                self.assertFalse((Path(folder) / 'native-source.jsonl').exists())
                self.assertTrue((Path(folder) / 'native-source.jsonl.zst').is_file())

    def test_api_key_is_per_project_and_not_exposed_in_output_or_trace(self):
        with tempfile.TemporaryDirectory() as folder:
            config = fixture_config(folder)
            config.env_vars.append({'key': 'CODEX_API_KEY', 'value': 'offline-secret-key'})
            from core.ai_module.chatgpt.options import process_environment
            original = os.environ.get('CODEX_HOME')
            env = process_environment(config)
            self.assertEqual(env['CODEX_HOME'], str(Path(folder) / '.worknode/chatgpt/codex'))
            self.assertEqual(os.environ.get('CODEX_HOME'), original)
            outputs, errors, done = [], [], threading.Event()
            with patch('core.ai_module.chatgpt.client.codex_command', return_value=[sys.executable, '-X', 'utf8', str(FIXTURE)]):
                run_ai('request', config, client_key=folder, on_output=lambda t,k: outputs.append((t,k)),
                       on_error=errors.append, on_finished=lambda _:done.set())
                self.assertTrue(done.wait(8), errors)
                remove_client(folder)
            self.assertIn('account/login/start', [item.get('method') for item in self.trace(folder)])
            self.assertNotIn('offline-secret-key', str(outputs) + str(errors) + str(self.trace(folder)))

    def test_custom_provider_fails_without_loading_a_backend(self):
        with tempfile.TemporaryDirectory() as folder:
            errors, exits = [], []
            run_ai('request', AIConfig(provider='custom', cwd=folder),
                on_error=errors.append, on_finished=exits.append, client_key=folder)
            self.assertEqual(exits, [1])
            self.assertTrue(errors[0])
            self.assertFalse(is_ai_running(folder))

    def test_dynamic_action_tools_use_the_existing_registry(self):
        from core.ai_module.actions import get_action_registry
        registry = get_action_registry()
        @registry.register('echo_fixture', description='Offline echo', parameters={
            'type': 'object', 'properties': {'text': {'type': 'string'}}, 'required': ['text']})
        def echo_fixture(text):
            return {'echo': text}
        self.addCleanup(registry.unregister, 'echo_fixture')
        with tempfile.TemporaryDirectory() as folder:
            config = fixture_config(folder, 'tool')
            config.enable_actions = True
            outputs, errors, done = [], [], threading.Event()
            with patch('core.ai_module.chatgpt.client.codex_command', return_value=[sys.executable, '-X', 'utf8', str(FIXTURE)]):
                run_ai('request', config, client_key=folder, on_output=lambda t, k: outputs.append((t, k)),
                       on_error=errors.append, on_finished=lambda _: done.set())
                self.assertTrue(done.wait(8), errors)
                remove_client(folder)
            self.assertEqual(errors, [''])
            self.assertIn('fixture action', str(outputs))

    def test_native_question_and_permission_requests_use_existing_ui_bridges(self):
        from core.bridge.ask_user import resolve_any as answer
        from core.bridge.permission import resolve_any as approve
        for mode, callback in [('question', {'on_ask_user': lambda qid, payload: answer(qid, {'answer': 'A'})}),
                               ('question', {'on_ask_user': lambda qid, payload: answer(qid, {'answered': True,
                                    'responses': [{'question': payload['questions'][0]['question'], 'answers': ['A']} ]})}),
                               ('approval', {'on_permission_request': lambda qid, payload: approve(qid, {'allow': True})})]:
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as folder:
                outputs, errors, exits, _, _ = self.run_fixture(folder, mode, permission_mode='acceptEdits', **callback)
                self.assertEqual(exits, [0])
                self.assertIn('A' if mode == 'question' else 'accept', str(outputs))

    def test_codex_handoff_never_calls_the_claude_summarizer(self):
        from core.ai_module.session_providers import record_session_provider
        from core.ai_module.session_handoff import generate_handoff_summary_async
        with tempfile.TemporaryDirectory() as folder:
            record_session_provider(folder, 'codex-fixture', 'chatgpt')
            with self.assertRaisesRegex(NotImplementedError, 'compact=True'):
                asyncio.run(generate_handoff_summary_async(folder, 'codex-fixture'))

    def test_request_stop_keeps_the_public_nonblocking_stop_contract(self):
        with tempfile.TemporaryDirectory() as folder:
            done, errors = threading.Event(), []
            with patch('core.ai_module.chatgpt.client.codex_command', return_value=[sys.executable, '-X', 'utf8', str(FIXTURE)]):
                run_ai('wait', fixture_config(folder, 'wait'), client_key=folder,
                       on_error=errors.append, on_finished=lambda _: done.set())
                deadline = time.monotonic() + 5
                while time.monotonic() < deadline:
                    if (Path(folder) / 'rpc.jsonl').exists() and 'turn/start' in (Path(folder) / 'rpc.jsonl').read_text(encoding='utf-8'):
                        break
                    time.sleep(.01)
                started = time.monotonic()
                self.assertTrue(request_stop_ai(folder))
                self.assertLess(time.monotonic() - started, .2)
                self.assertTrue(done.wait(8))
                remove_client(folder)
                self.assertIn('用户已停止', errors[0])

    def test_parallel_runs_stop_individually_and_by_workspace(self):
        with tempfile.TemporaryDirectory() as folder:
            keys = [run_client_key(folder, name) for name in ('one', 'two')]
            done = [threading.Event(), threading.Event()]
            with patch('core.ai_module.chatgpt.client.codex_command', return_value=[sys.executable, '-X', 'utf8', str(FIXTURE)]):
                try:
                    for index, key in enumerate(keys):
                        config = fixture_config(folder, 'wait')
                        config.env_vars[-1]['value'] = str(Path(folder) / f'trace-{index}.jsonl')
                        run_ai('wait', config, client_key=key, on_finished=lambda _, i=index: done[i].set())
                    deadline = time.monotonic() + 5
                    while time.monotonic() < deadline:
                        if all((Path(folder) / f'trace-{i}.jsonl').exists() and
                               'turn/start' in (Path(folder) / f'trace-{i}.jsonl').read_text(encoding='utf-8') for i in range(2)):
                            break
                        time.sleep(.01)
                    self.assertTrue(all(is_ai_running(key) for key in keys))
                    self.assertTrue(request_stop_ai(keys[0]))
                    self.assertTrue(done[0].wait(5))
                    self.assertFalse(done[1].is_set())
                    self.assertTrue(is_ai_running(keys[1]))
                    self.assertTrue(request_stop_ai(folder))
                    self.assertTrue(done[1].wait(5))
                finally:
                    remove_client(folder)


class EventTests(unittest.TestCase):
    def test_duplicate_message_tool_task_and_file_change_formats(self):
        with tempfile.TemporaryDirectory() as folder:
            outputs, changes, tasks = [], [], []
            mapper = EventMapper(fixture_config(folder, on_code_change=changes.append, on_task_list=tasks.append),
                                 lambda t, k: outputs.append((t, k)))
            item = {'id': 'reply', 'type': 'agentMessage', 'text': 'reason'}
            mapper.handle('item/completed', {'item': item})
            mapper.handle('item/completed', {'item': item})
            self.assertEqual(len(outputs), 1)
            path = Path(folder) / 'example.txt'
            path.write_text('before')
            change = {'id': 'edit-1', 'type': 'fileChange', 'status': 'inProgress',
                      'changes': [{'path': str(path), 'diff': '-before\n+after'}]}
            mapper.handle('item/started', {'item': change})
            path.write_text('after')
            change['status'] = 'completed'
            mapper.handle('item/completed', {'item': change})
            self.assertEqual(changes[0]['before'], 'before')
            self.assertEqual(changes[0]['after'], 'after')
            self.assertTrue(changes[0]['attribution_uncertain'])
            self.assertTrue(any(k == 'tool_diff(edit-1)' for _, k in outputs))
            mapper.handle('turn/plan/updated', {'plan': [{'step': 'Validate', 'status': 'inProgress'}]})
            self.assertEqual(tasks[0][0]['status'], 'running')

    def test_incompatible_permission_rules_are_not_silently_ignored(self):
        for extra in ({'disallowed_tools': ['Bash']}, {'allowed_tools': ['Read']}, {'max_budget_usd': 1}):
            with self.assertRaises(ValueError):
                thread_options(AIConfig(provider='chatgpt', **extra))


class McpProviderTests(unittest.IsolatedAsyncioTestCase):
    async def test_existing_builtin_tools_and_real_external_mcp_work_without_sdk_registration(self):
        from core.ai_module.chatgpt.tools import ToolHost
        from core.bridge.ask_user import AskUserBridge
        with tempfile.TemporaryDirectory() as folder:
            config = fixture_config(folder)
            config.enable_harmony_docs = True
            config.mcp_servers = [{'name': 'fixture', 'type': 'stdio', 'command': sys.executable,
                                  'args': ['-X', 'utf8', str(FIXTURE.with_name('mcp_testing_server.py'))]}]
            async with ToolHost(config, AskUserBridge(), lambda *_: None) as host:
                names = {spec['name'] for spec in host.specs}
                self.assertIn(host.names.wire('mcp__harmony_docs__describe'), names)
                self.assertIn(host.names.wire('mcp__fixture__call'), names)
                self.assertTrue(all(not name.startswith('mcp__') for name in names))
                definition = await host.call(host.names.wire('mcp__fixture__describe'), {'name': 'add'})
                self.assertTrue(definition['success'])
                response = await host.call(host.names.wire('mcp__fixture__call'), {'name': 'add', 'arguments': {'a': 3, 'b': 9}})
                self.assertTrue(response['success'])
                self.assertIn('12', str(response['contentItems']))
                await host.call('mcp__harmony_docs__describe', {'name': 'list_sources'})
                sources = await host.call('mcp__harmony_docs__call', {'name': 'list_sources', 'arguments': {}})
                self.assertTrue(sources['success'])

    async def test_mcp_deny_rules_still_apply_inside_the_lazy_gateway(self):
        from core.ai_module.chatgpt.tools import ToolHost
        from core.bridge.ask_user import AskUserBridge
        with tempfile.TemporaryDirectory() as folder:
            config = fixture_config(folder, disallowed_tools=['mcp__harmony_docs__list_sources'])
            config.enable_harmony_docs = True
            async with ToolHost(config, AskUserBridge(), lambda *_: None) as host:
                catalog = await host.call('mcp__harmony_docs__describe', {})
                self.assertNotIn('list_sources', str(catalog['contentItems']))
                denied = await host.call('mcp__harmony_docs__call', {'name': 'list_sources', 'arguments': {}})
                self.assertFalse(denied['success'])


if __name__ == '__main__':
    unittest.main()
