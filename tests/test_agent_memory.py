"""项目记忆（agentmemory）接入：脱敏、连接、采集、网关、交接、运行环境与宿主接线。

默认全用假服务与打桩的进程调用——不启动 agentmemory、不联网、不装组件。
设置 ``WORKNODE_AGENTMEMORY_LIVE=1`` 时另跑 ``LiveServiceTests``：对着本机托管目录里的真服务
（``.worknode/agentmemory``，没有就现场安装并启动）走一遍采集、上下文与工具调用。
"""
import ast
import asyncio
import contextlib
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from core.ai_module.mcp import agent_memory as memory  # noqa: E402
from core.ai_module.mcp.agent_memory import capture as capture_mod  # noqa: E402
from core.ai_module.mcp.agent_memory import coverage, runtime, scrub, service, session  # noqa: E402
from core.ai_module.mcp.agent_memory.client import MemoryClient, MemoryError, to_text  # noqa: E402

TOOLS = [
    {'name': 'memory_recall', 'description': 'Search stored memories and session observations.',
     'inputSchema': {'type': 'object', 'properties': {'query': {'type': 'string'}, 'project': {'type': 'string'},
                                                      'limit': {'type': 'integer'}}, 'required': ['query']}},
    {'name': 'memory_diagnose', 'description': 'Run health checks.',
     'inputSchema': {'type': 'object', 'properties': {'categories': {'type': 'string'}}}},
]
CONTEXT = ('<agentmemory-context project="demo_app">\n## Session ses_old (2026-12-03T00:00:00.000Z)\n'
           '- [command_run] Bash: {"command":"pytest -q"} | 3 passed\n</agentmemory-context>')
RUNTIME_ENTRY_POINTS = ('start', 'ensure_runtime', 'stop', 'stop_now')
#: 探活也一并打桩：单元测试不向本机 3211 端口发任何请求（哪怕托管实例正好在跑）
RUNTIME_PROBES = {'is_ready': {'return_value': False}, 'stop_in_flight': {'return_value': False}}


def run(coro):
    return asyncio.run(coro)


class FakeService:
    """假记忆服务：记下 REST 调用与工具调用，工具目录与记忆上下文可预设。"""

    def __init__(self, tools=None, context=CONTEXT):
        self.observed, self.ended, self.calls = [], [], []
        self.tools = TOOLS if tools is None else tools
        self.context_text = context
        self.down = False
        self.attempts = 0                   # 收到的 observe 请求次数（含被拒的）

    def livez(self):
        return not self.down

    def observe(self, body):
        self.attempts += 1
        if self.down:
            raise MemoryError('observe 请求失败')
        self.observed.append(body)
        return {'status': 'accepted'}

    def session_end(self, sid, final=True):
        self.ended.append((sid, final))
        return {'ended': True}

    def context(self, sid, project, budget=2000):
        return self.context_text

    def tool_catalog(self, refresh=False):
        return json.loads(json.dumps(self.tools))

    def call_tool(self, name, arguments):
        self.calls.append((name, arguments))
        return {'content': [{'type': 'text', 'text': '{"success": true}'}], 'isError': False}


def stub_runtime():
    """运行环境的入口换成空桩：安装 / 启动 / 停止 / 清理与探活。任何用例都碰不到 npm、真进程与本机端口。

    进程级服务的 ``start`` 也换成空操作：否则「探活没过 → 后台再拉一次」会在用例结束后还留着一个线程，
    等它跑到 ``runtime.start`` 时桩可能已经撤了。
    """
    patchers = [patch.object(runtime, name) for name in RUNTIME_ENTRY_POINTS]
    patchers += [patch.object(runtime, name, **kwargs) for name, kwargs in RUNTIME_PROBES.items()]
    patchers.append(patch.object(memory.memory_service(), 'start', return_value=False))
    patchers.append(patch.object(MemoryClient, 'livez', return_value=True))
    return patchers


def use_fake(test, fake=None):
    """实例级：换上假服务并打桩启动入口，用例结束时复原。"""
    for patcher in stub_runtime():
        patcher.start()
        test.addCleanup(patcher.stop)
    memory.memory_service().use(fake)
    test.addCleanup(memory.memory_service().reset)
    return fake


def write_transcript(path, texts):
    with open(path, 'w', encoding='utf-8') as stream:
        for text in texts:
            stream.write(json.dumps({'type': 'assistant', 'message': {'role': 'assistant', 'content': [
                {'type': 'text', 'text': text}]}}, ensure_ascii=False) + '\n')


def gateway_tool(server, name):
    return next(tool for tool in server['instance'].tools if tool.name == name)


def memory_hooks(options, event):
    return [callback for matcher in (options.hooks or {}).get(event, []) for callback in matcher.hooks
            if isinstance(getattr(callback, '__self__', None), capture_mod.MemoryCapture)]


def wait_until(condition, limit=5.0):
    """等后台线程把活干完（用 Event.wait 计时：用例里 time.sleep / time.monotonic 可能被打桩）。"""
    began, pause = time.perf_counter(), threading.Event()
    while time.perf_counter() - began < limit and not condition():
        pause.wait(0.005)
    return condition()


# ---------------------------------------------------------------- 脱敏 / 文本成形


class ScrubTests(unittest.TestCase):
    def test_common_secret_shapes_are_replaced(self):
        samples = {
            'api_key = sk-abcdefghijklmnopqrstuvwxyz': 'sk-abcdef',
            'token: "ABCDEFGHIJKLMNOPQRSTUVWXYZ"': 'ABCDEFGHIJKLMNOP',
            'Authorization: Bearer eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0In0.eyJrZXkiOiJ2YWx1ZSJ9': 'Bearer',
            'github_token=ghp_' + 'a' * 36: 'ghp_',
            'aws AKIA' + 'Q' * 16: 'AKIA',
            'AIza' + 'A' * 35: 'AIza',
            '-----BEGIN RSA PRIVATE KEY-----\nMIIabc\n-----END RSA PRIVATE KEY-----': 'MIIabc',
            'https://deploy:s3cretpass@example.com/repo.git': 's3cretpass',
        }
        for text, leaked in samples.items():
            with self.subTest(text=text[:24]):
                result = scrub.text(text)
                self.assertNotIn(leaked, result)
                self.assertIn(scrub.SECRET, result)

    def test_private_blocks_are_removed_even_when_unclosed(self):
        self.assertEqual(scrub.text('keep <private>drop this</private> and this'), 'keep [REDACTED] and this')
        self.assertEqual(scrub.text('keep <private data="x">everything after'), 'keep [REDACTED]')
        self.assertEqual(scrub.text('<private>a<private>b</private>c</private>d'), '[REDACTED]d')
        self.assertEqual(scrub.text('an </private> without opening stays'), 'an </private> without opening stays')

    def test_ordinary_text_and_code_are_kept(self):
        text = 'def refresh_token():\n    return cache.get("refresh")  # 见文档里的说明\n用户名：张三'
        self.assertEqual(scrub.text(text), text)

    def test_secret_like_mapping_keys(self):
        for key in ('API_KEY', 'awsSecretAccessKey', 'TOKEN', 'x-auth', 'password1', 'Authorization'):
            with self.subTest(key=key):
                self.assertTrue(scrub.secret_key(key))
        for key in ('description', 'author', 'monkey', 'tokenizer', 'name'):
            with self.subTest(key=key):
                self.assertFalse(scrub.secret_key(key))
        value = {'api_key': 'v', 'nested': {'password': 'p', 'n': 1, 'note': 'keep'}, 'name': 'ok'}
        self.assertEqual(scrub.mapping(value), {'api_key': scrub.SECRET,
                                                'nested': {'password': scrub.SECRET, 'n': 1, 'note': 'keep'}, 'name': 'ok'})


class ToTextTests(unittest.TestCase):
    def test_shapes(self):
        self.assertEqual(to_text('plain'), 'plain')
        self.assertEqual(to_text(None), '')
        self.assertEqual(to_text(True), '')
        self.assertEqual(to_text([{'type': 'text', 'text': 'a'}, {'type': 'text', 'text': ''}, 'b']), 'a\nb')
        self.assertEqual(to_text({'type': 'text', 'file': {'filePath': 'x.py', 'content': 'x = 1\n', 'numLines': 1}}), 'x = 1')
        self.assertEqual(to_text({'stdout': '3 passed', 'stderr': '', 'interrupted': False}), 'stdout: 3 passed')
        self.assertEqual(to_text({'content': [{'type': 'text', 'text': '{"success": true}'}], 'isError': False}),
                         '{"success": true}')
        self.assertEqual(to_text({'stdout': 'ok', 'stderr': 'warn'}), 'stdout: ok\nstderr: warn')
        self.assertEqual(to_text({'result': {'content': [{'type': 'text', 'text': 'x'}]}}), 'x')
        self.assertEqual(to_text({'stdout': ''}), '')
        self.assertEqual(to_text({'foo': 1, 'bar': [2]}), json.dumps({'bar': [2], 'foo': 1}, sort_keys=True))

    def test_images_never_enter_memory(self):
        self.assertEqual(to_text('iVBORw0KGgoAAAANSU'), '[image data extracted]')
        self.assertEqual(to_text('data:image/png;base64,AAAA'), '[image data extracted]')
        self.assertEqual(to_text({'type': 'image', 'data': 'AAAA', 'mimeType': 'image/png'}), '[image data extracted]')
        self.assertEqual(to_text([{'type': 'text', 'text': 'ok'}, {'type': 'image', 'data': 'AAAA'}]), 'ok')


# ---------------------------------------------------------------- 连接


class ClientTests(unittest.TestCase):
    def client(self, handler):
        client = MemoryClient('http://127.0.0.1:3211/', 's3cret', timeout=2)
        client._http.close()
        client._http = httpx.Client(base_url=client.base, transport=httpx.MockTransport(handler),
                                    headers={'Authorization': 'Bearer s3cret', 'Content-Type': 'application/json'})
        self.addCleanup(client._http.close)
        return client

    def test_rest_calls_carry_secret_and_json(self):
        seen = []

        def handler(request):
            seen.append(request)
            if request.url.path == '/agentmemory/livez':
                return httpx.Response(200, json={'status': 'ok'})
            return httpx.Response(201, json={'status': 'accepted', 'observationId': 'obs_1'})

        client = self.client(handler)
        self.assertTrue(client.livez())
        self.assertEqual(client.observe({'eventId': 'e1', 'hookType': 'stop'}), {'status': 'accepted', 'observationId': 'obs_1'})
        client.session_end('ses_1', final=True)
        client.session_start('ses_1', 'demo', 'E:\\demo')
        self.assertEqual(client.context('new', 'demo', 500), '')
        self.assertEqual(client.status(), {'status': 'accepted', 'observationId': 'obs_1'})
        self.assertEqual([item.method for item in seen], ['GET', 'POST', 'POST', 'POST', 'POST', 'GET'])
        self.assertEqual(seen[1].headers['authorization'], 'Bearer s3cret')
        self.assertEqual(json.loads(seen[1].content), {'eventId': 'e1', 'hookType': 'stop'})
        self.assertEqual(json.loads(seen[2].content), {'sessionId': 'ses_1', 'final': True})
        self.assertEqual(json.loads(seen[3].content), {'sessionId': 'ses_1', 'project': 'demo', 'cwd': 'E:\\demo'})
        self.assertEqual(json.loads(seen[4].content), {'sessionId': 'new', 'project': 'demo', 'budget': 500})
        self.assertEqual([item.url.path for item in seen], ['/agentmemory/livez', '/agentmemory/observe', '/agentmemory/session/end',
                                                           '/agentmemory/session/start', '/agentmemory/context', '/agentmemory/status'])

    def test_failures_collapse_into_memory_error(self):
        client = self.client(lambda request: httpx.Response(503, text='inbox full'))
        with self.assertRaisesRegex(MemoryError, '503'):
            client.observe({'eventId': 'e1'})
        self.assertFalse(client.livez())

        def refused(request):
            raise httpx.ConnectError('refused')

        client = self.client(refused)
        with self.assertRaisesRegex(MemoryError, 'context 请求失败'):
            client.context('new', 'demo')
        self.assertFalse(client.livez())

    def test_mcp_calls_run_in_their_own_loop_and_thread(self):
        import mcp
        import mcp.client.streamable_http as streamable_http
        client = MemoryClient('http://127.0.0.1:3211', 's3cret', timeout=5)
        loops, transports = [], []
        tool = SimpleNamespace(model_dump=lambda **kwargs: TOOLS[0])
        block = SimpleNamespace(model_dump=lambda **kwargs: {'type': 'text', 'text': '{}'})

        class FakeSession:
            def __init__(self, read_stream, write_stream):
                self.initialized = False

            async def __aenter__(self):
                return self

            async def __aexit__(self, *args):
                return False

            async def initialize(self):
                self.initialized = True

            async def list_tools(self, cursor=None):
                return SimpleNamespace(tools=[tool], nextCursor=None)

            async def call_tool(self, name, arguments):
                return SimpleNamespace(content=[block], isError=True)

        def transport(url, headers=None, **kwargs):
            transports.append((url, headers))

            class Streams:
                async def __aenter__(self):
                    return 'read', 'write', None

                async def __aexit__(self, *args):
                    return False
            return Streams()

        async def action(sid):
            loops.append(asyncio.get_running_loop())
            return 42

        async def broken(sid):
            raise RuntimeError('服务关了流')

        async def sleepy(sid):
            await asyncio.sleep(30)

        with patch.object(streamable_http, 'streamablehttp_client', transport), patch.object(mcp, 'ClientSession', FakeSession):
            self.assertEqual(client._mcp(action), 42)
            self.assertEqual(run(asyncio.wait_for(asyncio.to_thread(client._mcp, action), 10)), 42)
            self.assertEqual(len({id(loop) for loop in loops}), 2)      # 每次调用各起一个事件循环
            self.assertEqual(transports, [('http://127.0.0.1:3211/agentmemory/mcp', {'Authorization': 'Bearer s3cret'})] * 2)
            with self.assertRaisesRegex(MemoryError, '服务关了流'):
                client._mcp(broken)
            with self.assertRaises(MemoryError):
                MemoryClient('http://127.0.0.1:3211', 's3cret', timeout=0.05)._mcp(sleepy)
            self.assertEqual(client.tool_catalog(), [TOOLS[0]])
            self.assertEqual(client.tool_catalog(), [TOOLS[0]])
            self.assertEqual(len(transports), 5)                       # 目录缓存：第二次不再往返
            self.assertEqual(client.call_tool('memory_recall', {'query': 'x'}),
                             {'content': [{'type': 'text', 'text': '{}'}], 'isError': True})
            self.assertEqual(len(transports), 6)


# ---------------------------------------------------------------- 覆盖记录


class CoverageTests(unittest.TestCase):
    def test_counts_accumulate_and_nothing_is_created_outside_a_project(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(coverage.record(folder, 'ses_1'), {'delivered': 0, 'lost': 0})
            coverage.add(folder, 'ses_1', 3)          # 没有 .worknode：不替项目建目录
            self.assertEqual(list(Path(folder).iterdir()), [])
            (Path(folder) / '.worknode').mkdir()
            coverage.add(folder, 'ses_1', 5)
            coverage.add(folder, 'ses_1', 2, 1)
            coverage.add(folder, 'ses_1', 0, 0)
            self.assertEqual(coverage.record(folder, 'ses_1'), {'delivered': 7, 'lost': 1})
            self.assertEqual(coverage.delivered(folder, 'ses_1'), 7)
            self.assertEqual([p.name for p in (Path(folder) / '.worknode').iterdir()], ['agentmemory-capture.json'])

    def test_corrupt_marker_counts_as_no_record(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / '.worknode'
            root.mkdir()
            (root / 'agentmemory-capture.json').write_text('{not json', encoding='utf-8')
            self.assertEqual(coverage.record(folder, 'ses_1'), {'delivered': 0, 'lost': 0})
            (root / 'agentmemory-capture.json').write_text('["ses_1", 5]', encoding='utf-8')
            self.assertEqual(coverage.record(folder, 'ses_1'), {'delivered': 0, 'lost': 0})
            coverage.add(folder, 'ses_1', 1)
            self.assertEqual(coverage.delivered(folder, 'ses_1'), 1)

    def test_only_the_most_recent_sessions_are_kept(self):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / '.worknode').mkdir()
            for index in range(coverage.KEEP + 5):
                coverage.add(folder, f'ses_{index:03d}', 1)
            data = json.loads(coverage.marker_path(folder).read_text(encoding='utf-8'))
            self.assertEqual(len(data), coverage.KEEP)
            self.assertNotIn('ses_000', data)
            self.assertIn('ses_054', data)


# ---------------------------------------------------------------- 采集


class CaptureTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.project = Path(self.folder.name) / 'demo_app'
        (self.project / '.worknode').mkdir(parents=True)
        self.fake = use_fake(self, FakeService())

    def data(self, **extra):
        return {'session_id': 'ses_1', 'cwd': str(self.project), **extra}

    def capture(self):
        capture = memory.MemoryCapture(self.fake, 'demo_app', str(self.project))
        self.addCleanup(capture.close)
        return capture

    def test_tool_events_are_scrubbed_and_shaped(self):
        capture = self.capture()
        run(capture.after_tool(self.data(tool_name='Read', tool_use_id='t1', tool_input={'file_path': 'src/a.py'},
                                        tool_response={'type': 'text', 'file': {'filePath': 'src/a.py', 'content': 'x = 1\n' * 3}})))
        run(capture.after_tool(self.data(tool_name='Read', tool_use_id='t2', tool_input={'file_path': '.env'},
                                        tool_response={'file': {'content': 'TOKEN=abcdefghijklmnopqrstuvwxyz'}})))
        run(capture.after_tool(self.data(tool_name='Bash', tool_use_id='t3', tool_input={'command': 'env', 'API_KEY': 'z' * 18},
                                        tool_response={'stdout': 'password = hunter2hunter2hunter2\nHOME=/x', 'stderr': ''})))
        capture.close()
        events = [body['data'] for body in self.fake.observed]
        self.assertEqual(len(events), 3)
        self.assertEqual(events[0], {'tool_name': 'Read', 'tool_input': '{"file_path": "src/a.py"}',
                                     'tool_output': 'x = 1\nx = 1\nx = 1'})
        self.assertIn('内容不进记忆', events[1]['tool_output'])
        self.assertEqual(events[2]['tool_input'], '{"command": "env", "API_KEY": "[REDACTED_SECRET]"}')
        self.assertEqual(events[2]['tool_output'], 'stdout: [REDACTED_SECRET]\nHOME=/x')
        self.assertNotIn('abcdefghijklmnopqrstuvwxyz', json.dumps(events, ensure_ascii=False))
        first = self.fake.observed[0]
        self.assertEqual((first['hookType'], first['sessionId'], first['project'], first['cwd']),
                         ('post_tool_use', 'ses_1', 'demo_app', str(self.project)))
        self.assertRegex(first['eventId'], r'^evh_[0-9a-f]{32}$')
        self.assertRegex(first['timestamp'], r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z$')
        self.assertEqual(self.fake.ended, [('ses_1', True)])

    def test_event_id_follows_the_tool_call_so_retries_deduplicate(self):
        capture = self.capture()
        data = self.data(tool_name='Bash', tool_use_id='same', tool_input={'command': 'ls'}, tool_response='ok')
        run(capture.after_tool(data))
        run(capture.after_tool(data))
        run(capture.after_tool(self.data(tool_name='Bash', tool_use_id='other', tool_input={'command': 'ls'}, tool_response='ok')))
        capture.close()
        ids = [body['eventId'] for body in self.fake.observed]
        self.assertEqual(ids[0], ids[1])
        self.assertNotEqual(ids[0], ids[2])

    def test_memory_and_board_tools_are_not_captured(self):
        capture = self.capture()
        for name in ('mcp__agentmemory__call', 'mcp__agentmemory__describe', 'TaskCreate', 'TaskUpdate', 'TodoWrite',
                     'memory_recall', 'ToolSearch', 'ListMcpResources', 'ExitPlanMode'):
            run(capture.after_tool(self.data(tool_name=name, tool_use_id=name, tool_input={}, tool_response='x')))
        run(capture.after_tool(self.data(tool_name='Bash', tool_use_id='keep', tool_input={}, tool_response='x')))
        capture.close()
        self.assertEqual([body['data']['tool_name'] for body in self.fake.observed], ['Bash'])

    def test_long_outputs_keep_head_and_tail_within_the_cap(self):
        capture = self.capture()
        run(capture.after_tool(self.data(tool_name='Bash', tool_use_id='t1', tool_input={'command': 'cat log'},
                                        tool_response={'stdout': 'HEAD\n' + 'line\n' * 9000 + 'THE-END'})))
        run(capture.after_tool(self.data(tool_name='Read', tool_use_id='t2', tool_input={'file_path': 'a.py'},
                                        tool_response={'file': {'content': 'x' * 20000 + 'END-OF-FILE'}})))
        capture.close()
        bash, read = [body['data']['tool_output'] for body in self.fake.observed]
        self.assertLessEqual(len(bash), capture_mod.OUTPUT_MAX)
        self.assertTrue(bash.startswith('stdout: HEAD\n'))
        self.assertTrue(bash.endswith('THE-END'))
        self.assertIn('省略', bash)
        self.assertLessEqual(len(read), capture_mod.LOOKUP_OUTPUT_MAX)
        self.assertTrue(read.endswith('END-OF-FILE'))

    def test_prompt_and_stop_hook_record_the_request_and_final_reply(self):
        capture = self.capture()
        run(capture.on_prompt(self.data(prompt='修复登录超时')))
        run(capture.on_stop(self.data(last_assistant_message='已修复：刷新失败时重试。')))
        capture.close()
        self.assertEqual([body['hookType'] for body in self.fake.observed], ['prompt_submit', 'stop'])
        stop = self.fake.observed[1]['data']
        self.assertEqual(stop['last_assistant_message'], '已修复：刷新失败时重试。')
        self.assertEqual(stop['last_assistant_message_bytes'], len('已修复：刷新失败时重试。'.encode('utf-8')))
        self.assertEqual(self.fake.observed[0]['data'], {'prompt': '修复登录超时'})
        self.assertEqual(coverage.record(self.project, 'ses_1'), {'delivered': 2, 'lost': 0})

    def test_run_without_stop_hook_gets_its_reply_from_the_transcript(self):
        transcript = self.project / '.worknode' / 'transcript.jsonl'
        write_transcript(transcript, ['先看代码。', '已修复：刷新失败时重试一次。'])
        capture = self.capture()
        run(capture.after_tool(self.data(transcript_path=str(transcript), tool_name='Bash', tool_use_id='t1',
                                        tool_input={'command': 'pytest'}, tool_response='3 passed')))
        capture.close()
        capture.close()      # 幂等
        self.assertEqual([body['hookType'] for body in self.fake.observed], ['post_tool_use', 'stop'])
        self.assertEqual(self.fake.observed[1]['data']['last_assistant_message'], '已修复：刷新失败时重试一次。')
        self.assertEqual(self.fake.ended, [('ses_1', True)])
        self.assertEqual(capture_mod.last_assistant_message(self.project / 'missing.jsonl'), '')

    def test_final_reply_is_recorded_once_per_run(self):
        transcript = self.project / '.worknode' / 'transcript.jsonl'
        write_transcript(transcript, ['已修复。'])
        capture = self.capture()
        run(capture.on_stop(self.data(transcript_path=str(transcript), last_assistant_message='已修复。')))
        run(capture.on_stop(self.data(transcript_path=str(transcript), last_assistant_message='已修复。')))
        capture.close()
        self.assertEqual([body['hookType'] for body in self.fake.observed], ['stop'])

    def test_service_down_counts_losses_instead_of_blocking(self):
        self.fake.down = True
        began = time.monotonic()
        capture = self.capture()
        run(capture.after_tool(self.data(tool_name='Bash', tool_use_id='t1', tool_input={}, tool_response='x')))
        capture.close()
        self.assertLess(time.monotonic() - began, 5)
        self.assertEqual(coverage.record(self.project, 'ses_1'), {'delivered': 0, 'lost': 1})
        self.assertEqual(self.fake.ended, [('ses_1', True)])      # 结束会话照发，失败静默

    def test_outage_opens_a_breaker_then_capture_resumes(self):
        """服务中途没了：连续投不进去就熔断（不再一条条去撞），并让服务重新拉起；到点后自动恢复。"""
        clock = [1000.0]
        self.fake.down = True
        capture = self.capture()
        memory.memory_service().start.reset_mock()

        def tool(tag):
            run(capture.after_tool(self.data(tool_name='Bash', tool_use_id=tag, tool_input={}, tool_response='x')))

        with patch.object(capture_mod.time, 'sleep'), \
             patch.object(capture_mod.time, 'monotonic', side_effect=lambda: clock[0]):
            for index in range(capture_mod.FAILURES_MAX):
                tool(f't{index}')
            self.assertTrue(wait_until(lambda: not capture._queue and capture._pause_until > clock[0]))
            self.assertEqual(self.fake.attempts, capture_mod.FAILURES_MAX * 4)      # 每条重试 4 次后才放弃
            memory.memory_service().start.assert_called_once_with()               # 熔断时让服务在后台重新拉起
            tool('during')
            self.assertTrue(wait_until(lambda: not capture._queue))
            self.assertEqual(self.fake.attempts, capture_mod.FAILURES_MAX * 4)      # 熔断期间：直接丢弃
            self.fake.down = False
            tool('too-early')
            self.assertTrue(wait_until(lambda: not capture._queue))
            self.assertEqual(self.fake.attempts, capture_mod.FAILURES_MAX * 4)      # 服务回来了但没到点：照旧丢弃
            clock[0] += capture_mod.PAUSE_SECONDS + 1
            tool('resumed')
            self.assertTrue(wait_until(lambda: len(self.fake.observed) == 1))
            self.assertEqual((capture._failures, capture._pause_until), (0, 0.0))   # 恢复后清零
            tool('after-resume')
            self.assertTrue(wait_until(lambda: len(self.fake.observed) == 2))
        capture.close()
        record = coverage.record(self.project, 'ses_1')
        self.assertEqual((record['delivered'], record['lost']), (2, capture_mod.FAILURES_MAX + 2))

    def test_queue_overflow_drops_the_oldest_and_does_not_deadlock(self):
        """服务卡住时队列堆到上限：挤掉最旧的一条并计入丢失，入队这边不能把自己锁死。"""
        gate, seen = threading.Event(), []
        original = self.fake.observe

        def blocked(body):
            seen.append(body)
            gate.wait(5)
            return original(body)

        capture = self.capture()
        with patch.object(self.fake, 'observe', blocked), patch.object(capture_mod, 'QUEUE_MAX', 2):
            for index in range(6):
                run(capture.after_tool(self.data(tool_name='Bash', tool_use_id=f't{index}', tool_input={}, tool_response='x')))
            gate.set()
            self.assertTrue(wait_until(lambda: not capture._queue and len(seen) == self.fake.attempts >= 1))
        capture.close()
        record = coverage.record(self.project, 'ses_1')
        self.assertEqual(record['delivered'] + record['lost'], 6)
        self.assertGreaterEqual(record['lost'], 3)                    # 在飞的 1 条 + 排队的 2 条之外的都挤掉了

    def test_events_without_a_session_are_ignored(self):
        capture = self.capture()
        run(capture.after_tool({'tool_name': 'Bash', 'tool_use_id': 't1', 'tool_response': 'x'}))
        run(capture.on_prompt({'prompt': 'hi'}))
        run(capture.on_stop({'last_assistant_message': 'done'}))
        capture.close()
        self.assertEqual((self.fake.observed, self.fake.ended), ([], []))

    def test_hook_callbacks_never_raise(self):
        """SDK 把钩子当成 control request 的应答：回调抛异常会打断这次工具调用。"""
        capture = self.capture()
        with patch.object(capture_mod, '_tool_output', side_effect=RuntimeError('boom')), \
             patch.object(capture_mod, 'last_assistant_message', side_effect=RuntimeError('boom')):
            self.assertEqual(run(capture.after_tool(self.data(tool_name='Bash', tool_use_id='t1', tool_input={}, tool_response='x'))), {})
            self.assertEqual(run(capture.on_stop(self.data())), {})
        self.assertEqual(run(capture.after_tool(self.data(tool_name='Bash', tool_use_id='t2', tool_input=object(), tool_response=object()))), {})
        self.assertEqual(run(capture.after_tool(None)), {})
        self.assertEqual(run(capture.on_prompt(None)), {})
        capture.close()
        self.assertEqual([body['data']['tool_input'] for body in self.fake.observed], ['{}'])


# ---------------------------------------------------------------- 网关


class GatewayTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.project = Path(self.folder.name) / 'demo_app'
        (self.project / '.worknode').mkdir(parents=True)
        self.fake = use_fake(self, FakeService())
        self.emitted = []

    def options(self, denied=()):
        from claude_agent_sdk import ClaudeAgentOptions
        return ClaudeAgentOptions(cwd=str(self.project), setting_sources=[],
                                  allowed_tools=['Read', 'mcp__agentmemory__memory_recall'],
                                  disallowed_tools=list(denied), mcp_servers={})

    def config(self, **extra):
        fields = dict(enable_agent_memory=True, cwd=str(self.project), project_root=None,
                      mcp_prompts={'agentmemory': '记忆使用说明'})
        fields.update(extra)
        return SimpleNamespace(**fields)

    def install(self, options, config):
        from core.ai_module.toolkit import tool_backend
        with tool_backend('host'):
            return memory.install_agent_memory(options, config, lambda text, subtype='': self.emitted.append((text, subtype)))

    def test_disabled_or_projectless_runs_are_left_alone(self):
        options = self.options()
        self.assertIsNone(self.install(options, SimpleNamespace(cwd=str(self.project))))
        self.assertIsNone(self.install(options, self.config(cwd=None, project_root=None)))
        self.assertEqual((self.emitted, options.mcp_servers, options.hooks), ([], {}, None))

    def test_mount_publishes_gateway_and_binds_project_on_every_scoped_tool(self):
        from core.ai_module.lazy_mcp import configure_lazy_servers
        options, config = self.options(), self.config()
        capture = self.install(options, config)
        self.addCleanup(capture.close)
        self.assertIsInstance(capture, capture_mod.MemoryCapture)
        configure_lazy_servers(options, config.mcp_prompts)
        self.assertEqual(sorted(options.mcp_servers), ['agentmemory'])
        self.assertEqual(sorted(set(options.allowed_tools)), ['Read', 'mcp__agentmemory__call', 'mcp__agentmemory__describe'])
        server = options.mcp_servers['agentmemory']
        self.assertEqual(server['instance']._worknode_lazy_policy, {'denied': [], 'instructions': '记忆使用说明'})
        self.assertEqual(len(self.emitted), 1)
        self.assertIn('已接入项目记忆（demo_app）：2 个工具', self.emitted[0][0])
        self.assertEqual(self.emitted[0][1], 'system:info')
        for event in ('PostToolUse', 'UserPromptSubmit', 'Stop'):
            self.assertEqual(len(memory_hooks(options, event)), 1, event)

        describe, call = gateway_tool(server, 'describe'), gateway_tool(server, 'call')
        page = json.loads(run(describe.handler({}))['content'][0]['text'])
        self.assertEqual((page['tools'], page['total'], page['instructions']),
                         (['memory_recall', 'memory_diagnose'], 2, '记忆使用说明'))
        self.assertEqual(json.loads(run(describe.handler({'query': 'health'}))['content'][0]['text'])['tools'],
                         ['memory_diagnose'])
        # 没读定义就直接 call：不执行，把定义带回去（续接的会话记得定义、新的宿主进程还没登记）
        first = run(call.handler({'name': 'memory_recall', 'arguments': {'query': 'x'}}))
        self.assertTrue(first['is_error'])
        self.assertIn('本次未执行', first['content'][0]['text'])
        self.assertIn('inputSchema', first['content'][0]['text'])
        done = run(call.handler({'name': 'memory_recall', 'arguments': {'query': '登录', 'project': '别的项目'}}))
        self.assertIs(done['isError'], False)
        self.assertEqual(json.loads(done['content'][0]['text']), {'success': True})
        run(describe.handler({'name': 'memory_diagnose'}))       # 每个工具都要先读过定义
        run(call.handler({'name': 'memory_diagnose', 'arguments': {'categories': 'sessions'}}))
        self.assertEqual(self.fake.calls, [('memory_recall', {'query': '登录', 'project': 'demo_app'}),
                                           ('memory_diagnose', {'categories': 'sessions'})])
        unknown = run(call.handler({'name': 'memory_nope', 'arguments': {}}))
        self.assertTrue(unknown['is_error'])
        self.assertEqual(len(self.fake.calls), 2)

    def test_project_deny_rules_apply_to_the_gateway(self):
        from core.ai_module.lazy_mcp import configure_lazy_servers
        options = self.options(denied=['mcp__agentmemory__memory_*'])
        self.install(options, self.config())
        configure_lazy_servers(options, {'agentmemory': '说明'})
        server = options.mcp_servers['agentmemory']
        page = json.loads(run(gateway_tool(server, 'describe').handler({}))['content'][0]['text'])
        self.assertEqual((page['tools'], self.fake.calls), ([], []))

    def test_tool_errors_are_returned_to_the_model_not_raised(self):
        options = self.options()
        self.install(options, self.config())
        server = options.mcp_servers['agentmemory']
        run(gateway_tool(server, 'describe').handler({'name': 'memory_recall'}))
        with patch.object(self.fake, 'call_tool', side_effect=MemoryError('服务没应答')):
            result = run(gateway_tool(server, 'call').handler({'name': 'memory_recall', 'arguments': {'query': 'x'}}))
        self.assertTrue(result['is_error'])
        self.assertIn('项目记忆调用失败', result['content'][0]['text'])

    def test_not_ready_service_leaves_the_run_without_memory(self):
        memory.memory_service().reset()
        options = self.options()
        self.assertIsNone(self.install(options, self.config()))
        self.assertEqual((options.mcp_servers, len(self.emitted)), ({}, 1))
        self.assertIn('未就绪', self.emitted[0][0])

    def test_catalog_failure_is_reported_and_does_not_mount(self):
        options = self.options()
        with patch.object(self.fake, 'tool_catalog', side_effect=MemoryError('目录读不到')):
            self.assertIsNone(self.install(options, self.config()))
        self.assertEqual(options.mcp_servers, {})
        self.assertIn('目录读不到', self.emitted[0][0])

    def test_project_configured_server_with_the_same_name_wins(self):
        options = self.options()
        options.mcp_servers = {'agentmemory': {'type': 'stdio', 'command': 'npx'}}
        self.assertIsNone(self.install(options, self.config()))
        self.assertEqual(options.mcp_servers['agentmemory']['command'], 'npx')
        self.assertIn('使用项目配置', self.emitted[0][0])


# ---------------------------------------------------------------- 会话：带入上下文 / 记忆交接


class SessionTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.project = Path(self.folder.name) / 'demo_app'
        (self.project / '.worknode').mkdir(parents=True)
        self.fake = use_fake(self, FakeService())

    def config(self, **extra):
        fields = dict(enable_agent_memory=True, cwd=str(self.project), project_root=None, resume=False, fork_session=False)
        fields.update(extra)
        return SimpleNamespace(**fields)

    def test_project_identity_follows_the_host_project(self):
        self.assertEqual(session.project_name(self.config()), 'demo_app')
        # 循环执行等场景：cwd 是子目录，记忆仍归属宿主项目
        self.assertEqual(session.project_name(self.config(project_root='E:\\demo_app', cwd='E:\\demo_app\\loop\\item')), 'demo_app')
        self.assertEqual(session.project_name(self.config(cwd='E:\\demo_app\\loop\\item')), 'item')
        self.assertEqual(session.project_name(SimpleNamespace(cwd=None, project_root=None)), 'project')

    def test_new_session_gets_the_memory_context_in_front_of_the_prompt(self):
        emitted = []
        prompt = run(session.prepend_memory_context(self.config(), '当前请求', lambda *args: emitted.append(args)))
        self.assertTrue(prompt.startswith(session.HEADING + '\n<agentmemory-context project="demo_app">'))
        self.assertIn('pytest -q', prompt)
        self.assertIn(session._NOTE, prompt)
        self.assertTrue(prompt.endswith('\n\n当前请求'))
        self.assertEqual(len(emitted), 1)
        self.assertIn('已带入项目记忆', emitted[0][0])

    def test_resumed_forked_and_special_runs_do_not_get_context(self):
        emitted = []
        for extra in ({'resume': True}, {'fork_session': True}, {'init': True}, {'compact': True}, {'clear': True}):
            with self.subTest(**extra):
                self.assertEqual(run(session.prepend_memory_context(self.config(**extra), '请求', emitted.append)), '请求')
        self.assertEqual(run(session.prepend_memory_context(self.config(), '  /compact', emitted.append)), '  /compact')
        self.assertEqual(emitted, [])

    def test_empty_memory_or_disabled_memory_adds_nothing(self):
        emitted = []
        self.fake.context_text = ''
        self.assertEqual(run(session.prepend_memory_context(self.config(), '请求', emitted.append)), '请求')
        self.assertEqual(run(session.prepend_memory_context(self.config(enable_agent_memory=False), '请求', emitted.append)), '请求')
        self.assertEqual(emitted, [])

    def test_handoff_needs_complete_coverage_and_a_ready_service(self):
        def resumed(sid, **extra):
            return self.config(resume=True, session_id=sid, **extra)

        self.assertIsNone(session.handoff_plan(resumed('ses_none')))                 # 功能启用之前的旧会话
        coverage.add(self.project, 'ses_few', session.HANDOFF_MIN_DELIVERED - 1)
        coverage.add(self.project, 'ses_lost', 40, 1)
        self.assertIsNone(session.handoff_plan(resumed('ses_few')))                  # 记录太少
        self.assertIsNone(session.handoff_plan(resumed('ses_lost')))                 # 丢过记录：不完整
        coverage.add(self.project, 'ses_ok', 12)
        plan = session.handoff_plan(resumed('ses_ok'))
        self.assertIs(plan['client'], self.fake)
        self.assertEqual(plan['delivered'], 12)
        self.assertIsNone(session.handoff_plan(resumed('ses_ok', agent_memory_handoff=False)))
        self.assertIsNone(session.handoff_plan(resumed('ses_ok', enable_agent_memory=False)))
        self.assertFalse(session.handoff_covered(str(self.project), 'ses_ok', enabled=False, handoff=True))
        self.assertFalse(session.handoff_covered(str(self.project), 'ses_ok', enabled=True, handoff=False))
        memory.memory_service().reset()
        self.assertIsNone(session.handoff_plan(resumed('ses_ok')))                   # 服务没就绪：照旧生成摘要

    def test_handoff_notes_are_local_and_never_raise(self):
        config = self.config(resume=True, session_id='ses_old')
        self.assertEqual(session.handoff_notes(config), '')
        with patch('core.ai_module.session_context.extract_session_conclusions', side_effect=RuntimeError('boom')):
            self.assertEqual(session.handoff_notes(config), '')


class PreflightTests(unittest.IsolatedAsyncioTestCase):
    """上下文过大时：记忆里有完整记录就不调模型；否则照旧生成交接摘要。"""

    OVER = {'last_request_tokens': 676102, 'tokens': 607454, 'messages': 1203, 'partial': False, 'note': '估算说明'}

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.project = Path(self.tmp.name) / 'demo'
        (self.project / '.worknode').mkdir(parents=True)
        use_fake(self, FakeService())

    def config(self, **extra):
        from core.ai_module.config import ClaudeConfig
        fields = dict(cwd=str(self.project), session_id='source', resume=True, auto_handoff_tokens=600000,
                      enable_agent_memory=True)
        fields.update(extra)
        return ClaudeConfig(**fields)

    async def handoff(self, config, emit):
        from core.ai_module import context_preflight
        summary = AsyncMock(return_value='## 当前目标\n修复 crash')
        with patch.object(context_preflight, 'session_estimate', return_value=self.OVER), \
             patch.object(context_preflight, 'generate_handoff_summary_async', summary):
            fresh, prompt = await context_preflight.prepare_context(config, 'goal', emit)
        return fresh, prompt, summary

    async def test_covered_session_is_handed_off_with_memory_and_no_model_call(self):
        coverage.add(self.project, 'source', 12)
        output = []
        fresh, prompt, summary = await self.handoff(self.config(), lambda text, kind='': output.append(text))
        self.assertEqual(summary.await_count, 0)
        self.assertFalse(fresh.resume)
        self.assertIsNone(fresh.session_id)
        self.assertFalse(fresh.continue_conversation)
        self.assertTrue(fresh.enable_agent_memory)
        self.assertIn('过程记录', prompt)
        self.assertIn('mcp__agentmemory__describe / call', prompt)
        self.assertTrue(prompt.endswith('## 当前用户请求\ngoal'))
        self.assertEqual(len(output), 1)
        self.assertIn('不生成摘要', output[0])
        records = list((self.project / '.worknode/handoffs').glob('auto-*.md'))
        self.assertEqual(len(records), 1)
        self.assertIn('项目记忆交接（未生成摘要）', records[0].read_text(encoding='utf-8'))

    async def test_uncovered_or_incomplete_sessions_still_get_a_summary(self):
        fresh, prompt, summary = await self.handoff(self.config(), lambda *args: None)
        self.assertEqual(summary.await_count, 1)                 # 没有记忆记录：生成摘要
        self.assertFalse(fresh.resume)
        self.assertIn('以下是旧会话的任务交接资料', prompt)
        coverage.add(self.project, 'source', 40, 1)              # 丢过记录：记忆不完整，仍然生成摘要
        summary.reset_mock()
        fresh, prompt, summary = await self.handoff(self.config(), lambda *args: None)
        self.assertEqual(summary.await_count, 1)
        for config in (self.config(agent_memory_handoff=False), self.config(enable_agent_memory=False)):
            summary.reset_mock()
            fresh, prompt, summary = await self.handoff(config, lambda *args: None)
            self.assertEqual(summary.await_count, 1)

    async def test_memory_failure_falls_back_to_the_summary_path(self):
        from core.ai_module import context_preflight
        summary = AsyncMock(return_value='## 当前目标\n修复 crash')
        with patch('core.ai_module.mcp.agent_memory.handoff_plan', side_effect=RuntimeError('memory exploded')), \
             patch.object(context_preflight, 'session_estimate', return_value=self.OVER), \
             patch.object(context_preflight, 'generate_handoff_summary_async', summary):
            fresh, prompt = await context_preflight.prepare_context(self.config(), 'goal', lambda *args: None)
        self.assertFalse(fresh.resume)
        self.assertEqual(summary.await_count, 1)
        self.assertIn('以下是旧会话的任务交接资料', prompt)


# ---------------------------------------------------------------- 服务生命周期


class ServiceTests(unittest.TestCase):
    URL = 'http://127.0.0.1:3211'

    def setUp(self):
        self.svc = service.MemoryService()
        settings = {'start': {}, 'stop': {}, 'is_ready': {'return_value': False}, 'secret': {'return_value': 's'},
                    'stop_in_flight': {'return_value': False}, 'stop_now': {}, 'base_url': {'return_value': self.URL},
                    'cli_path': {'return_value': Path(__file__)}, 'managed_root': {'return_value': Path('E:/managed')}}
        self.mocks = {}
        for name, kwargs in settings.items():
            patcher = patch.object(runtime, name, **kwargs)
            self.mocks[name] = patcher.start()
            self.addCleanup(patcher.stop)
        patcher = patch.object(MemoryClient, 'livez', return_value=True)
        patcher.start()
        self.addCleanup(patcher.stop)

    def status(self, state, detail=''):
        return {'state': state, 'detail': detail, 'url': self.URL, 'root': 'E:\\managed',
                'tools': runtime.PINNED['@agentmemory/agentmemory']}

    def test_start_brings_up_the_service_and_exposes_a_client(self):
        self.mocks['is_ready'].side_effect = [False, True]
        self.assertEqual(self.svc.status(), self.status('idle'))
        self.assertTrue(self.svc.start(wait=True))
        self.assertEqual(self.svc.status(), self.status('ready'))
        client = self.svc.client()
        self.assertIsInstance(client, MemoryClient)
        self.assertEqual((client.base, client.secret), (self.URL, 's'))
        self.mocks['start'].assert_called_once_with()

    def test_a_running_service_is_adopted_without_starting_anything(self):
        self.mocks['is_ready'].return_value = True
        self.assertTrue(self.svc.start(wait=True))
        self.assertEqual(self.svc.status()['state'], 'ready')
        self.mocks['start'].assert_not_called()

    def test_a_stale_daemon_is_cleaned_up_and_the_start_retried_once(self):
        self.mocks['is_ready'].side_effect = [False, True]
        self.mocks['start'].side_effect = [runtime.MemoryUnavailable('守护进程在、接口没应答'), None]
        self.assertTrue(self.svc.start(wait=True))
        self.mocks['stop_now'].assert_called_once_with()
        self.assertEqual(self.svc.status(), self.status('ready'))

    def test_a_failed_start_reports_why_and_retries_on_the_next_run(self):
        reason = '项目记忆需要 Node.js 20 或以上版本（未找到 node）'
        self.mocks['start'].side_effect = runtime.MemoryUnavailable(reason)
        self.mocks['cli_path'].return_value = Path('never-installed/cli.mjs')
        self.assertFalse(self.svc.start(wait=True))
        self.assertEqual(self.svc.status(), self.status('unavailable', reason))
        self.mocks['stop_now'].assert_not_called()
        with patch.object(self.svc, 'start', return_value=False) as start:
            self.assertIsNone(self.svc.client())          # 探活没过：后台再拉一次，这次运行不带记忆
            start.assert_called_once_with()

    def test_unexpected_errors_are_reported_as_error_state(self):
        self.mocks['start'].side_effect = OSError('disk full')
        self.assertFalse(self.svc.start(wait=True))
        self.assertEqual(self.svc.status(), self.status('error', 'disk full'))

    def test_stop_at_exit_does_not_wait(self):
        self.svc.stop(wait=False)
        self.mocks['stop'].assert_called_once_with(wait=False)
        self.assertEqual(self.svc.status()['state'], 'idle')
        self.svc.stop(wait=True)
        self.mocks['stop'].assert_called_with(wait=True)

    def test_a_service_that_is_about_to_stop_is_not_ready(self):
        self.mocks['is_ready'].return_value = True
        self.mocks['stop_in_flight'].return_value = True
        self.assertFalse(self.svc.probe())
        self.assertEqual(self.svc.status()['state'], 'idle')


# ---------------------------------------------------------------- 运行环境


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / 'managed'
        self.root.mkdir(parents=True)
        env = patch.dict(os.environ, {'WORKNODE_AGENTMEMORY_DIR': str(self.root)})
        env.start()
        self.addCleanup(env.stop)

    def write_cli(self):
        """在真实位置（runtime/node_modules/@agentmemory/agentmemory/dist/cli.mjs）放一个假的 cli 文件。"""
        cli = runtime.cli_path()
        cli.parent.mkdir(parents=True, exist_ok=True)
        cli.write_text('// cli', encoding='utf-8')
        return cli

    def start_patches(self, **extra):
        """``runtime.start`` 依赖的外部东西换成桩（返回可直接 ``with`` 的上下文）；``Popen`` 指 subprocess 的。"""
        stack = contextlib.ExitStack()
        try:
            cli = extra.pop('cli', None) or self.write_cli()
            stack.enter_context(patch.object(runtime, 'ensure_runtime', return_value=str(cli)))
            stack.enter_context(patch.object(runtime, 'find_node', return_value=('node', 'npm')))
            stack.enter_context(patch.object(runtime, 'service_env', return_value={}))
            stack.enter_context(patch.object(runtime, '_await_previous_stop'))
            for name, value in extra.items():
                target = runtime.subprocess if name in ('Popen', 'run') else runtime
                stack.enter_context(patch.object(target, name, **value))
        except BaseException:
            stack.close()
            raise
        return stack

    def test_locations_and_port_of_the_dedicated_instance(self):
        self.assertEqual(runtime.managed_root(), self.root.resolve())
        self.assertEqual((runtime.runtime_dir().name, runtime.home_dir().name, runtime.data_dir().name),
                         ('runtime', 'home', 'data'))
        self.assertEqual(runtime.home_dir().parent, runtime.managed_root())
        self.assertEqual(runtime.cli_path().parts[-4:], ('@agentmemory', 'agentmemory', 'dist', 'cli.mjs'))
        self.assertEqual(runtime.base_url(), 'http://127.0.0.1:3211')
        self.assertNotEqual(runtime.REST_PORT, 3111)
        with patch.dict(os.environ, {'WORKNODE_AGENTMEMORY_DIR': ''}):
            runtime.set_managed_root_resolver(lambda: Path('E:/app/.worknode/agentmemory'))
            self.assertEqual(runtime.managed_root(), Path('E:/app/.worknode/agentmemory').resolve())
            runtime.set_managed_root_resolver(None)
            self.assertEqual(runtime.managed_root(), Path.home() / '.worknode' / 'agentmemory')

    def test_service_environment_drops_secrets_and_points_home_into_the_managed_dir(self):
        with patch.dict(os.environ, {'ANTHROPIC_AUTH_TOKEN': 't', 'API_KEY': 'k', 'MY_PASSWORD': 'p', 'GITHUB_TOKEN': 'g',
                                     'PYTHONKEYPREFIX': 'x', 'PLAIN_VAR': 'ok', 'NODE_OPTIONS': '--ok'}):
            env = runtime.service_env()
        self.assertEqual([key for key in env if key in ('ANTHROPIC_AUTH_TOKEN', 'API_KEY', 'MY_PASSWORD', 'GITHUB_TOKEN',
                                                        'PYTHONKEYPREFIX')], [])
        self.assertEqual((env['PLAIN_VAR'], env['NODE_OPTIONS']), ('ok', '--ok'))
        self.assertEqual((env['HOME'], env['USERPROFILE']), (str(runtime.home_dir()),) * 2)
        self.assertEqual(env['AGENTMEMORY_DATA_DIR'], str(runtime.data_dir()))
        self.assertEqual(Path(env['APPDATA']), runtime.home_dir() / 'AppData' / 'Roaming')
        self.assertEqual(Path(env['LOCALAPPDATA']), runtime.home_dir() / 'AppData' / 'Local')
        for folder in runtime._settings_dirs():
            text = (folder / '.env').read_text(encoding='utf-8')
            self.assertIn('AGENTMEMORY_TOOLS=core', text)
            self.assertIn('MAX_OBS_PER_SESSION=0', text)
            self.assertIn('AGENTMEMORY_ALLOW_AGENT_SDK=false', text)
            self.assertTrue(json.loads((folder / 'preferences.json').read_text(encoding='utf-8'))['firstRunAt'])

    def test_node_requirement_messages(self):
        with patch.object(runtime.shutil, 'which', return_value=None):
            with self.assertRaisesRegex(runtime.MemoryUnavailable, '未找到 node'):
                runtime.find_node()
        with patch.object(runtime.shutil, 'which', return_value='C:/node.exe'), \
             patch.object(runtime, '_node_version', return_value='v18.20.1'):
            with self.assertRaisesRegex(runtime.MemoryUnavailable, '当前 v18.20.1'):
                runtime.find_node()
        with patch.object(runtime.shutil, 'which', side_effect=lambda name: 'C:/node.exe' if name == 'node' else None), \
             patch.object(runtime, '_node_version', return_value='v24.18.1'):
            with self.assertRaisesRegex(runtime.MemoryUnavailable, '未找到 npm'):
                runtime.find_node()
        with patch.object(runtime.shutil, 'which', side_effect=lambda name: 'C:/' + name), \
             patch.object(runtime, '_node_version', return_value='v24.18.1'):
            self.assertEqual(runtime.find_node(), ('C:/node', 'C:/npm.cmd' if os.name == 'nt' else 'C:/npm'))

    def test_dependencies_list_the_platform_binary_for_chinese_search(self):
        for platform, binary in (('win32-x64', '@node-rs/jieba-win32-x64-msvc'), ('linux-arm64', '@node-rs/jieba-linux-arm64-gnu'),
                                 ('sunos-x86', None)):
            with self.subTest(platform=platform), \
                 patch.object(runtime.subprocess, 'run', return_value=SimpleNamespace(stdout=platform + '\n')):
                expected = {'@agentmemory/agentmemory': '0.9.34', '@node-rs/jieba': '2.0.4'}
                if binary:
                    expected[binary] = '2.0.4'
                self.assertEqual(runtime.dependencies('node'), expected)

    def test_fingerprint_follows_the_node_major_version(self):
        def fingerprint(version):
            with patch.object(runtime, 'dependencies', return_value={'a': '1'}), \
                 patch.object(runtime, '_node_version', return_value=version):
                return runtime._fingerprint('node')

        self.assertEqual(fingerprint('v24.18.1'), fingerprint('v24.18.1'))
        self.assertEqual(fingerprint('v24.18.1'), fingerprint('v24.9.0'))     # 同一大版本：不重装
        self.assertNotEqual(fingerprint('v24.18.1'), fingerprint('v22.1.0'))

    def test_install_is_skipped_when_the_marker_matches(self):
        cli = self.write_cli()
        marker = runtime.runtime_dir() / '.worknode-runtime'
        marker.parent.mkdir(parents=True, exist_ok=True)
        with patch.object(runtime, 'dependencies', return_value={}), patch.object(runtime, '_node_version', return_value='v24.18.1'):
            marker.write_text(runtime._fingerprint('node'), encoding='utf-8')
            with patch.object(runtime, 'find_node', return_value=('node', 'npm.cmd')), \
                 patch.object(runtime.subprocess, 'run', side_effect=AssertionError('must not install')):
                self.assertEqual(runtime.ensure_runtime(), str(cli))

    def test_install_writes_package_json_and_runs_npm_without_scripts(self):
        commands = []

        def fake(command, **kwargs):
            commands.append(list(command))
            if command[0] == 'npm.cmd':
                self.write_cli()
                return SimpleNamespace(returncode=0, stdout='', stderr='')
            return SimpleNamespace(returncode=0, stdout='v24.18.1' if '--version' in command else 'win32-x64', stderr='')

        with patch.object(runtime, 'find_node', return_value=('node', 'npm.cmd')), \
             patch.object(runtime.subprocess, 'run', side_effect=fake):
            self.assertEqual(runtime.ensure_runtime(), str(runtime.cli_path()))
        self.assertEqual(commands[0], ['node', '-p', 'process.platform + "-" + process.arch'])
        npm = next(command for command in commands if command[0] == 'npm.cmd')
        self.assertEqual(npm[:5], ['npm.cmd', 'install', '--ignore-scripts', '--omit=optional', '--no-audit'])
        self.assertIn('--no-fund', npm)
        self.assertEqual(commands[-1], ['node', '--version'])       # 装完再取一次指纹写进标记
        package = json.loads((runtime.runtime_dir() / 'package.json').read_text(encoding='utf-8'))
        self.assertEqual(package['dependencies'], {'@agentmemory/agentmemory': '0.9.34', '@node-rs/jieba': '2.0.4',
                                                   '@node-rs/jieba-win32-x64-msvc': '2.0.4'})
        self.assertTrue((runtime.runtime_dir() / '.worknode-runtime').is_file())
        runtime.cli_path().unlink()
        with patch.object(runtime, 'find_node', return_value=('node', 'npm.cmd')), \
             patch.object(runtime.subprocess, 'run', return_value=SimpleNamespace(returncode=1, stdout='', stderr='network down')):
            with self.assertRaisesRegex(runtime.MemoryUnavailable, 'network down'):
                runtime.ensure_runtime()

    def test_start_returns_at_once_when_the_service_already_answers(self):
        with patch.object(runtime, 'is_ready', return_value=True), \
             patch.object(runtime, 'ensure_runtime', side_effect=AssertionError('must not install')):
            runtime.start()

    def test_start_uses_the_dedicated_instance_with_core_tools_and_logs_to_a_file(self):
        spawned = []

        def popen(command, **kwargs):
            spawned.append((command, kwargs))
            return SimpleNamespace(wait=lambda timeout=None: 0)

        with self.start_patches(is_ready={'side_effect': [False, False, True]}, Popen={'side_effect': popen}):
            runtime.start()
            self.assertEqual([str(part) for part in spawned[0][0]],
                             ['node', str(runtime.cli_path()), '--instance', '1', '--tools', 'core'])
            kwargs = spawned[0][1]
            self.assertEqual(kwargs['env'], {})
            self.assertTrue(hasattr(kwargs['stdout'], 'write'))        # 输出写文件，不走管道
            self.assertNotIn('capture_output', kwargs)
            self.assertTrue((self.root / 'logs' / 'start.log').is_file())

    def test_start_failure_carries_the_cli_output(self):
        clock = iter([0, 5, 25])

        def spawn(command, **kwargs):
            kwargs['stdout'].write('Error: port 3211 is already in use\n')
            return SimpleNamespace(wait=lambda timeout=None: 1)

        with patch.object(runtime, 'is_ready', return_value=False), self.start_patches(Popen={'side_effect': spawn}), \
             patch.object(runtime.time, 'monotonic', side_effect=lambda: next(clock)), patch.object(runtime.time, 'sleep'):
            with self.assertRaisesRegex(runtime.MemoryUnavailable, 'port 3211 is already in use'):
                runtime.start()

    def test_start_timeout_kills_the_cli_and_explains_the_first_run_download(self):
        killed, waits = [], []

        def wait(timeout=None):
            waits.append(timeout)
            if len(waits) == 1:
                raise subprocess.TimeoutExpired(['node'], timeout)
            return 1

        with patch.object(runtime, 'is_ready', return_value=False), \
             self.start_patches(Popen={'return_value': SimpleNamespace(wait=wait, kill=lambda: killed.append(1))}):
            with self.assertRaisesRegex(runtime.MemoryUnavailable, '启动超时.*下载引擎'):
                runtime.start()
        self.assertEqual((killed, waits), ([1], [runtime.START_COLD_TIMEOUT, None]))   # 引擎还没下载：按冷启动等

    def test_stop_command_puts_the_subcommand_first(self):
        cli = self.write_cli()
        commands = []
        with patch.object(runtime, 'find_node', return_value=('node', 'npm')), patch.object(runtime, 'service_env', return_value={}), \
             patch.object(runtime.subprocess, 'run', side_effect=lambda command, **kwargs: commands.append(list(command))), \
             patch.object(runtime, 'kill_all') as kill:
            runtime.stop(wait=True)
        self.assertEqual([str(part) for part in commands[0]], ['node', str(cli), 'stop', '--instance', '1'])
        kill.assert_not_called()

    def test_stop_without_an_installed_runtime_only_cleans_up_on_request(self):
        with patch.object(runtime, 'cli_path', return_value=self.root / 'missing.mjs'), patch.object(runtime, 'kill_all') as kill:
            runtime.stop(wait=False)
            kill.assert_not_called()
            runtime.stop(wait=True)
            kill.assert_called_once_with()

    def test_detached_stop_records_its_pid_for_the_next_start(self):
        self.write_cli()
        spawned = []

        def popen(command, **kwargs):
            spawned.append(kwargs)
            return SimpleNamespace(pid=4242)

        with patch.object(runtime, 'find_node', return_value=('node', 'npm')), patch.object(runtime, 'service_env', return_value={}), \
             patch.object(runtime, 'is_ready', return_value=True), patch.object(runtime.subprocess, 'Popen', side_effect=popen):
            runtime.stop(wait=False)
            runtime.stop(wait=False)
        self.assertEqual(json.loads((self.root / '.stopping').read_text(encoding='utf-8'))['pid'], 4242)
        self.assertEqual(len(spawned), 2)
        self.assertEqual((spawned[0]['stdout'], spawned[0]['stderr']), (subprocess.DEVNULL, subprocess.DEVNULL))
        if os.name == 'nt':
            flags = spawned[0]['creationflags']
            self.assertTrue(flags & subprocess.CREATE_NO_WINDOW)   # 看不见的控制台：它调起的 PowerShell 继承它，不弹窗
            self.assertFalse(flags & subprocess.DETACHED_PROCESS)  # 完全脱离控制台时，stop 内部的 PowerShell 会闪黑窗
        self.assertTrue(spawned[0]['close_fds'])
        self.assertFalse(runtime.stop_in_flight())            # 进程号是假的：没有这样的进程就不算「正在停」

    def test_detached_stop_is_skipped_when_nothing_answers(self):
        self.write_cli()
        with patch.object(runtime, 'find_node', return_value=('node', 'npm')), patch.object(runtime, 'service_env', return_value={}), \
             patch.object(runtime, 'is_ready', return_value=False), patch.object(runtime.subprocess, 'Popen', side_effect=AssertionError('no')):
            runtime.stop(wait=False)
        self.assertFalse((self.root / '.stopping').exists())

    def test_next_start_waits_for_an_in_flight_stop_and_ignores_a_broken_marker(self):
        (self.root / '.stopping').write_text(json.dumps({'pid': 4242}), encoding='utf-8')
        with patch.object(runtime, 'stop_in_flight', side_effect=[True, True, False]), patch.object(runtime.time, 'sleep') as sleep:
            runtime._await_previous_stop()
        self.assertEqual(sleep.call_count, 2)
        self.assertFalse((self.root / '.stopping').exists())
        (self.root / '.stopping').write_text('not json', encoding='utf-8')
        with patch.object(runtime, '_process_matches', side_effect=AssertionError('a broken marker names no process')):
            runtime._await_previous_stop()                      # 坏标记：直接清掉，不等
        self.assertFalse((self.root / '.stopping').exists())

    def test_service_pids_match_only_processes_inside_the_managed_root(self):
        needle = runtime.managed_root()

        def process(pid, exe=None, cmdline=None):
            return SimpleNamespace(pid=pid, exe=lambda: exe, cmdline=lambda: cmdline)

        inside = [process(1, str(needle / 'home' / '.agentmemory' / 'bin' / 'iii.exe'), []),
                  process(2, 'C:\\Windows\\node.exe', ['node', str(needle / 'runtime' / 'cli.mjs'), 'stop'])]
        outside = [process(3, 'C:\\Windows\\node.exe', ['node', 'C:\\elsewhere\\cli.mjs']),
                   process(4, str(needle) + '-backup/x.exe', []), process(os.getpid(), str(needle / 'x.exe'), [])]
        with patch('psutil.process_iter', return_value=iter(inside + outside)):
            self.assertEqual(sorted(runtime.service_pids()), [1, 2])
        self.assertTrue(runtime._under('E:\\WorkNode\\.worknode\\agentmemory\\home', 'e:\\worknode\\.worknode\\agentmemory'))
        self.assertTrue(runtime._under('e:\\worknode\\.worknode\\agentmemory', 'e:\\worknode\\.worknode\\agentmemory'))
        self.assertFalse(runtime._under('E:\\WorkNode\\.worknode\\agentmemory-backup\\x', 'e:\\worknode\\.worknode\\agentmemory'))
        self.assertFalse(runtime._under('E:\\WorkNode\\.worknode\\agentmemory\\x', 'e:\\worknode\\.worknode\\agentmemory\\'))

    @unittest.skipUnless(os.name == 'nt', 'taskkill 只在 Windows 上')
    def test_kill_all_targets_only_the_recorded_pids(self):
        killed = []
        with patch.object(runtime, 'service_pids', return_value=[11, 12]), \
             patch.object(runtime.subprocess, 'run', side_effect=lambda command, **kwargs: killed.append(list(command))):
            self.assertEqual(runtime.kill_all(), 2)
        self.assertEqual([command[command.index('/PID') + 1] for command in killed], ['11', '12'])
        self.assertTrue(all('/F' in command and '/T' in command for command in killed))


# ---------------------------------------------------------------- 配置与宿主接线


class WiringTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.patchers = stub_runtime()
        for patcher in cls.patchers:
            patcher.start()

    @classmethod
    def tearDownClass(cls):
        memory.memory_service().reset()
        for patcher in cls.patchers:
            patcher.stop()

    def setUp(self):
        self.fake = use_fake(self, FakeService())

    def read(self, relative):
        return (ROOT / relative).read_text(encoding='utf-8')

    def test_config_defaults(self):
        from core.ai_module.ai_config import AIProjectConfig, build_ai_config_extra, from_dict, to_dict
        from core.ai_module.config import ClaudeConfig
        self.assertFalse(ClaudeConfig().enable_agent_memory)
        self.assertTrue(ClaudeConfig().agent_memory_handoff)
        self.assertTrue(AIProjectConfig().enable_agent_memory)          # 所有项目默认启用
        self.assertTrue(AIProjectConfig().agent_memory_handoff)
        extra = build_ai_config_extra(AIProjectConfig())
        self.assertTrue(extra['enable_agent_memory'])
        self.assertTrue(extra['agent_memory_handoff'])
        cfg = from_dict(dict(enable_agent_memory=False, agent_memory_handoff=False))
        self.assertFalse(to_dict(cfg)['enable_agent_memory'])
        self.assertFalse(to_dict(cfg)['agent_memory_handoff'])

    def test_project_setting_round_trips_through_yaml(self):
        from core.ai_module.ai_config import load_config, save_config
        with tempfile.TemporaryDirectory() as folder:
            cfg = load_config(folder)
            cfg.enable_agent_memory, cfg.agent_memory_handoff = False, False
            save_config(folder, cfg)
            text = (Path(folder) / '.worknode/settings.yaml').read_text(encoding='utf-8')
            self.assertIn('enable_agent_memory: false', text)
            self.assertIn('agent_memory_handoff: false', text)
            loaded = load_config(folder)
            self.assertFalse(loaded.enable_agent_memory)
            self.assertFalse(loaded.agent_memory_handoff)

    def test_readonly_and_tool_panel_runs_never_get_memory(self):
        from core.ai_module.config import ClaudeConfig
        from core.ai_module.readonly import readonly_config
        config = ClaudeConfig(cwd='E:\\demo', enable_agent_memory=True)
        self.assertFalse(readonly_config(config, '只读', plan_mode=False).enable_agent_memory)
        self.assertFalse(memory.enabled_for(ClaudeConfig(cwd='E:\\demo')))            # 技能面板等直接构造的配置
        self.assertIn('enable_agent_memory=False', self.read('core/repositories/exploration.py'))
        self.assertNotIn('enable_agent_memory', self.read('ui/skill_manager.py'))

    def test_run_ai_forwards_both_flags(self):
        source = self.read('ui/main_window.py')
        tree = ast.parse(source)
        node = next(item for item in ast.walk(tree) if isinstance(item, ast.FunctionDef) and item.name == 'run_ai')
        defaults = {argument.arg: default.value for argument, default in
                    zip(node.args.args[len(node.args.args) - len(node.args.defaults):], node.args.defaults)
                    if isinstance(default, ast.Constant)}
        self.assertIs(defaults['enable_agent_memory'], False)          # 不传 = 不接入（技能面板等无项目语境的 run）
        self.assertIs(defaults['agent_memory_handoff'], True)
        self.assertEqual(source.count('enable_agent_memory=enable_agent_memory'), 1)
        self.assertEqual(source.count('agent_memory_handoff=agent_memory_handoff'), 1)

    def test_project_runs_pass_the_project_setting(self):
        start_work = self.read('ui/start_work.py')
        self.assertEqual(start_work.count('enable_agent_memory=cfg.enable_agent_memory'), 1)
        self.assertIn('cfg_kwargs.setdefault("enable_agent_memory", cfg.enable_agent_memory)', start_work)
        self.assertIn('cfg_kwargs.setdefault("agent_memory_handoff", cfg.agent_memory_handoff)', start_work)
        self.assertIn('下次发送将带项目记忆开新会话（不生成摘要）', start_work)
        self.assertIn("enable_agent_memory=_ai_config.load_config(str(cwd)).enable_agent_memory",
                      self.read('ui/work_products/ai_runner.py'))
        self.assertIn("'enable_agent_memory','mcp_servers'", self.read('ui/specification_controller.py'))
        from core.project.ai_config_sync import PAGE_FIELDS
        self.assertIn('enable_agent_memory', PAGE_FIELDS['MCP'])
        self.assertIn('agent_memory_handoff', PAGE_FIELDS['会话'])

    def test_sdk_adapter_mounts_memory_on_both_paths_and_closes_the_capture(self):
        source = self.read('core/ai_module/claude/client.py')
        self.assertIn('user_prompt = await prepend_memory_context(config, user_prompt, emit_output)', source)
        self.assertIn('self._memory_capture = install_agent_memory(options, config, emit_output)', source)
        self.assertIn("install_agent_memory(options, config, emit_output, capture=getattr(self, '_memory_capture', None))", source)
        self.assertIn('capture.close()', source)

    def test_application_entry_point_owns_the_service_lifecycle(self):
        source = self.read('main.py')
        self.assertIn("runtime.set_managed_root_resolver(lambda: state_dir() / 'agentmemory')", source)
        self.assertIn('QTimer.singleShot(2000, memory_service().start)', source)
        shown, running, stopping = (source.index('    window.show()'), source.index('    exit_code = app.exec()'),
                                    source.index('\n    _stop_agent_memory(startup)'))
        self.assertLess(shown, source.index('    _start_agent_memory(startup)'))
        self.assertLess(source.index('    _start_agent_memory(startup)'), running)
        self.assertLess(running, stopping)
        self.assertLess(stopping, source.index('    _release_device_on_exit(startup)'))
        self.assertIn('module.memory_service().stop(wait=False)', source)

    def test_prompt_defaults_and_test_catalog_know_the_builtin(self):
        from core.ai_module.ai_config import AIProjectConfig, resolve_mcp_prompt, resolved_mcp_prompts
        from core.mcp_setup.sources import BUILTIN_NAMES
        from core.mcp_testing.catalog import build_builtin, configured_targets
        prompt = resolve_mcp_prompt('agentmemory')
        self.assertIn('memory_save', prompt)
        self.assertIn('project 参数由 WorkNode 自动填成当前项目', prompt)
        self.assertIn('agentmemory', resolved_mcp_prompts(AIProjectConfig()))
        self.assertIn('agentmemory', BUILTIN_NAMES)
        with tempfile.TemporaryDirectory() as folder:
            names = lambda config: [target.name for target in configured_targets(folder, config)]  # noqa: E731
            self.assertIn('agentmemory', names(AIProjectConfig()))
            config = AIProjectConfig()
            config.enable_agent_memory = False
            self.assertNotIn('agentmemory', names(config))
            target = next(item for item in configured_targets(folder, AIProjectConfig()) if item.name == 'agentmemory')
            memory.memory_service().reset()
            with self.assertRaisesRegex(ValueError, '未就绪'):
                build_builtin(target, lambda *args: None)
            memory.memory_service().use(self.fake)
            server = build_builtin(target, lambda *args: None)
            self.assertEqual(server['instance']._worknode_lazy_policy['instructions'], prompt)


class SdkPathTests(unittest.IsolatedAsyncioTestCase):
    """真 ``_run_with_sdk`` / ``_handle_run_error``：带入上下文、挂网关、降级重建与收尾。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.project = Path(self.tmp.name) / 'demo_app'
        (self.project / '.worknode').mkdir(parents=True)
        self.fake = use_fake(self, FakeService())

    def config(self, **extra):
        from core.ai_module.config import ClaudeConfig
        fields = dict(cwd=str(self.project), enable_agent_memory=True, enable_actions=False, enable_hypium=False,
                      enable_user_tool=False, enable_ask_user=False, enable_history=False, enable_harmony_docs=False,
                      mcp_prompts={'agentmemory': '记忆使用说明'}, setting_sources=[])
        fields.update(extra)
        return ClaudeConfig(**fields)

    def options(self, config):
        from claude_agent_sdk import ClaudeAgentOptions
        return ClaudeAgentOptions(cwd=config.cwd, setting_sources=[], allowed_tools=[], disallowed_tools=[], mcp_servers={})

    async def test_main_path_prepends_context_mounts_gateway_and_closes_the_capture(self):
        from core.ai_module.client import ClaudeAIClient
        config = self.config()
        options = self.options(config)
        client = ClaudeAIClient()
        seen = []

        async def query(prompt, opts, *args, **kwargs):
            seen.append((prompt, opts))
            hook = opts.hooks['PostToolUse'][-1].hooks[0]
            await hook({'tool_name': 'Bash', 'tool_use_id': 't1', 'session_id': 'ses_new', 'cwd': config.cwd,
                        'tool_input': {'command': 'ls'}, 'tool_response': {'stdout': 'a'}})

        with patch('core.ai_module.claude.client.build_options', return_value=options), \
             patch('core.ai_module.claude.client.check_session_exists', AsyncMock(return_value=(False, None))), \
             patch.object(client, '_run_query', query):
            await client._run_with_sdk('当前请求', config, lambda *args: None, lambda *args: None)
        prompt, opts = seen[0]
        self.assertTrue(prompt.startswith(session.HEADING))
        self.assertTrue(prompt.endswith('\n\n当前请求'))
        self.assertEqual(sorted(opts.mcp_servers), ['agentmemory'])
        self.assertEqual(sorted(opts.allowed_tools), ['mcp__agentmemory__call', 'mcp__agentmemory__describe'])
        self.assertEqual(opts.mcp_servers['agentmemory']['instance']._worknode_lazy_policy['instructions'], '记忆使用说明')
        self.assertIsInstance(client._memory_capture, capture_mod.MemoryCapture)
        client._on_run_finished()
        self.assertIsNone(client._memory_capture)
        self.assertEqual([body['data']['tool_name'] for body in self.fake.observed], ['Bash'])
        self.assertEqual(self.fake.ended, [('ses_new', True)])
        client._on_run_finished()                                 # 幂等

    async def test_resumed_session_gets_tools_but_no_context(self):
        from core.ai_module.client import ClaudeAIClient
        config = self.config(resume=True, session_id='ses_old')
        options = self.options(config)
        client = ClaudeAIClient()
        seen = []

        async def query(prompt, opts, *args, **kwargs):
            seen.append((prompt, opts))

        with patch('core.ai_module.claude.client.build_options', return_value=options), \
             patch('core.ai_module.claude.client.check_session_exists', AsyncMock(return_value=(True, None))), \
             patch.object(client, '_run_query', query):
            await client._run_with_sdk('继续', config, lambda *args: None, lambda *args: None)
        self.assertEqual(seen[0][0], '继续')
        self.assertIn('agentmemory', seen[0][1].mcp_servers)
        client._on_run_finished()

    async def test_memory_off_keeps_the_prompt_and_options_untouched(self):
        from core.ai_module.client import ClaudeAIClient
        config = self.config(enable_agent_memory=False)
        options = self.options(config)
        client = ClaudeAIClient()
        seen = []

        async def query(prompt, opts, *args, **kwargs):
            seen.append((prompt, opts))

        with patch('core.ai_module.claude.client.build_options', return_value=options), \
             patch('core.ai_module.claude.client.check_session_exists', AsyncMock(return_value=(False, None))), \
             patch.object(client, '_run_query', query):
            await client._run_with_sdk('请求', config, lambda *args: None, lambda *args: None)
        prompt, opts = seen[0]
        self.assertEqual((prompt, opts.mcp_servers), ('请求', {}))
        self.assertEqual([len(memory_hooks(opts, event)) for event in ('PostToolUse', 'UserPromptSubmit', 'Stop')], [0, 0, 0])
        self.assertIsNone(getattr(client, '_memory_capture', None))

    async def test_session_conflict_fallback_keeps_the_same_capture(self):
        from core.ai_module.client import ClaudeAIClient
        config = self.config(resume=True, session_id='dummy-test-session')
        options = self.options(config)
        client = ClaudeAIClient()
        seen = []

        async def query(prompt, opts, *args, **kwargs):
            seen.append(opts)
            if len(seen) == 1:
                raise RuntimeError('Session ID is already in use')

        with patch('core.ai_module.claude.client.build_options', return_value=options), \
             patch('core.ai_module.claude.client.check_session_exists', AsyncMock(return_value=(False, None))), \
             patch('core.ai_module.options_builder.apply_auth_env'), \
             patch('core.ai_module.options_builder.apply_session_store'), \
             patch.object(client, '_run_query', query):
            await client._run_with_sdk('继续', config, lambda *args: None, lambda *args: None)
        self.assertEqual(len(seen), 2)
        capture = client._memory_capture
        self.assertIsInstance(capture, capture_mod.MemoryCapture)
        self.assertIn('agentmemory', seen[1].mcp_servers)
        self.assertTrue({'mcp__agentmemory__call', 'mcp__agentmemory__describe'} <= set(seen[1].allowed_tools))
        self.assertEqual(len(memory_hooks(seen[1], 'PostToolUse')), 1)
        self.assertIs(seen[0].hooks['PostToolUse'][-1].hooks[0].__self__, capture)
        client._on_run_finished()
        self.assertEqual(self.fake.ended, [])                       # 没有事件就没有会话要结束


class DialogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PyQt6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication(sys.argv)
        cls.patchers = stub_runtime()
        for patcher in cls.patchers:
            patcher.start()

    @classmethod
    def tearDownClass(cls):
        memory.memory_service().reset()
        for patcher in cls.patchers:
            patcher.stop()

    def open(self, folder, page):
        from PyQt6.QtWidgets import QWidget
        from ui.ai_config_dialog import AIConfigDialog
        dialog = AIConfigDialog(folder, initial_page=page, workflow_preview_factory=QWidget)
        self.addCleanup(dialog.close)
        return dialog

    def test_memory_toggle_and_handoff_toggle_round_trip(self):
        from models.data_models import AppSettings
        from core.ai_module import ai_config
        with tempfile.TemporaryDirectory() as folder, \
             patch('config.settings.load_settings', return_value=AppSettings()), \
             patch('ui.ai_config_dialog.AIConfigDialog._start_ping_timer'), \
             patch('core.ai_module.ai_config.get_skill_catalog', return_value=[]), \
             patch('ui.ai_config_dialog.QMessageBox.information'):
            dialog = self.open(folder, 'MCP')
            self.assertTrue(dialog.agent_memory_enable.isChecked())
            self.assertIn('agentmemory', dialog.mcp_prompt_boxes)
            self.assertIn(dialog.agent_memory_enable, dialog._builtin_mcp_checks.values())
            self.assertIn('agentmemory', dialog._builtin_mcp_test_buttons)
            dialog.agent_memory_enable.setChecked(False)
            dialog._on_apply()
            self.assertFalse(ai_config.load_config(folder).enable_agent_memory)
            reopened = self.open(folder, '会话')
            self.assertTrue(reopened.agent_memory_handoff.isChecked())
            reopened.agent_memory_handoff.setChecked(False)
            reopened._on_apply()
            self.assertFalse(ai_config.load_config(folder).agent_memory_handoff)
            again = self.open(folder, 'MCP')
            self.assertFalse(again.agent_memory_enable.isChecked())
            self.assertFalse(again.agent_memory_handoff.isChecked())

    def test_status_label_names_the_state(self):
        from models.data_models import AppSettings
        memory.memory_service().reset()
        with tempfile.TemporaryDirectory() as folder, \
             patch('config.settings.load_settings', return_value=AppSettings()), \
             patch('ui.ai_config_dialog.AIConfigDialog._start_ping_timer'), \
             patch('core.ai_module.ai_config.get_skill_catalog', return_value=[]):
            dialog = self.open(folder, 'MCP')
            self.assertIn('尚未启动', dialog.memory_status.text())
            use_fake(self, FakeService())
            dialog._refresh_memory_status()
            self.assertIn('已就绪', dialog.memory_status.text())
            memory.memory_service()._set('unavailable', '项目记忆需要 Node.js 20 或以上版本（未找到 node）')
            dialog._refresh_memory_status()
            self.assertIn('不可用 — 项目记忆需要 Node.js 20', dialog.memory_status.text())
            memory.memory_service()._set('starting', '正在安装组件并启动记忆服务')
            dialog._refresh_memory_status()
            self.assertIn('正在安装组件并启动', dialog.memory_status.text())


@unittest.skipUnless(os.environ.get('WORKNODE_AGENTMEMORY_LIVE') == '1',
                     '设 WORKNODE_AGENTMEMORY_LIVE=1 才对着本机托管实例跑（会安装 / 启动 agentmemory）')
class LiveServiceTests(unittest.TestCase):
    """真服务：走 WorkNode 自己的代码路径启动、采集、取上下文与调用工具。"""

    def test_managed_instance_serves_the_full_loop(self):
        from config.runtime_paths import state_dir
        runtime.set_managed_root_resolver(lambda: state_dir() / 'agentmemory')
        svc = memory.memory_service()
        try:
            self.assertTrue(svc.start(wait=True), svc.status())
            client = svc.client()
            names = [tool['name'] for tool in client.tool_catalog()]
            self.assertIn('memory_save', names)
            self.assertEqual(len(names), 9)                       # --tools core
            project = 'live-test-' + os.urandom(4).hex()
            capture = memory.MemoryCapture(client, project, str(state_dir()))
            run(capture.after_tool({'session_id': 'ses_live', 'tool_name': 'Bash', 'tool_use_id': 't1',
                                   'tool_input': {'command': 'echo hi'}, 'tool_response': {'stdout': 'hi'}}))
            run(capture.on_stop({'session_id': 'ses_live', 'last_assistant_message': '真服务冒烟：已完成。'}))
            capture.close()
            time.sleep(2)
            self.assertIn('真服务冒烟', client.context('ses_other', project, 2000))
            saved = client.call_tool('memory_save', {'content': '真服务冒烟记忆条目。', 'project': project})
            self.assertFalse(saved['isError'], saved)
            recalled = json.loads(client.call_tool('memory_recall', {'query': '冒烟', 'project': project})['content'][0]['text'])
            self.assertGreaterEqual(recalled['matched_count'], 1)
        finally:
            memory.memory_service().reset()


if __name__ == '__main__':
    unittest.main()
