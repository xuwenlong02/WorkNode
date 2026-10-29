"""Bounded, project-owned remote capture. Never kill a service by global name."""
import json
import hashlib
from pathlib import Path
import re
import shlex
import threading
import time

from .models import ProfilingError, OperationCancelled
from .store import file_digest


def _transport_down(exc):
    """DeviceService 的超时/无法启动包装：本机通道已死，设备端清理无从谈起。"""
    text = str(exc)
    return '设备命令超时' in text or text.startswith('无法运行')


def _varint(value):
    result = bytearray()
    while value > 127:
        result.append((value & 127) | 128)
        value >>= 7
    result.append(value)
    return bytes(result)


def _message(field, value):
    value = value.encode('utf8') if isinstance(value, str) else value
    return _varint((field << 3) | 2) + _varint(len(value)) + value


def perfetto_config(duration, application='', mode='system', pid=0):
    """TraceConfig/DataSourceConfig/FtraceConfig from public Perfetto protobufs."""
    events = ('sched/sched_switch', 'sched/sched_wakeup', 'power/cpu_frequency', 'power/cpu_idle',
              'sched/sched_blocked_reason', 'block/block_rq_issue', 'block/block_rq_complete')
    ftrace = b''.join(_message(1, event) for event in events)
    ftrace += b''.join(_message(2, name) for name in ('gfx', 'view', 'wm', 'am'))
    if application:
        ftrace += _message(3, application)
    data_source = _message(1, 'linux.ftrace') + _message(100, ftrace)
    buffer = _varint(1 << 3) + _varint(8192)
    result = _message(1, buffer) + _message(2, _message(1, data_source))
    process_config = _varint(2 << 3) + b'\x01' + _varint(4 << 3) + _varint(1000)
    result += _message(2, _message(1, _message(1, 'linux.process_stats') + _message(103, process_config)))
    if mode == 'native_heap':
        heap = _varint(1 << 3) + _varint(4096)
        heap += (_varint(4 << 3) + _varint(pid)) if pid else _message(2, application)
        heap += _message(6, _varint(6 << 3) + _varint(1000))
        heap += _varint(8 << 3) + _varint(8 * 1024 * 1024)
        result += _message(2, _message(1, _message(1, 'android.heapprofd') + _message(105, heap)))
    elif mode == 'native_cpu':
        scope = (_varint(1 << 3) + _varint(pid)) if pid else _message(2, application)
        perf = _message(15, _varint(2 << 3) + _varint(100)) + _message(16, _message(1, scope))
        result += _message(2, _message(1, _message(1, 'linux.perf') + _message(111, perf)))
    if mode in ('system', 'frames'):
        result += _message(2, _message(1, _message(1, 'android.surfaceflinger.frametimeline')))
    return result + _varint(3 << 3) + _varint(duration * 1000)


def hiprofiler_config(duration, output, mode='system', pid=0, categories=(), application=''):
    events = ('sched/sched_switch', 'sched/sched_wakeup', 'sched/sched_wakeup_new',
              'sched/sched_process_exit', 'task/task_newtask', 'task/task_rename', 'power/cpu_frequency', 'power/cpu_idle')
    lines = ['request_id: 1', 'session_config {', ' buffers { pages: 4096 }',
             ' result_file: ' + json.dumps(output), f' sample_duration: {duration * 1000}', '}',
             'plugin_configs {', ' plugin_name: "ftrace-plugin"', ' sample_interval: 1000', ' config_data {']
    lines.extend('  ftrace_events: ' + json.dumps(event) for event in events)
    lines.extend('  hitrace_categories: ' + json.dumps(category) for category in categories)
    if application:
        lines.extend('  hitrace_apps: ' + json.dumps(app) for app in (application, 'render_service', 'com.ohos.sceneboard'))
    lines += ['  buffer_size_kb: 8192', '  flush_interval_ms: 1000', '  flush_threshold_kb: 4096',
              '  parse_ksyms: true', '  clock: "boot"', '  trace_period_ms: 200', '  debug_on: false',
              f'  hitrace_time: {duration}', ' }', '}']
    if mode == 'native_heap':
        from .harmony_native import native_hook_plugin
        lines.append(native_hook_plugin(pid))
    return '\n'.join(lines) + '\n'


class CaptureControl:
    def __init__(self):
        self.stop = threading.Event()
        self.cancel = threading.Event()


class RemoteCapture:
    def __init__(self, devices, store, session_id, control=None, emit=None):
        self.devices, self.store, self.id = devices, store, session_id
        self.control = control or CaptureControl()
        self.emit = emit or (lambda _: None)
        self.directory = store.directory(session_id)
        self.remote = '/data/local/tmp/worknode-profiler-' + session_id
        self.commands, self.warnings, self.daemons = [], [], []
        self.device = None
        self.pid = None
        self.launched = False
        self.finished = False
        self.is_hiprofiler = False
        self.created = False
        self.transport_down = False

    def event(self, phase, message):
        self.emit(dict(phase=phase, message=message, session_id=self.id))

    def shell(self, args, timeout=10, allowed_codes=(0,)):
        self.commands.append(dict(operation='shell', argv=list(args), timeout=timeout))
        try:
            self.store.update(self.id, commands=self.commands[-100:])
        except OSError as exc:
            # Logging failure must not prevent cleanup of an already-started device command.
            if not any(w.startswith('命令日志写入失败') for w in self.warnings):
                self.warnings.append('命令日志写入失败：' + str(exc)[:200])
        # HDC may return transport exit 0 even when the remote command failed.
        marker = '__WN_PROFILER_RC_' + self.id + '='
        script = shlex.join(args) + '; _worknode_status=$?; printf "\\n' + marker + '%s\\n" "$_worknode_status"'
        try:
            output = self.devices.shell(self.device, ['sh', '-c', script], timeout=timeout)
        except Exception as exc:
            if _transport_down(exc):
                # 通道死亡要在收尾前知晓：继续发清理命令只会把本机 HDC 服务再次压垮。
                self.transport_down = True
            raise
        body, found, code = output.rpartition(marker)
        if not found or not re.fullmatch('[0-9]{1,3}', code.strip()):
            raise ProfilingError('设备命令没有返回可验证的远端退出码')
        if int(code.strip()) not in allowed_codes:
            raise ProfilingError(f'设备命令失败（远端 {code.strip()}）：{body[-2000:].strip()}')
        return body.strip()

    def pids(self, name):
        result = self.shell(['pidof', name], allowed_codes=(0, 1))
        if not result.strip():
            return []
        parts = result.split()
        if not all(re.fullmatch('[1-9][0-9]*', part) for part in parts):
            raise ProfilingError('设备进程查询返回异常，不能证明服务不存在：' + result[:500])
        return [int(part) for part in parts]

    def _identity(self, pid):
        command = self.shell(['cat', f'/proc/{pid}/cmdline']).replace('\x00', ' ')
        stat = self.shell(['cat', f'/proc/{pid}/stat'])
        try:
            start = stat[stat.rindex(') ') + 2:].split()[19]
        except (ValueError, IndexError) as exc:
            raise ProfilingError('无法确认采集进程身份，停止操作未执行') from exc
        return command, start

    def _signal(self, pid, token, start='', signal='INT'):
        try:
            command, actual_start = self._identity(pid)
            if token not in command or (start and actual_start != start):
                self.warnings.append(f'PID {pid} 身份已变化，未向其发送信号')
                return False
            self.shell(['kill', '-' + signal, str(pid)])
            return True
        except RuntimeError:
            # It may already have exited; the exit marker remains the success criterion.
            return False

    def _start_daemons(self):
        names = ('hiprofilerd', 'hiprofiler_plugins')
        before = {name: set(self.pids(name)) for name in names}
        if self.pids('hiprofiler_cmd'):
            raise ProfilingError('设备已有 Profiler 采集客户端运行，本工具未接管')
        if all(before.values()):
            # DevEco（OpenHarmonyDevice.startHiProfiler 逆向）对已运行服务也是无条件
            # `hiprofiler_cmd -s` + 等待存在即复用：hiprofilerd 是共享多会话服务。
            # 本工具同样复用：不登记归属（daemons 为空 → 收尾 _stop_daemons 直接跳过），
            # 绝不关闭非本次启动的守护进程（避免抢占 DevEco 或其他项目的会话）。
            self.warnings.append('复用设备上已在运行的共享 Profiler 服务，采集结束不会关闭它：'
                                 + ', '.join(f'{name}={".".join(map(str, sorted(pids)))}' for name, pids in before.items()))
            self.store.update(self.id, owned_daemons=[], shared_daemons={name: sorted(pids) for name, pids in before.items()})
            return
        if any(before.values()):
            # 部分存在时无法安全收尾：新拉起的守护进程只能靠全局 -k 停止，会连带杀掉既有进程。
            raise ProfilingError('设备已有部分 Profiler 服务运行，不能接管；请先结束原有 IDE 会话')
        self.shell(['hiprofiler_cmd', '-s'], timeout=15, allowed_codes=(0, 1))
        for name in names:
            for pid in set(self.pids(name)) - before[name]:
                command, start = self._identity(pid)
                if command.split() and Path(command.split()[0]).name == name:
                    self.daemons.append((pid, name, start))
        self.store.update(self.id, owned_daemons=[dict(pid=pid, name=name, start_time=start) for pid, name, start in self.daemons])
        if not all(self.pids(name) for name in names):
            raise ProfilingError('hiprofiler 服务未就绪，请确认设备开发者模式和 Profiler 权限')

    def _stop_daemons(self):
        if not self.daemons:
            return
        owned = {pid for pid, _, _ in self.daemons}
        current = set(self.pids('hiprofilerd')) | set(self.pids('hiprofiler_plugins'))
        if not current:
            return
        if not current <= owned or self.pids('hiprofiler_cmd'):
            self.warnings.append('Profiler 服务已有其他使用者，未关闭共享服务')
            return
        for pid, name, start in self.daemons:
            if pid not in current:
                continue
            command, actual_start = self._identity(pid)
            if not command.split() or Path(command.split()[0]).name != name or actual_start != start:
                self.warnings.append('Profiler 服务进程身份发生变化，未关闭共享服务')
                return
        # Daemons run under a separate UID; this delegated command is used ONLY
        # after proving all live daemons were started by this capture, never for preexisting ones.
        self.shell(['hiprofiler_cmd', '-k'], allowed_codes=(0, 1))
        remaining = current
        for _ in range(10):
            remaining = (set(self.pids('hiprofilerd')) | set(self.pids('hiprofiler_plugins'))) & owned
            if not remaining:
                return
            time.sleep(.1)
        self.warnings.append('本次启动的 Profiler 服务尚未退出：' + ','.join(map(str, sorted(remaining))))

    def _launch(self, command):
        from .supervisor import detached_capture_script
        self.shell(['sh', '-c', detached_capture_script(command, self.remote)])
        self.launched = True
        for _ in range(20):
            text = self.shell(['sh', '-c', 'cat ' + shlex.quote(self.remote + '/pid') + ' 2>/dev/null || true'])
            if re.fullmatch('[1-9][0-9]*', text.strip()):
                self.pid = int(text)
                return
            time.sleep(.1)
        detail = self.shell(['tail', '-c', '2000', self.remote + '/supervisor.log'], allowed_codes=(0, 1))
        raise ProfilingError('设备采集进程没有生成 PID，未进入录制状态：' + detail)

    def _wait(self, duration):
        deadline = time.monotonic() + duration + 20
        signaled = False
        # hdc.exe 是按调用拉起的客户端进程：0.2 秒一轮远程轮询 ≈ 每秒 5 个 hdc 进程，
        # 长采集会把本机 HDC 服务压到无响应（真机事故：hdc 恢复后重连依然超时）。
        # 改为设备端每轮先睡至多 2 秒再读 exit 文件，客户端拉起次数降低一个量级，
        # 停止请求最迟 ~2 秒内仍会被下一轮发现。
        exit_file = shlex.quote(self.remote + '/exit')
        poll_script = ('i=0; while [ "$i" -lt 2 ]; do [ -f ' + exit_file + ' ] && break; '
                       'sleep 1; i=$((i+1)); done; cat ' + exit_file + ' 2>/dev/null || true')
        while time.monotonic() < deadline:
            text = self.shell(['sh', '-c', poll_script], timeout=15)
            if re.fullmatch('[0-9]{1,3}', text.strip()):
                self.finished = True
                code = int(text)
                if code and not (signaled and code in (130, 143)):
                    output = self.shell(['tail', '-c', '4000', self.remote + '/capture.log'])
                    raise ProfilingError(f'设备采集失败（{code}）：{output}')
                return
            if (self.control.stop.is_set() or self.control.cancel.is_set()) and not signaled:
                if self.is_hiprofiler:
                    # No global -k: other IDEs may use this shared daemon. The bounded session expires safely.
                    self.event('stopping', '已请求停止；等待本次有界 hiprofiler 会话结束，不关闭其他程序的服务')
                else:
                    self._signal(self.pid, self.remote)
                    self.event('stopping', '正在停止本次采集并等待记录写完')
                signaled = True
            time.sleep(.2)
        raise ProfilingError('设备采集超时，正在清理本次会话')

    def run(self, device, options):
        options.validate(device.platform)
        self.device = device
        lease = self.devices.acquire(device, str(self.store.workspace), 'profiler')
        suffix = '.perfetto-trace' if device.platform == 'android' else '.perfdata' if options.mode == 'native_cpu' else '.htrace'
        local = self.directory / ('raw' + suffix)
        remote_file = self.remote + '/raw' + suffix
        try:
            self.event('probing', '正在确认设备采集能力')
            if self.control.cancel.is_set():
                raise OperationCancelled('已取消')
            target_pid = options.pid
            if options.mode in ('native_heap', 'native_cpu'):
                from .targets import resolve_pid
                target_pid, start = resolve_pid(self, options)
                self.store.update(self.id, target_pid=target_pid, target_start_ticks=start)
            tool = 'perfetto' if device.platform == 'android' else 'hiperf' if options.mode == 'native_cpu' else 'hiprofiler_cmd'
            resolved = self.shell(['sh', '-c', 'command -v ' + tool])
            if not resolved.strip().startswith('/'):
                raise ProfilingError('设备未提供 ' + tool)
            help_args = [tool, 'record', '--help'] if tool == 'hiperf' else [tool, '--help']
            help_text = self.shell(help_args, allowed_codes=(0, 1))
            (self.directory / 'collector-help.txt').write_text(help_text, encoding='utf8')
            properties = {}
            probes = {'api': ['getprop', 'ro.build.version.sdk'], 'os': ['getprop', 'ro.build.version.release']} if device.platform == 'android' else {'api': ['param', 'get', 'const.ohos.apiversion'], 'os': ['param', 'get', 'const.ohos.fullname']}
            for key, args in probes.items():
                try:
                    properties[key] = self.shell(args)[:1000]
                except RuntimeError:
                    properties[key] = 'unavailable'
            self.store.update(self.id, collector=tool, device_tool=resolved.strip(),
                              collector_help_sha256=hashlib.sha256(help_text.encode('utf8')).hexdigest(),
                              device_properties=properties, collector_version='device built-in; see OS/API and collector-help.txt',
                              transport=self.devices.tool(device.platform))
            self.shell(['mkdir', '-p', self.remote])
            self.created = True
            if tool == 'perfetto':
                config = self.directory / 'capture.config.pb'
                config.write_bytes(perfetto_config(options.duration, options.application, options.mode, target_pid))
                self.devices.push(device, config, self.remote + '/config.pb')
                command = [tool, '-c', self.remote + '/config.pb', '-o', remote_file]
            elif tool == 'hiperf':
                pid = target_pid
                if '-d' not in help_text or '-o' not in help_text:
                    raise ProfilingError('此版本 hiperf 不支持有界采集参数')
                command = [tool, 'record', '-p', str(pid), '-d', str(options.duration), '-f', '500', '-o', remote_file, '--call-stack', 'dwarf']
                self.store.update(self.id, target_pid=pid)
            else:
                self.is_hiprofiler = True
                # hiprofilerd has a separate UID. Grant write/search on this unique
                # temporary directory, retaining listing permission for its shell owner.
                self.shell(['chmod', '0733', self.remote])
                if '--config' not in help_text and '-c' not in help_text:
                    raise ProfilingError('此版本 hiprofiler_cmd 不支持配置文件采集')
                self._start_daemons()
                plugins = self.shell([tool, '-l'], allowed_codes=(0, 1))
                (self.directory / 'collector-plugins.txt').write_text(plugins, encoding='utf8')
                if 'ftrace-plugin' not in plugins:
                    raise ProfilingError('设备缺少 ftrace-plugin，不能采集系统 Trace')
                if options.mode == 'native_heap' and 'nativehook' not in plugins:
                    raise ProfilingError('设备没有 nativehook 插件，不能采集 Native 堆分配；请使用支持调试的系统/应用')
                categories = []
                try:
                    available = self.shell(['hitrace', '--list_categories'])
                    (self.directory / 'collector-categories.txt').write_text(available, encoding='utf8')
                    wanted = ('sched', 'freq', 'idle', 'ability', 'ace', 'graphic', 'window', 'app', 'animation', 'multimodalinput')
                    categories = [name for name in wanted if re.search(r'^\s*' + name + r'\s+-', available, re.MULTILINE)]
                except RuntimeError as exc:
                    self.warnings.append('无法枚举 HiTrace 分类，只采集已配置的调度事件：' + str(exc)[:300])
                config = self.directory / 'capture.config.txt'
                config.write_text(hiprofiler_config(options.duration, remote_file, options.mode, target_pid, categories, options.application), encoding='utf8')
                self.devices.push(device, config, self.remote + '/config.txt')
                command = [tool, '-c', self.remote + '/config.txt', '-o', remote_file, '-t', str(options.duration)]
            self.store.update(self.id, status='starting', collector_command=command, remote_directory=self.remote)
            self.event('starting', '正在启动采集并确认设备进程')
            self._launch(command)
            self.store.update(self.id, status='recording', collector_pid=self.pid)
            self.event('recording', f'正在采集（最长 {options.duration} 秒）')
            self._wait(options.duration)
            self.event('pulling', '正在拉取原始记录')
            size_text = self.shell(['sh', '-c', 'wc -c < ' + shlex.quote(remote_file)])
            if not size_text.strip().isdigit() or not 0 < int(size_text.strip()) <= 1024 * 1024 * 1024:
                output = self.shell(['tail', '-c', '4000', self.remote + '/capture.log'])
                raise ProfilingError('远端记录为空、大小无效或超过 1 GiB，未拉取。采集器输出：' + output[-2000:])
            self.devices.pull(device, remote_file, local, timeout=120)
            digest, size = file_digest(local)
            self.store.update(self.id, raw_file=local.name, sha256=digest, size=size)
            if tool == 'hiperf' and not self.control.cancel.is_set():
                self.event('analyzing', '正在由设备 HiPerf 生成真实热点报告')
                try:
                    report = self.shell(['hiperf', 'report', '-i', remote_file, '--limit-percent', '1'], timeout=60)
                    if len(report.encode('utf8')) > 16 * 1024 * 1024:
                        raise ProfilingError('HiPerf 报告超过上限')
                    (self.directory / 'native-report.txt').write_text(report, encoding='utf8')
                    self.store.update(self.id, report_file='native-report.txt', report_source='device hiperf report')
                except RuntimeError as exc:
                    self.warnings.append('HiPerf 报告生成失败，原始采样已保留：' + str(exc)[:500])
            try:
                self.devices.pull(device, self.remote + '/capture.log', self.directory / 'capture.log', timeout=10)
            except RuntimeError:
                pass
            if self.control.cancel.is_set():
                raise OperationCancelled('采集已结束，原始记录已保留；分析已取消')
            return local
        finally:
            dead = self.transport_down
            unconfirmed = self.launched and not self.pid and not self.finished
            try:
                if self.launched and not dead:
                    try:
                        self.devices.pull(device, self.remote + '/capture.log', self.directory / 'capture.log', timeout=10)
                    except RuntimeError as exc:
                        if _transport_down(exc):
                            dead = True
                if self.pid and not self.finished and not dead:
                    self._signal(self.pid, self.remote, signal='TERM')
                if not dead:
                    self._stop_daemons()
                if self.created and not dead and not unconfirmed and self.remote == '/data/local/tmp/worknode-profiler-' + self.id:
                    self.shell(['rm', '-rf', self.remote], timeout=10)
            except Exception as exc:
                dead = dead or _transport_down(exc)
                self.warnings.append('设备断连或清理失败：' + str(exc)[:500])
            if dead:
                # 采集命令都带时长上限，设备端进程会自行结束；通道已死时继续发清理
                # 命令，只会把刚恢复的 HDC 服务再次压垮（真机：恢复后重连依然超时）。
                self.warnings.append('设备通道无响应，已跳过设备端清理；远端临时目录待设备恢复后可手动清理：'
                                     + self.remote)
            elif unconfirmed:
                self.warnings.append('采集启动状态未确认，已保留设备端日志和临时目录：' + self.remote)
            try:
                self.store.update(self.id, warnings=self.warnings, commands=self.commands[-100:])
            finally:
                self.devices.release(lease)
