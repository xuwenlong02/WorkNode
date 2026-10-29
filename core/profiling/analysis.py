"""Bounded offline trace recognition, native parsing, and read-only SQLite queries."""
import json
import hashlib
from contextlib import closing
import os
from pathlib import Path
import sqlite3
import signal
import subprocess
import time
import uuid

from .models import ProfilingError, OperationCancelled
from .store import atomic_json
from .native_report import report_database

MAX_SQL_BYTES = 16 * 1024
MAX_QUERY_ROWS = 200
MAX_QUERY_COLUMNS = 128
MAX_QUERY_BYTES = 512 * 1024


def identify(path):
    path = Path(path)
    with path.open('rb') as stream:
        head = stream.read(8192)
    if not head:
        raise ProfilingError('记录文件为空')
    if head.startswith(b'SQLite format 3\x00'):
        return 'sqlite'
    if head.startswith(b'JAVA PROFILE 1.0.'):
        return 'heap_snapshot'
    if head.startswith(b'PERFILE2') or head.startswith(b'2ELIFREP'):
        return 'perf_data'
    stripped = head.lstrip(b'\xef\xbb\xbf \r\n\t')
    if stripped.startswith((b'{', b'[')):
        if b'"worknode_profile"' in head:
            return 'process_samples'
        if b'"snapshot"' in head or path.suffix.lower() == '.heapsnapshot':
            return 'heap_snapshot'
        if b'"traceEvents"' in head or stripped.startswith(b'['):
            return 'chrome_json'
        if b'"nodes"' in head and (b'"samples"' in head or path.suffix.lower() == '.cpuprofile'):
            return 'cpu_profile'
        raise ProfilingError('JSON 不是支持的 Trace、CPU Profile、堆快照或进程采样')
    if b'count' in head and b'comm' in head and b'dso' in head and b'func' in head:
        return 'hiperf_report'
    from .diagnostic_import import report_kind
    if report_kind(head):
        return 'diagnostic_report'
    if b'# tracer:' in head or b'tracing_mark_write:' in head or b' sched_switch:' in head:
        return 'ftrace'
    if path.suffix.lower() in ('.htrace', '.sys'):
        return 'htrace'
    if path.suffix.lower() in ('.log', '.txt') and path.stat().st_size <= 16 * 1024 * 1024:
        # Reports may occur after an application's ordinary log preamble.
        from .diagnostic_import import report_kind
        if report_kind(path.read_bytes()):
            return 'diagnostic_report'
    # Trace is a protobuf with repeated length-delimited TracePacket field 1.
    # This is a candidate until the real processor validates it, never proof by suffix alone.
    if head[:1] == b'\x0a' and path.suffix.lower() in ('.trace', '.pftrace', '.pbtrace', '.perfetto-trace', '.pb'):
        return 'perfetto'
    raise ProfilingError('无法识别记录格式；支持 Perfetto、htrace/ftrace、perf.data、Chrome Trace JSON、cpuprofile 和 SQLite')


def run_native(argv, cwd, log_path, timeout=120, cancel=None, check=True):
    """Keep binary/large data off pipes; reap only the process tree created here."""
    started = time.monotonic()
    process_options = {'creationflags': subprocess.CREATE_NO_WINDOW} if os.name == 'nt' else {'start_new_session': True}
    with Path(log_path).open('wb') as log:
        process = subprocess.Popen([str(x) for x in argv], cwd=str(cwd), stdin=subprocess.DEVNULL,
                                   stdout=log, stderr=subprocess.STDOUT,
                                   **process_options)
        try:
            while process.poll() is None:
                if cancel and cancel.is_set():
                    raise OperationCancelled('已取消分析')
                if time.monotonic() - started > timeout:
                    raise ProfilingError(f'分析命令超时（{timeout} 秒）')
                if Path(log_path).stat().st_size > 8 * 1024 * 1024:
                    raise ProfilingError('分析器输出超过 8 MiB 上限')
                time.sleep(.05)
        finally:
            if process.poll() is None:
                if os.name == 'nt':
                    subprocess.run(['taskkill.exe', '/PID', str(process.pid), '/T', '/F'],
                                   stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                   timeout=10, creationflags=subprocess.CREATE_NO_WINDOW)
                else:
                    try:
                        os.killpg(process.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                process.wait(timeout=10)
    with Path(log_path).open('rb') as stream:
        stream.seek(max(0, Path(log_path).stat().st_size - 32 * 1024))
        output = stream.read().decode('utf-8', errors='replace')
    if check and process.returncode:
        raise ProfilingError(f'分析器退出码 {process.returncode}：{output[-3000:].strip()}')
    return output.strip()


def _open_readonly(path):
    conn = sqlite3.connect(Path(path).resolve().as_uri() + '?mode=ro&immutable=1', uri=True, timeout=.2)
    conn.enable_load_extension(False)
    conn.execute('PRAGMA query_only=ON')
    conn.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 8 * 1024 * 1024)
    conn.setlimit(sqlite3.SQLITE_LIMIT_SQL_LENGTH, MAX_SQL_BYTES)
    conn.setlimit(sqlite3.SQLITE_LIMIT_COLUMN, MAX_QUERY_COLUMNS)
    return conn


def query_database(path, sql, row_limit=200, timeout=2.0, cancel=None):
    if not isinstance(sql, str) or not sql.strip() or len(sql.encode('utf8')) > MAX_SQL_BYTES:
        raise ProfilingError('SQL 必须为不超过 16 KiB 的单条查询')
    row_limit = max(1, min(int(row_limit), MAX_QUERY_ROWS))
    deadline = time.monotonic() + min(max(float(timeout), .01), 5.0)
    allowed = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION, sqlite3.SQLITE_RECURSIVE}

    def authorize(action, one, two, *_):
        if action not in allowed:
            return sqlite3.SQLITE_DENY
        if action == sqlite3.SQLITE_FUNCTION and (two or '').lower() in ('load_extension', 'readfile', 'writefile', 'fts3_tokenizer'):
            return sqlite3.SQLITE_DENY
        return sqlite3.SQLITE_OK

    try:
        with closing(_open_readonly(path)) as conn:
            conn.set_authorizer(authorize)
            conn.set_progress_handler(lambda: int(time.monotonic() > deadline or bool(cancel and cancel.is_set())), 1000)
            cursor = conn.execute(sql)
            if cursor.description is None:
                raise ProfilingError('只允许只读 SELECT 查询')
            rows, truncated, used = [], False, 0
            columns = [c[0] for c in cursor.description]
            used += len(json.dumps(columns, ensure_ascii=False).encode('utf8'))
            while len(rows) < row_limit:
                if time.monotonic() > deadline or (cancel and cancel.is_set()):
                    raise ProfilingError('查询已到达时间或取消限制')
                value = cursor.fetchone()
                if value is None:
                    break
                row = [(v[:4096] + '…' if len(v) > 4096 else v) if isinstance(v, str)
                       else f'<{len(v)} bytes>' if isinstance(v, bytes) else v for v in value]
                encoded_size = len(json.dumps(row, ensure_ascii=False).encode('utf8'))
                if used + encoded_size > MAX_QUERY_BYTES:
                    truncated = True
                    break
                used += encoded_size
                rows.append(row)
            else:
                truncated = cursor.fetchone() is not None
            return dict(columns=columns, rows=rows, truncated=truncated,
                        output_bytes=used, output_budget=MAX_QUERY_BYTES)
    except (sqlite3.Error, ValueError) as exc:
        if cancel and cancel.is_set():
            raise OperationCancelled('已取消查询') from exc
        raise ProfilingError(f'查询失败（只读、最多 {row_limit} 行、限时 {timeout:g} 秒）：{exc}') from exc


def database_summary(path, cancel=None):
    tables = query_database(path, "SELECT name FROM sqlite_master WHERE type IN ('table','view') AND name NOT LIKE 'sqlite_%' ORDER BY (substr(name,1,2)='__'), name", 100, cancel=cancel)['rows']
    result = dict(tables=[], metrics={}, notes=[])
    with closing(_open_readonly(path)) as conn:
        for (name,) in tables:
            # SQLite identifiers come from its schema, never from a UI field.
            try:
                columns = [row[1] for row in conn.execute('PRAGMA table_info("' + name.replace('"', '""') + '")')][:100]
            except sqlite3.Error:
                # Perfetto exports some optional views whose SQL functions are processor-only.
                continue
            result['tables'].append(dict(name=name, columns=columns))
    names = {t['name']: set(t['columns']) for t in result['tables']}
    candidates = [name for name in ('sched', 'sched_slice', 'slice', 'callstack', 'cpu_usage', 'measure', 'counter', 'process', 'thread') if name in names]
    for name in candidates:
        try:
            result['metrics'][name + '_rows'] = query_database(path, 'SELECT COUNT(*) FROM "' + name + '"', cancel=cancel)['rows'][0][0]
        except ProfilingError as exc:
            result['notes'].append(str(exc))
    for name in ('sched', 'sched_slice'):
        if {'cpu', 'dur'} <= names.get(name, set()):
            result['cpu_running_time'] = query_database(path, f'SELECT cpu, SUM(dur) AS running_ns FROM "{name}" WHERE dur > 0 GROUP BY cpu ORDER BY cpu', 100, cancel=cancel)
            result['schedule_table'] = name
            break
    if {'name', 'dur'} <= names.get('slice', set()):
        result['longest_slice_groups'] = query_database(path, 'SELECT name, COUNT(*) AS occurrences, SUM(dur) AS total_duration_ns FROM slice WHERE dur > 0 GROUP BY name ORDER BY total_duration_ns DESC LIMIT 20', cancel=cancel)
    for name in ('slice', 'sched', 'sched_slice'):
        if {'ts', 'dur'} <= names.get(name, set()):
            result['time_range_ns'] = query_database(path, f'SELECT MIN(ts) AS start_ns, MAX(ts + dur) AS end_ns FROM "{name}" WHERE dur >= 0', cancel=cancel)['rows'][0]
            break
    if {'utid', 'dur'} <= names.get('sched', set()) and {'utid', 'tid', 'name'} <= names.get('thread', set()):
        result['top_threads'] = query_database(path, 'SELECT t.name,t.tid,SUM(s.dur) AS running_ns FROM sched s JOIN thread t ON t.utid=s.utid WHERE s.dur > 0 GROUP BY s.utid ORDER BY running_ns DESC LIMIT 20', cancel=cancel)
    elif {'itid', 'dur'} <= names.get('sched_slice', set()) and {'itid', 'tid', 'name'} <= names.get('thread', set()):
        result['top_threads'] = query_database(path, 'SELECT t.name,t.tid,SUM(s.dur) AS running_ns FROM sched_slice s JOIN thread t ON t.itid=s.itid WHERE s.dur > 0 GROUP BY s.itid ORDER BY running_ns DESC LIMIT 20', cancel=cancel)
        result['thread_id_column'] = 'itid'
    if 'native_hotspots' in names:
        result['native_hotspots'] = query_database(path, 'SELECT symbol,overhead_percent,event_count,comm,pid,tid,dso,event FROM native_hotspots ORDER BY overhead_percent DESC LIMIT 100', cancel=cancel)
    if not candidates and 'native_hotspots' not in names and 'cpu_nodes' not in names:
        result['notes'].append('未发现支持的指标表；请查看表结构并执行只读 SQL，不显示推算指标。')
    return result


def _cpu_profile_database(raw, output, cancel=None):
    if raw.stat().st_size > 64 * 1024 * 1024:
        raise ProfilingError('cpuprofile JSON 超过 64 MiB，暂不支持内存加载')
    data = json.loads(raw.read_text(encoding='utf-8-sig'))
    if not isinstance(data, dict) or not isinstance(data.get('nodes'), list):
        raise ProfilingError('cpuprofile 结构无效')
    samples, deltas = data.get('samples', []), data.get('timeDeltas', [])
    if not isinstance(samples, list) or not isinstance(deltas, list) or len(samples) != len(deltas):
        raise ProfilingError('cpuprofile samples 与 timeDeltas 不一致')
    with closing(sqlite3.connect(output)) as conn:
        conn.executescript('CREATE TABLE cpu_nodes(id INTEGER PRIMARY KEY, function_name TEXT, url TEXT, line INTEGER); CREATE TABLE cpu_samples(node_id INTEGER, duration_us INTEGER);')
        for node in data['nodes']:
            frame = node.get('callFrame', {})
            conn.execute('INSERT INTO cpu_nodes VALUES(?,?,?,?)', (int(node['id']), str(frame.get('functionName', '')), str(frame.get('url', '')), int(frame.get('lineNumber', -1)) + 1))
        for index, (node, delta) in enumerate(zip(samples, deltas)):
            if index % 1000 == 0 and cancel and cancel.is_set():
                raise OperationCancelled('已取消分析')
            if not isinstance(node, int) or not isinstance(delta, (int, float)) or delta < 0:
                raise ProfilingError('cpuprofile 采样值无效')
            conn.execute('INSERT INTO cpu_samples VALUES(?,?)', (node, int(delta)))
        conn.commit()


class Analyzer:
    def __init__(self, tool_resolver):
        self.resolve_tool = tool_resolver

    def analyze(self, raw, directory, cancel=None):
        raw, directory = Path(raw), Path(directory)
        kind = identify(raw)
        temporary = directory / ('analysis-' + uuid.uuid4().hex + '.sqlite')
        target = directory / 'analysis.sqlite'
        tool, version, command = '', '', []
        extra = {}
        try:
            if kind == 'sqlite':
                # The raw copy remains authoritative; queries never write to this database.
                db = raw
            elif kind in ('perf_data', 'hiperf_report'):
                report = directory / 'native-report.txt' if kind == 'perf_data' else raw
                if kind == 'perf_data' and not report.is_file():
                    try:
                        tool = self.resolve_tool('hiperf')
                    except RuntimeError as exc:
                        raise ProfilingError('perf.data 需要 HiPerf 报告；请配置 hiperf_host 分析器，或使用连接设备的 Native CPU 采集自动生成报告') from exc
                    command = [tool, 'report', '-i', str(raw), '--limit-percent', '1', '-o', str(report)]
                    run_native(command, directory, directory / 'native-report.log', 120, cancel)
                    if not report.is_file():
                        raise ProfilingError('hiperf_host 没有生成报告')
                report_database(report, temporary, cancel)
                os.replace(temporary, target)
                db = target
            elif kind == 'cpu_profile':
                _cpu_profile_database(raw, temporary, cancel)
                os.replace(temporary, target)
                db = target
            elif kind in ('heap_snapshot', 'process_samples', 'diagnostic_report'):
                from .heap_snapshot import parse_heap
                from .diagnostic_import import sample_database, diagnostic_database
                parser = {'heap_snapshot': parse_heap, 'process_samples': sample_database,
                          'diagnostic_report': diagnostic_database}[kind]
                extra = parser(raw, temporary, cancel)
                os.replace(temporary, target)
                db = target
            else:
                key = 'trace_streamer' if kind in ('htrace', 'ftrace', 'perf_data') else 'trace_processor'
                tool = self.resolve_tool(key)
                if Path(tool).suffix.lower() in ('.py', '.cmd', '.bat'):
                    raise ProfilingError('请配置已经安装的分析器二进制；不自动运行下载包装脚本')
                version = run_native([tool, '-v' if key == 'trace_streamer' else '--version'], directory,
                                     directory / 'analyzer-version.log', 15, cancel, check=False)[:1000]
                command = [tool, '-l', 'I', str(raw), '-e', str(temporary)] if key == 'trace_streamer' else [tool, '-e', str(temporary), str(raw)]
                run_native(command, directory, directory / 'analysis.log', 120, cancel)
                if not temporary.is_file() or temporary.stat().st_size < 16:
                    raise ProfilingError('分析器没有生成数据库；请检查工具版本和记录格式')
                with temporary.open('rb') as stream:
                    if stream.read(16) != b'SQLite format 3\x00':
                        raise ProfilingError('分析器生成的文件不是 SQLite 数据库')
                os.replace(temporary, target)
                db = target
            result = database_summary(db, cancel)
            result.update(extra)
            from .timeline_analysis import enrich_summary
            result.update(enrich_summary(db, result, cancel))
            result.update(format=kind, database=db.name, analyzer=tool or 'WorkNode SQLite/CPU Profile', tool_version=version,
                          command=command, source_file=raw.name)
            if tool:
                with Path(tool).open('rb') as stream:
                    result['analyzer_sha256'] = hashlib.file_digest(stream, 'sha256').hexdigest()
            if kind == 'cpu_profile':
                result['cpu_sample_hotspots'] = query_database(db, 'SELECT n.function_name,n.url,n.line,COUNT(*) AS samples,SUM(s.duration_us) AS sampled_us FROM cpu_samples s JOIN cpu_nodes n ON n.id=s.node_id GROUP BY n.id ORDER BY sampled_us DESC LIMIT 30', cancel=cancel)
            atomic_json(directory / 'summary.json', result)
            return result
        finally:
            temporary.unlink(missing_ok=True)
