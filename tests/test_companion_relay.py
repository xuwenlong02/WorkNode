"""The desktop's built-in connector against the real relay gateway, both on loopback.

This is the compatibility check between the two sides of the wire protocol. It needs the
relay-service checkout next to this repository and is skipped when it is not there.
"""
import asyncio
import http.client
import json
from pathlib import Path
import sys
import tempfile
import threading
import time
import unittest
from tempfile import TemporaryDirectory
from uuid import uuid4

try:
    relay = Path(__file__).resolve().parents[1] / 'relay-service'
    if relay.is_dir():
        sys.path.insert(0, str(relay))
    import aiohttp  # noqa: F401
    from aiohttp import web
    from leap_relay.common import new_gateway_config, new_service, token_hash
    from leap_relay.gateway import Gateway
except ImportError:
    Gateway = web = new_gateway_config = new_service = token_hash = None

from core.companion.accounts import Accounts
from core.companion.api import CompanionAPI
from core.companion.relay import RelayConnector
from core.companion.settings import RelaySettings

KEY = 'k' * 43
SERVICE = 'a' * 8


def settled(predicate, timeout=10):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(.05)
    return bool(predicate())


@unittest.skipIf(Gateway is None, 'relay-service checkout not found next to this repository')
class RelayLinkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = TemporaryDirectory()
        cls.dir = Path(cls.temp.name).resolve()
        (cls.dir / 'demo' / '.worknode').mkdir(parents=True)
        (cls.dir / 'demo' / '.worknode' / 'schedule.md').write_text('# 计划 [已完成]\n', encoding='utf-8')
        cls.api = CompanionAPI([cls.dir / 'demo'], Accounts(cls.dir / 'accounts.json'))
        config = new_gateway_config('http://127.0.0.1:8787', 'admin-pass-long-123')
        config['services'] = [dict(new_service([]), id=SERVICE, name='家里电脑', key_hash=token_hash(KEY))]
        cls.gateway = Gateway(config)
        cls.loop, cls.online = asyncio.new_event_loop(), threading.Event()

        async def serve():
            runner = web.AppRunner(cls.gateway.app(), access_log=None, handler_cancellation=True)
            try:
                await runner.setup()
                site = web.TCPSite(runner, '127.0.0.1', 0)
                await site.start()
                cls.port = site._server.sockets[0].getsockname()[1]
                cls.gateway.config['public_origin'] = f'http://127.0.0.1:{cls.port}'
                cls.online.set()
                await asyncio.Event().wait()
            finally:
                await runner.cleanup()

        def run():
            asyncio.set_event_loop(cls.loop)
            cls.serving = cls.loop.create_task(serve())
            try:
                cls.loop.run_until_complete(cls.serving)
            except asyncio.CancelledError:
                pass
            finally:
                cls.loop.close()

        threading.Thread(target=run, daemon=True).start()
        if not cls.online.wait(15):
            raise RuntimeError('relay gateway did not start')

    @classmethod
    def tearDownClass(cls):
        cls.loop.call_soon_threadsafe(cls.serving.cancel)
        for _ in range(100):
            if cls.loop.is_closed():
                break
            time.sleep(.05)
        cls.temp.cleanup()

    def tearDown(self):
        self.gateway.config['services'][0]['key_hash'] = token_hash(KEY)
        self.api.accounts._records.clear()
        self.api.requests._items.clear()

    def phone(self, method, target, payload=None, token=None):
        """A phone talks to its service's public port, emulated by the Host header."""
        connection = http.client.HTTPConnection('127.0.0.1', self.port, timeout=10)
        headers = {'Host': '127.0.0.1:8443', 'Content-Type': 'application/json'}
        if token:
            headers['Authorization'] = 'Bearer ' + token
        try:
            connection.request(method, target, body=None if payload is None else json.dumps(payload).encode(), headers=headers)
            response = connection.getresponse()
            return response.status, json.loads(response.read() or b'{}')
        finally:
            connection.close()

    def connect(self, key=KEY):
        connector = RelayConnector(RelaySettings('127.0.0.1', self.port, key, secure=False), self.api)
        connector.start()
        self.addCleanup(connector.stop)
        self.assertTrue(settled(lambda: connector.link.status in ('online', 'retrying')), connector.link)
        return connector

    def test_phone_applies_is_approved_here_and_submits_through_the_relay(self):
        connector = self.connect()
        self.assertEqual(connector.link.status, 'online')
        self.assertIn(f'http://127.0.0.1:{self.port}', connector.link.detail)
        credentials = {'username': 'alice', 'password': 'password-123', 'note': '我是张三'}
        self.assertEqual(self.phone('POST', '/v1/account/apply', credentials), (202, {'state': 'pending'}))
        self.assertEqual([item.username for item in self.api.accounts.pending()], ['alice'])
        login = {'username': 'alice', 'password': 'password-123'}
        self.assertEqual(self.phone('POST', '/v1/account/login', login)[0], 403)
        self.assertEqual(self.phone('GET', '/v1/state')[0], 401)
        self.api.accounts.decide('alice', True)
        status, payload = self.phone('POST', '/v1/account/login', login)
        self.assertEqual(status, 200, payload)
        token = payload['token']
        status, state = self.phone('GET', '/v1/state', token=token)
        self.assertEqual(status, 200)
        self.assertEqual(([p['name'] for p in state['projects']], state['account']), (['demo'], 'alice'))
        key = str(uuid4())
        task = {'id': key, 'project_id': state['projects'][0]['id'], 'prompt': '只检查进度'}
        self.assertEqual(self.phone('POST', '/v1/requests', task, token=token), (202, {'id': key, 'state': 'pending'}))
        self.assertEqual(self.api.requests.pending(), [(key, task['project_id'], '只检查进度', 'alice')])
        self.assertEqual(self.phone('GET', '/v1/state', token=token)[1]['requests'], [{'id': key, 'project_id': task['project_id'], 'state': 'pending', 'prompt': '只检查进度'}])
        self.api.requests.transition(key, 'pending', 'running')
        self.api.requests.output(key, '检查进度完成\n')
        self.api.requests.conclude(key, '当前计划正常。')
        self.api.requests.transition(key, 'running', 'finished')
        status, detail = self.phone('GET', '/v1/requests/' + key, token=token)
        self.assertEqual((status, detail['logs'], detail['conclusion']),
                         (200, '检查进度完成\n', '当前计划正常。'))
        self.assertEqual(self.phone('POST', '/v1/account/logout', {}, token=token), (200, {}))
        self.assertEqual(self.phone('GET', '/v1/state', token=token)[0], 401)

    def test_relay_shows_the_desktop_online_and_healthy(self):
        self.connect()
        self.assertTrue(settled(lambda: self.gateway.live[SERVICE].upstream_ok and self.gateway.live[SERVICE].online))

    def test_wrong_key_is_reported_and_never_echoed(self):
        wrong = 'x' * 43
        link = self.connect(wrong).link
        self.assertEqual(link.status, 'retrying')
        self.assertIn('key 无效', link.detail)
        self.assertNotIn(wrong, link.detail)

    def test_a_second_connector_for_the_same_key_is_refused(self):
        self.assertEqual(self.connect().link.status, 'online')
        link = self.connect().link
        self.assertEqual(link.status, 'retrying')
        self.assertIn('已有电脑在线', link.detail)

    def test_stopping_leaves_the_service_offline_until_the_desktop_returns(self):
        connector = self.connect()
        connector.stop()
        self.assertEqual(connector.link.status, 'stopped')
        self.assertTrue(settled(lambda: not self.gateway.controls))
        status, payload = self.phone('GET', '/v1/state')
        self.assertEqual(status, 503)
        self.assertIn('电脑未连接', payload['message'])
        self.assertEqual(self.connect().link.status, 'online')

    def test_only_the_companion_api_routes_are_ever_answered(self):
        connector = self.connect()
        for meta in ({'method': 'GET', 'target': '/etc/passwd'}, {'method': 'DELETE', 'target': '/v1/state'},
                     {'method': 'GET', 'target': '/v1/../secret'}, {'method': 'GET', 'target': '/_relay/api/status'}):
            with self.subTest(meta=meta):
                self.assertEqual(asyncio.run(connector._call(meta, b'')), (404, {'error': '不存在此接口'}))


if __name__ == '__main__':
    unittest.main()
