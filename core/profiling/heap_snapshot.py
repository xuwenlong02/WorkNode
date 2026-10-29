"""Bounded, offline heap evidence. Sizes are shallow, never retained sizes.

V8/Ark JSON is read incrementally; HPROF is scanned without loading array payloads
into memory. A failed or cancelled import never replaces the published database.
"""
from collections import deque, OrderedDict
from contextlib import closing
import os
from pathlib import Path
import sqlite3
import tempfile

from .models import OperationCancelled, ProfilingError

MAX_FILE_BYTES = 2 * 1024**3
MAX_OBJECTS = 5_000_000
MAX_EDGES = 20_000_000
MAX_PATH_VISITS = 100_000
MAX_PATH_DEPTH = 256
TABLE_LIMIT = 200
MAX_DATABASE_BYTES = 2 * 1024**3
MAX_DISPLAY_CHARS = 2048


class TextCache:
    """An LRU whose text budget also covers unusually long producer names."""
    def __init__(self):
        self.values, self.chars = OrderedDict(), 0

    def resolve(self, key, lookup):
        if key in self.values:
            self.values.move_to_end(key)
            return self.values[key]
        value = lookup()
        if len(value) <= 4096:
            while self.values and (len(self.values) >= 4096 or self.chars + len(value) > 1024 * 1024):
                _, removed = self.values.popitem(last=False)
                self.chars -= len(removed)
            self.values[key] = value
            self.chars += len(value)
        return value


def check_cancel(cancel):
    if cancel is not None and cancel.is_set():
        raise OperationCancelled('已取消堆快照分析')


class HeapWriter:
    """Shared batched sink; all importers use the same size/count bounds."""
    def __init__(self, conn, cancel):
        self.conn, self.cancel = conn, cancel
        self.objects = self.edges = 0
        self.object_batch, self.edge_batch = [], []
        self.object_chars = self.edge_chars = 0

    def object(self, object_id, name, node_type, size, *, class_name=None, size_basis='reported'):
        self.objects += 1
        if self.objects > MAX_OBJECTS:
            raise ProfilingError(f'堆对象超过 {MAX_OBJECTS:,} 个上限')
        if not isinstance(size, int) or not 0 <= size <= 2**63 - 1:
            raise ProfilingError('堆对象浅大小无效或超过 SQLite 整数范围')
        self.object_batch.append((str(object_id), name, node_type, size, class_name or name, size_basis))
        self.object_chars += len(name) + len(class_name or name) + len(node_type)
        if len(self.object_batch) >= 2000 or self.object_chars >= 1024 * 1024:
            self.flush_objects()

    def edge(self, source, target, name, edge_type='reference', strong=True):
        self.edges += 1
        if self.edges > MAX_EDGES:
            raise ProfilingError(f'堆引用超过 {MAX_EDGES:,} 条上限')
        self.edge_batch.append((str(source), str(target), str(name), edge_type, int(strong)))
        self.edge_chars += len(str(name)) + len(edge_type)
        if len(self.edge_batch) >= 2000 or self.edge_chars >= 1024 * 1024:
            self.flush_edges()

    def root(self, object_id, kind='root'):
        if str(object_id) != '0':
            self.conn.execute('INSERT OR IGNORE INTO heap_roots VALUES(?,?)', (str(object_id), kind))

    def flush_objects(self):
        check_cancel(self.cancel)
        self.conn.executemany('INSERT INTO heap_objects VALUES(?,?,?,?,?,?)', self.object_batch)
        self.object_batch.clear()
        self.object_chars = 0

    def flush_edges(self):
        check_cancel(self.cancel)
        self.conn.executemany('INSERT INTO heap_edges VALUES(?,?,?,?,?)', self.edge_batch)
        self.edge_batch.clear()
        self.edge_chars = 0

    def flush(self):
        self.flush_objects()
        self.flush_edges()


def _schema(conn):
    conn.executescript('''
        PRAGMA journal_mode=OFF;
        PRAGMA synchronous=OFF;
        PRAGMA temp_store=FILE;
        PRAGMA page_size=4096;
        PRAGMA cache_size=-16384;
        PRAGMA max_page_count=524288;
        CREATE TABLE heap_objects(object_id TEXT PRIMARY KEY, name TEXT NOT NULL,
            node_type TEXT NOT NULL, shallow_size INTEGER NOT NULL,
            class_name TEXT NOT NULL, size_basis TEXT NOT NULL);
        CREATE TABLE heap_edges(source TEXT NOT NULL, target TEXT NOT NULL, name TEXT NOT NULL,
            edge_type TEXT NOT NULL, strong INTEGER NOT NULL);
        CREATE TABLE heap_roots(object_id TEXT PRIMARY KEY, kind TEXT NOT NULL);
        CREATE TABLE heap_classes(class_name TEXT PRIMARY KEY, object_count INTEGER, shallow_bytes INTEGER);
        CREATE TABLE heap_metadata(key TEXT PRIMARY KEY, value TEXT);
    ''')


def _table(conn, sql, args=()):
    cursor = conn.execute(sql, args)
    rows, bytes_used, truncated = [], 0, False
    for row in cursor:
        values = [value[:MAX_DISPLAY_CHARS] + '…' if isinstance(value, str) and len(value) > MAX_DISPLAY_CHARS else value for value in row]
        size = sum(len(value.encode('utf8')) if isinstance(value, str) else 16 for value in values)
        if bytes_used + size > 512 * 1024:
            truncated = True
            break
        truncated |= values != list(row)
        rows.append(values)
        bytes_used += size
    return {'columns': [col[0] for col in cursor.description], 'rows': rows, 'truncated': truncated}


def parse_heap(raw, output_sqlite, cancel=None):
    """Import a heap file atomically, returning real counts and bounded result tables.

    Limits: input 2 GiB, 5 million objects, 20 million references. Individual
    JSON/HPROF strings and JSON metadata are bounded by their respective readers.
    Existing output is preserved on malformed input, cancellation, or I/O failure.
    """
    raw, output = Path(raw), Path(output_sqlite)
    if raw.resolve() == output.resolve():
        raise ProfilingError('堆输入文件与分析数据库不能相同')
    check_cancel(cancel)
    if not 0 < raw.stat().st_size <= MAX_FILE_BYTES:
        raise ProfilingError('堆快照为空或超过 2 GiB 上限')
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.heap-import-', dir=output.parent) as temporary:
        database = Path(temporary) / 'heap.sqlite'
        try:
            with closing(sqlite3.connect(database)) as conn:
                _schema(conn)
                conn.set_progress_handler(lambda: int(cancel is not None and cancel.is_set()), 2000)
                writer = HeapWriter(conn, cancel)
                with raw.open('rb') as stream:
                    signature = stream.read(32)
                if signature.startswith(b'JAVA PROFILE '):
                    from .heap_hprof import read_hprof
                    info = read_hprof(raw, writer)
                else:
                    from .heap_json import read_json_heap
                    info = read_json_heap(raw, writer, Path(temporary))
                writer.flush()
                if not writer.objects:
                    raise ProfilingError('堆快照没有对象')
                # Dangling HPROF references may point to VM/internal objects absent
                # from the file. Preserve them as evidence; do not fabricate nodes.
                conn.executescript('''
                    CREATE INDEX heap_edge_targets ON heap_edges(target, strong);
                    CREATE INDEX heap_edge_sources ON heap_edges(source);
                    INSERT INTO heap_classes
                        SELECT class_name, COUNT(*), SUM(shallow_size)
                        FROM heap_objects GROUP BY class_name;
                ''')
                for key, value in info.items():
                    conn.execute('INSERT INTO heap_metadata VALUES(?,?)', (key, str(value)))
                statistics = dict(zip(('objects', 'shallow_bytes', 'classes'), conn.execute(
                    'SELECT COUNT(*), COALESCE(SUM(shallow_size),0), COUNT(DISTINCT class_name) FROM heap_objects').fetchone()))
                statistics.update({'references': writer.edges, 'roots': conn.execute('SELECT COUNT(*) FROM heap_roots').fetchone()[0],
                                   'size_semantics': info['size_semantics'], 'format': info['format'],
                                   'producer': info.get('producer', info['format']),
                                   'retained_size_computed': False})
                summary = {
                    'heap_statistics': statistics,
                    'heap_classes': _table(conn, 'SELECT class_name,object_count,shallow_bytes FROM heap_classes '
                                          'ORDER BY shallow_bytes DESC,object_count DESC,class_name LIMIT 200'),
                    'heap_largest_objects': _table(conn, 'SELECT object_id,name,node_type,shallow_size,size_basis FROM heap_objects '
                                                  'ORDER BY shallow_size DESC,object_id LIMIT 200'),
                    'limitations': info['limitations'],
                }
                conn.commit()
                check_cancel(cancel)
            os.replace(database, output)
            return summary
        except (sqlite3.Error, UnicodeError, ValueError, OverflowError) as error:
            check_cancel(cancel)
            if isinstance(error, sqlite3.Error) and getattr(error, 'sqlite_errorcode', None) == sqlite3.SQLITE_FULL:
                raise ProfilingError('堆分析数据库超过 2 GiB 上限，或磁盘空间不足') from error
            raise ProfilingError(f'堆快照格式无效：{error}') from error


def _readonly(path, cancel):
    check_cancel(cancel)
    conn = sqlite3.connect(Path(path).resolve().as_uri() + '?mode=ro&immutable=1', uri=True)
    try:
        conn.execute('PRAGMA query_only=ON')
        conn.enable_load_extension(False)
        conn.execute('SELECT object_id FROM heap_objects LIMIT 0')
        conn.set_progress_handler(lambda: int(cancel is not None and cancel.is_set()), 1000)
        return conn
    except BaseException:
        conn.close()
        raise


def heap_path(database, object_id, cancel=None):
    """Shortest recorded strong reference path, roots -> selected object.

    The reverse BFS is bounded (100k nodes / depth 256). A missing path is not
    evidence that an object is unreachable: roots/edges can be absent in a dump.
    """
    object_id = str(object_id).strip()
    if not object_id or len(object_id) > 128:
        raise ProfilingError('堆对象 ID 无效')
    try:
        with closing(_readonly(database, cancel)) as conn:
            if not conn.execute('SELECT 1 FROM heap_objects WHERE object_id=?', (object_id,)).fetchone():
                aliases = []
                if conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='heap_node_ids'").fetchone():
                    aliases = conn.execute('SELECT object_id FROM heap_node_ids WHERE raw_object_id=? LIMIT 2', (object_id,)).fetchall()
                if len(aliases) > 1:
                    raise ProfilingError('该原始对象 ID 对应多个 Ark 节点，请使用对象列表中的完整 ID')
                if not aliases:
                    raise ProfilingError(f'堆对象不存在：{object_id}')
                object_id = aliases[0][0]
            queue = deque([(object_id, 0)])
            toward_target = {object_id: None}
            root, truncated, scanned_edges = None, False, 0
            while queue:
                check_cancel(cancel)
                current, depth = queue.popleft()
                if conn.execute('SELECT 1 FROM heap_roots WHERE object_id=?', (current,)).fetchone():
                    root = current
                    break
                if depth >= MAX_PATH_DEPTH:
                    truncated = True
                    continue
                for source, name, edge_type in conn.execute(
                        'SELECT source,name,edge_type FROM heap_edges WHERE target=? AND strong=1', (current,)):
                    scanned_edges += 1
                    if scanned_edges % 2000 == 0:
                        check_cancel(cancel)
                    if source in toward_target:
                        continue
                    if len(toward_target) >= MAX_PATH_VISITS:
                        truncated = True
                        break
                    toward_target[source] = (current, name, edge_type)
                    queue.append((source, depth + 1))
                if len(toward_target) >= MAX_PATH_VISITS:
                    break
            nodes, edges, current = [], [], root
            while current is not None:
                row = conn.execute('SELECT object_id,name,node_type,shallow_size FROM heap_objects WHERE object_id=?', (current,)).fetchone()
                nodes.append({'object_id': current, 'name': row[1][:MAX_DISPLAY_CHARS] if row else '(未记录的根对象)',
                              'node_type': row[2] if row else 'unknown', 'shallow_size': row[3] if row else None})
                link = toward_target[current]
                if link is None:
                    break
                target, name, edge_type = link
                edges.append({'source': current, 'target': target, 'name': name[:MAX_DISPLAY_CHARS], 'edge_type': edge_type})
                current = target
            rows = [[node['object_id'], node['name'], node['node_type'], node['shallow_size'],
                     edges[index]['name'] if index < len(edges) else ''] for index, node in enumerate(nodes)]
            return {'object_id': object_id, 'found': root is not None, 'root_id': root, 'nodes': nodes, 'edges': edges,
                    'truncated': truncated, 'visited_objects': len(toward_target),
                    'columns': ['object_id', 'name', 'node_type', 'shallow_size', 'reference_to_next'], 'rows': rows,
                    'explanation': '已记录的强引用链；存在引用链不等于泄漏。' if root else
                    '在本快照和搜索上限内未找到 GC Root 强引用链，不能据此认定对象不可达。'}
    except sqlite3.Error as error:
        check_cancel(cancel)
        raise ProfilingError(f'无法查询堆引用链：{error}') from error


def compare_heaps(before_database, after_database, cancel=None):
    """Class population deltas, not an allocation timeline or a leak verdict."""
    try:
        with closing(_readonly(before_database, cancel)) as conn:
            # Both snapshots stay read-only. SQLite performs the potentially
            # large comparison using a bounded cache and disk temp storage.
            conn.execute('PRAGMA temp_store=FILE')
            conn.execute('PRAGMA cache_size=-16384')
            conn.execute('ATTACH DATABASE ? AS after_heap', (Path(after_database).resolve().as_uri() + '?mode=ro&immutable=1',))
            conn.execute('SELECT class_name FROM after_heap.heap_classes LIMIT 0')
            cte = '''WITH names AS (
                SELECT class_name FROM main.heap_classes UNION SELECT class_name FROM after_heap.heap_classes
            ), deltas AS (
                SELECT names.class_name AS class_name,
                    COALESCE(b.object_count,0) AS before_count, COALESCE(a.object_count,0) AS after_count,
                    COALESCE(a.object_count,0)-COALESCE(b.object_count,0) AS count_delta,
                    COALESCE(b.shallow_bytes,0) AS before_shallow_bytes, COALESCE(a.shallow_bytes,0) AS after_shallow_bytes,
                    COALESCE(a.shallow_bytes,0)-COALESCE(b.shallow_bytes,0) AS shallow_bytes_delta
                FROM names LEFT JOIN main.heap_classes b USING(class_name)
                    LEFT JOIN after_heap.heap_classes a USING(class_name)
            ) '''
            total, candidates = conn.execute(cte + 'SELECT COUNT(*),COALESCE(SUM(count_delta>0 AND shallow_bytes_delta>0),0) FROM deltas').fetchone()
            check_cancel(cancel)
            comparison = _table(conn, cte + 'SELECT * FROM deltas ORDER BY shallow_bytes_delta DESC,count_delta DESC,class_name LIMIT 200')
            growth = _table(conn, cte + 'SELECT * FROM deltas WHERE count_delta>0 AND shallow_bytes_delta>0 '
                            'ORDER BY shallow_bytes_delta DESC,count_delta DESC,class_name LIMIT 200')
            return {'heap_comparison': comparison,
                    'heap_growth_candidates': growth,
                    'class_count': total, 'growth_candidate_count': candidates,
                    'truncated': total > TABLE_LIMIT or comparison['truncated'] or growth['truncated'],
                    'explanation': '增长只表示两次快照间对象数量和浅大小增加，是排查候选；需要同一应用、可比场景、GC 后重复快照与引用链确认，不能直接确诊内存泄漏。'}
    except sqlite3.Error as error:
        check_cancel(cancel)
        raise ProfilingError(f'无法比较堆快照：{error}') from error
