"""Offline Codex JSON-RPC fixture. Never calls a model or modifies user files."""
import json
import os
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')
sys.stdin.reconfigure(encoding='utf-8')
MODE = os.environ.get('WORKNODE_CODEX_FIXTURE_MODE', 'success')
TRACE = os.environ.get('WORKNODE_CODEX_FIXTURE_TRACE')
DYNAMIC_TOOLS = []
IS_PLANNING = False


def send(value):
    print(json.dumps(value, ensure_ascii=False), flush=True)


def event(method, params):
    send({'method': method, 'params': params})


def finish(status='completed', error='fixture failure'):
    event('thread/tokenUsage/updated', {'threadId': 'codex-fixture', 'turnId': 'turn-1',
        'tokenUsage': {'total': {'inputTokens': 1120, 'cachedInputTokens': 220, 'outputTokens': 35},
                      'last': {'inputTokens': 120, 'cachedInputTokens': 20, 'outputTokens': 15}}})
    event('turn/completed', {'threadId': 'codex-fixture', 'turn': {'id': 'turn-1', 'status': status,
        **({'error': {'message': error}} if status == 'failed' else {})}})


for line in sys.stdin:
    message = json.loads(line)
    method = message.get('method')
    params = message.get('params') or {}
    if TRACE:
        safe = {**message, 'params': {**params, **({'apiKey': '[hidden]'} if 'apiKey' in params else {})}}
        with open(TRACE, 'a', encoding='utf-8') as stream:
            stream.write(json.dumps(safe, ensure_ascii=False) + '\n')
    if method == 'initialize':
        if MODE == 'timeout':
            continue
        send({'id': message['id'], 'result': {'userAgent': 'offline-fixture'}})
    elif method == 'account/login/start':
        send({'id': message['id'], 'result': {'type': 'apiKey'}})
    elif method == 'account/read':
        account = None if MODE == 'status-logged-out' else {'type': 'apiKey' if MODE == 'status-api-key' else 'chatgpt'}
        send({'id': message['id'], 'result': {'account': account, 'requiresOpenaiAuth': True}})
    elif method == 'model/list':
        if MODE == 'models-fail':
            send({'id': message['id'], 'error': {'code': -32603, 'message': 'fixture catalog unavailable'}})
        elif not params.get('cursor'):
            send({'id': message['id'], 'result': {'data': [
                {'id': 'internal-one', 'model': 'codex-one', 'displayName': 'Codex One', 'isDefault': True},
                {'id': 'hidden', 'model': 'codex-hidden', 'hidden': True}], 'nextCursor': 'page-two'}})
        else:
            send({'id': message['id'], 'result': {'data': [
                {'id': 'internal-one', 'model': 'codex-one'},
                {'id': 'internal-two', 'model': 'codex-two', 'displayName': 'Codex Two'}],
                'nextCursor': 'page-two' if MODE == 'models-repeat-cursor' else None}})
    elif method == 'thread/list':
        send({'id': message['id'], 'result': {'data': [{'id': 'codex-fixture', 'cwd': os.getcwd()}]}})
    elif method == 'thread/read':
        if MODE == 'resume-fail':
            send({'id': message['id'], 'error': {'code': -32602, 'message': 'thread not found'}})
            continue
        sid = params['threadId']
        path = Path.cwd() / ('native-' + sid + '.jsonl')
        compressed = path.with_suffix('.jsonl.zst')
        if not path.exists() and not compressed.exists():
            sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
            from core.ai_module.project_context import build_project_context
            context = build_project_context(Path.cwd())
            rows = [{'type': 'session_meta', 'payload': {'dynamic_tools': json.loads(os.environ.get('WORKNODE_CODEX_OLD_TOOLS', '[]'))}},
                    {'type': 'response_item', 'payload': {'type': 'message', 'role': 'developer',
                        'content': [{'type': 'input_text', 'text': context['text']}]}},
                    {'type': 'response_item', 'payload': {'type': 'message', 'role': 'user',
                        'content': [{'type': 'input_text', 'text': 'Keep the previous requirement.'}]}},
                    {'type': 'response_item', 'payload': {'type': 'message', 'role': 'assistant',
                        'content': [{'type': 'output_text', 'text': 'Previous analysis, still needs verification.'}]}}]
            text = '\n'.join(json.dumps(row) for row in rows)
            if MODE == 'compressed':
                try:
                    from compression import zstd
                except ImportError:
                    from backports import zstd
                compressed.write_bytes(zstd.compress(text.encode('utf-8')))
            else:
                path.write_text(text, encoding='utf-8')
        send({'id': message['id'], 'result': {'thread': {'id': sid, 'cwd': os.getcwd(), 'path': str(path)}}})
    elif method in ('thread/start', 'thread/resume', 'thread/fork'):
        if MODE == 'paginated' and method != 'thread/start' and params.get('path'):
            sid = params['threadId']
            current = Path(os.environ['WORKNODE_CODEX_FIXTURE_SOURCE_CWD']) / ('native-' + sid + '.jsonl')
            if Path(params['path']).resolve() != current.resolve():
                send({'id': message['id'], 'error': {'code': -32600, 'message':
                    f'cannot resume paginated thread {sid} with stale path: requested {params["path"]}, '
                    f'current {current}; omit path and resume by thread id'}})
                continue
        IS_PLANNING = '尚未获得开发授权' in params.get('developerInstructions', '')
        if method == 'thread/start':
            DYNAMIC_TOOLS = params.get('dynamicTools') or []
            invalid = next((tool['name'] for tool in DYNAMIC_TOOLS if
                tool['name'].startswith('mcp__') or not re.fullmatch(r'[A-Za-z0-9_-]{1,64}', tool['name'])), None)
            if invalid:
                send({'id': message['id'], 'error': {'code': -32600, 'message': 'dynamic tool name is reserved or invalid: ' + invalid}})
                continue
        if MODE == 'resume-fail' and method != 'thread/start':
            send({'id': message['id'], 'error': {'code': -32602, 'message': 'thread not found'}})
        else:
            send({'id': message['id'], 'result': {'thread': {'id': 'codex-fixture',
                'cwd': params.get('cwd', os.getcwd())}, 'model': 'fixture-model'}})
    elif method == 'thread/compact/start':
        send({'id': message['id'], 'result': {}})
        event('item/completed', {'threadId': 'codex-fixture', 'item': {'id': 'compact-1', 'type': 'contextCompaction'}})
    elif method == 'turn/start':
        send({'id': message['id'], 'result': {'turn': {'id': 'turn-1', 'status': 'inProgress'}}})
        if MODE == 'malformed':
            print('invalid JSON', flush=True)
            continue
        if MODE == 'eof':
            break
        if MODE in ('wait', 'steer'):
            event('item/started', {'threadId': 'codex-fixture', 'item': {'id': 'waiting', 'type': 'reasoning'}})
            continue
        if MODE == 'failure':
            finish('failed')
            continue
        if MODE == 'workspace-routing-failure':
            finish('failed', 'workspace routing discovery failed')
            continue
        if MODE == 'tool':
            send({'id': 'tool-describe', 'method': 'item/tool/call', 'params': {'threadId': 'codex-fixture',
                'turnId': 'turn-1', 'callId': 'tool-1',
                'tool': next(tool['name'] for tool in DYNAMIC_TOOLS if tool['name'].startswith('worknode_ai_actions_describe_')),
                'arguments': {'name': 'echo_fixture'}}})
            continue
        if MODE == 'deveco-analysis':
            send({'id': 'analysis-describe', 'method': 'item/tool/call', 'params': {'threadId': 'codex-fixture',
                'turnId': 'turn-1', 'callId': 'analysis-1',
                'tool': next(tool['name'] for tool in DYNAMIC_TOOLS if tool['name'].startswith('worknode_deveco_describe_')),
                'arguments': {'name': 'analyze'}}})
            continue
        if MODE == 'question':
            send({'id': 'question-1', 'method': 'item/tool/requestUserInput', 'params': {
                'questions': [{'id': 'choice', 'header': '选择', 'question': '离线测试请选择', 'options': [{'label': 'A'}]}]}})
            continue
        if MODE == 'approval':
            send({'id': 'approval-1', 'method': 'item/commandExecution/requestApproval', 'params': {'command': 'fixture-only'}})
            continue
        if MODE == 'specification' and IS_PLANNING:
            text = json.dumps({'items': [{'requirement': '增加文件打开入口', 'acceptance': '选择文件后展示内容'}]}, ensure_ascii=False)
            event('item/completed', {'threadId': 'codex-fixture', 'item': {'id': 'reply', 'type': 'agentMessage', 'phase': 'final_answer', 'text': text}})
            finish()
            continue
        event('item/agentMessage/delta', {'threadId': 'codex-fixture', 'itemId': 'reply', 'delta': '你好'})
        event('item/agentMessage/delta', {'threadId': 'codex-fixture', 'itemId': 'reply', 'delta': ' Codex'})
        event('item/completed', {'threadId': 'codex-fixture', 'item': {'id': 'reply', 'type': 'agentMessage', 'phase': 'final_answer', 'text': '你好 Codex'}})
        finish()
    elif method == 'turn/steer':
        if MODE != 'steer':
            send({'id': message['id'], 'error': {'code': -32600, 'message': 'no active turn to steer'}})
            continue
        send({'id': message['id'], 'result': {'turnId': 'turn-1'}})
        text = '已收到：' + params['input'][0]['text']
        event('item/completed', {'threadId': 'codex-fixture', 'item': {'id': 'reply', 'type': 'agentMessage', 'phase': 'final_answer', 'text': text}})
        finish()
    elif method == 'turn/interrupt':
        send({'id': message['id'], 'result': {}})
        finish('interrupted')
    elif message.get('id') == 'tool-describe':
        send({'id': 'tool-call', 'method': 'item/tool/call', 'params': {'threadId': 'codex-fixture',
            'turnId': 'turn-1', 'callId': 'tool-2',
            'tool': next(tool['name'] for tool in DYNAMIC_TOOLS if tool['name'].startswith('worknode_ai_actions_call_')),
            'arguments': {'name': 'echo_fixture', 'arguments': {'text': 'fixture action'}}}})
    elif message.get('id') == 'analysis-describe':
        send({'id': 'analysis-call', 'method': 'item/tool/call', 'params': {'threadId': 'codex-fixture',
            'turnId': 'turn-1', 'callId': 'analysis-2',
            'tool': next(tool['name'] for tool in DYNAMIC_TOOLS if tool['name'].startswith('worknode_deveco_call_')),
            'arguments': {'name': 'analyze', 'arguments': {'question': 'Analyze F03-002 and F03-003.'}}}})
    elif message.get('id') in ('tool-call', 'question-1', 'approval-1', 'analysis-call'):
        text = json.dumps(message.get('result'), ensure_ascii=False)
        event('item/completed', {'threadId': 'codex-fixture', 'item': {'id': 'reply', 'type': 'agentMessage', 'text': text}})
        finish()
