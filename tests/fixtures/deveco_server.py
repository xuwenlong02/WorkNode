"""Offline subprocess fixture for the published DevEco HTTP/SSE contract."""
import base64
import json
import os
import queue
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from uuid import uuid4

sessions, messages, statuses, listeners = {}, {}, {}, []
pending = threading.Event()
scenario = os.environ.get('WORKNODE_DEVECO_SCENARIO', '')
trace_path = os.environ.get('WORKNODE_DEVECO_TRACE')
if os.environ.get('WORKNODE_DEVECO_PID'):
    Path(os.environ['WORKNODE_DEVECO_PID']).write_text(str(os.getpid()))
contract = json.loads(Path(os.environ['WORKNODE_DEVECO_CONTRACT']).read_text('utf-8'))
schema = {'paths': {}, 'components': {'schemas': contract['schemas']}}
for route, method in contract['operations']:
    schema['paths'].setdefault(route, {})[method] = {}
for item in contract['request_bodies']:
    schema['paths'][item['path']][item['method']]['requestBody'] = item['schema']


def publish(kind, value):
    for listener in list(listeners):
        listener.put({'type': kind, 'properties': value})


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def allowed(self):
        expected = base64.b64encode(('deveco:' + os.environ['DEVECO_SERVER_PASSWORD']).encode()).decode()
        if self.headers.get('Authorization') != 'Basic ' + expected:
            self.send_error(401)
            return False
        return True

    def reply(self, value=None, code=200):
        data = json.dumps(value).encode('utf-8') if value is not None else b''
        self.send_response(code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if not self.allowed():
            return
        route = self.path.split('?')[0]
        if route == '/event':
            events = queue.Queue()
            listeners.append(events)
            self.send_response(200)
            self.send_header('Content-Type', 'text/event-stream')
            self.end_headers()
            events.put({'type': 'server.connected', 'properties': {}})
            try:
                while True:
                    event = events.get(timeout=60)
                    self.wfile.write(('data: ' + json.dumps(event) + '\n\n').encode())
                    self.wfile.flush()
            except (OSError, queue.Empty):
                listeners.remove(events)
            return
        if route == '/global/health':
            return self.reply({'healthy': True, 'version': '0.2.4'})
        if route == '/doc':
            return self.reply(schema)
        if route == '/session/status':
            return self.reply(statuses)
        if route == '/provider':
            return self.reply({'all': [{'id': 'fixture', 'name': 'Fixture',
                                      'models': {'model': {'name': 'Fixture', 'variants': {}}}}],
                               'connected': ['fixture']})
        if route == '/session':
            return self.reply(list(sessions.values()))
        if route.startswith('/permission') or route.startswith('/question'):
            return self.reply([])
        if route.endswith('/children') or route.endswith('/diff') or route.endswith('/todo'):
            return self.reply([])
        sid = route.split('/')[2]
        return self.reply(messages.get(sid, [])) if route.endswith('/message') else self.reply(sessions[sid])

    def do_POST(self):
        if not self.allowed():
            return
        raw = self.rfile.read(int(self.headers.get('Content-Length', 0)))
        body = json.loads(raw) if raw else {}
        route = self.path.split('?')[0]
        if trace_path:
            with open(trace_path, 'a', encoding='utf-8') as stream:
                stream.write(json.dumps({'path': route, 'body': body,
                    'permission': json.loads(os.environ['DEVECO_CONFIG_CONTENT'])['permission']}) + '\n')
        if route == '/mcp':
            return self.reply({body['name']: {'status': 'connected'}})
        if route.endswith('/disconnect'):
            return self.reply(True)
        if route == '/session':
            sid = 'ses_' + uuid4().hex
            sessions[sid] = {'id': sid, 'directory': os.getcwd(), 'title': body.get('title', ''),
                             'time': {'updated': int(time.time() * 1000)}}
            messages[sid] = []
            statuses[sid] = {'type': 'idle'}
            return self.reply(sessions[sid])
        if route.startswith('/question/') or route.startswith('/permission/'):
            pending.set()
            return self.reply(True)
        sid = route.split('/')[2]
        if route.endswith('/abort'):
            statuses[sid] = {'type': 'idle'}
            pending.set()
            return self.reply(True)
        if route.endswith('/prompt_async'):
            statuses[sid] = {'type': 'busy'}
            parent = body['messageID']
            messages[sid].append({'info': {'id': parent, 'sessionID': sid, 'role': 'user'},
                                  'parts': body['parts']})
            def finish():
                if scenario == 'wait':
                    pending.wait(60)
                if scenario in ('question', 'permission'):
                    pending.clear()
                    payload = {'id': 'req_fixture', 'sessionID': sid}
                    if scenario == 'question':
                        payload['questions'] = [{'header': 'Mode', 'question': 'Choose',
                                                  'options': [{'label': 'A', 'description': 'Continue'}]}]
                    else:
                        payload.update(permission='bash', patterns=['echo fixture'], always=['echo fixture'])
                    publish(scenario + '.asked', payload)
                    pending.wait(60)
                info = {'id': 'msg_' + uuid4().hex, 'parentID': parent, 'sessionID': sid,
                        'role': 'assistant', 'providerID': 'fixture', 'modelID': 'model',
                        'time': {'completed': int(time.time()*1000)}, 'finish': 'stop',
                        'tokens': {'input': 10, 'output': 5, 'reasoning': 0, 'cache': {}}, 'cost': 0}
                if scenario == 'error':
                    info['error'] = {'message': 'fixture model rejected request'}
                part = {'id': 'prt_' + uuid4().hex, 'type': 'text', 'text': '' if scenario == 'empty' else 'DevEco fixture response',
                        'sessionID': sid, 'messageID': info['id']}
                messages[sid].append({'info': info, 'parts': [part]})
                publish('message.part.updated', {'part': part})
                publish('message.updated', {'info': info})
                statuses[sid] = {'type': 'idle'}
                publish('session.status', {'sessionID': sid, 'status': {'type': 'idle'}})
            threading.Thread(target=finish, daemon=True).start()
            return self.reply(code=204)
        return self.reply(True)


server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
print('deveco server listening on http://127.0.0.1:' + str(server.server_port), flush=True)
server.serve_forever()
