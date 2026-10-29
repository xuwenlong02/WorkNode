"""Explicit user commands on a device, with bounded output and owned cancellation."""
from collections import deque
import shlex
import subprocess
import threading
import time
import uuid

from .tools import system_environment


class DeviceCommand:
    def __init__(self, service, device, command, owner, callback, timeout=120, shared_session=None):
        if not isinstance(command, str) or not command.strip() or len(command) > 32768 or '\x00' in command:
            raise ValueError('请输入不超过 32 KiB 的设备命令')
        self.id = uuid.uuid4().hex
        self.service, self.device, self.command = service, device, command
        self.owner, self.callback, self.timeout = str(owner), callback, timeout
        self.shared_session = shared_session
        self.cancelled, self.done = threading.Event(), threading.Event()
        self._process = None
        self._lock = threading.Lock()
        self._chunks = deque(maxlen=8)
        self._received = 0
        self._read_error = ''

    def start(self):
        threading.Thread(target=self._run, name='device-command-' + self.id[:8], daemon=True).start()
        return self

    def cancel(self):
        self.cancelled.set()
        with self._lock:
            process = self._process
        if process is not None:
            try:
                process.kill()
            except OSError:
                pass

    def _emit(self, **value):
        self.callback(dict(id=self.id, owner=self.owner, device_key=self.device.key, **value))

    def _tail(self):
        with self._lock:
            return b''.join(self._chunks)[-65536:].decode('utf-8', errors='replace')

    def _read(self, process):
        try:
            while chunk := process.stdout.read1(16384):
                with self._lock:
                    self._chunks.append(chunk)
                    self._received += len(chunk)
                    overflow = self._received > 8 * 1024 * 1024
                    if overflow:
                        self._read_error = '命令输出达到 8 MiB 上限，已停止本次本机连接'
                if overflow:
                    process.kill()
                    break
        except (OSError, ValueError) as exc:
            if not self.cancelled.is_set():
                self._read_error = str(exc)

    def _run(self):
        marker = '__WN_COMMAND_' + self.id + '__'
        script = shlex.join(['sh', '-c', self.command]) + '; _worknode_status=$?; printf '\
                 + shlex.quote('\n' + marker + '%s\n') + ' "$_worknode_status"'
        code, error, tail, lease, reader = None, '', '', None, None
        try:
            shared = self.shared_session
            if not (shared and shared.device.key == self.device.key and shared.owner == self.owner
                    and shared.state in ('streaming', 'external_window')):
                lease = self.service.acquire(self.device, self.owner, 'command')
            with self._lock:
                if self.cancelled.is_set():
                    raise RuntimeError('命令已取消')
                process = subprocess.Popen(self.service.argv(self.device) + ['shell', script],
                    stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                    env=system_environment(), creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
                self._process = process
            reader = threading.Thread(target=self._read, args=(process,), daemon=True)
            reader.start()
            deadline = time.monotonic() + self.timeout
            while process.poll() is None:
                if self.cancelled.wait(.1):
                    raise RuntimeError('命令已取消；已停止本次本机连接，设备端后台任务须自行确认')
                if time.monotonic() >= deadline:
                    raise RuntimeError(f'命令达到 {self.timeout:g} 秒时限，已停止本次本机连接')
                self._emit(kind='output', output=self._tail().rsplit(marker, 1)[0])
            reader.join(2)
            if self._read_error:
                raise RuntimeError(self._read_error)
            if self.cancelled.is_set():
                raise RuntimeError('命令已取消；已停止本次本机连接，设备端后台任务须自行确认')
            text = self._tail()
            tail, found, status = text.rpartition(marker)
            if process.returncode or not found or not status.strip().isdigit():
                raise RuntimeError('命令连接失败或未取得设备端退出码：' + text[-2000:])
            code = int(status.strip())
            tail = tail.rstrip('\r\n')
        except Exception as exc:
            error, tail = str(exc), self._tail().rsplit(marker, 1)[0]
        finally:
            with self._lock:
                process = self._process
            if process is not None:
                try:
                    if process.poll() is None:
                        process.kill()
                    process.wait(timeout=5)
                    if reader:
                        reader.join(1)
                    if reader is None or not reader.is_alive():
                        process.stdout.close()
                except (OSError, subprocess.TimeoutExpired) as exc:
                    error = (error + '\n本机连接清理失败：' + str(exc)).strip()
            if lease:
                self.service.release(lease)
            self.done.set()
            self._emit(kind='finished', output=tail, exit_code=code, error=error)
