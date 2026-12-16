"""web 围栏插件：围栏 → 请求规格 → 渲染 → 预览内发送 → 响应排版。

围栏语法、渲染和排版是纯逻辑；发送用本机回环上的临时 HTTP 服务验证（不访问外网），
执行器走真实的 PreviewCommandRunner / PreviewExecutionResults。
"""
import json
import os
import tempfile
import threading
import time
import unittest
from contextlib import contextmanager
from dataclasses import replace
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from core.md_plugins import PluginContext, render_markdown  # noqa: E402
from core.md_plugins.exec_fences import extract_exec_fences  # noqa: E402
from core.md_plugins.prompt_context import task_prose  # noqa: E402
from core.md_plugins.scenarios import scenarios_for  # noqa: E402
from core.md_plugins.templates import template_for  # noqa: E402
from core.md_plugins.web import (  # noqa: E402
    CELL_WIDTH, EXECUTOR, PARAMS, WebRequest, WebResponse, address_scheme, describe_auth_headers, human_size,
    is_binary_type, looks_binary, parse_web, render_body, render_table, render_values, select_json, sniff_format,
)
from ui.preview_exec import PreviewCommandRunner  # noqa: E402
from ui.preview_exec_results import PreviewExecutionResults  # noqa: E402
from ui.preview_web import EXECUTOR as WEB_EXECUTOR  # noqa: E402
from ui.preview_web import execute_web, save_response_body  # noqa: E402

DEVICE = '192.168.1.10:8080/api/status'
STATUS_JSON = {'code': 0, 'data': {'device': 'camera', 'online': True},
               'list': [{'name': '摄像头', 'status': '在线'}, {'name': '门磁', 'status': '离线'}], 'total': 2}
SCOPE = ('project', 'schedule.md', 'step')


def fence(args='', body=''):
    head = f'```web {args}' if args else '```web'
    return f'{head}\n{body}\n```' if body else f'{head}\n```'


def render(md):
    ctx = PluginContext(project_path='.', code_blocks=[])
    return render_markdown(md, ctx), ctx


def web_blocks():
    """一份带 POST 请求体的 web 围栏渲染后登记进 code_blocks 的条目。"""
    return render(fence('{ address: "a.b", method: POST }', '{"a": 1}'))[1].code_blocks


def fake_job(payload, command=''):
    """runner 作业对象的替身：只带执行器用得到的字段（字段清单同 preview_exec._ExecJob）。"""
    return SimpleNamespace(job_id='job-x', terminal_key=EXECUTOR, command=command, payload=payload, label='',
                           interrupt=None, cancelled=threading.Event(), status_text='', subject='', command_label='命令')


def run_job(runner, key, command, payload=None):
    """受理一个作业并跑到结束；按发出顺序收集 outcome / output / finished 三类信号。"""
    from PyQt6.QtCore import Qt
    done, events = threading.Event(), []
    runner.job_outcome.connect(lambda j, s: events.append(('outcome', j, s)), Qt.ConnectionType.DirectConnection)
    runner.job_output.connect(lambda j, t: events.append(('output', j, t)), Qt.ConnectionType.DirectConnection)
    runner.job_finished.connect(lambda j, c, p: (events.append(('finished', j, c, p)), done.set()),
                                Qt.ConnectionType.DirectConnection)
    job_id = runner.run(key, command, payload)
    assert job_id and done.wait(10), '作业没有结束'
    return job_id, events


def must_not_spawn(*args, **kwargs):
    raise AssertionError('这些作业不该去拉终端')


@contextmanager
def local_server():
    """本机回环上的临时 HTTP 服务：几种响应形态 + 记录收到的请求。"""
    seen = []

    class Handler(BaseHTTPRequestHandler):
        protocol_version = 'HTTP/1.1'

        def log_message(self, *args):
            pass

        def handle_one_request(self):
            try:                      # 客户端用完就关连接、停止时半途断开：都是预期内的，不往测试输出里刷栈
                super().handle_one_request()
            except (ConnectionError, TimeoutError):
                self.close_connection = True

        def reply(self, status, kind, payload, extra=()):
            self.send_response(status)
            self.send_header('Content-Type', kind)
            self.send_header('Content-Length', str(len(payload)))
            for name, value in extra:
                self.send_header(name, value)
            self.end_headers()
            self.wfile.write(payload)

        def do_GET(self):
            seen.append((self.command, self.path, self.headers.get('X-Token')))
            routes = {
                '/api/status': lambda: self.reply(200, 'application/json; charset=utf-8', json.dumps(STATUS_JSON, ensure_ascii=False).encode(),
                                                   [('Set-Cookie', 'sid=secret-123')]),
                '/api/csv': lambda: self.reply(200, 'text/csv', '名称,状态\n摄像头,在线\n'.encode()),
                '/api/text': lambda: self.reply(200, 'text/plain; charset=utf-8', '纯文本响应'.encode()),
                '/api/binary': lambda: self.reply(200, 'image/png', bytes(range(256)) * 8),
                '/api/big': lambda: self.reply(200, 'text/plain', b'x' * 200_000),
                '/api/redirect': lambda: self.reply(302, 'text/plain', b'', [('Location', '/api/status')]),
                '/api/notfound': lambda: self.reply(404, 'text/plain', b'no such thing'),
                '/api/unauthorized': lambda: self.reply(401, 'application/json',
                                                         b'{"message": "401 Unauthorized, invalid token"}'),
            }
            routes.get(self.path, lambda: self.reply(500, 'text/plain', b'unexpected'))()

        def do_POST(self):
            seen.append((self.command, self.path, self.headers.get('X-Token')))
            length = int(self.headers.get('Content-Length') or 0)
            answer = {'method': 'POST', 'type': self.headers.get('Content-Type'), 'token': self.headers.get('X-Token'),
                      'body': self.rfile.read(length).decode('utf-8')}
            self.reply(200, 'application/json', json.dumps(answer, ensure_ascii=False).encode())

    class SlowHandler(Handler):
        def do_GET(self):
            if self.path == '/api/slow':
                seen.append((self.command, self.path, None))
                time.sleep(3)
                self.reply(200, 'application/json', b'{"slow": true}')
                return
            super().do_GET()

    server = ThreadingHTTPServer(('127.0.0.1', 0), SlowHandler)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield f'http://127.0.0.1:{server.server_address[1]}', seen
    finally:
        server.shutdown()
        server.server_close()


# ---------------------------------------------------------------- 围栏 → 请求规格


class ParseTests(unittest.TestCase):
    def test_defaults_and_address_forms(self):
        request = parse_web('', {'address': DEVICE})
        self.assertEqual((request.protocol, request.method, request.url), ('http', 'GET', 'http://' + DEVICE))
        self.assertEqual((request.timeout, request.verify, request.redirects, request.proxy), (30.0, True, True, False))
        self.assertEqual((request.format, request.select, request.headers, request.fields), ('auto', '', (), ()))
        self.assertEqual(request.label, f'HTTP GET — {DEVICE}')
        self.assertEqual(parse_web('', {'address': 'localhost:8080/x'}).url, 'http://localhost:8080/x',
                         '字母开头的主机名:端口不能被当成协议')
        self.assertEqual(parse_web('', {'address': '[::1]:8080/x'}).url, 'http://[::1]:8080/x')
        https = parse_web('', {'address': 'https://example.com/a/b?x=1#frag'})
        self.assertEqual((https.protocol, https.url), ('https', 'https://example.com/a/b?x=1#frag'))
        self.assertEqual(parse_web('', {'address': 'a.b/c', 'protocol': 'HTTPS', 'method': 'post', 'name': '查询'}).method, 'POST')

    def test_body_keeps_inner_formatting_and_loses_edge_blank_lines(self):
        self.assertEqual(parse_web('\n\n{"a": 1,\n "b": 2}\n\n\n', {'address': 'a.b'}).body, '{"a": 1,\n "b": 2}')
        self.assertEqual(parse_web('a\r\nb', {'address': 'a.b'}).body, 'a\nb')

    def test_headers_timeout_and_flags(self):
        request = parse_web('', {'address': 'a.b', 'headers': ['Content-Type: application/json', 'X-A: 1', 'X-A: 2'],
                                 'timeout': '5', 'verify': False, 'redirects': False, 'proxy': True})
        self.assertEqual(request.headers, (('Content-Type', 'application/json'), ('X-A', '1'), ('X-A', '2')),
                         '同名请求头都保留')
        self.assertEqual((request.timeout, request.verify, request.redirects, request.proxy), (5.0, False, False, True))
        self.assertEqual(parse_web('', {'address': 'a.b', 'headers': 'X-Solo: yes'}).headers, (('X-Solo', 'yes'),),
                         '单个字符串也算一个请求头')
        self.assertEqual(parse_web('', {'address': 'a.b', 'timeout': ''}).timeout, 30.0)

    def test_errors_name_the_problem(self):
        cases = {
            'mqtt 暂未实现': ({'address': 'broker:1883', 'protocol': 'mqtt'}, '协议 mqtt 暂未实现'),
            'ftp 未知协议': ({'address': 'ftp://x/y'}, '未知协议：ftp'),
            '缺 address': ({'method': 'GET'}, 'web 围栏需要 address'),
            '未知参数': ({'address': 'a.b', 'adress': 'x'}, '未知参数：adress'),
            'protocol 与地址不一致': ({'address': 'http://a.b', 'protocol': 'https'}, '两者要一致'),
            '地址没有主机': ({'address': 'http:///x'}, '不像地址'),
            '端口无效': ({'address': 'a.b:99999'}, '端口无效'),
            'method 无效': ({'address': 'a.b', 'method': 'FETCH'}, 'method 无效：FETCH'),
            '请求头缺冒号': ({'address': 'a.b', 'headers': ['Content-Type']}, '请求头 要写成「名称: 值」'),
            'timeout 不是数': ({'address': 'a.b', 'timeout': 'soon'}, 'timeout 要是秒数'),
            'timeout 超上限': ({'address': 'a.b', 'timeout': '9999'}, 'timeout 要在'),
            'verify 不是布尔': ({'address': 'a.b', 'verify': 'no'}, 'verify 要写 true 或 false'),
            'format 无效': ({'address': 'a.b', 'format': 'xml'}, 'format 无效：xml'),
            'select 不是 JSONPath': ({'address': 'a.b', 'select': '$.a..['}, 'select：JSONPath 无效'),
            'fields 缺冒号': ({'address': 'a.b', 'fields': ['名称']}, 'fields 要写成「名称: 值」'),
            'fields 缺路径': ({'address': 'a.b', 'fields': ['名称: ']}, 'fields 要写成「列名: JSONPath」'),
            'fields 路径无效': ({'address': 'a.b', 'fields': ['名称: [']}, 'fields 的「名称」'),
            '占位符没换（尖括号）': ({'address': 'a.b', 'headers': ['Authorization: Bearer <令牌>']},
                                 r'请求头 Authorization 的值两头包着一层尖括号（< >）：这是示例里占位符的写法'),
            '令牌外面的尖括号没去': ({'address': 'a.b', 'headers': ['X-Token: <abc123>']},
                                 '请求头 X-Token 的值两头包着一层尖括号'),
            '令牌带着引号': ({'address': 'a.b', 'headers': ['Authorization: Bearer "abc123"']},
                           "请求头 Authorization 的值两头包着一层引号"),
            'cell_width 不是整数': ({'address': 'a.b', 'cell_width': 'wide'}, 'cell_width 要是 0 或正整数：wide'),
            'cell_width 是负数': ({'address': 'a.b', 'cell_width': -1}, 'cell_width 要是 0 或正整数：-1'),
            'output 是盘符路径': ({'address': 'a.b', 'output': 'E:/tmp/x.json'}, 'output 要是项目内的相对路径'),
            'output 以斜杠开头': ({'address': 'a.b', 'output': '/tmp/x.json'}, 'output 要是项目内的相对路径'),
            'output 往上逃': ({'address': 'a.b', 'output': '.worknode/../x.json'}, 'output 要是项目内的相对路径'),
            'layout 无效': ({'address': 'a.b', 'fields': ['a: $.a'], 'layout': 'cards'}, 'layout 无效：cards'),
            'layout 没配输出字段': ({'address': 'a.b', 'layout': 'list'}, 'layout / template 要和 fields'),
            'template 没配输出字段': ({'address': 'a.b', 'template': '- 固定文字'}, 'layout / template 要和 fields'),
            'custom 没写 template': ({'address': 'a.b', 'fields': ['a: $.a'], 'layout': 'custom'}, '时要写 template'),
            'template 的占位符不是标签': ({'address': 'a.b', 'fields': ['a: $.a'], 'template': '{{b}}'},
                                   r'\{\{b\}\} 不是 fields 里定义的标签'),
            '逐条又写了 template': ({'address': 'a.b', 'fields': ['a: $.a'], 'layout': 'list', 'template': '- {{a}}'},
                                '就不用再写 template'),
        }
        for label, (args, message) in cases.items():
            with self.subTest(case=label), self.assertRaisesRegex(ValueError, message):
                parse_web('', args)
        # 不涉及认证的请求头里的尖括号 / 引号是合法写法；认证值里带引号的参数（Digest）也不算「被引号包住」
        request = parse_web('', {'address': 'a.b', 'headers': [
            'From: "Name" <a@b.c>', 'Referer: https://x/<id>', 'Cookie: sid=<abc>; theme=dark',
            'Authorization: Digest username="alice", realm="r", nonce="n"', 'Authorization: Bearer abc123']})
        self.assertEqual(len(request.headers), 5)
        self.assertEqual(set(PARAMS), set(WebRequest.__dataclass_fields__) - {'url', 'body'},
                         '参数表与请求规格的字段一一对应（url 由 address 和 protocol 推出来，body 是围栏正文）')

    def test_payload_round_trip(self):
        request = parse_web('{"a": 1}', {'address': DEVICE, 'method': 'POST', 'select': '$.a',
                                         'fields': ['名称: $.list[*].name']})
        self.assertEqual(WebRequest.from_payload(request.payload()), request)
        edited = WebRequest.from_payload(request.payload(), body='{"a": 2}')
        self.assertEqual((edited.body, edited.method, edited.select), ('{"a": 2}', 'POST', '$.a'))
        self.assertEqual(json.loads(json.dumps(request.payload()))['fields'], [['名称', '$.list[*].name']])


# ---------------------------------------------------------------- 渲染


class RenderTests(unittest.TestCase):
    def test_block_html_and_registered_payload(self):
        md = fence('{ protocol: https, method: POST, address: "https://example.com/api?q=1", '
                   'headers: ["X-Token: abc"], select: "$.data", verify: false, name: "查询<1>" }', '{"a": 1}')
        html, ctx = render(md)
        self.assertIn('collapsible-code-block web-block', html)
        self.assertIn('onclick="event.stopPropagation(); onExecClicked(0, \'web\')"', html)
        self.assertIn('<code id="code-0" class="language-json" contenteditable="plaintext-only"', html)
        self.assertIn('{&quot;a&quot;: 1}</code>', html, '请求体转义后放进可编辑区')
        self.assertIn('HTTP POST — https://example.com/api?q=1 · 查询&lt;1&gt;</span>', html)
        for expected in ('<span class="web-meta-key">请求头</span><pre class="web-meta-value">X-Token: abc</pre>',
                         '只取 $.data</pre>', '不校验证书，跟随跳转</pre>'):
            with self.subTest(expected=expected):
                self.assertIn(expected, html)
        self.assertEqual(len(ctx.code_blocks), 1)
        block = ctx.code_blocks[0]
        self.assertEqual((block['code'], block['terminal'], block['lang']), ('{"a": 1}', EXECUTOR, 'web'))
        self.assertEqual(block['payload']['label'], '围栏 · HTTP POST')
        self.assertEqual(WebRequest.from_payload(block['payload']['request']), parse_web('{"a": 1}', {
            'protocol': 'https', 'method': 'POST', 'address': 'https://example.com/api?q=1',
            'headers': ['X-Token: abc'], 'select': '$.data', 'verify': False, 'name': '查询<1>'}))

    def test_empty_body_and_plain_get(self):
        html, ctx = render(fence(f'{{ address: "{DEVICE}", format: json, proxy: true }}'))
        self.assertRegex(html, r'<code id="code-0" class="language-text"[^>]*></code>')
        self.assertIn(f'HTTP GET — {DEVICE}</span>', html)
        self.assertIn('按 JSON</pre>', html)
        self.assertIn('跟随跳转，走系统代理</pre>', html)
        self.assertNotIn('web-meta-key">请求头', html)
        self.assertEqual(ctx.code_blocks[0]['code'], '')

    def test_syntax_error_is_a_red_block_and_registers_nothing(self):
        html, ctx = render('段落\n\n' + fence('{ protocol: mqtt, address: "broker:1883" }') + '\n\n后面')
        self.assertIn('plugin-syntax-error', html)
        self.assertIn('<strong>围栏插件语法错误：web</strong>', html)
        self.assertIn('协议 mqtt 暂未实现：目前支持 http / https', html)
        self.assertIn('<p>后面</p>', html, '其余正文照常渲染')
        self.assertEqual(ctx.code_blocks, [])

    def test_brackets_left_around_the_token_are_a_red_block(self):
        """真机（2026-12-04）：示例写的是 Bearer <令牌>，换成真实令牌时只换了里面的字、尖括号没去。"""
        user_fence = ('```web { protocol: https, method: GET, address: "https://api.gitcode.com/x/y?per_page=100&page=1", '
                      'headers: ["Authorization: Bearer <demo-token-0001>"], format: json, '
                      'fields: ["评论人: $[*].user.name"], name: "PR 评论" }\n```')
        html, ctx = render(user_fence)
        self.assertIn('plugin-syntax-error', html)
        self.assertIn('请求头 Authorization 的值两头包着一层尖括号（&lt; &gt;）', html)
        self.assertEqual(ctx.code_blocks, [], '判参数有误：块里不登记请求，没有 ▶ 可点')
        html, ctx = render(user_fence.replace('<demo-token-0001>', 'demo-token-0001'))
        self.assertIn('web-block', html)
        self.assertEqual([block['terminal'] for block in ctx.code_blocks], [EXECUTOR])

    def test_web_fence_is_not_a_command_and_stays_local(self):
        md = fence('{ address: "a.b" }') + '\n\n```wsl\necho hi\n```\n'
        self.assertEqual(extract_exec_fences(md), [('wsl', 'echo hi')], 'web 围栏不是终端命令')
        self.assertEqual(task_prose(fence('{ address: "a.b" }', 'secret')), '', '插件正文不进 AI 的共享正文')

    def test_template_scenarios_and_insert_dialog(self):
        self.assertIn('web-block', render(template_for('web').fence)[0])
        scenarios = scenarios_for('web')
        self.assertGreaterEqual(len(scenarios), 3)
        for scenario in scenarios:
            with self.subTest(title=scenario.title):
                self.assertIn('web-block', render(scenario.md)[0])
        from ui.components.plugin_insert_dialog import PLUGIN_FORMS, build_fence
        self.assertEqual(PLUGIN_FORMS['web'][2].key, 'address')
        text, anchor = build_fence('web', {
            'protocol': 'https', 'method': 'POST', 'address': 'example.com/api', 'headers': 'X-A: 1\nX-B: 2',
            'body': '{"a": 1}', 'format': 'json', 'select': '$.a', 'fields': '名称: $.a', 'name': '测试'})
        self.assertEqual((anchor, text.count('```web {')), ('', 1))
        self.assertEqual(text, '```web { protocol: https, method: POST, address: example.com/api, '
                               'headers: ["X-A: 1", "X-B: 2"], fields: ["名称: $.a"], format: json, select: $.a, name: 测试 }\n'
                               '{"a": 1}\n```')
        html, ctx = render(text)
        self.assertIn('web-block', html)
        request = WebRequest.from_payload(ctx.code_blocks[0]['payload']['request'])
        self.assertEqual((request.url, request.method), ('https://example.com/api', 'POST'))
        self.assertEqual((request.headers, request.format, request.select, request.fields, request.name),
                         ((('X-A', '1'), ('X-B', '2')), 'json', '$.a', (('名称', '$.a'),), '测试'))
        nested = build_fence('web', {'address': 'a.b', 'body': '```bash\necho hi\n```'})
        self.assertTrue(nested[0].startswith('````web { address: a.b }'), '请求体里有围栏时外层多一个反引号')
        self.assertEqual((build_fence('web', {'address': ''}), build_fence('web', {'address': 'a.b', 'select': '$..['})),
                         (('', ''), ('', '')))


# ---------------------------------------------------------------- 响应排版


class FormatTests(unittest.TestCase):
    PLAIN = parse_web('', {'address': 'a.b'})

    @staticmethod
    def response(text, kind='application/json', status=200, **more):
        return WebResponse(status, 'OK', (), kind, text, len(text.encode()), 0.3, **more)

    def test_json_text_csv_and_the_notes(self):
        render = lambda r: render_body(self.PLAIN, r)  # noqa: E731
        self.assertEqual(render(self.response('{"b": 1, "a": [1, 2]}')), '{\n  "b": 1,\n  "a": [\n    1,\n    2\n  ]\n}')
        self.assertEqual(render(self.response('名称,状态\n摄像头,在线\n', 'text/csv')),
                         '名称    状态\n' + '-' * 12 + '\n摄像头  在线')
        self.assertEqual(render(self.response('纯文本', 'text/plain')), '纯文本')
        self.assertEqual(render(self.response('', 'application/json')), '（空响应体）')
        self.assertEqual(render(self.response('\x00\x01\x02' * 10, 'application/octet-stream', binary=True)),
                         '（二进制内容：30 B，类型 application/octet-stream，不显示）')
        self.assertEqual(render(self.response('abc', 'text/plain', truncated=True)), '响应体超过 3 B，只读取了前面一部分\nabc')
        self.assertEqual(render(self.response('<html>oops</html>')),
                         '（响应体不是合法 JSON，按原文显示）\n<html>oops</html>')
        forced = parse_web('', {'address': 'a.b', 'format': 'text'})
        self.assertEqual(render_body(forced, self.response('{"a": 1}')), '{"a": 1}')

    def test_select_and_fields(self):
        response = self.response(json.dumps(STATUS_JSON, ensure_ascii=False))
        pick = lambda **args: render_body(parse_web('', dict(address='a.b', **args)), response)  # noqa: E731
        self.assertEqual(pick(select='$.data'), '{\n  "device": "camera",\n  "online": true\n}')
        self.assertEqual(pick(select='list[*]'), 'name    status\n' + '-' * 14 + '\n摄像头  在线\n门磁    离线',
                         '省略 $. 前缀也认')
        self.assertEqual(pick(select='$.list[*].name'), '摄像头\n门磁')
        self.assertEqual(pick(select='$.list[?(@.status == "在线")].name'), '摄像头')
        self.assertEqual(pick(select='$.missing'), '（没有匹配的数据）')
        self.assertEqual(pick(fields=['名称: $.list[*].name', '总数: $.total', '缺失: $.none']),
                         '名称    总数  缺失\n' + '-' * 18 + '\n摄像头  2\n门磁    2\n列「缺失」没有取到值',
                         '只命中一值的列在每行重复，没有取到值的列说明')
        self.assertEqual(render_body(parse_web('', {'address': 'a.b', 'fields': ['a: $.a']}), self.response('{}')),
                         '（没有匹配的数据）\n列「a」没有取到值')
        self.assertEqual(render_values([{'a': 1}]), '{\n  "a": 1\n}', '单个值原样显示')
        self.assertEqual(render_values([{'a': 1, 'b': 2}, {'b': 3}]), 'a  b\n' + '-' * 4 + '\n1  2\n   3')
        self.assertEqual(select_json({'a': {'b': [1, 2]}}, '$.a.b[*]'), [1, 2])

    def test_error_response_shows_the_servers_message(self):
        """非 2xx：响应体是接口对这次请求的说明，原样给出——select / fields 不作用于它。

        真机：带错令牌请求 PR 评论（配了表格列）得到 401，结果里只剩「（没有匹配的数据）」
        和几句「列…没有取到值」，接口说的「invalid token」一个字都看不到。
        """
        body = json.dumps({'message': '401 Unauthorized, invalid token', 'docs_url': 'https://example.com/docs'})
        note = '（接口返回的是错误：响应体原样显示，不按 select / fields 取值）'
        hint = ('提示：检查请求头里的认证信息：令牌 / 账号有没有写对、有没有过期（常见写法「Authorization: Bearer 令牌」）\n'
                '本次请求的认证头：没有带认证相关的请求头')
        denied = WebResponse(401, 'Unauthorized', (), 'application/json', body, len(body.encode()), 0.25)
        pick = lambda **args: render_body(parse_web('', dict(address='a.b', **args)), denied)  # noqa: E731
        shown = f'{note}\n{{\n  "message": "401 Unauthorized, invalid token",\n  "docs_url": "https://example.com/docs"\n}}\n{hint}'
        self.assertEqual(pick(), shown)
        self.assertEqual(pick(select='$.data'), shown, 'select 不作用于错误响应')
        self.assertEqual(pick(fields=['评论人: $[*].user.name', '内容: $[*].body']), shown, 'fields 不作用于错误响应')
        self.assertNotIn('没有匹配的数据', pick(fields=['a: $.a']))
        self.assertEqual(pick(format='text'), f'{note}\n{body}\n{hint}', '显式 format: text 仍按原文')
        forced_csv = parse_web('', {'address': 'a.b', 'format': 'csv', 'fields': ['a: $.a']})
        self.assertEqual(render_body(forced_csv, denied), shown, 'csv 表格不拿来排一段错误说明')
        self.assertTrue(denied.render(parse_web('', {'address': 'a.b', 'fields': ['a: $.a']})).endswith(shown))
        missing = WebResponse(404, 'Not Found', (), 'text/plain', 'no such thing', 13, 0.4)
        self.assertEqual(render_body(self.PLAIN, missing),
                         f'{note}\nno such thing\n提示：检查地址里的路径和资源是否存在；有些接口对无权访问的资源也返回 404')
        broken = WebResponse(500, 'Internal Server Error', (), 'application/json', '{"error": "boom"}', 16, 0.1)
        self.assertEqual(render_body(self.PLAIN, broken), f'{note}\n{{\n  "error": "boom"\n}}',
                         '没有列到提示的状态码只给响应体')
        forbidden = WebResponse(403, 'Forbidden', (), 'text/plain', 'forbidden', 9, 0.1)
        self.assertIn('提示：认证信息被认了，但没有权限', render_body(self.PLAIN, forbidden))
        self.assertEqual(render_body(self.PLAIN, WebResponse(302, 'Found', (), '', '', 0, 0.01)), '（空响应体）')
        self.assertEqual(render_body(self.PLAIN, WebResponse(502, 'Bad Gateway', (), '', '<html>down</html>', 17, 0.01)),
                         f'{note}\n<html>down</html>', '没有 Content-Type 的错误响应按原文')
        # 认证被拒：结果里带出这次请求的认证头写法（不给值本身）；响应体是空的一样给
        wrong = parse_web('', {'address': 'a.b', 'headers': ['Authorization: token abc123']})
        bare = WebResponse(401, 'Unauthorized', (), '', '', 0, 0.01)
        self.assertEqual(render_body(wrong, bare), '（空响应体）\n' + hint.split('\n')[0]
                         + '\n本次请求的认证头：Authorization: token <6 字符>')
        self.assertEqual(render_body(wrong, self.response('{"message": "no"}', status=401)).splitlines()[-1],
                         '本次请求的认证头：Authorization: token <6 字符>')

    def test_auth_header_shape_and_address_scheme(self):
        """认证头的写法只给请求头名、关键字、长度——值本身不进结果（结果会落日志）。"""
        base = parse_web('', {'address': 'a.b'})
        # 带引号 / 尖括号的凭证现在 parse_web 就拦下了（见 ParseTests）；这里直接构造请求，只为验证排版
        shape = lambda *headers: describe_auth_headers(  # noqa: E731
            replace(base, headers=tuple(tuple(item.split(': ', 1)) for item in headers)))
        self.assertEqual(shape('Authorization: Bearer abc123', 'X-Token: t1', 'Content-Type: application/json'),
                         'Authorization: Bearer <6 字符>；X-Token: <2 字符>', '不涉及认证的请求头不提')
        self.assertEqual(shape('Authorization: token abc123'), 'Authorization: token <6 字符>')
        self.assertEqual(shape('Authorization: Basic dXNlcjpwYXNz'), 'Authorization: Basic <12 字符>')
        self.assertEqual(shape('Authorization: abc123'), 'Authorization: <6 字符>', '没写关键字的只给长度')
        long_first = 'q7_zX9wQ4kL2mN8pR5sT'
        self.assertEqual(shape(f'Authorization: {long_first} extra'), f'Authorization: <{len(long_first) + 6} 字符>',
                         '第一段不像关键字（太长 / 带数字）就不当关键字输出')
        self.assertEqual(shape('Authorization: Bearer "abc123"'), 'Authorization: Bearer <8 字符，两头带着引号>')
        self.assertEqual(shape("Authorization: 'abc123'"), 'Authorization: <8 字符，两头带着引号>')
        self.assertEqual(shape('Authorization: Bearer <abc123>'), 'Authorization: Bearer <8 字符，两头带着尖括号>')
        self.assertEqual(shape('Cookie: sid=secret-123'), f'Cookie: <{len("sid=secret-123")} 字符>')
        self.assertEqual(shape(), '没有带认证相关的请求头')
        # 地址开头写的协议：引导表单的「协议」下拉靠它跟地址走
        self.assertEqual([address_scheme(value) for value in
                          ('https://a.b/x', 'HTTP://1.2.3.4:8080/status', '  https://a.b ', '192.168.1.10:8080/api',
                           'mqtt://broker/x', '', None)],
                         ['https', 'http', 'https', '', 'mqtt', '', ''])

    def test_status_line_exit_code_headers_and_clipping(self):
        response = WebResponse(200, 'OK', (('Content-Type', 'application/json'), ('Set-Cookie', 'sid=1'),
                                           ('X-Api-Key', 'k'), ('Authorization', 'Bearer t'), ('Cache-Control', 'no-cache')),
                               'application/json', '{"a": 1}', 7, 0.312)
        text = response.render(self.PLAIN)
        self.assertEqual(text.splitlines()[:4], ['HTTP 200 OK · 0.31 秒 · 7 B · application/json', '响应头:',
                                                 '  Content-Type: application/json', '  Set-Cookie: ****'])
        self.assertIn('  X-Api-Key: ****\n  Authorization: ****\n  Cache-Control: no-cache', text, '令牌、口令打码，其余照常')
        self.assertTrue(text.endswith('\n\n{\n  "a": 1\n}'), text)
        self.assertEqual((response.status_text(), response.exit_code()), ('✅ HTTP 200 OK · 0.31 秒', 0))
        moved = WebResponse(302, 'Found', (), '', '', 0, 0.01)
        self.assertEqual((moved.status_text(), moved.exit_code()), ('⚠️ HTTP 302 Found · 0.01 秒', 1))
        missing = WebResponse(404, 'Not Found', (), 'text/plain', 'nope', 4, 0.5)
        self.assertEqual((missing.status_text(), missing.exit_code()), ('❌ HTTP 404 Not Found · 0.50 秒', 1))
        with patch('core.md_plugins.web.MAX_BODY_CHARS', 50):
            clipped = self.response('x' * 80, 'text/plain').render(self.PLAIN)
        self.assertTrue(clipped.endswith('x' * 50 + '\n…（共 80 字符，只显示前 50 个；'
                                            '要完整的内容，在参数区加 output: "文件路径" 把响应体另存成文件）'), clipped)

    def test_layout_list_and_custom_template(self):
        """输出配置：同一组输出字段可以排成表格 / 逐条 / 自定义条目模板（``{{标签}}`` 引用字段）。"""
        data = {'list': [{'name': '摄像头', 'status': '在线', 'note': '第一行\n第二行'},
                         {'name': '门磁', 'status': '离线', 'note': ''}], 'total': 2}
        response = self.response(json.dumps(data, ensure_ascii=False))
        fields = ['名称: $.list[*].name', '状态: $.list[*].status', '备注: $.list[*].note', '总数: $.total', '缺失: $.none']
        pick = lambda **args: render_body(parse_web('', dict(address='a.b', fields=fields, **args)), response)  # noqa: E731
        # 逐条：一条记录一个条目，每个字段一行「标签: 值」，不截断；多行值的续行对齐到值的那一列
        self.assertEqual(pick(layout='list'), '\n'.join([
            '- 名称: 摄像头', '  状态: 在线', '  备注: 第一行', '        第二行', '  总数: 2', '  缺失: ',
            '- 名称: 门磁', '  状态: 离线', '  备注: ', '  总数: 2', '  缺失: ',
            '列「缺失」没有取到值']))
        # 自定义：一行模板；占位符两边可以带空格；没取到值的字段留空
        self.assertEqual(pick(layout='custom', template='- {{ 名称 }}（{{状态}}）: {{备注}}'),
                         '- 摄像头（在线）: 第一行\n第二行\n- 门磁（离线）: \n列「缺失」没有取到值')
        # 多行模板写成列表（每项一行）；只写 template 不写 layout 也按自定义；空行不计
        self.assertEqual(pick(template=['### {{名称}}（{{状态}}）', '{{备注}}', '']),
                         '### 摄像头（在线）\n第一行\n第二行\n### 门磁（离线）\n\n列「缺失」没有取到值')
        # 模板行首的缩进原样保留（Markdown 的续行靠缩进）
        self.assertEqual(pick(template=['- {{名称}}', '  {{备注}}']),
                         '- 摄像头\n  第一行\n第二行\n- 门磁\n  \n列「缺失」没有取到值')
        # 请求块把版式写在「解析」行；表格单元宽度的说明只对表格版式有意义
        html, ctx = render(fence('{ address: "a.b", fields: ["名称: $.a"], layout: list, cell_width: 0 }'))
        self.assertIn('逐条显示（名称）', html)
        self.assertNotIn('表格单元', html, '逐条不截断，不存在单元宽度')
        html, ctx = render(fence('{ address: "a.b", fields: ["名称: $.a"], template: ["- {{名称}}"] }'))
        self.assertIn('自定义显示（名称）', html)
        html, _ = render(fence('{ address: "a.b", fields: ["名称: $.a"] }'))
        self.assertIn('表格显示（名称）', html)
        request = WebRequest.from_payload(ctx.code_blocks[0]['payload']['request'])
        self.assertEqual((request.layout, request.template), ('custom', ('- {{名称}}',)), '请求规格带着版式和模板')
        listed = parse_web('', {'address': DEVICE, 'fields': fields, 'layout': 'list', 'template': []})
        self.assertEqual((listed.layout, listed.template), ('list', ()))
        self.assertEqual(WebRequest.from_payload(listed.payload()), listed)

    def test_cell_width_and_output_control_large_content(self):
        """内容多的两个开关：cell_width（表格单元最宽多少列，0 = 不截断）、output（完整响应体另存成文件）。"""
        long_note = 'x' * 80
        response = self.response(json.dumps({'list': [{'name': '摄像头', 'note': long_note}], 'total': 1}))
        pick = lambda **args: render_body(parse_web('', dict(address='a.b', **args)), response)  # noqa: E731
        fields = ['名称: $.list[*].name', '备注: $.list[*].note']
        default = pick(fields=fields)
        self.assertTrue(default.endswith('摄像头  ' + 'x' * 39 + '…'), '默认单元最宽 40 列，超出截断加 …')
        full = '名称    备注\n' + '-' * (6 + 2 + 80) + '\n摄像头  ' + long_note   # 首列按「摄像头」撑到 6 列
        self.assertEqual(pick(fields=fields, cell_width=0), full, 'cell_width: 0 = 不截断，表格按最长单元撑宽')
        self.assertEqual(pick(fields=fields, cell_width=100), full)
        self.assertEqual(pick(fields=fields, cell_width='80'), full, '数字写成字符串也行')
        self.assertTrue(pick(fields=fields, cell_width=60).endswith('x' * 59 + '…'))
        two = self.response(json.dumps({'list': [{'name': '摄像头', 'note': long_note}, {'name': '门磁', 'note': '离线'}]}))
        pick_many = lambda **args: render_body(parse_web('', dict(address='a.b', **args)), two)  # noqa: E731
        self.assertTrue(pick_many(select='$.list[*]', cell_width=0).endswith('离线'), 'select 出的字典列表同样生效')
        self.assertTrue(pick_many(select='$.list[*]').splitlines()[-2].endswith('x' * 39 + '…'))
        csv_text = '名称,备注\n摄像头,' + long_note + '\n'
        self.assertEqual(render_body(parse_web('', {'address': 'a.b', 'cell_width': 0}),
                                     self.response(csv_text, 'text/csv')).splitlines()[-1], '摄像头  ' + long_note)
        self.assertEqual(render_table(['A'], [['x' * 80]], 0), 'A\n' + '-' * 80 + '\n' + 'x' * 80)
        self.assertEqual(render_table(['A'], [['x' * 80]]), 'A\n' + '-' * 40 + '\n' + 'x' * 39 + '…', '不传宽度 = 默认 40')
        # 请求块把这两项写在「解析 / 另存」行里；默认宽度不提
        html, ctx = render(fence('{ address: "a.b", fields: ["名称: $.list[*].name"], cell_width: 0, '
                                 'output: ".worknode/output/comments.json" }'))
        self.assertIn('表格单元不截断', html)
        self.assertIn('<span class="web-meta-key">另存</span><pre class="web-meta-value">.worknode/output/comments.json</pre>', html)
        html, _ = render(fence('{ address: "a.b", fields: ["名称: $.list[*].name"], cell_width: 80 }'))
        self.assertIn('表格单元最宽 80 列', html)
        html, _ = render(fence('{ address: "a.b", fields: ["名称: $.list[*].name"] }'))
        self.assertNotIn('表格单元', html, '默认宽度不啰嗦')
        request = WebRequest.from_payload(ctx.code_blocks[0]['payload']['request'])
        self.assertEqual((request.cell_width, request.output), (0, '.worknode/output/comments.json'))
        plain = parse_web('', {'address': DEVICE})
        self.assertEqual((plain.cell_width, plain.output), (CELL_WIDTH, ''), '没写就是默认宽度、不另存')
        # 旧版本登记的请求规格里没有这两项：还原时取默认值
        legacy = {key: value for key, value in plain.payload().items() if key not in ('cell_width', 'output')}
        self.assertEqual(WebRequest.from_payload(legacy), plain)

    def test_small_helpers(self):
        self.assertEqual(render_table(['A', 'B'], [['x' * 50, '中文'], ['', None]]),
                         '\n'.join(['A' + ' ' * 41 + 'B', '-' * 46, 'x' * 39 + '…  中文', '']))
        self.assertEqual([sniff_format(kind) for kind in ('application/json; charset=utf-8', 'text/csv', 'text/html')],
                         ['json', 'csv', 'text'])
        self.assertEqual([is_binary_type(kind) for kind in ('image/png', 'application/pdf', 'text/plain')],
                         [True, True, False])
        self.assertEqual([looks_binary(data) for data in (b'hello', bytes(range(32)) * 4, b'')], [False, True, False])
        self.assertEqual([human_size(size) for size in (0, 1536, 3 * 1048576)], ['0 B', '1.5 KB', '3.0 MB'])


# ---------------------------------------------------------------- 执行器（runner）


class RunnerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PyQt6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication(['test_web_fence'])

    def test_executor_job_runs_without_a_terminal(self):
        def execute(job, emit):
            emit('中间')
            return 'ok', 0

        with tempfile.TemporaryDirectory() as folder:
            runner = PreviewCommandRunner(cwd=folder, pty_spawn=must_not_spawn)
            runner.register_executor(EXECUTOR, execute)
            job_id, events = run_job(runner, EXECUTOR, '', {'label': '围栏 · HTTP GET'})
            self.assertEqual([event[0] for event in events], ['output', 'output', 'finished'], '没有状态行的执行器不发 outcome')
            self.assertEqual(events[-1][1:3], (job_id, 0))
            lines = Path(events[-1][3]).read_text('utf-8').splitlines()
            self.assertTrue(events[-1][3].endswith('_web.log'))
            self.assertEqual((lines[1], lines[2], lines[3], lines[5]), ('终端: web', '退出码: 0', '命令: (空)', 'ok'))

    def test_status_line_and_log_header_come_from_the_executor(self):
        def execute(job, emit):
            job.status_text, job.subject, job.command_label = '✅ HTTP 200', '请求: GET http://a.b', '请求体'
            return '{"a": 1}', 0

        with tempfile.TemporaryDirectory() as folder:
            runner = PreviewCommandRunner(cwd=folder, pty_spawn=must_not_spawn)
            runner.register_executor(EXECUTOR, execute)
            job_id, events = run_job(runner, EXECUTOR, '{"a": 1}', {})
            self.assertEqual([event[0] for event in events], ['output', 'outcome', 'finished'],
                             '最终输出 → 状态行 → 完成：状态行排在最后一次输出之后')
            self.assertEqual(events[1], ('outcome', job_id, '✅ HTTP 200'))
            lines = Path(events[-1][3]).read_text('utf-8').splitlines()
            self.assertEqual(lines[1:5], ['请求: GET http://a.b', '退出码: 0', '请求体: {"a": 1}', '─' * 60])

    def test_executor_failure_and_user_stop(self):
        def explode(job, emit):
            raise RuntimeError('boom')

        with tempfile.TemporaryDirectory() as folder:
            runner = PreviewCommandRunner(cwd=folder, pty_spawn=must_not_spawn)
            runner.register_executor(EXECUTOR, explode)
            job_id, events = run_job(runner, EXECUTOR, '', {})
            self.assertEqual((events[-1][1], events[-1][2]), (job_id, 1))
            self.assertEqual(events[-2], ('output', job_id, '[错误] 执行失败: boom'))
            started, release = threading.Event(), threading.Event()

            def slow(job, emit):
                job.interrupt = release.set
                started.set()
                release.wait(10)
                return 'late output', 0

            runner.register_executor(EXECUTOR, slow)
            threading.Thread(target=run_job, args=(runner, EXECUTOR, '', {})).start()
            self.assertTrue(started.wait(10))
            clock = time.monotonic()
            self.assertTrue(runner.stop_current())
            self.assertTrue(release.wait(5) and time.monotonic() - clock < 5, '停止调用执行器登记的打断函数')
            deadline = time.monotonic() + 10
            while runner.is_busy() and time.monotonic() < deadline:
                time.sleep(0.02)
            self.assertFalse(runner.is_busy())

    def test_commands_keep_their_rules_and_executor_keys_may_be_empty(self):
        runner = PreviewCommandRunner(pty_spawn=must_not_spawn)
        self.assertEqual((runner.run('web', '   '), runner.run('nope', 'x'), runner.run('wsl', '')), ('', '', ''),
                         '没有执行器的键：空正文、未知类型都拒绝，也不会去拉终端')
        runner.register_executor('web', lambda job, emit: ('', 0))
        self.assertTrue(runner.run('web', '   '), '有执行器的键：空正文可以受理（没有请求体的 GET）')
        deadline = time.monotonic() + 10
        while runner.is_busy() and time.monotonic() < deadline:
            time.sleep(0.02)


# ---------------------------------------------------------------- 结果状态与真发送


class Recorder:
    """记下 runner.run 的调用；只认得三种终端和 web 执行器。"""

    def __init__(self):
        self.calls = []

    def run(self, terminal, command, payload=None):
        if terminal not in ('powershell', 'gitbash', 'wsl', EXECUTOR) or (terminal != EXECUTOR and not command.strip()):
            return ''
        self.calls.append((terminal, command, payload))
        return f'job-{len(self.calls)}'

    def current_job_id(self):
        return 'job-1'


class ResultsTests(unittest.TestCase):
    def test_payload_reaches_the_runner_and_status_line_survives_the_finish(self):
        runner = Recorder()
        results = PreviewExecutionResults(runner, Mock(), Mock())
        blocks = web_blocks()
        self.assertTrue(results.run(SCOPE, blocks, EXECUTOR, '{"a": 2}', source_index=0, payload=blocks[0]['payload']))
        self.assertEqual(runner.calls[0][:2], (EXECUTOR, '{"a": 2}'), '预览里改过的请求体作为正文交给执行器')
        self.assertEqual(WebRequest.from_payload(runner.calls[0][2]['request']).url, 'http://a.b')
        self.assertEqual(results.replay(SCOPE, blocks)[0][1:4], ['exec-running', '⏳ 运行中…', ''])
        results.output('job-1', '{"a": 1}')
        results.set_status('job-1', '✅ HTTP 200 OK · 0.30 秒')
        results.finish('job-1', 0, 'exec_1_web.log')
        self.assertEqual(results.replay(SCOPE, blocks)[0][1:5],
                         ['exec-ok', '✅ HTTP 200 OK · 0.30 秒', '{"a": 1}', '📄 exec_1_web.log'])
        self.assertTrue(results.run(SCOPE, blocks, EXECUTOR, '{"a": 3}', source_index=0))
        results.set_status('job-2', '❌ HTTP 500')
        results.finish('job-2', 1, '')
        self.assertEqual(results.replay(SCOPE, blocks)[0][1:3], ['exec-err', '❌ HTTP 500'])
        self.assertTrue(results.run(SCOPE, blocks, EXECUTOR, '{"a": 4}', source_index=0))
        results.set_status('job-3', '✅ 不该留下')
        results.finish('job-3', -1, '')
        self.assertEqual(results.replay(SCOPE, blocks)[0][1:3], ['exec-stopped', '⏹ 已停止'], '停止优先于执行器的状态行')

    def test_commands_without_payload_keep_the_old_runner_call(self):
        runner = Recorder()
        results = PreviewExecutionResults(runner, Mock(), Mock())
        blocks = [dict(terminal='powershell', code='Write-Output hello')]
        self.assertTrue(results.run(SCOPE, blocks, 'powershell', 'Write-Output hello', 0))
        results.finish('job-1', 0, '')
        self.assertTrue(results.run(SCOPE, blocks, 'powershell', 'Write-Output next', 0, payload=None))
        self.assertEqual(runner.calls, [('powershell', 'Write-Output hello', None), ('powershell', 'Write-Output next', None)])


class HttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PyQt6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication(['test_web_fence'])
        cls.stack = local_server()
        cls.base, cls.seen = cls.stack.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.stack.__exit__(None, None, None)

    def send(self, **args):
        """对回环服务发一次请求：返回 (job, request, 输出, 退出码)。"""
        path = args.pop('address')
        request = parse_web(args.pop('body', ''), dict(args, address=self.base + path))
        job = fake_job({'label': '围栏 · HTTP GET', 'request': request.payload()}, request.body)
        output, code = execute_web(job, lambda text: None)
        return job, request, output, code

    def test_get_json_masks_sensitive_headers_and_reports_status(self):
        job, _, output, code = self.send(address='/api/status', headers=['X-Token: abc'], select='$.data')
        self.assertEqual((code, job.subject, job.command_label, job.interrupt), (0, f'请求: GET {self.base}/api/status', '请求体', None))
        self.assertRegex(job.status_text, r'^✅ HTTP 200 OK · \d+\.\d\d 秒$')
        self.assertIn('  Set-Cookie: ****', output, '响应头里的口令打码')
        self.assertNotIn('secret-123', output)
        self.assertTrue(output.endswith('{\n  "device": "camera",\n  "online": true\n}'), output)
        self.assertEqual(self.seen[-1], ('GET', '/api/status', 'abc'))
        # 响应对象留在作业上（添加插件的测试面板靠它切「原始响应」，不重发）
        self.assertEqual((job.response.status, json.loads(job.response.text)), (200, STATUS_JSON))

    def test_post_sends_headers_and_the_body_it_was_given(self):
        job, _, output, code = self.send(address='/api/echo', method='POST',
                                         headers=['Content-Type: application/json', 'X-Token: t1'], body='{"device": "camera"}')
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output.split('\n\n', 1)[1]),
                         {'method': 'POST', 'type': 'application/json', 'token': 't1', 'body': '{"device": "camera"}'})
        edited = WebRequest.from_payload(job.payload['request'], body='{"device": "door"}')
        output, _ = execute_web(fake_job(job.payload, edited.body), lambda text: None)
        self.assertEqual(json.loads(output.split('\n\n', 1)[1])['body'], '{"device": "door"}', '预览里改过的请求体优先')

    def test_fields_csv_and_plain_text(self):
        _, _, output, _ = self.send(address='/api/status', fields=['名称: $.list[*].name', '状态: $.list[*].status', '总数: $.total'])
        self.assertTrue(output.endswith('名称    状态  总数\n' + '-' * 18 + '\n摄像头  在线  2\n门磁    离线  2'), output)
        _, _, output, _ = self.send(address='/api/csv')
        self.assertTrue(output.endswith('名称    状态\n' + '-' * 12 + '\n摄像头  在线'), output)
        _, _, output, _ = self.send(address='/api/text')
        self.assertTrue(output.endswith('纯文本响应'), output)

    def test_http_errors_redirects_and_timeouts(self):
        job, _, output, code = self.send(address='/api/notfound')
        self.assertEqual(code, 1)
        self.assertRegex(job.status_text, r'^❌ HTTP 404 Not Found · \d+\.\d\d 秒$')
        self.assertIn('HTTP 404 Not Found · ', output)
        job, _, _, code = self.send(address='/api/redirect')
        self.assertEqual((code, job.status_text[:8]), (0, '✅ HTTP 2'), '默认跟随跳转')
        job, _, _, code = self.send(address='/api/redirect', redirects=False)
        self.assertEqual((code, job.status_text.startswith('⚠️ HTTP 302')), (1, True))
        job, _, output, code = self.send(address='/api/slow', timeout='0.5')
        self.assertEqual((code, job.status_text), (1, '❌ 请求超时：0.5 秒内没有拿到完整响应'))
        self.assertIn('请求超时', output)

    def test_error_status_shows_the_servers_message_even_with_fields(self):
        """带错令牌 + 配了表格列：结果里给的是接口的说明和一句排查方向，不是「没有匹配的数据」。"""
        job, _, output, code = self.send(address='/api/unauthorized', headers=['Authorization: Bearer wrong'],
                                         fields=['评论人: $[*].user.name'])
        self.assertEqual(code, 1)
        self.assertRegex(job.status_text, r'^❌ HTTP 401 Unauthorized · \d+\.\d\d 秒$')
        self.assertIn('HTTP 401 Unauthorized · ', output)
        body_end = ('（接口返回的是错误：响应体原样显示，不按 select / fields 取值）\n'
                    '{\n  "message": "401 Unauthorized, invalid token"\n}')
        self.assertIn(body_end, output)
        self.assertNotIn('没有匹配的数据', output)
        self.assertNotIn('Bearer wrong', output, '请求头不进结果')
        self.assertEqual(output.splitlines()[-2:], [
            '提示：检查请求头里的认证信息：令牌 / 账号有没有写对、有没有过期（常见写法「Authorization: Bearer 令牌」）',
            '本次请求的认证头：Authorization: Bearer <5 字符>'], '认证被拒时带出这次请求的认证头写法')
        self.assertEqual(job.response.status, 401)

    def test_connection_failure_binary_and_truncated_bodies(self):
        request = parse_web('', {'address': 'http://127.0.0.1:9/status'})
        job = fake_job({'request': request.payload()})
        output, code = execute_web(job, lambda text: None)
        self.assertEqual((code, job.status_text), (1, '❌ 请求失败：GET http://127.0.0.1:9/status'))
        self.assertIn('默认不走系统代理', output)
        self.assertIsNone(job.response, '没拿到响应就没有响应对象')
        job, _, output, code = self.send(address='/api/binary')
        self.assertEqual(code, 0)
        self.assertIn('（二进制内容：2.0 KB，类型 image/png，不显示）', output)
        with patch('ui.preview_web.MAX_BODY_BYTES', 1000):
            _, _, output, _ = self.send(address='/api/big')
        self.assertIn('响应体超过 1000 B，只读取了前面一部分', output)

    def test_output_saves_the_full_response_body_inside_the_project(self):
        """output 参数：收到的响应体原样另存（未解析、未截断），结果第一行说明存在哪里。"""
        request = parse_web('', {'address': self.base + '/api/status', 'select': '$.total', 'output': '.worknode/output/status.json'})
        with tempfile.TemporaryDirectory() as folder:
            project = os.path.join(folder, '项目 目录')
            os.makedirs(project)
            job = fake_job({'request': request.payload()})
            job.cwd = project
            output, code = execute_web(job, lambda text: None)
            saved = os.path.join(project, '.worknode', 'output', 'status.json')
            self.assertEqual((code, os.path.isfile(saved)), (0, True))
            with open(saved, 'rb') as handle:
                self.assertEqual(json.loads(handle.read().decode('utf-8')), STATUS_JSON, '另存的是收到的完整响应体')
            self.assertEqual(output.splitlines()[0],
                             f'响应体已另存: .worknode/output/status.json（{os.path.getsize(saved)} B）')
            self.assertTrue(output.endswith('\n2'), '结果里照旧按解析配置排版（select 只取 total）')
            # 没有项目目录（两个对话框里的测试请求）：不写文件，如实说明
            job = fake_job({'request': request.payload()})
            output, _ = execute_web(job, lambda text: None)
            self.assertEqual(output.splitlines()[0],
                             '响应体另存: 测试请求不写文件——在预览里点 ▶ 执行时才写入 .worknode/output/status.json')
            # 逃出项目的路径、写不进去的位置：只影响这一行说明
            job.cwd = project
            escaping = replace(request, output='sub/../../escape.json')
            self.assertTrue(save_response_body(job, escaping, b'{}', True).startswith(
                '[错误] 响应体没有另存：output 必须是项目内的相对路径'))
            self.assertFalse(os.path.exists(os.path.join(folder, 'escape.json')))
            blocker = os.path.join(project, 'blocker')
            with open(blocker, 'wb') as handle:
                handle.write(b'x')
            self.assertTrue(save_response_body(job, replace(request, output='blocker/status.json'), b'{}')
                            .startswith('[错误] 响应体另存失败'))
            # 二进制响应按收到的字节原样写；没读完的注明
            binary = parse_web('', {'address': self.base + '/api/binary', 'output': '.worknode/output/shot.png'})
            job = fake_job({'request': binary.payload()})
            job.cwd = project
            execute_web(job, lambda text: None)
            with open(os.path.join(project, '.worknode', 'output', 'shot.png'), 'rb') as handle:
                self.assertEqual(handle.read(), bytes(range(256)) * 8)
            self.assertTrue(save_response_body(job, binary, b'abc', True).endswith('（3 B），响应体超过上限、只读到前面一部分'))

    def test_runner_hands_the_project_folder_to_the_executor(self):
        """预览里点 ▶：runner 把自己的项目根交给作业，执行器才知道往哪里另存。"""
        with tempfile.TemporaryDirectory() as folder:
            runner = PreviewCommandRunner(cwd=folder, pty_spawn=must_not_spawn)
            seen = []
            runner.register_executor(EXECUTOR, lambda job, emit: (seen.append(job.cwd) or ('ok', 0)))
            self.assertTrue(runner.run(EXECUTOR, '', {'anything': 1}))
            deadline = time.monotonic() + 5
            while not seen and time.monotonic() < deadline:
                time.sleep(0.02)
            self.assertEqual(seen, [folder])
            while runner.is_busy() and time.monotonic() < deadline:
                time.sleep(0.02)
            runner.shutdown()

    def test_stop_interrupts_an_in_flight_request_through_the_runner(self):
        with tempfile.TemporaryDirectory() as folder:
            runner = PreviewCommandRunner(cwd=folder, pty_spawn=must_not_spawn)
            runner.register_executor(EXECUTOR, execute_web)
            request = parse_web('', {'address': self.base + '/api/slow'})
            finished, fins = threading.Event(), []
            from PyQt6.QtCore import Qt
            runner.job_finished.connect(lambda j, c, p: (fins.append((j, c)), finished.set()),
                                        Qt.ConnectionType.DirectConnection)
            def slow_requests():
                return sum(1 for _, path, _ in self.seen if path == '/api/slow')

            seen_before = slow_requests()
            job_id = runner.run(EXECUTOR, '', {'request': request.payload()})
            deadline = time.monotonic() + 5
            while slow_requests() == seen_before and time.monotonic() < deadline:
                time.sleep(0.02)
            self.assertGreater(slow_requests(), seen_before, '请求已经在途')
            clock = time.monotonic()
            self.assertTrue(runner.stop_current())
            self.assertTrue(finished.wait(5) and time.monotonic() - clock < 2.5, '不用等慢接口自己返回')
            self.assertEqual(fins, [(job_id, -1)])
            self.assertFalse(runner.is_busy())
            # 发出后立刻停止（执行器还没来得及登记打断函数）：同样按停止收尾，不必等接口返回
            fins.clear()
            finished.clear()
            clock = time.monotonic()
            late = runner.run(EXECUTOR, '', {'request': request.payload()})
            self.assertTrue(runner.stop_current())
            self.assertTrue(finished.wait(5) and time.monotonic() - clock < 2.5)
            self.assertEqual(fins, [(late, -1)])

    def test_full_stack_from_a_rendered_fence_to_the_result_block(self):
        with tempfile.TemporaryDirectory() as folder:
            runner = PreviewCommandRunner(cwd=folder, pty_spawn=must_not_spawn)
            runner.register_executor(EXECUTOR, execute_web)
            settled = threading.Event()
            results = PreviewExecutionResults(runner, lambda r: settled.set() if not r.job_id else None, Mock())
            from PyQt6.QtCore import Qt
            # 真 App 里这三根线由 MarkdownPreview 接（经事件循环投递）；这里直连
            runner.job_output.connect(results.output, Qt.ConnectionType.DirectConnection)
            runner.job_outcome.connect(results.set_status, Qt.ConnectionType.DirectConnection)
            runner.job_finished.connect(results.finish, Qt.ConnectionType.DirectConnection)
            html, ctx = render(fence(f'{{ address: "{self.base}/api/status", select: "$.data" }}'))
            self.assertIn('web-block', html)
            blocks = ctx.code_blocks
            self.assertTrue(results.run(SCOPE, blocks, EXECUTOR, blocks[0]['code'], source_index=0, payload=blocks[0]['payload']))
            self.assertTrue(settled.wait(10))
            payload = results.replay(SCOPE, blocks)[0]
            self.assertEqual((payload[1], payload[5]), ('exec-ok', 0))
            self.assertRegex(payload[2], r'^✅ HTTP 200 OK · \d+\.\d\d 秒$')
            self.assertIn('HTTP 200 OK · ', payload[3])
            self.assertTrue(payload[3].endswith('{\n  "device": "camera",\n  "online": true\n}'), payload[3])
            self.assertRegex(payload[4], r'^📄 exec_\d{8}_\d{6}_\d{3}_web\.log$')


# ---------------------------------------------------------------- 宿主接线


class HostWiringTests(unittest.TestCase):
    def test_preview_registers_the_executor_and_styles_the_block(self):
        import inspect
        from ui.widgets import markdown_preview
        self.assertEqual(WEB_EXECUTOR, EXECUTOR)
        source = inspect.getsource(markdown_preview.MarkdownPreview)
        self.assertIn('self._exec_runner.register_executor(WEB_EXECUTOR, execute_web)', source)
        self.assertIn('self._exec_runner.job_outcome.connect(self._on_exec_job_outcome)', source)
        self.assertIn('payload=block.get("payload")', source, '来源围栏的执行器参数随作业交给 runner')
        page = Path(markdown_preview.__file__).read_text('utf-8')
        for selector in ('.exec-btn-web {', '.collapsible-code-block pre.web-meta-value {', '.collapsible-code-block .web-body code {'):
            self.assertIn(selector, page, selector)

    def test_outcome_reaches_the_result_before_the_finish(self):
        from ui.widgets.markdown_preview import MarkdownPreview
        view = MarkdownPreview.__new__(MarkdownPreview)
        runner = Recorder()
        view._exec_runner, view._code_blocks = runner, web_blocks()
        view._project_path, view._document_path, view._document_url, view._execution_scope = 'p', 'd.md', '', ''
        view._exec_results = PreviewExecutionResults(runner, Mock(), Mock())
        scope = view.execution_context()
        self.assertTrue(view.run_exec_internal(EXECUTOR, '{"a": 2}', source_index=0))
        self.assertEqual(runner.calls[0][:2], (EXECUTOR, '{"a": 2}'))
        self.assertEqual(WebRequest.from_payload(runner.calls[0][2]['request']).method, 'POST')
        view._on_exec_job_outcome('job-1', '✅ HTTP 200')
        view._on_exec_job_output('job-1', '{"a": 1}')
        view._on_exec_job_outcome('job-1', '✅ HTTP 200')
        view._on_exec_job_finished('job-1', 0, 'x.log')
        self.assertEqual(view._exec_results.replay(scope, view._code_blocks)[0][1:4], ['exec-ok', '✅ HTTP 200', '{"a": 1}'])
        self.assertTrue(view.run_exec_internal('powershell', 'Write-Output hi'), '普通命令照旧走原来的路径')
        self.assertEqual(runner.calls[-1], ('powershell', 'Write-Output hi', None))


if __name__ == '__main__':
    unittest.main()
