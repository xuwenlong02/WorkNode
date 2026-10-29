"""Incremental Chrome/V8/Ark heap-snapshot JSON reader (no extra dependency)."""
from functools import lru_cache
from contextlib import closing
import json
import struct

from .models import ProfilingError
from .heap_snapshot import check_cancel, TextCache
from . import heap_snapshot as limits

MAX_VALUE_CHARS = 1024 * 1024
MAX_STRINGS = 10_000_000
MAX_FIELDS = 64
UINT64 = struct.Struct('<Q')


class JSONStream:
    """Only retain a 64 KiB chunk plus one bounded JSON value at a time."""
    def __init__(self, stream, cancel):
        self.stream, self.cancel = stream, cancel
        self.buffer, self.pos, self.eof = '', 0, False
        self.decoder = json.JSONDecoder(parse_constant=self.invalid_constant)

    @staticmethod
    def invalid_constant(value):
        raise ProfilingError(f'JSON 包含非有限数字：{value}')

    def fill(self):
        check_cancel(self.cancel)
        self.buffer = self.buffer[self.pos:]
        self.pos = 0
        data = self.stream.read(64 * 1024)
        self.eof = not data
        self.buffer += data

    def peek(self):
        while True:
            while self.pos < len(self.buffer) and self.buffer[self.pos].isspace():
                self.pos += 1
            if self.pos < len(self.buffer):
                return self.buffer[self.pos]
            if self.eof:
                return ''
            self.fill()

    def expect(self, char):
        if self.peek() != char:
            raise ProfilingError(f'堆快照 JSON 格式错误，预期 {char!r}')
        self.pos += 1

    def value(self):
        if not self.peek():
            raise ProfilingError('堆快照 JSON 被截断')
        while True:
            try:
                value, end = self.decoder.raw_decode(self.buffer, self.pos)
                # A number may continue in the next chunk; wait for its delimiter.
                if end == len(self.buffer) and not self.eof:
                    self.fill()
                    continue
                if isinstance(value, (int, float)) and not isinstance(value, bool) and end < len(self.buffer) and self.buffer[end] not in ' \t\r\n,]}':
                    if not self.eof and len(self.buffer) - self.pos <= MAX_VALUE_CHARS:
                        self.fill()
                        continue
                    raise ProfilingError('堆快照 JSON 数字格式无效')
                if end - self.pos > MAX_VALUE_CHARS:
                    raise ProfilingError('堆快照单个字符串或元数据超过 1 MiB 字符上限')
                self.pos = end
                return value
            except json.JSONDecodeError as error:
                if self.eof:
                    raise ProfilingError(f'堆快照 JSON 被截断或格式无效：{error.msg}') from error
                if len(self.buffer) - self.pos > MAX_VALUE_CHARS:
                    raise ProfilingError('堆快照单个字符串或元数据超过 1 MiB 字符上限')
                self.fill()
            except RecursionError as error:
                raise ProfilingError('堆快照 JSON 元数据嵌套过深') from error

    def array(self):
        self.expect('[')
        if self.peek() == ']':
            self.pos += 1
            return
        while True:
            yield self.value()
            char = self.peek()
            if char == ']':
                self.pos += 1
                return
            self.expect(',')

    def skip(self, depth=0):
        """Validate unused allocation/locations arrays without retaining them."""
        if depth > 128:
            raise ProfilingError('堆快照辅助 JSON 嵌套超过 128 层上限')
        char = self.peek()
        if char not in ('[', '{'):
            self.value()
            return
        self.pos += 1
        closing_char = ']' if char == '[' else '}'
        if self.peek() == closing_char:
            self.pos += 1
            return
        while True:
            if char == '{':
                if not isinstance(self.value(), str):
                    raise ProfilingError('堆快照辅助 JSON 的对象键不是字符串')
                self.expect(':')
            self.skip(depth + 1)
            if self.peek() == closing_char:
                self.pos += 1
                return
            self.expect(',')


def _unsigned(value, label):
    if type(value) is not int or not 0 <= value <= 2**64 - 1:
        raise ProfilingError(f'堆快照 {label} 必须是 0 到 2^64-1 的整数')
    return value


def _metadata(meta, group, required):
    fields = meta.get(f'{group}_fields')
    types = meta.get(f'{group}_types')
    if (not isinstance(fields, list) or not fields or len(fields) > MAX_FIELDS
            or not all(isinstance(item, str) for item in fields) or len(set(fields)) != len(fields)
            or not set(required).issubset(fields) or not isinstance(types, list) or len(types) > MAX_FIELDS
            or len(types) <= fields.index('type')):
        raise ProfilingError(f'堆快照 {group} 元数据不受支持或缺少 {", ".join(required)}')
    enumeration = types[fields.index('type')]
    if not isinstance(enumeration, list) or not enumeration or not all(isinstance(item, str) for item in enumeration):
        raise ProfilingError(f'堆快照 {group}_types 缺少类型枚举')
    return fields, enumeration


def _records(path, width):
    record = struct.Struct('<' + 'Q' * width)
    with path.open('rb') as stream:
        while data := stream.read(record.size):
            if len(data) != record.size:
                raise ProfilingError('堆快照平铺数组长度不是元数据字段数的整数倍')
            yield record.unpack(data)


def read_json_heap(raw, writer, temporary):
    conn, cancel = writer.conn, writer.cancel
    conn.executescript('''
        CREATE TABLE _heap_strings(string_index INTEGER PRIMARY KEY,value TEXT NOT NULL);
        CREATE TABLE _heap_index(node_index INTEGER PRIMARY KEY,object_id TEXT NOT NULL,edge_count INTEGER NOT NULL);
    ''')
    files, counts, seen, snapshot = {}, {}, set(), None
    with raw.open('r', encoding='utf-8-sig') as stream:
        reader = JSONStream(stream, cancel)
        reader.expect('{')
        if reader.peek() == '}':
            raise ProfilingError('JSON 不是包含 snapshot/nodes/edges/strings 的堆快照')
        while True:
            key = reader.value()
            if not isinstance(key, str) or key in seen:
                raise ProfilingError('堆快照 JSON 属性重复或不是字符串')
            seen.add(key)
            reader.expect(':')
            if key in ('nodes', 'edges'):
                path = temporary / (key + '.flat')
                maximum = (limits.MAX_OBJECTS if key == 'nodes' else limits.MAX_EDGES) * MAX_FIELDS
                count = 0
                with path.open('wb') as spool:
                    for value in reader.array():
                        count += 1
                        if count > maximum:
                            raise ProfilingError(f'堆快照 {key} 数组超过支持上限')
                        if (count + sum(counts.get(name, 0) for name in ('nodes', 'edges'))) * UINT64.size > limits.MAX_DATABASE_BYTES:
                            raise ProfilingError('堆快照数字数组临时文件超过 2 GiB 上限')
                        spool.write(UINT64.pack(_unsigned(value, key)))
                        if count % 8192 == 0:
                            check_cancel(cancel)
                files[key], counts[key] = path, count
            elif key == 'strings':
                batch = []
                batch_chars = 0
                count = 0
                for count, value in enumerate(reader.array(), 1):
                    if not isinstance(value, str) or count > MAX_STRINGS:
                        raise ProfilingError('堆快照 strings 必须为字符串数组，且不超过 10,000,000 项')
                    batch.append((count - 1, value))
                    batch_chars += len(value)
                    if len(batch) >= 2000 or batch_chars >= 1024 * 1024:
                        conn.executemany('INSERT INTO _heap_strings VALUES(?,?)', batch)
                        batch.clear()
                        batch_chars = 0
                        check_cancel(cancel)
                conn.executemany('INSERT INTO _heap_strings VALUES(?,?)', batch)
                counts[key] = count
            elif key == 'snapshot':
                snapshot = reader.value()
            else:
                reader.skip()
            if reader.peek() == '}':
                reader.pos += 1
                break
            reader.expect(',')
        if reader.peek():
            raise ProfilingError('堆快照 JSON 结尾包含多余数据')
    if not {'nodes', 'edges', 'strings', 'snapshot'}.issubset(seen) or not isinstance(snapshot, dict):
        raise ProfilingError('JSON 不是包含 snapshot/nodes/edges/strings 的堆快照')
    meta = snapshot.get('meta')
    if not isinstance(meta, dict):
        raise ProfilingError('堆快照缺少 snapshot.meta')
    fields, node_types = _metadata(meta, 'node', ('type', 'name', 'id', 'self_size', 'edge_count'))
    edge_fields, edge_types = _metadata(meta, 'edge', ('type', 'name_or_index', 'to_node'))
    # Ark's documented serializer extends the Chrome schema with native_size
    # and spells this enumeration "slicedstring". Its raw IDs can repeat;
    # edges still address flattened node offsets, which are unambiguous.
    is_ark = 'native_size' in fields and 'slicedstring' in node_types
    conn.execute('CREATE TABLE heap_node_ids(object_id TEXT PRIMARY KEY,raw_object_id TEXT NOT NULL,node_offset INTEGER NOT NULL UNIQUE)')
    width, edge_width = len(fields), len(edge_fields)
    if counts['nodes'] % width or counts['edges'] % edge_width:
        raise ProfilingError('堆快照平铺数组长度不是元数据字段数的整数倍')
    node_count, edge_count = counts['nodes'] // width, counts['edges'] // edge_width
    if node_count > limits.MAX_OBJECTS or edge_count > limits.MAX_EDGES:
        raise ProfilingError(f'堆快照超过 {limits.MAX_OBJECTS:,} 对象或 {limits.MAX_EDGES:,} 引用上限')
    for key, actual in (('node_count', node_count), ('edge_count', edge_count)):
        if key in snapshot and (type(snapshot[key]) is not int or snapshot[key] != actual):
            raise ProfilingError(f'堆快照声明的 {key} 与实际数组不一致')

    string_cache = TextCache()
    def string(index):
        def lookup():
            row = conn.execute('SELECT value FROM _heap_strings WHERE string_index=?', (index,)).fetchone()
            if row is None:
                raise ProfilingError(f'堆快照引用不存在的字符串索引：{index}')
            return row[0]
        return string_cache.resolve(index, lookup)

    indexes = {name: fields.index(name) for name in fields}
    index_batch, total_edges = [], 0
    with closing(_records(files['nodes'], width)) as node_records:
        for index, row in enumerate(node_records):
            if index % 2000 == 0:
                check_cancel(cancel)
            type_index = row[indexes['type']]
            if type_index >= len(node_types):
                raise ProfilingError('堆快照节点类型索引越界')
            name = string(row[indexes['name']])
            raw_object_id, size, n_edges = row[indexes['id']], row[indexes['self_size']], row[indexes['edge_count']]
            object_id = f'ark:{index * width}:{raw_object_id}' if is_ark else str(raw_object_id)
            node_type = node_types[type_index]
            class_name = f'[{node_type}]' if node_type in ('string', 'concatenated string', 'sliced string', 'slicedstring', 'number', 'bigint', 'symbol') else name
            writer.object(object_id, name, node_type, size, class_name=class_name)
            conn.execute('INSERT INTO heap_node_ids VALUES(?,?,?)', (object_id, str(raw_object_id), index * width))
            total_edges += n_edges
            if total_edges > edge_count:
                raise ProfilingError('堆快照节点引用数量超过 edges 数组')
            index_batch.append((index, str(object_id), n_edges))
            if len(index_batch) >= 2000:
                conn.executemany('INSERT INTO _heap_index VALUES(?,?,?)', index_batch)
                index_batch.clear()
    conn.executemany('INSERT INTO _heap_index VALUES(?,?,?)', index_batch)
    writer.flush_objects()
    if total_edges != edge_count:
        raise ProfilingError('堆快照节点引用数量与 edges 数组不一致')
    root_index = snapshot.get('root_index', 0)
    # V8's root_index is a flattened node-array offset, not an object ID.
    if type(root_index) is not int or root_index < 0 or root_index % width or root_index // width >= node_count:
        raise ProfilingError('堆快照 GC Root 索引无效')
    root_id = conn.execute('SELECT object_id FROM _heap_index WHERE node_index=?', (root_index // width,)).fetchone()[0]
    conn.execute('INSERT INTO heap_roots VALUES(?,?)', (root_id, 'snapshot root'))
    ei = {name: edge_fields.index(name) for name in edge_fields}

    @lru_cache(maxsize=4096)
    def target_id(index):
        row = conn.execute('SELECT object_id FROM _heap_index WHERE node_index=?', (index,)).fetchone()
        if row is None:
            raise ProfilingError('堆快照引用的目标节点不存在')
        return row[0]

    with closing(_records(files['edges'], edge_width)) as edge_records:
        for source, count in conn.execute('SELECT object_id,edge_count FROM _heap_index ORDER BY node_index'):
            check_cancel(cancel)
            for _ in range(count):
                row = next(edge_records)
                if row[ei['type']] >= len(edge_types):
                    raise ProfilingError('堆快照引用类型索引越界')
                edge_type = edge_types[row[ei['type']]]
                offset = row[ei['to_node']]
                if offset % width or offset // width >= node_count:
                    raise ProfilingError('堆快照 to_node 偏移越界或未对齐')
                name_index = row[ei['name_or_index']]
                name = str(name_index) if edge_type in ('element', 'hidden') else string(name_index)
                writer.edge(source, target_id(offset // width), name, edge_type, strong=edge_type != 'weak')
    conn.executescript('DROP TABLE _heap_strings; DROP TABLE _heap_index;')
    conn.execute('CREATE INDEX heap_raw_object_ids ON heap_node_ids(raw_object_id)')
    return {'format': 'heap_snapshot_json', 'size_semantics': '快照 self_size（浅大小）；未计算 retained size',
            'producer': 'ark' if is_ark else 'chrome_v8_compatible',
            'limitations': ('Ark 对象 ID 使用 node offset 与原始 ID 组合，原始 ID 保存在 heap_node_ids，引用严格按文件偏移解析。' if is_ark else '')
            + '只分析快照记录的对象和引用，weak 引用不作为 GC Root 强引用链；浅大小与增长不是内存泄漏结论。'}
