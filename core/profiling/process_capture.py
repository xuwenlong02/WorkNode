"""Selected-process resource sampling, language heap snapshots and diagnostic logs."""
from datetime import datetime, timezone
from pathlib import Path
import re
import shlex
import time

from .capture import RemoteCapture
from .models import OperationCancelled, ProfilingError
from .store import atomic_json, file_digest
from .targets import resolve_pid


def parse_proc_sections(output, marker):
    sections = {}
    current = None
    for line in output.splitlines():
        if line.startswith(marker + ' '):
            current = line[len(marker) + 1:]
            sections[current] = []
        elif current is not None:
            sections[current].append(line)
    result = {}
    status = '\n'.join(sections.get('status', []))
    for key, field in [('VmRSS', 'rss_bytes'), ('VmHWM', 'peak_rss_bytes'), ('VmSwap', 'swap_bytes')]:
        match = re.search(r'^' + key + r':\s+(\d+)\s+kB', status, re.MULTILINE)
        if match:
            result[field] = int(match[1]) * 1024
    threads = re.search(r'^Threads:\s+(\d+)', status, re.MULTILINE)
    if threads:
        result['threads'] = int(threads[1])
    stat = '\n'.join(sections.get('stat', []))
    try:
        fields = stat[stat.rindex(') ') + 2:].split()
        result['cpu_ticks'] = int(fields[11]) + int(fields[12])
        result['start_ticks'] = fields[19]
    except (ValueError, IndexError):
        pass
    system = '\n'.join(sections.get('system', []))
    total = re.search(r'^cpu\s+([0-9 ]+)$', system, re.MULTILINE)
    if total:
        result['system_ticks'] = sum(map(int, total[1].split()[:8]))
        result['cores'] = len(re.findall(r'^cpu\d+\s', system, re.MULTILINE))
    io = '\n'.join(sections.get('io', []))
    for field in ('read_bytes', 'write_bytes'):
        match = re.search(r'^' + field + r':\s*(\d+)', io, re.MULTILINE)
        if match:
            result[field] = int(match[1])
    return result


def parse_memory(output, platform):
    output = output.replace('\r', '')
    result = {}
    if platform == 'android':
        pss = re.search(r'TOTAL PSS:\s*(\d+)', output)
        if pss:
            result['pss_bytes'] = int(pss[1]) * 1024
    total = re.search(r'^\s*(?:TOTAL|Total)\s+((?:\d+[ \t]+)*\d+)[ \t]*$', output, re.MULTILINE)
    if total:
        numbers = list(map(int, total[1].split()))
        result.setdefault('pss_bytes', numbers[0] * 1024)
        dirty = 4 if platform == 'harmony' else 1
        if len(numbers) > dirty:
            result['private_dirty_bytes'] = numbers[dirty] * 1024
    for label, field in [('Native Heap', 'native_heap_bytes'), ('Dalvik Heap', 'java_heap_bytes'), ('Java Heap', 'java_heap_bytes')]:
        line = re.search(r'^\s*' + label + r'\s+((?:\d+[ \t]+)*\d+)[ \t]*$', output, re.MULTILINE | re.IGNORECASE)
        if line:
            numbers = list(map(int, line[1].split()))
            if len(numbers) >= 7:
                result[field] = numbers[-2] * 1024
    if platform == 'harmony':
        ark = re.search(r'^\s*ark ts heap\s+(\d+)', output, re.MULTILINE | re.IGNORECASE)
        if ark:
            result['ark_heap_pss_bytes'] = int(ark[1]) * 1024
    return result


class ProcessCapture(RemoteCapture):
    def run(self, device, options):
        options.validate(device.platform)
        self.device = device
        lease = self.devices.acquire(device, str(self.store.workspace), 'profiler')
        try:
            if self.control.cancel.is_set():
                raise OperationCancelled('已取消')
            pid, start = resolve_pid(self, options)
            self.store.update(self.id, target_pid=pid, target_start_ticks=start, collector=options.mode, status='recording')
            self.event('recording', '正在采集所选应用：' + (options.application or str(pid)))
            if options.mode == 'heap_snapshot':
                return self._heap(device, pid)
            if options.mode == 'race_log':
                return self._diagnostic_log(device, pid, options.duration)
            return self._sample(device, pid, start, options)
        finally:
            try:
                if self.created and self.remote == '/data/local/tmp/worknode-profiler-' + self.id:
                    try:
                        self.shell(['rm', '-rf', '--', self.remote])
                    except RuntimeError as exc:
                        self.warnings.append('本次临时目录清理失败：' + str(exc)[:500])
                self.store.update(self.id, warnings=self.warnings, commands=self.commands[-100:])
            finally:
                self.devices.release(lease)

    def _finish(self, raw):
        digest, size = file_digest(raw)
        self.store.update(self.id, raw_file=raw.name, sha256=digest, size=size)
        if self.control.cancel.is_set():
            raise OperationCancelled('采集已取消，已保存取得的数据')
        return raw

    def _sample(self, device, pid, start, options):
        marker = '__WN_SAMPLE_' + self.id + '__'
        paths = dict(status=f'/proc/{pid}/status', stat=f'/proc/{pid}/stat', io=f'/proc/{pid}/io', system='/proc/stat')
        script = '; '.join('printf "\\n' + marker + ' ' + key + '\\n"; head -c 16384 '
                           + shlex.quote(path) + ' 2>/dev/null || true' for key, path in paths.items())
        samples, notes = [], set()
        started_at = datetime.now(timezone.utc).isoformat()
        deadline = time.monotonic() + options.duration
        raw = self.directory / 'raw.process.json'
        try:
            while True:
                if self.control.cancel.is_set():
                    break
                sample = parse_proc_sections(self.shell(['sh', '-c', script]), marker)
                if sample.get('start_ticks') != start:
                    raise ProfilingError('目标进程已退出、身份信息不可读或 PID 身份变化，采样已停止')
                sample['ts_ns'] = time.monotonic_ns()
                if options.mode == 'memory':
                    command = ['hidumper', '--mem', str(pid)] if device.platform == 'harmony' else ['dumpsys', 'meminfo', str(pid)]
                    try:
                        sample.update(parse_memory(self.shell(command, timeout=15), device.platform))
                    except RuntimeError as exc:
                        notes.add('PSS/堆指标不可用：' + str(exc)[:300])
                for key, description in [('rss_bytes', 'RSS'), ('cpu_ticks', 'CPU ticks'), ('read_bytes', '进程 I/O')]:
                    if key not in sample:
                        notes.add(description + ' 无访问权限或当前设备未提供；该指标留空')
                samples.append(sample)
                self.event('recording', f'已取得 {len(samples)} 个资源样本')
                if self.control.stop.is_set() or time.monotonic() >= deadline:
                    break
                for _ in range(5):
                    if self.control.cancel.wait(.2) or self.control.stop.is_set():
                        break
        finally:
            if samples:
                atomic_json(raw, dict(worknode_profile=1, mode=options.mode, platform=device.platform,
                    application=options.application, pid=pid, clock='host_monotonic_ns',
                    started_at=started_at, samples=samples, notes=sorted(notes)))
                digest, size = file_digest(raw)
                self.store.update(self.id, raw_file=raw.name, sha256=digest, size=size)
        if not samples:
            raise OperationCancelled('采集取消，尚无样本')
        return self._finish(raw)

    def _heap(self, device, pid):
        if device.platform == 'harmony':
            from .ark_heap_capture import capture_ark_heap
            raw = self.directory / 'raw.heapsnapshot'
            application = self.store.read(self.id).get('application', '')
            result = capture_ark_heap(self.devices, device, pid, raw, self.control.cancel,
                                      self.emit, application=application)
            self.commands.extend(result.get('commands', []))
            self.warnings.extend(result.get('warnings', []))
            self.store.update(self.id, heap_transport='ark_websocket', heap_chunks=result.get('chunks'))
            return self._finish(raw)
        self.shell(['mkdir', '-p', self.remote])
        self.created = True
        self.shell(['chmod', '0733', self.remote])
        remote = self.remote + '/heap.hprof'
        self.shell(['am', 'dumpheap', str(pid), remote], timeout=60)
        raw = self.directory / 'raw.hprof'
        previous = None
        for _ in range(30):
            if self.control.cancel.is_set():
                raise OperationCancelled('已取消堆快照等待')
            try:
                size = self.shell(['stat', '-c', '%s', remote])
            except RuntimeError:
                size = ''
            if size.isdecimal() and 0 < int(size) <= 1024 * 1024 * 1024 and size == previous:
                break
            previous = size
            self.control.cancel.wait(.5)
        else:
            raise ProfilingError('堆快照尚未写完、大小无效或超过 1 GiB')
        self.event('pulling', '正在拉取语言堆快照')
        self.devices.pull(device, remote, raw, timeout=120)
        return self._finish(raw)

    def _diagnostic_log(self, device, pid, duration):
        seen, lines = set(), []
        deadline = time.monotonic() + duration
        while not self.control.cancel.is_set():
            args = ['hilog', '-x', '-z', '2000', '-P', str(pid)] if device.platform == 'harmony' else ['logcat', '-d', '--pid=' + str(pid), '-v', 'threadtime', '-t', '2000']
            output = self.shell(args, timeout=15)
            for line in output.splitlines()[-4000:]:
                if line not in seen:
                    seen.add(line)
                    lines.append(line)
            if sum(len(line) for line in lines) > 8 * 1024 * 1024:
                raise ProfilingError('诊断日志超过 8 MiB，请缩短采集时间')
            if self.control.stop.is_set() or time.monotonic() >= deadline:
                break
            self.control.cancel.wait(1)
        raw = self.directory / 'raw.diagnostics.log'
        raw.write_text('WorkNode diagnostic capture v1\n' + ('\n'.join(lines) or '没有捕获日志'), encoding='utf8')
        self.warnings.append('竞态检测需要应用启用 ThreadSanitizer 等插桩；普通日志无报告不代表不存在竞态或泄漏')
        self.warnings.append('日志可能包含开始采集前已在进程缓冲区中的内容，不能只按本次采集时长归因')
        return self._finish(raw)
