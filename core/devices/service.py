"""Local HDC/ADB commands and process-wide exclusive device leases."""
from __future__ import annotations
from dataclasses import replace
from contextlib import contextmanager
import os
from pathlib import Path
import shlex
from urllib.parse import urlsplit
import subprocess
import threading
import time
import uuid

from .models import DeviceRef, DeviceLease, DeviceBusyError
from .tools import ToolPaths, system_environment
from .file_transfer import check_hdc_transfer
from .hdc_errors import check_hdc_rejection


class DeviceService:
    def __init__(self, paths=None, runner=None):
        self.paths = paths or ToolPaths()
        self._runner = runner
        self._lock = threading.RLock()
        self._leases = {}
        self.discovery_errors = {}
        self._commands = {}
        self._operations = {}
        self._local = threading.local()

    @contextmanager
    def operation(self, owner):
        """Scope a finite file/device operation so project close can cancel its client."""
        cancelled = threading.Event()
        token = uuid.uuid4().hex
        previous = getattr(self._local, 'operation', None)
        self._local.operation = (str(owner), token, cancelled)
        with self._lock:
            self._operations[token] = (str(owner), cancelled)
        try:
            yield cancelled
        finally:
            with self._lock:
                self._operations.pop(token, None)
            self._local.operation = previous

    def cancel_owner(self, owner):
        with self._lock:
            for operation_owner, cancelled in self._operations.values():
                if operation_owner == str(owner):
                    cancelled.set()
            processes = [process for process, operation_owner in self._commands.values() if operation_owner == str(owner)]
        for process in processes:
            try:
                process.kill()
            except OSError:
                pass

    def _execute(self, argv, timeout, on_tick=None):
        options = dict(stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                       creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0), env=system_environment())
        if self._runner is not None:
            return self._runner(argv, timeout=timeout, **options)
        operation = getattr(self._local, 'operation', None)
        with self._lock:
            if operation and operation[2].is_set():
                raise RuntimeError('设备操作已取消')
            process = subprocess.Popen(argv, **options)
            self._commands[id(process)] = (process, operation[0] if operation else '')
        try:
            try:
                if on_tick is None:
                    stdout, stderr = process.communicate(timeout=timeout)
                else:
                    deadline = time.monotonic() + timeout
                    while True:
                        remaining = deadline - time.monotonic()
                        if remaining <= 0:
                            raise subprocess.TimeoutExpired(argv, timeout)
                        try:
                            stdout, stderr = process.communicate(timeout=min(.5, remaining))
                            break
                        except subprocess.TimeoutExpired:
                            if operation and operation[2].is_set():
                                raise RuntimeError('设备操作已取消')
                            remaining = deadline - time.monotonic()
                            if remaining > 0:
                                on_tick(remaining)
            except BaseException:
                process.kill()
                process.communicate()
                raise
            if operation and operation[2].is_set():
                raise RuntimeError('设备操作已取消')
            return subprocess.CompletedProcess(argv, process.returncode, stdout, stderr)
        finally:
            with self._lock:
                self._commands.pop(id(process), None)

    def tool(self, platform):
        return self.paths.resolve(platform)

    def run(self, argv, timeout=20, binary=False, *, on_tick=None):
        try:
            result = self._execute([str(x) for x in argv], timeout, on_tick=on_tick)
        except subprocess.TimeoutExpired as exc:
            name = Path(str(argv[0])).name
            hint = ('；HDC 服务或设备通道无响应（hdc：' + str(argv[0]) + '）。重连后仍超时，可在设备投屏页的“HDC 恢复…”中手动恢复；'
                    '若恢复后仍失败，请检查本机是否混用多个版本的 hdc（SDK / DevEco / 命令行工具）。'
                    if name.lower() in ('hdc', 'hdc.exe') else '')
            raise RuntimeError(f'设备命令超时（{timeout} 秒）：{name}' + hint) from exc
        except OSError as exc:
            raise RuntimeError(f'无法运行 {argv[0]}：{exc}') from exc
        if result.returncode:
            text = (result.stderr or result.stdout).decode('utf-8', errors='replace')[-8000:]
            raise RuntimeError(f'设备命令失败（{result.returncode}）：{text.strip()}')
        if len(result.stdout) > 32 * 1024 * 1024:
            raise RuntimeError('设备命令输出超过 32 MiB，请使用文件传输')
        return result.stdout if binary else result.stdout.decode('utf-8', errors='replace').strip()

    def argv(self, device):
        return [self.tool(device.platform), '-s' if device.platform == 'android' else '-t', device.serial]

    def discover(self, platform=None):
        devices, errors = [], {}
        for kind in ((platform,) if platform else ('android', 'harmony')):
            try:
                if kind == 'android':
                    text = self.run([self.tool(kind), 'devices', '-l'], timeout=12)
                    for line in text.splitlines():
                        line = line.strip()
                        if not line or line.startswith(('List of devices', '*')):
                            continue
                        parts = line.split()
                        if len(parts) < 2:
                            continue
                        serial, state = parts[:2]
                        props = dict(p.split(':', 1) for p in parts[2:] if ':' in p)
                        devices.append(DeviceRef(kind, serial, props.get('model', serial).replace('_', ' '), state, props))
                else:
                    text = self.run([self.tool(kind), 'list', 'targets'], timeout=12)
                    for line in text.splitlines():
                        line = line.strip()
                        if not line or line == '[Empty]':
                            continue
                        if line.startswith('[') or any(c.isspace() for c in line):
                            raise RuntimeError('无法识别 HDC 设备列表：' + line[:150])
                        devices.append(DeviceRef(kind, line, line))
            except (RuntimeError, ValueError) as exc:
                errors[kind] = str(exc)
        with self._lock:
            self.discovery_errors = errors
        return list({d.key: d for d in devices}.values())

    def shell(self, device, args, timeout=20, *, bundle=''):
        if not isinstance(args, (list, tuple)) or not args or not all(isinstance(x, str) and '\x00' not in x for x in args):
            raise ValueError('shell 参数必须为非空字符串数组')
        # HDC can return host status 0 when the remote command failed. Authenticate
        # the command's completion with an unpredictable marker and its real status.
        marker = '__WORKNODE_EXIT_' + uuid.uuid4().hex + '__'
        script = shlex.join(args) + '; _worknode_status=$?; printf '\
                 + shlex.quote('\n' + marker + '%s\n') + ' "$_worknode_status"'
        scope = []
        if bundle:
            from .sandbox_files import checked_bundle
            scope = ['-b', checked_bundle(device, bundle)]
        output = self.run(self.argv(device) + ['shell'] + scope + [script], timeout=timeout)
        body, found, status = output.rpartition(marker)
        if not found or not status.strip().isdigit():
            if device.platform == 'harmony':
                check_hdc_rejection(output, bundle)
            raise RuntimeError('设备端命令没有返回完整退出状态：' + output[-2000:])
        code = int(status.strip())
        if code:
            raise RuntimeError(f'设备端命令失败（{code}）：{body.strip()[-4000:]}')
        return body.strip()

    def push(self, device, local, remote, timeout=120, *, bundle='', on_tick=None):
        if not Path(local).is_file():
            raise ValueError('本地文件不存在：' + str(local))
        cmd = ['push'] if device.platform == 'android' else ['file', 'send']
        if bundle:
            from .sandbox_files import checked_bundle
            cmd += ['-b', checked_bundle(device, bundle)]
        expected_size = Path(local).stat().st_size
        options = dict(on_tick=on_tick) if on_tick is not None else {}
        output = self.run(self.argv(device) + cmd + [str(local), str(remote)], timeout=timeout, **options)
        return check_hdc_transfer(output, expected_size, bundle=bundle) if device.platform == 'harmony' else output

    def pull(self, device, remote, local, timeout=120, *, bundle=''):
        Path(local).parent.mkdir(parents=True, exist_ok=True)
        cmd = ['pull'] if device.platform == 'android' else ['file', 'recv']
        if bundle:
            from .sandbox_files import checked_bundle
            cmd += ['-b', checked_bundle(device, bundle)]
        output = self.run(self.argv(device) + cmd + [str(remote), str(local)], timeout=timeout)
        return check_hdc_transfer(output, bundle=bundle) if device.platform == 'harmony' else output

    def details(self, device):
        queries = {'model': ['getprop', 'ro.product.model'], 'os': ['getprop', 'ro.build.version.release'],
                   'api': ['getprop', 'ro.build.version.sdk'], 'abi': ['getprop', 'ro.product.cpu.abi']}
        if device.platform == 'harmony':
            queries = {'model': ['param', 'get', 'const.product.model'], 'os': ['param', 'get', 'const.ohos.fullname'],
                       'api': ['param', 'get', 'const.ohos.apiversion'], 'abi': ['param', 'get', 'const.product.cpu.abilist']}
        props = dict(device.properties)
        for key, args in queries.items():
            props[key] = self.shell(device, args, timeout=10)
        return replace(device, name=props.get('model') or device.name, properties=props)

    @staticmethod
    def endpoint(value):
        if (not isinstance(value, str) or len(value) > 512 or any(c.isspace() or ord(c) < 32 for c in value)
                or any(c in value for c in '/\\?#@')):
            raise ValueError('请输入设备的 IP:端口；IPv6 使用 [地址]:端口')
        try:
            parsed = urlsplit('//' + value)
            valid = parsed.hostname and parsed.port and 1 <= parsed.port <= 65535
        except ValueError:
            valid = False
        if not valid or value.startswith('-'):
            raise ValueError('请输入设备的 IP:端口；IPv6 使用 [地址]:端口')
        return value

    def connect(self, platform, endpoint):
        endpoint = self.endpoint(endpoint)
        tool = self.tool(platform)
        command = 'connect' if platform == 'android' else 'tconn' if platform == 'harmony' else None
        if command is None:
            raise ValueError('未知设备平台')
        output = self.run([tool, command, endpoint], timeout=20)
        # HDC and ADB can report transport failure with a zero host exit status.
        if any(word in output.casefold() for word in ('fail', 'unable', 'cannot', 'error', 'refused')):
            raise RuntimeError('连接设备失败：' + output)
        return output or '连接命令已完成，请刷新核对设备状态'

    def disconnect(self, device, owner='device-manager'):
        self.endpoint(device.serial)  # USB devices are not detached through a TCP command.
        lease = self.acquire(replace(device, state='device'), owner, 'disconnect')
        try:
            argv = ([self.tool('android'), 'disconnect', device.serial] if device.platform == 'android'
                    else [self.tool('harmony'), 'tconn', device.serial, '-remove'])
            output = self.run(argv, timeout=15)
            if device.platform == 'harmony':
                check_hdc_rejection(output, label='断开设备失败')
            elif any(word in output.casefold() for word in ('failed', 'cannot', 'error')):
                raise RuntimeError('断开设备失败：' + output)
            return output
        finally:
            self.release(lease)

    def _force_kill_hdc_processes(self):
        """hdc kill 超时（服务端已卡死，客户端等不到回应）时的升级手段：直接结束本机 hdc 进程。

        仅 Windows；taskkill 的输出是本地化文本，不解析内容，能执行即视为已尽力。"""
        if os.name != 'nt':
            return False
        try:
            self._execute(['taskkill', '/F', '/IM', 'hdc.exe'], 8)
            return True
        except (OSError, subprocess.TimeoutExpired, RuntimeError):
            return False

    def _verify_hdc_targets(self, tool):
        """start 之后的服务端验证：刚重启的服务端首次应答可能抖动，有界重试；取消立即穿透。"""
        error = None
        for attempt in range(3):
            try:
                output = self.run([tool, 'list', 'targets'], timeout=5)
                check_hdc_rejection(output, label='HDC 服务检查失败')
                return
            except RuntimeError as exc:
                if '设备操作已取消' in str(exc):
                    raise
                error = exc
                if attempt < 2:
                    time.sleep(1.5)
        raise error

    def restart_hdc(self, owner='device-recovery'):
        """Explicit user action only; refuse to interrupt any leased Harmony task."""
        lease = self.acquire(DeviceRef('harmony', '*'), owner, 'HDC 服务恢复')
        try:
            tool = self.tool('harmony')
            operation = getattr(self._local, 'operation', None)
            if operation and operation[2].is_set():
                raise RuntimeError('设备操作已取消')
            notes = []
            # Once stopping starts, always finish the bounded start attempt.
            # Closing the dialog cancels reconnect, without leaving HDC stopped.
            with self.operation(str(owner) + ':hdc-restart'):
                try:
                    output = self.run([tool, 'kill'], timeout=8)
                    check_hdc_rejection(output, label='HDC 服务停止失败')
                except RuntimeError as exc:
                    if '设备命令超时' not in str(exc):
                        raise
                    # kill 超时 = 服务端已卡死（真机事故：恢复后重连依然超时）。DevEco
                    # 同样是直接结束 hdc 进程再重启，而不是继续等 kill 回应。
                    if self._force_kill_hdc_processes():
                        notes.append('hdc kill 超时（服务无响应），已强制结束本机 hdc 进程')
                    else:
                        notes.append('hdc kill 超时（服务无响应），强制结束本机 hdc 进程未完成，'
                                     '请手动结束 hdc 进程后重试')
                finally:
                    output = self.run([tool, 'start'], timeout=8)
                    check_hdc_rejection(output, label='HDC 服务启动失败')
                self._verify_hdc_targets(tool)
            result = '本机 HDC 服务已重启'
            if notes:
                result += '；' + '；'.join(notes)
            return result
        except RuntimeError as exc:
            raise RuntimeError('HDC 恢复未完成：' + str(exc)
                + '。可退出占用 HDC 的工具后重试，或在 SDK 的 toolchains 目录手动执行 hdc kill、hdc start。') from exc
        finally:
            self.release(lease)

    def acquire(self, device, owner, purpose):
        if device.state != 'device':
            raise RuntimeError(f'设备不可操作：{device.state}；请在设备上完成授权并刷新')
        if not owner or not purpose:
            raise ValueError('设备会话需要 owner 和 purpose')
        with self._lock:
            for lease in self._leases.values():
                same = lease.device.platform == device.platform and (
                    lease.device.serial == device.serial or '*' in (lease.device.serial, device.serial))
                if same:
                    # Explicit interactive tools share only within one project.
                    # Profiler, Hypium, other projects and duplicate shells stay exclusive.
                    pair = {lease.purpose,str(purpose)}
                    if (lease.owner == str(owner) and lease.device.key == device.key and len(pair) == 2
                            and '设备终端' in pair and pair <= {'设备终端','设备投屏','screenshot','install','recording','command'}):
                        continue
                    raise DeviceBusyError(f'设备正由 {lease.owner} 使用（{lease.purpose}），请先停止该会话')
            lease = DeviceLease(uuid.uuid4().hex, device, str(owner), str(purpose))
            self._leases[lease.id] = lease
            return lease

    def release(self, lease):
        with self._lock:
            if self._leases.get(lease.id) == lease:
                self._leases.pop(lease.id, None)

    def leases(self, device=None):
        with self._lock:
            return [l for l in self._leases.values() if device is None or l.device.key == device.key or
                    (l.device.platform == device.platform and l.device.serial == '*')]

    def screenshot(self, device, destination):
        destination = Path(destination)
        destination.parent.mkdir(parents=True, exist_ok=True)
        if device.platform == 'android':
            data = self.run(self.argv(device) + ['exec-out', 'screencap', '-p'], binary=True)
            if not data.startswith(b'\x89PNG\r\n\x1a\n'):
                raise RuntimeError('设备未返回有效 PNG 截图')
            destination.write_bytes(data)
        else:
            remote = '/data/local/tmp/worknode-shot-' + uuid.uuid4().hex + '.png'
            try:
                self.shell(device, ['snapshot_display', '-f', remote])
                self.pull(device, remote, destination)
                if not destination.read_bytes().startswith(b'\x89PNG\r\n\x1a\n'):
                    raise RuntimeError('设备未返回有效 PNG 截图')
            finally:
                self.shell(device, ['rm', '-f', remote], timeout=10)
        return str(destination)

    def install(self, device, path):
        source = Path(path)
        expected = '.apk' if device.platform == 'android' else '.hap'
        if not source.is_file() or source.suffix.lower() != expected:
            raise ValueError('请选择 ' + expected + ' 安装包')
        if device.platform == 'android':
            output = self.run(self.argv(device) + ['install', '-r', str(source)], timeout=180)
            if 'Success' not in output:
                raise RuntimeError(output or '安装未返回成功结果')
            return output
        remote = '/data/local/tmp/worknode-install-' + uuid.uuid4().hex + '.hap'
        try:
            self.push(device, source, remote)
            result = self.shell(device, ['bm', 'install', '-p', remote], timeout=180)
            if 'success' not in result.lower():
                raise RuntimeError(result or '安装未返回成功结果')
            return result
        finally:
            self.shell(device, ['rm', '-f', remote], timeout=10)


_service = None
_service_lock = threading.Lock()


def get_device_service():
    global _service
    with _service_lock:
        if _service is None:
            _service = DeviceService()
        return _service
