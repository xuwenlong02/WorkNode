"""Bounded import of detector reports and WorkNode process samples.

Report markers follow LLVM sanitizer and LeakCanary's published text formats.
The source remains authoritative: importing a report does not rerun its detector.
"""
from contextlib import closing
import json
import math
from pathlib import Path
import re
import sqlite3

from .models import OperationCancelled, ProfilingError

MAX_INPUT_BYTES = 16 * 1024 * 1024
MAX_ISSUES = 1000
MAX_FRAMES = 200
MAX_SAMPLES = 20000
DIAGNOSTIC_HEADER = 'WorkNode diagnostic capture v1'
SAMPLE_FIELDS = ('rss_bytes', 'pss_bytes', 'private_dirty_bytes', 'native_heap_bytes',
                 'java_heap_bytes', 'ark_heap_pss_bytes', 'cpu_ticks', 'system_ticks', 'cores', 'read_bytes',
                 'write_bytes', 'threads', 'fd_count')


def _cancel(cancel):
    if cancel and cancel.is_set():
        raise OperationCancelled('已取消离线诊断解析')


def _text(raw):
    path = Path(raw)
    if path.stat().st_size > MAX_INPUT_BYTES:
        raise ProfilingError('诊断报告或进程采样超过 16 MiB 上限')
    with path.open('rb') as stream:
        contents = stream.read(MAX_INPUT_BYTES + 1)
    if len(contents) > MAX_INPUT_BYTES:
        raise ProfilingError('诊断报告或进程采样超过 16 MiB 上限')
    return contents.decode('utf-8-sig', errors='replace')


def report_kind(head):
    """Recognition helper for Analyzer; a marker is not proof of report completeness."""
    if isinstance(head, bytes):
        head = head.decode('utf8', errors='replace')
    if head.lstrip('\ufeff').splitlines()[:1] == [DIAGNOSTIC_HEADER]:
        return 'diagnostic_report'
    if re.search(r'(?:WARNING|ERROR):\s*(?:ThreadSanitizer|AddressSanitizer|LeakSanitizer):', head):
        return 'diagnostic_report'
    if 'GC Root:' in head or ('LeakCanary' in head and any(marker in head for marker in (
            'HEAP ANALYSIS RESULT', 'APPLICATION LEAKS', 'LIBRARY LEAKS'))):
        return 'diagnostic_report'
    return ''


def _frames(lines):
    result, thread = [], ''
    for line in lines:
        match = re.search(r'by (?:thread (T\d+)|(?P<main>main thread))', line)
        if match:
            thread = match.group(1) or 'main'
        stack = re.search(r'#(\d{1,6})\s+(?:0x[0-9a-fA-F]+\s+)?(?:in\s+)?(.+)', line)
        if stack:
            body = stack.group(2).strip()
            location = re.search(r'\s+([^\s]+?):(\d{1,10})(?::\d+)?(?:\s|$)', body)
            function = body[:location.start()].strip() if location else body
            result.append((thread, int(stack.group(1)), function[:2048],
                           location.group(1)[:2048] if location else '',
                           int(location.group(2)) if location else None))
        elif re.search(r'[├╰][─→]|\s↓\s', line):
            # Retention references are not stack frames; preserve their literal chain.
            result.append(('reference_path', len(result), line.strip()[:2048], '', None))
        if len(result) == MAX_FRAMES:
            break
    return result


def _reports(text, cancel=None):
    lines = text.splitlines()
    starts = []
    marker = re.compile(r'(?:WARNING|ERROR):\s*(ThreadSanitizer|AddressSanitizer|LeakSanitizer):\s*(.+)')
    for index, line in enumerate(lines):
        if index % 1000 == 0:
            _cancel(cancel)
        match = marker.search(line)
        if match:
            tool, detail = match.groups()
            kind = 'data_race' if tool == 'ThreadSanitizer' and 'data race' in detail.lower() else (
                'memory_leak' if tool == 'LeakSanitizer' or 'detected memory leaks' in detail.lower()
                else 'memory_error' if tool == 'AddressSanitizer' else 'thread_sanitizer')
            starts.append((index, kind, f'{tool}: {detail.strip()}'))
        elif 'GC Root:' in line:
            starts.append((max(0, index - 1), 'memory_leak', 'LeakCanary 对象保留引用链'))
        if len(starts) > MAX_ISSUES:
            raise ProfilingError('诊断报告超过 1000 个问题上限；请拆分报告')
    result = []
    for offset, (start, kind, title) in enumerate(starts):
        end = starts[offset + 1][0] if offset + 1 < len(starts) else len(lines)
        chunk = lines[start:end]
        # A summary terminates this detector report; trailing application logs are not evidence.
        for n, line in enumerate(chunk):
            if n and ('SUMMARY: ' in line or (kind == 'memory_leak' and 'HEAP ANALYSIS RESULT' in line)):
                chunk = chunk[:n + 1]
                break
        evidence = '\n'.join(chunk)[:32768]
        result.append((kind, title[:2048], 'error' if kind != 'thread_sanitizer' else 'warning',
                       evidence, _frames(chunk)))
    return result


def diagnostic_database(raw, output_sqlite, cancel=None):
    """Import report findings, never infer the absence of errors from an empty report."""
    _cancel(cancel)
    text = _text(raw)
    if not report_kind(text):
        raise ProfilingError('未识别到 TSan、ASan、LSan 或 LeakCanary 诊断报告')
    reports = _reports(text, cancel)
    with closing(sqlite3.connect(output_sqlite)) as conn:
        conn.executescript('''
            CREATE TABLE diagnostic_issues(id INTEGER PRIMARY KEY,kind TEXT,title TEXT,severity TEXT,message TEXT);
            CREATE TABLE diagnostic_frames(issue_id INTEGER,thread_id TEXT,frame_index INTEGER,function TEXT,file TEXT,line INTEGER);
            CREATE TABLE diagnostic_metadata(key TEXT PRIMARY KEY,value TEXT);
        ''')
        for index, (kind, title, severity, message, frames) in enumerate(reports, 1):
            _cancel(cancel)
            conn.execute('INSERT INTO diagnostic_issues VALUES(?,?,?,?,?)', (index, kind, title, severity, message))
            conn.executemany('INSERT INTO diagnostic_frames VALUES(?,?,?,?,?,?)',
                             [(index,) + frame for frame in frames])
        conn.execute('INSERT INTO diagnostic_metadata VALUES(?,?)', ('source', Path(raw).name))
        conn.commit()
    # Late import keeps the public SQL sandbox in one module without an import cycle.
    from .analysis import query_database
    issues = query_database(output_sqlite, 'SELECT * FROM diagnostic_issues ORDER BY id', cancel=cancel)
    return {'diagnostic_findings': issues, 'diagnostic_issues': issues,
            'diagnostic_frames': query_database(output_sqlite, 'SELECT * FROM diagnostic_frames ORDER BY issue_id,frame_index', cancel=cancel),
            'notes': ['报告未包含可解析的问题；这不表示应用没有泄漏或数据竞争。'] if not reports else []}


def _number(value, label, *, optional=False):
    if value is None and optional:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)) or (isinstance(value, float) and not math.isfinite(value)):
        raise ProfilingError(f'进程采样 {label} 必须是有限非负整数')
    if value < 0 or value != int(value) or value > 2**63 - 1:
        raise ProfilingError(f'进程采样 {label} 超出非负 64 位整数范围')
    return int(value)


def sample_database(raw, output, cancel=None):
    """Store actual counters and derived deltas; unavailable metrics remain NULL."""
    _cancel(cancel)
    try:
        data = json.loads(_text(raw))
    except (ValueError, RecursionError) as exc:
        raise ProfilingError('进程采样 JSON 无效') from exc
    if not isinstance(data, dict) or data.get('worknode_profile') != 1:
        raise ProfilingError('不是 WorkNode 进程采样记录')
    samples = data.get('samples')
    if not isinstance(samples, list) or not samples or len(samples) > MAX_SAMPLES:
        raise ProfilingError('进程采样必须包含 1 到 20000 个采样点')
    rows, previous = [], None
    for index, sample in enumerate(samples):
        if index % 100 == 0:
            _cancel(cancel)
        if not isinstance(sample, dict):
            raise ProfilingError('进程采样点必须是对象')
        values = {'ts_ns': _number(sample.get('ts_ns'), 'ts_ns')}
        values.update({field: _number(sample.get(field), field, optional=True) for field in SAMPLE_FIELDS})
        if values['cores'] is not None and not 1 <= values['cores'] <= 4096:
            raise ProfilingError('进程采样 CPU 核数无效')
        cpu, read_rate, write_rate = None, None, None
        if previous:
            delta_ns = values['ts_ns'] - previous['ts_ns']
            if delta_ns <= 0:
                raise ProfilingError('进程采样时间戳必须严格递增')
            if all(values[x] is not None and previous[x] is not None for x in ('cpu_ticks', 'system_ticks')):
                process_delta = values['cpu_ticks'] - previous['cpu_ticks']
                system_delta = values['system_ticks'] - previous['system_ticks']
                cores = values['cores']
                if cores and previous['cores'] == cores and system_delta > 0 and 0 <= process_delta <= system_delta:
                    cpu = 100.0 * process_delta * cores / system_delta
            rates = []
            for field in ('read_bytes', 'write_bytes'):
                now, before = values[field], previous[field]
                rates.append((now - before) * 1e9 / delta_ns if now is not None and before is not None and now >= before else None)
            read_rate, write_rate = rates
        rows.append(tuple(values[x] for x in ('ts_ns',) + SAMPLE_FIELDS) + (cpu, read_rate, write_rate))
        previous = values
    columns = ('ts_ns',) + SAMPLE_FIELDS + ('cpu_percent', 'read_bytes_per_second', 'write_bytes_per_second')
    with closing(sqlite3.connect(output)) as conn:
        conn.execute('CREATE TABLE process_samples(' + ','.join(f'{x} ' + ('REAL' if x in columns[-3:] else 'INTEGER') for x in columns) + ')')
        conn.execute('CREATE TABLE process_sample_metadata(key TEXT PRIMARY KEY,value TEXT)')
        conn.executemany('INSERT INTO process_samples VALUES(' + ','.join('?' for _ in columns) + ')', rows)
        metadata = {key: data.get(key, '') for key in ('mode', 'platform', 'application', 'pid', 'started_at')}
        notes = data.get('notes', [])
        if not isinstance(notes, list) or len(notes) > 200 or any(not isinstance(note, str) or len(note) > 4096 for note in notes):
            raise ProfilingError('进程采样备注格式无效')
        metadata['notes'] = notes
        conn.executemany('INSERT INTO process_sample_metadata VALUES(?,?)',
                         [(key, json.dumps(value, ensure_ascii=False)) for key, value in metadata.items()])
        conn.commit()
    from .analysis import query_database
    return {'process_samples': query_database(output, 'SELECT * FROM process_samples ORDER BY ts_ns', cancel=cancel),
            'notes': notes + ['CPU 百分比以单核 100% 计；只有有效的进程/系统 tick 差值和稳定 CPU 核数才显示。']}
