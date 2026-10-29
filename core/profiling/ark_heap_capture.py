"""HeapProfiler streaming over an owned HDC Ark forward; no faultlog access.

Only Runtime.enable and HeapProfiler.enable/takeHeapSnapshot are sent. No
Debugger, ConnectServer, properties, app lifecycle, or shared forward is changed.
"""
import hashlib
from contextlib import nullcontext
import json
import os
from pathlib import Path
import re
import socket
import tempfile
import time

from .models import ProfilingError, OperationCancelled

MAX_SNAPSHOT_BYTES = 512 * 1024 * 1024
MAX_MESSAGE_BYTES = 2 * 1024 * 1024


def _connect(uri):
    try:
        from websockets.sync.client import connect
    except ImportError as error:
        raise ProfilingError('Ark 堆采集需要 websockets（支持 sync.client），请安装应用运行依赖') from error
    return connect(uri, proxy=None, open_timeout=5, close_timeout=1,
                   compression=None, ping_interval=None, max_size=MAX_MESSAGE_BYTES, max_queue=2)


def _cancelled(cancel):
    if cancel is not None and cancel.is_set():
        raise OperationCancelled('已取消 Ark 堆快照采集')


def _forwards(text):
    text = text.strip()
    if not text or text == '[Empty]':
        return []
    rows = []
    for line in text.splitlines():
        match = re.fullmatch(r'(\S+)\s+(\S+)\s+(\S+)\s+\[(Forward|Reverse)\]', line.strip())
        if not match:
            raise ProfilingError('无法核对 HDC 端口转发占用，未连接 Ark 调试接口')
        rows.append(match.groups())
    return rows


def _belongs_to_pid(remote, pid):
    if remote.startswith('ark:'):
        return remote[4:].split('@', 1)[0] == str(pid)
    if remote.startswith('localabstract:'):
        return bool(re.match(re.escape(str(pid)) + r'(?:PandaDebugger|[0-9]*PandaDebugger|[^0-9].*)?$', remote[14:]))
    return remote == f'jdwp:{pid}'


def _available_port():
    with socket.socket() as probe:
        probe.bind(('127.0.0.1', 0))
        return probe.getsockname()[1]


def _receive(ws, request_id, cancel, deadline, consume=None, label='Ark 协议响应'):
    while time.monotonic() < deadline:
        _cancelled(cancel)
        try:
            message = ws.recv(timeout=min(.25, max(.001, deadline - time.monotonic())))
        except TimeoutError:
            continue
        if not isinstance(message, str) or len(message.encode('utf8')) > MAX_MESSAGE_BYTES:
            raise ProfilingError('Ark 返回非文本消息或单条消息超过 2 MiB 上限')
        try:
            item = json.loads(message)
        except (ValueError, RecursionError) as error:
            raise ProfilingError('Ark 调试接口返回无效 JSON') from error
        if not isinstance(item, dict):
            raise ProfilingError('Ark 调试接口响应不是对象')
        if consume is not None:
            consume(item)
        if item.get('id') == request_id:
            if 'error' in item:
                error = item['error']
                code = error.get('code', '?') if isinstance(error, dict) else '?'
                message = error.get('message', '未知协议错误') if isinstance(error, dict) else '未知协议错误'
                raise ProfilingError(f'Ark HeapProfiler 拒绝请求（{code}）：{str(message)[:300]}')
            if not isinstance(item.get('result'), dict):
                raise ProfilingError('Ark HeapProfiler 没有返回成功结果')
            return
    raise ProfilingError(f'等待 {label} 超时；应用可能不是可调试 Ark 进程、已退出或已有其他调试连接，本工具未接管外部会话')


def capture_ark_heap(service, device, pid, output, cancel=None, emit=None, timeout=60, application=''):
    """Capture one running debug process's main Ark VM to an atomic local file.

    service is DeviceService-compatible (argv/run/shell); emit accepts progress
    dictionaries. Conflicting forwards are rejected BEFORE opening any socket.
    The runtime also rejects a second inspector rather than replacing its VM
    inspector. This helper never sends debugger enable/resume/disable commands.
    """
    if getattr(device, 'platform', None) != 'harmony':
        raise ProfilingError('Ark WebSocket 堆采集仅适用于 HarmonyOS 设备')
    if type(pid) is not int or not 0 < pid < 2**31:
        raise ProfilingError('Ark 堆采集 PID 无效')
    if not isinstance(timeout, (int, float)) or not 1 <= timeout <= 120:
        raise ProfilingError('Ark 堆快照超时必须在 1 到 120 秒之间')
    if application and not re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*(?:\.[A-Za-z_][A-Za-z_0-9]*)+', application):
        raise ProfilingError('Ark 堆采集应用包名无效')
    output = Path(output)
    emit = emit or (lambda _event: None)
    commands, warnings = [], []

    def run(*args):
        commands.append(list(args))
        text = service.run(service.argv(device) + list(args), timeout=10)
        if not isinstance(text, str) or '[Fail]' in text or re.search(r'\[E[0-9]+\]', text):
            raise ProfilingError('HDC 拒绝 Ark 堆采集命令：' + str(text)[:500])
        return text

    _cancelled(cancel)
    forwards = _forwards(run('fport', 'ls'))
    if any(serial == device.serial and _belongs_to_pid(remote, pid) for serial, _, remote, _ in forwards):
        raise ProfilingError('该应用已有设备调试/Profiler 端口转发，请先结束原有 IDE 会话；未打开或接管调试连接')
    registered = run('jpid').split()
    if not all(re.fullmatch(r'[1-9][0-9]*', value) for value in registered) or str(pid) not in registered:
        raise ProfilingError('目标进程未注册 HDC Ark 调试接口；请使用运行中的已签名 debug 应用')
    if application:
        command = service.shell(device, ['cat', f'/proc/{pid}/cmdline'], timeout=5).split('\x00', 1)[0]
        if command != application and not command.startswith(application + ':'):
            raise ProfilingError('所选 PID 已不属于目标应用，请刷新应用列表后重试')
    port = _available_port()
    local, remote = f'tcp:{port}', f'ark:{pid}@Debugger'
    if any(node == local for _, node, _, _ in forwards):
        raise ProfilingError('临时端口已被 HDC 占用，请重试')
    output.parent.mkdir(parents=True, exist_ok=True)
    descriptor, filename = tempfile.mkstemp(prefix='.ark-heap-', suffix='.partial', dir=output.parent)
    partial, attempted = Path(filename), False
    digest, total, chunks = hashlib.sha256(), 0, 0
    try:
        # Re-check immediately before fport mutation; a concurrently opened IDE
        # session must not be joined or reset by this capture.
        current = _forwards(run('fport', 'ls'))
        if any(serial == device.serial and _belongs_to_pid(target, pid) for serial, _, target, _ in current):
            raise ProfilingError('应用调试端口刚被其他会话占用，本次堆采集未连接')
        _cancelled(cancel)
        # An explicit successful creation acknowledgement is required before
        # cleanup may remove a tuple. A failed add can race another client.
        acknowledgement = run('fport', local, remote)
        if not re.search(r'Forwardport\s+result\s*:\s*OK\b', acknowledgement, re.IGNORECASE):
            raise ProfilingError('HDC 未确认创建本次临时转发，未连接或清理无法确认归属的转发')
        attempted = True
        if (device.serial, local, remote, 'Forward') not in _forwards(run('fport', 'ls')):
            raise ProfilingError('HDC 未建立本次 Ark 临时转发')
        emit({'phase': 'collecting', 'message': '通过 Ark HeapProfiler 流式采集主线程堆快照…', 'bytes': 0, 'chunks': 0})
        with os.fdopen(descriptor, 'wb') as stream:
            descriptor = None
            with _connect(f'ws://127.0.0.1:{port}') as ws:
                _cancelled(cancel)
                ws.send(json.dumps({'id': 1, 'method': 'Runtime.enable', 'params': {}}))
                _receive(ws, 1, cancel, time.monotonic() + min(timeout, 5), label='Runtime.enable 响应')
                ws.send(json.dumps({'id': 2, 'method': 'HeapProfiler.enable', 'params': {}}))
                _receive(ws, 2, cancel, time.monotonic() + min(timeout, 5), label='HeapProfiler.enable 响应')

                def consume(item):
                    nonlocal total, chunks
                    if item.get('method') != 'HeapProfiler.addHeapSnapshotChunk':
                        return
                    params = item.get('params')
                    chunk = params.get('chunk') if isinstance(params, dict) else None
                    if not isinstance(chunk, str):
                        raise ProfilingError('Ark 堆快照分片格式无效')
                    data = chunk.encode('utf8')
                    if total + len(data) > MAX_SNAPSHOT_BYTES:
                        raise ProfilingError('Ark 堆快照超过 512 MiB 采集上限')
                    stream.write(data)
                    digest.update(data)
                    total += len(data)
                    chunks += 1
                    if chunks % 16 == 0:
                        emit({'phase': 'collecting', 'message': f'已接收 Ark 堆快照 {total // 1024:,} KiB', 'bytes': total, 'chunks': chunks})

                ws.send(json.dumps({'id': 3, 'method': 'HeapProfiler.takeHeapSnapshot', 'params': {}}))
                _receive(ws, 3, cancel, time.monotonic() + timeout, consume, label='HeapProfiler.takeHeapSnapshot 分片/完成响应')
        if not total:
            raise ProfilingError('Ark HeapProfiler 返回成功但没有快照分片，未发布记录')
        with partial.open('rb') as stream:
            head = stream.read(4096).lstrip()
            stream.seek(max(0, total - 4096))
            tail = stream.read().rstrip()
        if not head.startswith(b'{') or not tail.endswith(b'}'):
            raise ProfilingError('Ark 堆快照内容被截断或不是 JSON，未发布记录')
        _cancelled(cancel)
        os.replace(partial, output)
    except (OSError, ValueError) as error:
        _cancelled(cancel)
        raise ProfilingError('Ark 堆快照采集失败：' + str(error)[:500]) from error
    except Exception as error:
        if isinstance(error, (ProfilingError, OperationCancelled)):
            raise
        _cancelled(cancel)
        raise ProfilingError('Ark 调试连接失败或已断开，未接管其他 IDE 会话：' + str(error)[:300]) from error
    finally:
        if descriptor is not None:
            os.close(descriptor)
        partial.unlink(missing_ok=True)
        if attempted:
            try:
                # A workspace cancellation can cancel DeviceService's current
                # operation. Cleanup gets its own bounded scope so that it can
                # remove exactly this forward even after the capture is cancelled.
                operation = getattr(service, 'operation', None)
                scope = operation('ark-heap-cleanup-' + str(port)) if callable(operation) else nullcontext()
                with scope:
                    if (device.serial, local, remote, 'Forward') in _forwards(run('fport', 'ls')):
                        run('fport', 'rm', local, remote)
            except Exception as error:
                warnings.append('本次临时转发清理失败：' + str(error)[:200])
                emit({'phase': 'warning', 'message': warnings[-1]})
    return {'path': str(output), 'bytes': total, 'chunks': chunks, 'sha256': digest.hexdigest(),
            'pid': pid, 'transport': 'ark_websocket', 'commands': commands, 'warnings': warnings}
