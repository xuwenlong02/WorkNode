"""Suggested regression files from indexed imports; never claim runtime coverage."""
from pathlib import PurePosixPath
import re


def is_test_file(file):
    path = PurePosixPath(file.replace('\\', '/').lower())
    return (any(part in ('test', 'tests', '__tests__', 'spec', 'specs') for part in path.parts[:-1]) or
            bool(re.search(r'(^test_|_test\.|\.(?:test|spec)\.)', path.name)))


def regression_tests(conn, affected, limit=100):
    matches = {file: dict(file=file, basis='affected_test_file', confidence='inferred', via=[]) for file in affected if is_test_file(file)}
    files, scanned = sorted(affected), 0
    truncated = False
    for start in range(0, len(files), 400):
        batch = files[start:start + 400]
        rows = conn.execute('SELECT s.file_path,t.file_path FROM edges e JOIN nodes s ON s.id=e.source_id '
                            'JOIN nodes t ON t.id=e.target_id WHERE e.type=\'IMPORTS\' AND s.type=\'File\' '
                            'AND t.type=\'File\' AND t.file_path IN (' + ','.join('?' for _ in batch) + ') '
                            'ORDER BY s.file_path,t.file_path LIMIT ?', batch + [10001 - scanned])
        for source, target in rows:
            scanned += 1
            if scanned > 10000:
                truncated = True
                break
            if is_test_file(source):
                row = matches.setdefault(source, dict(file=source, basis='file_import_heuristic', confidence='inferred', via=[]))
                if target not in row['via']:
                    row['via'].append(target)
        if truncated:
            break
    values = [matches[key] for key in sorted(matches)]
    return dict(regression_tests=values[:limit], regression_tests_total=len(values),
                regression_tests_truncated=truncated or len(values) > limit,
                regression_tests_note='按已索引 IMPORTS 和测试文件命名推导，未执行测试；未命中不代表无需回归。')
