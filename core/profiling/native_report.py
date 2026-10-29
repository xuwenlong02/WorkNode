"""Read the documented HiPerf text report without inventing symbols or samples."""
import re
import sqlite3
from contextlib import closing

from .models import ProfilingError, OperationCancelled


def report_database(report, output, cancel=None):
    if report.stat().st_size > 16 * 1024 * 1024:
        raise ProfilingError('HiPerf 报告超过 16 MiB 上限')
    text = report.read_text(encoding='utf-8-sig', errors='replace')
    row = re.compile(r'^\s*(\d+(?:\.\d+)?)%\s+(\d+)\s+(\S+)\s+(\d+)\s+(\d+)\s+(\S+)\s+(.+?)\s*$')
    rows, event, recognized_header = [], '', False
    for index, line in enumerate(text.splitlines()):
        if index % 1000 == 0 and cancel and cancel.is_set():
            raise OperationCancelled('已取消报告解析')
        if line.lower().startswith(('event:', 'event: ')):
            event = line.split(':', 1)[1].strip()
        header = line.lower().split()
        if all(word in header for word in ('count', 'comm', 'pid', 'tid', 'dso', 'func')):
            recognized_header = True
            continue
        match = row.match(line) if recognized_header else None
        if match:
            percent, count, comm, pid, tid, dso, symbol = match.groups()
            if 0 <= float(percent) <= 100:
                rows.append((event, float(percent), int(count), comm, int(pid), int(tid), dso, symbol))
    if not recognized_header:
        raise ProfilingError('HiPerf 报告列格式不受支持；原始报告已保留，不推算热点')
    with closing(sqlite3.connect(output)) as conn:
        conn.execute('CREATE TABLE native_hotspots(event TEXT, overhead_percent REAL, event_count INTEGER, comm TEXT, pid INTEGER, tid INTEGER, dso TEXT, symbol TEXT)')
        conn.executemany('INSERT INTO native_hotspots VALUES(?,?,?,?,?,?,?,?)', rows)
        conn.commit()
    return len(rows)
