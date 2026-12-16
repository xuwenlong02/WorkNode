"""Outbound link from this desktop's companion API to one service on a relay. Nothing listens here.

One control socket carries assignments; each phone request gets a data socket of its own, so a slow
request or a phone hanging up never blocks the others. The relay is trusted only as a carrier: every
relayed call still goes through the companion API, which checks the phone's login itself.
"""
import asyncio
import json
import logging
import random
import ssl
import threading
import time
from dataclasses import dataclass

from websockets.asyncio.client import connect
from websockets.exceptions import InvalidStatus, InvalidURI

from .settings import RelaySettings

log = logging.getLogger(__name__)

# Must match the relay gateway; a different number means the two sides speak different protocols.
PROTOCOL = 2
MAX_CONTROL = 128 * 1024
MAX_BODY = 4 * 1024 * 1024 + 8192
CHUNK = 32 * 1024
HEARTBEAT_SECONDS = 15
MAX_ACTIVE = 32
REFUSALS = {401: 'key 无效，请对照中转管理页上的服务 key',
            409: '这个 key 已有电脑在线，同一服务只接受一个连接',
            503: '中转已暂停'}


class ProtocolMismatch(Exception):
    """The relay and this desktop disagree on the wire protocol."""


@dataclass(frozen=True)
class Link:
    status: str          # stopped | connecting | online | retrying
    detail: str


class RelayConnector:
    def __init__(self, settings: RelaySettings, api, *, on_change=None):
        self._settings, self._api, self._on_change = settings, api, on_change
        self._lock = threading.Lock()
        self._link = Link('stopped', '未连接')
        self._halt = threading.Event()
        self._thread = self._loop = self._task = None

    @property
    def link(self) -> Link:
        with self._lock:
            return self._link

    def start(self):
        if self._thread is not None:
            return
        self._halt.clear()
        self._thread = threading.Thread(target=self._main, name='companion-relay', daemon=True)
        self._thread.start()

    def stop(self):
        """Returns once the link is down; a dead network costs at most about a second of waiting."""
        thread, loop = self._thread, self._loop
        self._thread = None
        self._halt.set()
        if thread is not None:
            # Safe before the thread's loop exists: the flag alone makes it exit as soon as it starts.
            if loop is not None:
                loop.call_soon_threadsafe(self._cancel)
            thread.join(timeout=5)
            self._loop = None
        self._set('stopped', '已断开')

    def _cancel(self):
        if self._task is not None:
            self._task.cancel()

    def _set(self, status, detail):
        with self._lock:
            if self._link == Link(status, detail):
                return
            self._link = Link(status, detail)
        if self._on_change is not None:
            self._on_change(self._link)

    @staticmethod
    def _loop_error(loop, context):
        """After a failed attempt websockets tears down a connection that was never set up. The link status
        already says what happened, so that noise stays out of the console and at debug level here."""
        log.debug('relay link callback failed: %s (%r)', context.get('message'), context.get('exception'))

    def _main(self):
        async def run():
            loop = asyncio.get_running_loop()
            self._loop, self._task = loop, asyncio.current_task()
            loop.set_exception_handler(self._loop_error)
            backoff = 1.0
            while not self._halt.is_set():
                opened = time.monotonic()
                try:
                    await self._serve()
                    reason = '中转关闭了连接'
                except asyncio.CancelledError:
                    raise
                except Exception as exc:  # noqa: BLE001 - whatever went wrong, the answer is the same: wait and retry
                    reason = self._reason(exc)
                # A link that lasted a while was healthy; start the wait-over from the bottom again.
                backoff = 1.0 if time.monotonic() - opened > 30 else min(backoff * 2, 30)
                delay = backoff + random.uniform(0, 0.5)
                self._set('retrying', f'{reason}，{delay:.0f} 秒后重试')
                await asyncio.sleep(delay)

        try:
            asyncio.run(run())
        except asyncio.CancelledError:
            pass
        finally:
            self._loop = None
            self._set('stopped', '已断开')

    async def _serve(self):
        self._set('connecting', '正在连接中转…')
        headers = {'Authorization': 'Bearer ' + self._settings.key}
        # close_timeout is short on purpose: disconnecting must never keep the desktop's interface waiting.
        async with connect(self._settings.control_url, additional_headers=headers, open_timeout=15, close_timeout=1,
                           ping_interval=20, ping_timeout=20, max_size=MAX_CONTROL, compression=None) as stream:
            ready = json.loads(await asyncio.wait_for(stream.recv(), 15))
            if not isinstance(ready, dict) or ready.get('op') != 'ready' or ready.get('version') != PROTOCOL:
                raise ProtocolMismatch
            self._set('online', f'已连接中转，手机访问地址 {self._settings.service_url}')
            log.info('Connected to relay service %s', ready.get('service', ''))
            beat = asyncio.create_task(self._heartbeat(stream))
            active = set()
            try:
                async for raw in stream:
                    command = json.loads(raw)
                    if not isinstance(command, dict) or command.get('op') != 'request' or len(active) >= MAX_ACTIVE:
                        continue
                    task = asyncio.create_task(self._forward(command))
                    active.add(task)
                    task.add_done_callback(active.discard)
            finally:
                beat.cancel()
                for task in active:
                    task.cancel()
                await asyncio.gather(beat, *active, return_exceptions=True)

    async def _heartbeat(self, stream):
        """Tell the relay every few seconds whether this desktop's own API is answering."""
        while True:
            started = time.monotonic()
            try:
                okay, _ = await asyncio.to_thread(self._api.handle, 'GET', '/v1/state', [], b'')
                okay = okay == 401   # no phone login here: 401 simply means the API is up and checking
            except Exception:  # noqa: BLE001
                okay = False
            await stream.send(json.dumps({'op': 'status', 'version': 'worknode', 'upstream_ok': okay,
                                          'latency_ms': round((time.monotonic() - started) * 1000)}))
            await asyncio.sleep(HEARTBEAT_SECONDS)

    async def _forward(self, command):
        headers = {'Authorization': 'Bearer ' + self._settings.key,
                   'X-Relay-Request': str(command.get('id', '')), 'X-Relay-Ticket': str(command.get('ticket', ''))}
        call = gone = None
        try:
            async with connect(self._settings.data_url, additional_headers=headers, open_timeout=12, ping_interval=None,
                               close_timeout=1, max_size=MAX_CONTROL, compression=None) as stream:
                meta = json.loads(await asyncio.wait_for(stream.recv(), 15))
                if not isinstance(meta, dict) or meta.get('op') != 'request':
                    return
                body = bytearray()
                while True:
                    message = await asyncio.wait_for(stream.recv(), 180)
                    if isinstance(message, bytes):
                        if len(body) + len(message) > MAX_BODY:
                            return
                        body += message
                    elif isinstance(message, str) and json.loads(message).get('op') == 'body_end':
                        break
                    else:
                        return
                call = asyncio.create_task(self._call(meta, bytes(body)))
                gone = asyncio.create_task(stream.recv())   # a phone hanging up closes this socket
                done, _ = await asyncio.wait({call, gone}, return_when=asyncio.FIRST_COMPLETED)
                if call not in done:
                    return
                try:
                    status, payload = call.result()
                except Exception:  # noqa: BLE001
                    status, payload = 500, {'error': '电脑端处理请求失败'}
                data = json.dumps(payload, ensure_ascii=False).encode()
                await stream.send(json.dumps({'op': 'response', 'status': status, 'headers': [
                    ['Content-Type', 'application/json; charset=utf-8'], ['Cache-Control', 'no-store']]}))
                for offset in range(0, len(data), CHUNK):
                    await stream.send(data[offset:offset + CHUNK])
                await stream.send(json.dumps({'op': 'end'}))
        except asyncio.CancelledError:
            raise
        except Exception as exc:  # noqa: BLE001 - a single dropped request never affects the link
            log.debug('Relayed request ended early: %s', self._reason(exc))
        finally:
            for task in (call, gone):
                if task is not None and not task.done():
                    task.cancel()
            await asyncio.gather(*(task for task in (call, gone) if task is not None), return_exceptions=True)

    async def _call(self, meta, body):
        """Only the companion API's own routes, with only the phone's login attached."""
        method, target = meta.get('method'), meta.get('target')
        if method not in ('GET', 'POST') or not isinstance(target, str) or not target.startswith('/v1/') or len(target) > 200:
            return 404, {'error': '不存在此接口'}
        headers = [(str(name), str(value)) for name, value in meta.get('headers') or []
                   if isinstance(value, str) and str(name).lower() == 'authorization']
        return await asyncio.to_thread(self._api.handle, method, target, headers, body)

    @staticmethod
    def _reason(exc) -> str:
        """Why the link is down, in words for the person at this desktop. Never the key."""
        if isinstance(exc, ProtocolMismatch):
            return '中转与电脑端的协议版本不一致，请把中转和 WorkNode 都更新到最新版'
        if isinstance(exc, InvalidStatus):
            return REFUSALS.get(exc.response.status_code, f'中转拒绝了连接（HTTP {exc.response.status_code}）')
        if isinstance(exc, InvalidURI):
            return '服务器地址或端口不正确'
        if isinstance(exc, ssl.SSLCertVerificationError):
            return '中转证书校验失败：请确认服务器地址没填错、电脑时间准确'
        if isinstance(exc, TimeoutError):
            return '连接中转超时，请检查网络以及服务器地址和端口'
        if isinstance(exc, OSError):
            return '连不上中转服务器，请检查网络、服务器地址和端口'
        return '与中转的连接中断'
