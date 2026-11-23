"""Pure contracts and optional native OpenCode tests against a local fake model API."""
import asyncio
import json
import os
import tempfile
import threading
import time
import unittest
from contextlib import contextmanager
from dataclasses import replace
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from types import SimpleNamespace
from unittest.mock import patch

from core.ai_module import AIConfig, remove_client, run_ai
from core.ai_module.opencode.events import EventMapper
from core.ai_module.opencode.options import (
    native_model,
    permission_rules,
    validate_options,
)
from core.ai_module.opencode.usage import UsageLedger


@contextmanager
def fake_model_api(scenario=(), planning_reply=None, gate=None):
    requests = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            requests.append(body)
            if gate and body.get('stream') and not gate[0].is_set():
                gate[0].set()
                gate[1].wait(30)
            usage = {'prompt_tokens': 120, 'completion_tokens': 20,
                     'prompt_tokens_details': {'cached_tokens': 20}, 'completion_tokens_details': {'reasoning_tokens': 5}}
            base = {'id': 'chatcmpl-fixture-' + str(len(requests)), 'created': int(time.time()), 'model': 'fixture-model'}
            if body.get('stream'):
                tools = {row['function']['name'] for row in body.get('tools') or []}
                stage = sum(1 for row in body.get('messages') or [] if row.get('role') == 'tool')
                call = scenario[stage] if tools and stage < len(scenario) else None
                if call:
                    name, arguments = call
                    if name == 'HOST':
                        name = next(name for name in tools if name.startswith('worknode_'))
                    delta = {'role': 'assistant', 'tool_calls': [{'index': 0, 'id': 'call-fixture-' + str(stage),
                        'type': 'function', 'function': {'name': name, 'arguments': json.dumps(arguments)}}]}
                    chunks = ((delta, None), ({}, 'tool_calls'))
                else:
                    planning = planning_reply is not None and '尚未获得开发授权' in json.dumps(body.get('messages'), ensure_ascii=False)
                    text = planning_reply if planning else 'Hello from fixture.'
                    chunks = (({'role': 'assistant', 'content': text}, None), ({}, 'stop'))
                self.send_response(200)
                self.send_header('Content-Type', 'text/event-stream')
                self.end_headers()
                for delta, finish in chunks:
                    chunk = {**base, 'object': 'chat.completion.chunk', 'choices': [{'index': 0, 'delta': delta, 'finish_reason': finish}]}
                    if finish:
                        chunk['usage'] = usage
                    self.wfile.write(('data: ' + json.dumps(chunk) + '\n\n').encode())
                    self.wfile.flush()
                self.wfile.write(b'data: [DONE]\n\n')
            else:
                response = {**base, 'object': 'chat.completion', 'choices': [{'index': 0,
                    'message': {'role': 'assistant', 'content': 'Fixture title'}, 'finish_reason': 'stop'}], 'usage': usage}
                raw = json.dumps(response).encode()
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

    server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    worker = threading.Thread(target=server.serve_forever, daemon=True)
    worker.start()
    try:
        yield 'http://127.0.0.1:' + str(server.server_port) + '/v1', requests
    finally:
        server.shutdown()
        server.server_close()
        worker.join(timeout=2)


def fixture_config(folder, url, **kwargs):
    config = AIConfig(provider='opencode', cwd=folder, model='fixture/fixture-model',
        permission_mode='acceptEdits', enable_actions=False, enable_hypium=False,
        enable_user_tool=False, enable_ask_user=False, enable_history=False, enable_harmony_docs=False,
        opencode_options={'providers': {'fixture': {'npm': '@ai-sdk/openai-compatible',
            'options': {'baseURL': url, 'apiKey': 'fixture-not-a-secret'},
            'models': {'fixture-model': {'name': 'Fixture model', 'limit': {'context': 64000, 'output': 4096}}}}}})
    return replace(config, **kwargs)


class OpenCodeContractTests(unittest.TestCase):
    def test_sse_reconnect_deduplicates_event_ids_without_resending_prompt(self):
        from core.ai_module.opencode.transport import Transport

        async def check():
            class Response:
                async def __aenter__(self):
                    return self
                async def __aexit__(self, *_):
                    pass
                def raise_for_status(self):
                    pass
                async def aiter_lines(self):
                    for value in ({'type': 'server.connected'}, {'id': 'evt_same', 'type': 'message.part.delta', 'properties': {'delta': 'Hello'}}):
                        yield 'data: ' + json.dumps(value)
                        yield ''

            class Http:
                calls = 0
                def stream(self, *args, **kwargs):
                    self.calls += 1
                    return Response()

            server = SimpleNamespace(url='http://127.0.0.1:1', password='fixture', options={'request_timeout': 1},
                                     config=SimpleNamespace(cwd='fixture'), safe_error=str)
            transport = Transport(server)
            await transport.http.aclose()
            transport.http = Http()
            await transport._read()
            events = []
            while not transport.events.empty():
                events.append(transport.events.get_nowait())
            self.assertEqual(transport.http.calls, 3)
            self.assertEqual(sum(event['type'] == 'message.part.delta' for event in events), 1)
            self.assertEqual(events[-1]['type'], '_transport_error')
        asyncio.run(check())

    def test_child_usage_uses_baselines_and_preserves_model_breakdown(self):
        async def check():
            old = {'id': 'old', 'role': 'assistant', 'time': {'completed': 1}, 'providerID': 'p', 'modelID': 'child', 'tokens': {'input': 5}}
            fresh = {**old, 'id': 'fresh', 'tokens': {'input': 10}}
            class Api:
                fresh = False
                async def request(self, method, path):
                    if path == '/session/root/children':
                        return [{'id': 'child'}]
                    if path == '/session/child/children':
                        return []
                    rows = [{'info': old, 'parts': []}]
                    if self.fresh:
                        rows.append({'info': fresh, 'parts': [{'id': 'tool', 'type': 'tool'}]})
                    return rows
            api, ledger = Api(), UsageLedger()
            await ledger.collect_children(api, 'root', baseline=True)
            api.fresh = True
            await ledger.collect_children(api, 'root')
            await ledger.collect_children(api, 'root')
            usage = ledger.summary()
            self.assertEqual(usage['input_tokens'], 10)
            self.assertEqual(usage['tool_calls'], 1)
            self.assertEqual(usage['child_sessions_observed'], 1)
            self.assertEqual(usage['model_usage']['p/child']['input_tokens'], 10)
            self.assertIsNone(usage['model_usage']['p/child']['cost_usd'])
        asyncio.run(check())

    def test_cancellation_during_server_startup_reaps_owned_process(self):
        from pathlib import Path

        from core.ai_module.opencode.options import process_environment
        from core.ai_module.opencode.server import OpenCodeServer

        async def check(folder):
            script = Path(folder) / 'slow_opencode.py'
            script.write_text('import time\ntime.sleep(60)\n', encoding='utf-8')
            config = AIConfig(cwd=folder, opencode_options={'cli_path': str(script)})
            options = validate_options(config)
            server = OpenCodeServer(config, options, process_environment(config, options))
            task = asyncio.create_task(server.__aenter__())
            await asyncio.sleep(.08)
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
            self.assertIsNotNone(server.process)
            self.assertIsNotNone(server.process.returncode)
            self.assertTrue(all(reader.done() for reader in server.readers))

        with tempfile.TemporaryDirectory(prefix='worknode-opencode-start-cancel-') as folder:
            asyncio.run(check(folder))

    def test_database_startup_retry_is_bounded_and_precedes_any_model_request(self):
        from pathlib import Path

        from core.ai_module.opencode.options import process_environment
        from core.ai_module.opencode.server import OpenCodeServer

        fixture = '''import json, os, sys
from pathlib import Path
from http.server import BaseHTTPRequestHandler, HTTPServer
marker = Path('starts.txt')
count = int(marker.read_text()) + 1 if marker.exists() else 1
marker.write_text(str(count))
if count == 1 or os.environ.get('KEEP_FAILING'):
    print('disk I/O error', file=sys.stderr, flush=True)
    sys.exit(1)
class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args): pass
    def do_GET(self):
        raw = json.dumps({'healthy': True, 'version': '1.18.18'}).encode()
        self.send_response(200)
        self.send_header('Content-Length', str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)
    def do_POST(self):
        Path('unexpected-request.txt').write_text(self.path)
        self.send_error(500)
server = HTTPServer(('127.0.0.1', 0), Handler)
print('opencode server listening on http://127.0.0.1:' + str(server.server_port), flush=True)
server.serve_forever()
'''

        async def check(folder, persistent):
            script = Path(folder) / 'startup.py'
            script.write_text(fixture, encoding='utf-8')
            config = AIConfig(cwd=folder, opencode_options={'cli_path': str(script)},
                             env_vars=[{'key': 'KEEP_FAILING', 'value': '1' if persistent else ''}])
            options = validate_options(config)
            server = OpenCodeServer(config, options, process_environment(config, options))
            if persistent:
                with self.assertRaisesRegex(RuntimeError, 'disk I/O error'):
                    await server.__aenter__()
            else:
                async with server:
                    self.assertTrue(server.url)
            self.assertEqual((Path(folder) / 'starts.txt').read_text(), '2')
            self.assertFalse((Path(folder) / 'unexpected-request.txt').exists())
            self.assertIsNotNone(server.process.returncode)

        for persistent in (False, True):
            with self.subTest(persistent=persistent), tempfile.TemporaryDirectory() as folder:
                asyncio.run(check(folder, persistent))

    def test_message_ids_follow_native_sorting_and_validate_session_paths(self):
        from core.ai_module.opencode.protocol import message_id, session_path
        with patch('core.ai_module.opencode.protocol.time.time', return_value=1_792_461_000.123):
            first, second = message_id(), message_id()
        self.assertRegex(first, r'^msg_[0-9a-f]{12}[A-Za-z0-9]{14}$')
        self.assertLess(first, second)
        self.assertEqual(int(first[4:16], 16) // 4096, 1_792_461_000_123 % (1 << 36))
        with self.assertRaises(ValueError):
            session_path('../session/other/abort')

    def test_model_id_and_unsupported_options(self):
        self.assertEqual(native_model('gateway/vendor/model'), {'providerID': 'gateway', 'modelID': 'vendor/model'})
        for overrides in ({'max_turns': 1}, {'effort': 'high'}, {'opencode_options': {'request_timeout': 0}},
                          {'opencode_options': {'typo': True}}, {'model': 'missing-provider'},
                          {'disallowed_tools': ['Bash(hdc:*)']}):
            with self.subTest(overrides=overrides), self.assertRaises(ValueError):
                validate_options(AIConfig(provider='opencode', **overrides))

    def test_readonly_wins_over_allow_list(self):
        policy = permission_rules(AIConfig(permission_mode='plan', allowed_tools=['Bash', 'Write', 'Read']))
        self.assertEqual(policy['bash'], 'deny')
        self.assertEqual(policy['edit'], 'deny')
        self.assertEqual(policy['read'], 'allow')
        self.assertEqual(policy['worknode_*'], 'deny')

    def test_message_accounting_does_not_count_parts_or_repeated_snapshots(self):
        ledger = UsageLedger(['old'])
        info = {'id': 'new', 'role': 'assistant', 'time': {'completed': 1}, 'providerID': 'p', 'modelID': 'm',
                'tokens': {'input': 100, 'output': 15, 'reasoning': 5, 'cache': {'read': 20, 'write': 10}}, 'cost': .001}
        for _ in range(3):
            ledger.observe(info)
            ledger.observe({**info, 'id': 'old'})
        usage = ledger.summary()
        self.assertEqual(usage['input_tokens'], 100)
        self.assertEqual(usage['output_tokens'], 20)
        self.assertEqual(usage['reasoning_tokens'], 5)
        self.assertEqual(usage['cache_read_tokens'], 20)
        self.assertEqual(usage['model_requests'], 1)

    def test_delta_followed_by_snapshot_is_not_replayed(self):
        outputs = []
        mapper = EventMapper(AIConfig(), lambda text, kind: outputs.append((text, kind)), UsageLedger())
        mapper.part({'id': 'p', 'type': 'text', 'text': ''})
        mapper.handle({'type': 'message.part.delta', 'properties': {'partID': 'p', 'field': 'text', 'delta': 'Hello'}})
        mapper.part({'id': 'p', 'type': 'text', 'text': 'Hello world'})
        mapper.part({'id': 'p', 'type': 'text', 'text': 'Hello world'})
        self.assertEqual([text for text, kind in outputs if kind.startswith('assistant_stream(')], ['Hello'])
        mapper.commit()
        self.assertEqual([text for text, kind in outputs if kind == 'assistant'], ['Hello world'])


@unittest.skipUnless(os.environ.get('WORKNODE_OPENCODE_INTEGRATION') == '1', 'Native CLI integration is opt-in')
class NativeOpenCodeTests(unittest.TestCase):
    def test_appended_prompt_reaches_the_busy_native_session_without_aborting_current_work(self):
        from core.ai_module.client import append_ai_prompt, run_client_key
        started, release, delivered = threading.Event(), threading.Event(), threading.Event()
        with tempfile.TemporaryDirectory(prefix='worknode-opencode-queue-') as folder, fake_model_api(gate=(started, release)) as (url, requests):
            sessions, errors, codes, outputs = [], [], [], []
            done = threading.Event()
            def bound(sid):
                sessions.append(sid)
            def output(text, kind):
                outputs.append((kind, text))
                if kind == 'system:append_sent':
                    delivered.set()
            key = run_client_key(folder, 'queued')
            try:
                run_ai('initial native requirement', fixture_config(folder, url), client_key=key,
                    on_session_id=bound, on_error=errors.append,
                    on_output=output,
                    on_finished=lambda code: (codes.append(code), done.set()))
                self.assertTrue(started.wait(30), errors)
                try:
                    self.assertTrue(append_ai_prompt(key, 'queued follow-up requirement'))
                    self.assertTrue(delivered.wait(15), outputs)
                    self.assertFalse(done.is_set())
                finally:
                    release.set()
                self.assertTrue(done.wait(45), errors)
                self.assertEqual(codes, [0], errors)
                self.assertFalse(any(errors))
                self.assertEqual(len(sessions), 1)
                self.assertEqual(len([kind for kind, _ in outputs if kind == 'success']), 1)
                prompts = [row for row in requests if row.get('stream')]
                self.assertGreaterEqual(len(prompts), 2)
                self.assertIn('queued follow-up requirement', json.dumps(prompts[-1], ensure_ascii=False))
                self.assertEqual(json.dumps(prompts[-1]['messages'], ensure_ascii=False).count('queued follow-up requirement'), 1)
                self.assertIn('initial native requirement', json.dumps(prompts[-1], ensure_ascii=False))
            finally:
                remove_client(key)

    def test_focus_directories_do_not_block_native_writes_elsewhere(self):
        from pathlib import Path
        from core.bridge.permission import resolve_any as answer_permission
        from core.ai_module.ai_config import AIProjectConfig, save_config
        with tempfile.TemporaryDirectory(prefix='worknode-focus-native-') as folder:
            root = Path(folder)/'project'
            (root/'src').mkdir(parents=True)
            external = Path(folder)/'dependency'
            external.mkdir()
            targets = [root/'src/inside.py', root/'outside.py', external/'helper.py']
            save_config(str(root), AIProjectConfig(project_context={'code_roots': ['src']}))
            scenario = [('write', {'filePath': str(path), 'content': 'fixture = True\n'}) for path in targets]
            errors, codes, permissions, outputs = [], [], [], []
            done = threading.Event()
            def permit(qid, payload):
                permissions.append(payload)
                answer_permission(qid, {'allow': True})
            with fake_model_api(scenario) as (url, requests):
                try:
                    run_ai('Write the requested dependency fixtures outside the focus directory.',
                        fixture_config(str(root), url, permission_mode='bypassPermissions',
                            on_permission_request=permit),
                        client_key=folder, on_error=errors.append,
                        on_output=lambda text, kind: outputs.append((kind, text)),
                        on_finished=lambda code: (codes.append(code), done.set()))
                    self.assertTrue(done.wait(45), errors)
                    self.assertEqual(codes, [0], errors)
                    self.assertFalse(any(errors))
                    self.assertEqual(permissions, [])
                    for path in targets:
                        self.assertEqual(path.read_text(encoding='utf-8'), 'fixture = True\n')
                    kinds = [kind for kind, _ in outputs]
                    self.assertIn('success', kinds)
                    self.assertNotIn('code_changes', kinds)
                    self.assertFalse((root/'.worknode/ai_work/code_snapshots').exists())
                    self.assertIn('代码关注目录', json.dumps(requests, ensure_ascii=False))
                finally:
                    remove_client(folder)

    def test_chatgpt_opencode_and_back_share_history_through_real_adapters(self):
        import sys
        from pathlib import Path
        from core.ai_module.local_transcripts import append_message
        from core.ai_module.session_providers import record_session_provider
        from tests.test_ai_providers import fixture_config as codex_config, FIXTURE
        with tempfile.TemporaryDirectory(prefix='worknode-shared-native-') as folder, fake_model_api() as (url, requests):
            sid = 'codex-source'
            record_session_provider(folder, sid, 'chatgpt')
            append_message(folder, sid, 'user', 'Shared requirement: keep ABI unchanged.', 'chatgpt')
            append_message(folder, sid, 'assistant', 'The implementation is done; verification remains.', 'chatgpt')
            errors, sessions, exits = [], [], []
            done = threading.Event()
            try:
                run_ai('Continue verification', fixture_config(folder, url, session_id=sid, resume=True),
                       client_key=folder, on_session_id=sessions.append, on_error=errors.append,
                       on_finished=lambda code: (exits.append(code), done.set()))
                self.assertTrue(done.wait(45), errors)
                self.assertEqual(exits, [0], errors)
                self.assertEqual(errors, [''])
                self.assertTrue(sessions[-1].startswith('ses_'))
                self.assertIn('keep ABI unchanged', json.dumps(requests, ensure_ascii=False))
                remove_client(folder)
                done.clear()
                errors.clear()
                exits.clear()
                with patch('core.ai_module.chatgpt.client.codex_command', return_value=[sys.executable, '-X', 'utf8', str(FIXTURE)]):
                    run_ai('Finish verification', codex_config(folder, session_id=sessions[-1], resume=True),
                           client_key=folder, on_error=errors.append,
                           on_finished=lambda code: (exits.append(code), done.set()))
                    self.assertTrue(done.wait(10), errors)
                self.assertEqual(exits, [0], errors)
                rows = [json.loads(line) for line in (Path(folder)/'rpc.jsonl').read_text(encoding='utf-8').splitlines()]
                methods = [row.get('method') for row in rows]
                self.assertIn('thread/start', methods)
                self.assertNotIn('thread/resume', methods)
                turn = next(row for row in rows if row.get('method') == 'turn/start')
                prompt = turn['params']['input'][0]['text']
                self.assertIn('keep ABI unchanged', prompt)
                self.assertIn('Hello from fixture.', prompt)
                self.assertTrue(prompt.endswith('Finish verification'))
            finally:
                remove_client(folder)

    def test_rejected_permission_finishes_without_a_success_result(self):
        scenario = [('bash', {'command': 'echo fixture', 'description': 'Print fixture'})]
        with tempfile.TemporaryDirectory(prefix='worknode-opencode-reject-') as folder, fake_model_api(scenario) as (url, _):
            errors, outputs, codes = [], [], []
            done = threading.Event()
            try:
                run_ai('OPEN_CODE_FIXTURE rejected permission', fixture_config(folder, url), client_key='opencode-reject',
                    on_output=lambda text, kind: outputs.append((text, kind)), on_error=errors.append,
                    on_finished=lambda code: (codes.append(code), done.set()))
                self.assertTrue(done.wait(20), 'Permission rejection left the run waiting forever')
                self.assertEqual(codes, [1])
                self.assertTrue(errors[0])
                self.assertFalse(any(kind == 'success' for _, kind in outputs))
            finally:
                remove_client('opencode-reject')

    def test_stop_cleans_pending_host_mcp_question(self):
        from core.ai_module import request_stop_ai
        from core.ai_module.toolkit import LocalServer, Tool
        pending, done = threading.Event(), threading.Event()
        outputs, errors = [], []

        def builtins(owner):
            async def wait(arguments):
                return {'content': [{'type': 'text', 'text': json.dumps(await owner.bridge.ask({'questions': []}))}]}
            owner._add('fixture', {'instance': LocalServer([Tool('wait', 'Wait for user', {'type': 'object'}, wait)])})

        with tempfile.TemporaryDirectory(prefix='worknode-opencode-mcp-stop-') as folder, fake_model_api([('HOST', {})]) as (url, requests):
            config = fixture_config(folder, url, permission_mode='bypassPermissions', on_ask_user=lambda *_: pending.set())
            try:
                with patch('core.ai_module.host_tools.HostTools._builtins', builtins):
                    run_ai('OPEN_CODE_FIXTURE wait in host', config, client_key='opencode-mcp-stop',
                        on_output=lambda text, kind: outputs.append((text, kind)), on_error=errors.append, on_finished=lambda code: done.set())
                    self.assertTrue(pending.wait(20), f'MCP question was not delivered: errors={errors}, requests={len(requests)}, outputs={outputs[-5:]}')
                    request_stop_ai('opencode-mcp-stop')
                    self.assertTrue(done.wait(12), 'Pending host MCP did not close')
                self.assertFalse(any(kind == 'success' for _, kind in outputs))
            finally:
                remove_client('opencode-mcp-stop')

    def test_stop_while_question_waits_does_not_interrupt_another_run(self):
        from core.ai_module import request_stop_ai
        from core.bridge.ask_user import resolve_any
        scenario = [('question', {'questions': [{'header': 'Wait', 'question': 'Choose a mode',
            'options': [{'label': 'A', 'description': 'Continue'}]}]})]
        asked = threading.Event()
        stopped = threading.Event()
        completed = threading.Event()
        first_outputs, second_outputs, second_errors = [], [], []
        with tempfile.TemporaryDirectory(prefix='worknode-opencode-concurrent-') as folder, fake_model_api(scenario) as (url, _):
            first = fixture_config(folder, url, on_ask_user=lambda *_: asked.set())
            second = replace(first, on_ask_user=lambda qid, payload: resolve_any(qid, {'answer': ['A']}))
            try:
                run_ai('OPEN_CODE_FIXTURE pending first', first, client_key='opencode-concurrent::first',
                    on_output=lambda text, kind: first_outputs.append((text, kind)), on_finished=lambda code: stopped.set())
                self.assertTrue(asked.wait(20), 'First run never reached its question')
                run_ai('OPEN_CODE_FIXTURE continuing second', second, client_key='opencode-concurrent::second',
                    on_output=lambda text, kind: second_outputs.append((text, kind)), on_error=second_errors.append,
                    on_finished=lambda code: completed.set())
                self.assertTrue(request_stop_ai('opencode-concurrent::first'))
                self.assertTrue(stopped.wait(10), 'Stopping a pending question did not finish')
                self.assertTrue(completed.wait(25), 'Independent run did not finish')
                self.assertFalse(any(kind == 'success' for _, kind in first_outputs))
                self.assertEqual(second_errors, [''])
                self.assertEqual([text for text, kind in second_outputs if kind == 'success'], ['Hello from fixture.'])
            finally:
                remove_client('opencode-concurrent')

    def test_native_question_permissions_todo_and_host_mcp(self):
        from core.ai_module.toolkit import LocalServer, Tool
        from core.bridge.ask_user import resolve_any as answer_question
        from core.bridge.permission import resolve_any as answer_permission
        scenario = [
            ('question', {'questions': [{'header': 'Mode', 'question': 'Choose a mode',
                'options': [{'label': 'A', 'description': 'First mode'}, {'label': 'B', 'description': 'Second mode'}]}]}),
            ('bash', {'command': 'echo fixture-one', 'description': 'Print first fixture'}),
            ('bash', {'command': 'echo fixture-two', 'description': 'Print second fixture'}),
            ('todowrite', {'todos': [{'content': 'Fixture task', 'status': 'completed', 'priority': 'high'}]}),
            ('HOST', {'message': 'host-value'}),
        ]
        questions, permissions, todos, host_calls = [], [], [], []

        async def echo(arguments):
            host_calls.append(arguments)
            return {'content': [{'type': 'text', 'text': 'host-result'}]}

        def builtins(owner):
            owner._add('fixture', {'instance': LocalServer([Tool('echo', 'Echo fixture value',
                {'type': 'object', 'properties': {'message': {'type': 'string'}}, 'required': ['message']}, echo)])})

        def ask(qid, payload):
            questions.append(payload)
            answer_question(qid, {'answered': True, 'responses': [{'question': 'Choose a mode', 'answers': ['A']}]})

        def permit(qid, payload):
            permissions.append(payload)
            answer_permission(qid, {'allow': True, 'always': True})

        with tempfile.TemporaryDirectory(prefix='worknode-opencode-tools-') as folder, fake_model_api(scenario) as (url, requests):
            config = fixture_config(folder, url, on_ask_user=ask, on_permission_request=permit, on_task_list=todos.append)
            outputs, errors, usages = [], [], []
            done = threading.Event()
            try:
                with patch('core.ai_module.host_tools.HostTools._builtins', builtins):
                    run_ai('OPEN_CODE_FIXTURE tools workflow', config, client_key='opencode-tools',
                        on_output=lambda text, kind, output=outputs: output.append((text, kind)), on_error=errors.append,
                        on_usage=usages.append, on_finished=lambda code: done.set())
                    self.assertTrue(done.wait(45), 'Native tool workflow did not finish')
                self.assertEqual(errors, [''], repr(errors))
                self.assertEqual(len(questions), 1)
                self.assertEqual(len(permissions), 1, 'Run-scoped allow-all must stay in the host bridge')
                self.assertTrue(any(rows and rows[0]['status'] == 'done' for rows in todos), repr(todos))
                self.assertEqual(host_calls, [{'message': 'host-value'}])
                self.assertEqual([text for text, kind in outputs if kind == 'success'], ['Hello from fixture.'])
                self.assertEqual(usages[0]['tool_calls'], 5)
                self.assertEqual(usages[0]['model_requests'], 6)
                self.assertTrue(requests)
            finally:
                remove_client('opencode-tools')

    def test_real_server_fake_model_stream_usage_and_resume(self):
        with tempfile.TemporaryDirectory(prefix='worknode-opencode-test-') as folder, fake_model_api() as (url, requests):
            config = fixture_config(folder, url)
            session = []
            for index in range(5):
                outputs, errors, usages, exits = [], [], [], []
                finished = threading.Event()
                key = 'opencode-integration-' + str(index)
                try:
                    current = replace(config, session_id=session[0], resume=True, compact=index == 2) if session else config
                    if index == 3:
                        current = replace(config, session_id=session[0], fork_session=True)
                    elif index == 4:
                        current = replace(config, session_id='foreign-session', clear=True, resume=True, fork_session=True)
                    run_ai('OPEN_CODE_FIXTURE say hello', current, client_key=key,
                        on_output=lambda text, kind, output=outputs: output.append((text, kind)), on_error=errors.append,
                        on_session_id=session.append, on_usage=usages.append,
                        on_finished=lambda code, codes=exits, done=finished: (codes.append(code), done.set()))
                    self.assertTrue(finished.wait(45), 'Native OpenCode did not finish')
                    self.assertEqual(errors, [''], repr(errors))
                    self.assertEqual(exits, [0])
                    self.assertEqual([text for text, kind in outputs if kind == 'success'], ['Hello from fixture.'])
                    self.assertFalse(any(kind == 'assistant' for text, kind in outputs), 'Final answer must not be appended twice')
                    self.assertTrue(any(kind.startswith('assistant_stream(') for text, kind in outputs))
                    self.assertGreaterEqual(usages[0]['input_tokens'], 100)
                    self.assertGreaterEqual(usages[0]['cache_read_tokens'], 20)
                    self.assertGreaterEqual(usages[0]['output_tokens'], 20)
                    self.assertEqual(usages[0]['provider'], 'opencode')
                finally:
                    remove_client(key)
            self.assertGreaterEqual(len(requests), 2)
            from core.ai_module.opencode.session_store import messages
            self.assertEqual(len(messages(folder, session[0])), 6)
            import asyncio

            from core.ai_module.opencode.sessions import read_sessions
            native = asyncio.run(read_sessions(config))
            self.assertEqual({row.session_id for row in native}, set(session))
            self.assertEqual(len(set(session)), 3)
            history = asyncio.run(read_sessions(config, session[0]))
            self.assertTrue(any(row.type == 'assistant' for row in history))


if __name__ == '__main__':
    unittest.main()
