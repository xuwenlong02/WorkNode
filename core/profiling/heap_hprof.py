"""Streaming Java/Android HPROF 1.0.1/1.0.2/1.0.3 graph reader.

Format references (parser is original code):
https://github.com/openjdk/jdk/blob/master/src/hotspot/share/services/heapDumper.cpp
https://android.googlesource.com/platform/dalvik/+/refs/heads/main/tools/hprof-conv/HprofConv.c

Class instance_size is recorded size. Arrays only record element payload bytes;
object headers/alignment and java.lang.Class shallow sizes cannot be recovered.
"""
from collections import OrderedDict

from .models import ProfilingError
from .heap_snapshot import check_cancel, TextCache

VALUE_SIZES = {4: 1, 5: 2, 6: 4, 7: 8, 8: 1, 9: 2, 10: 4, 11: 8}
PRIMITIVES = {4: 'boolean', 5: 'char', 6: 'float', 7: 'double', 8: 'byte', 9: 'short', 10: 'int', 11: 'long'}
ROOTS = {
    0xff: ('unknown', 0), 0x01: ('JNI global', 'id'),
    0x02: ('JNI local', 8), 0x03: ('Java frame', 8),
    0x04: ('native stack', 4), 0x05: ('system class', 0),
    0x06: ('thread block', 4), 0x07: ('monitor', 0), 0x08: ('thread', 8),
    0x89: ('interned string', 0), 0x8a: ('finalizing', 0),
    0x8b: ('debugger', 0), 0x8c: ('reference cleanup', 0),
    0x8d: ('VM internal', 0), 0x8e: ('JNI monitor', 8),
}
MAX_STRINGS = 2_000_000
MAX_CLASSES = 200_000
MAX_FIELDS = 2_000_000
MAX_STRING_BYTES = 1024 * 1024
MAX_CLASS_DEPTH = 256


class HprofReader:
    def __init__(self, stream, length):
        self.stream, self.length, self.limit = stream, length, length
        self.id_size = 4

    def read(self, count):
        if count < 0 or self.stream.tell() + count > self.limit:
            raise ProfilingError('HPROF 记录被截断或声明的长度越界')
        data = self.stream.read(count)
        if len(data) != count:
            raise ProfilingError('HPROF 文件被截断')
        return data

    def skip(self, count):
        if count < 0 or self.stream.tell() + count > self.limit:
            raise ProfilingError('HPROF 记录被截断或声明的长度越界')
        self.stream.seek(count, 1)

    def uint(self, size):
        return int.from_bytes(self.read(size), 'big')

    def id(self):
        return str(self.uint(self.id_size))

    def value(self, type_id):
        size = self.id_size if type_id == 2 else VALUE_SIZES.get(type_id)
        if size is None:
            raise ProfilingError(f'HPROF 不支持的字段类型：0x{type_id:02x}')
        return str(self.uint(size)) if type_id == 2 else self.skip(size)


def _class_name(value):
    depth = len(value) - len(value.lstrip('['))
    if depth:
        tail = value[depth:]
        name = {'Z': 'boolean', 'C': 'char', 'F': 'float', 'D': 'double', 'B': 'byte',
                'S': 'short', 'I': 'int', 'J': 'long'}.get(tail, tail)
        if name.startswith('L') and name.endswith(';'):
            name = name[1:-1]
        return name.replace('/', '.') + '[]' * depth
    return value.replace('/', '.')


def _modified_utf8(data):
    # Java's modified UTF-8 uses C0 80 for NUL and surrogate pairs for astral
    # characters. Decode and combine them without losing class/field identity.
    value = data.replace(b'\xc0\x80', b'\x00').decode('utf-8', errors='surrogatepass')
    return value.encode('utf-16', errors='surrogatepass').decode('utf-16')


class HprofImport:
    def __init__(self, reader, writer):
        self.reader, self.writer = reader, writer
        self.conn, self.cancel = writer.conn, writer.cancel
        self.strings = self.classes = self.fields = 0
        self.string_cache, self.class_cache = TextCache(), TextCache()
        self.layouts = OrderedDict()
        self.heap_records = 0
        self.conn.executescript('''
            CREATE TABLE _hprof_strings(string_id TEXT PRIMARY KEY,value TEXT NOT NULL);
            CREATE TABLE _hprof_loads(class_id TEXT PRIMARY KEY,name_id TEXT NOT NULL);
            CREATE TABLE _hprof_classes(class_id TEXT PRIMARY KEY,super_id TEXT,instance_size INTEGER);
            CREATE TABLE _hprof_fields(class_id TEXT,ordinal INTEGER,name_id TEXT,type INTEGER);
            CREATE INDEX _hprof_fields_class ON _hprof_fields(class_id,ordinal);
            CREATE TABLE _hprof_instances(object_id TEXT PRIMARY KEY,class_id TEXT,data_offset INTEGER,data_length INTEGER);
            CREATE TABLE _hprof_arrays(object_id TEXT PRIMARY KEY,class_id TEXT);
        ''')

    def edge(self, source, target, name, **kwargs):
        if target != '0':
            self.writer.edge(source, target, name, **kwargs)

    def heap(self):
        r, writer = self.reader, self.writer
        while r.stream.tell() < r.limit:
            check_cancel(self.cancel)
            tag = r.uint(1)
            if tag in ROOTS:
                kind, extra = ROOTS[tag]
                writer.root(r.id(), kind)
                r.skip(r.id_size if extra == 'id' else extra)
            elif tag == 0x90:  # Android unreachable marker is NOT a GC root.
                r.skip(r.id_size)
            elif tag == 0xfe:  # Android heap selector, not an object.
                r.skip(4 + r.id_size)
            elif tag == 0x20:
                self.class_dump()
            elif tag == 0x21:
                object_id = r.id()
                r.skip(4)
                class_id, length = r.id(), r.uint(4)
                writer.object(object_id, f'instance@{class_id}', 'object', 0, size_basis='pending')
                self.conn.execute('INSERT INTO _hprof_instances VALUES(?,?,?,?)',
                                  (object_id, class_id, r.stream.tell(), length))
                r.skip(length)
            elif tag == 0x22:
                self.object_array()
            elif tag in (0x23, 0xc3):
                self.primitive_array(tag == 0xc3)
            else:
                raise ProfilingError(f'HPROF 不支持的堆子记录 0x{tag:02x}，不能安全跳过')

    def class_dump(self):
        r = self.reader
        class_id = r.id()
        r.skip(4)
        parent = r.id()
        for label in ('<class_loader>', '<signers>', '<protection_domain>'):
            self.edge(class_id, r.id(), label, edge_type='class metadata')
        r.skip(2 * r.id_size)
        size = r.uint(4)
        self.edge(class_id, parent, '<superclass>', edge_type='class metadata')
        self.classes += 1
        if self.classes > MAX_CLASSES:
            raise ProfilingError('HPROF 类定义超过 200,000 个上限')
        self.conn.execute('INSERT INTO _hprof_classes VALUES(?,?,?)', (class_id, parent, size))
        self.writer.object(class_id, f'class@{class_id}', 'class', 0,
                           class_name='java.lang.Class', size_basis='unknown_class_object_size')
        for _ in range(r.uint(2)):
            index, type_id = r.uint(2), r.uint(1)
            value = r.value(type_id)
            if type_id == 2:
                self.edge(class_id, value, f'<constant_pool[{index}]>', edge_type='constant pool')
        for _ in range(r.uint(2)):
            name_id, type_id = r.id(), r.uint(1)
            value = r.value(type_id)
            if type_id == 2:
                # Store string IDs until the complete UTF8 table has been read.
                self.edge(class_id, value, name_id, edge_type='static field unresolved')
        fields = r.uint(2)
        self.fields += fields
        if self.fields > MAX_FIELDS:
            raise ProfilingError('HPROF 字段定义超过 2,000,000 项上限')
        batch = []
        for ordinal in range(fields):
            name_id, type_id = r.id(), r.uint(1)
            if type_id != 2 and type_id not in VALUE_SIZES:
                raise ProfilingError(f'HPROF 不支持的实例字段类型：0x{type_id:02x}')
            batch.append((class_id, ordinal, name_id, type_id))
        self.conn.executemany('INSERT INTO _hprof_fields VALUES(?,?,?,?)', batch)

    def object_array(self):
        r = self.reader
        object_id = r.id()
        r.skip(4)
        count, class_id = r.uint(4), r.id()
        if count * r.id_size > r.limit - r.stream.tell():
            raise ProfilingError('HPROF 对象数组长度越界')
        self.writer.object(object_id, f'array@{class_id}', 'array', count * r.id_size,
                           size_basis='array_payload_excludes_header_alignment')
        self.conn.execute('INSERT INTO _hprof_arrays VALUES(?,?)', (object_id, class_id))
        self.edge(object_id, class_id, '<class>', edge_type='class metadata')
        # Each reference is small; large array payloads are never read at once.
        for index in range(count):
            if index % 8192 == 0:
                check_cancel(self.cancel)
            self.edge(object_id, r.id(), f'[{index}]', edge_type='array element')

    def primitive_array(self, no_data=False):
        r = self.reader
        object_id = r.id()
        r.skip(4)
        count, type_id = r.uint(4), r.uint(1)
        if type_id not in VALUE_SIZES:
            raise ProfilingError('HPROF 原始类型数组的类型无效')
        size = count * VALUE_SIZES[type_id]
        if not no_data:
            r.skip(size)
        self.writer.object(object_id, PRIMITIVES[type_id] + '[]', 'array', size,
                           size_basis='array_payload_excludes_header_alignment')

    def records(self):
        r = self.reader
        segmented_ended = unsegmented = False
        while r.stream.tell() < r.length:
            check_cancel(self.cancel)
            r.limit = r.length
            tag = r.uint(1)
            r.skip(4)
            length = r.uint(4)
            end = r.stream.tell() + length
            if end > r.length:
                raise ProfilingError('HPROF 顶层记录长度超出文件')
            r.limit = end
            if tag == 0x01:
                if length < r.id_size or length - r.id_size > MAX_STRING_BYTES:
                    raise ProfilingError('HPROF UTF8 记录长度无效或超过 1 MiB 上限')
                string_id = r.id()
                value = _modified_utf8(r.read(length - r.id_size))
                self.strings += 1
                if self.strings > MAX_STRINGS:
                    raise ProfilingError('HPROF UTF8 记录超过 2,000,000 项上限')
                self.conn.execute('INSERT INTO _hprof_strings VALUES(?,?)', (string_id, value))
            elif tag == 0x02:
                if length != 8 + 2 * r.id_size:
                    raise ProfilingError('HPROF LOAD_CLASS 记录长度无效')
                r.skip(4)
                class_id = r.id()
                r.skip(4)
                self.conn.execute('INSERT OR REPLACE INTO _hprof_loads VALUES(?,?)', (class_id, r.id()))
            elif tag in (0x0c, 0x1c):
                if segmented_ended or unsegmented or (tag == 0x0c and self.heap_records):
                    raise ProfilingError('一个 HPROF 文件包含多个快照，请先拆分后分析')
                unsegmented = tag == 0x0c
                self.heap_records += 1
                self.heap()
            elif tag == 0x2c:
                if length or not self.heap_records or segmented_ended:
                    raise ProfilingError('HPROF HEAP_DUMP_END 记录无效')
                segmented_ended = True
            else:
                r.skip(length)
            if r.stream.tell() != end:
                raise ProfilingError('HPROF 记录长度与实际数据不一致')
        if not self.heap_records:
            raise ProfilingError('HPROF 不含 HEAP_DUMP 或 HEAP_DUMP_SEGMENT')
        if not unsegmented and not segmented_ended:
            raise ProfilingError('HPROF 分段快照缺少 HEAP_DUMP_END，无法确认采集完整')
        return segmented_ended

    def string(self, string_id):
        def lookup():
            row = self.conn.execute('SELECT value FROM _hprof_strings WHERE string_id=?', (string_id,)).fetchone()
            if row is None:
                raise ProfilingError(f'HPROF 引用了不存在的字符串 ID：{string_id}')
            return row[0]
        return self.string_cache.resolve(string_id, lookup)

    def class_name(self, class_id):
        def lookup():
            row = self.conn.execute('SELECT name_id FROM _hprof_loads WHERE class_id=?', (class_id,)).fetchone()
            if row is None:
                raise ProfilingError(f'HPROF 缺少类 {class_id} 的 LOAD_CLASS 名称记录')
            return _class_name(self.string(row[0]))
        return self.class_cache.resolve(class_id, lookup)

    def layout(self, class_id):
        if class_id in self.layouts:
            self.layouts.move_to_end(class_id)
            return self.layouts[class_id]
        value = self._layout(class_id)
        if len(self.layouts) >= 16:
            self.layouts.popitem(last=False)
        self.layouts[class_id] = value
        return value

    def _layout(self, class_id):
        fields, seen, own_size = [], set(), None
        layout_chars = 0
        current = class_id
        while current != '0':
            if current in seen or len(seen) >= MAX_CLASS_DEPTH:
                raise ProfilingError('HPROF 类继承链循环或超过 256 层')
            seen.add(current)
            row = self.conn.execute('SELECT super_id,instance_size FROM _hprof_classes WHERE class_id=?', (current,)).fetchone()
            if row is None:
                raise ProfilingError(f'HPROF 实例缺少类定义：{current}')
            if own_size is None:
                own_size = row[1]
            declaring = self.class_name(current)
            for name_id, type_id in self.conn.execute('SELECT name_id,type FROM _hprof_fields WHERE class_id=? ORDER BY ordinal', (current,)):
                name = self.string(name_id)
                layout_chars += len(declaring) + len(name)
                if layout_chars > 4 * 1024 * 1024:
                    raise ProfilingError('HPROF 单个类布局的字段名称合计超过 4 MiB 字符上限')
                fields.append((declaring, name, type_id))
                if len(fields) > 65536:
                    raise ProfilingError('HPROF 单个实例继承字段超过 65,536 项上限')
            current = row[0]
        return own_size, tuple(fields)

    def resolve(self):
        self.writer.flush()
        r = self.reader
        for class_id, in self.conn.execute('SELECT class_id FROM _hprof_classes'):
            check_cancel(self.cancel)
            self.conn.execute('UPDATE heap_objects SET name=? WHERE object_id=?', (self.class_name(class_id) + ' [class]', class_id))
        for object_id, class_id in self.conn.execute('SELECT object_id,class_id FROM _hprof_arrays'):
            name = self.class_name(class_id)
            self.conn.execute('UPDATE heap_objects SET name=?,class_name=? WHERE object_id=?', (name, name, object_id))
        # Updating names in place while iterating the table requires rowid to
        # identify duplicates without accidentally altering other references.
        for rowid, name_id in self.conn.execute("SELECT rowid,name FROM heap_edges WHERE edge_type='static field unresolved'"):
            self.conn.execute("UPDATE heap_edges SET name=?,edge_type='static field' WHERE rowid=?", (self.string(name_id), rowid))
        for index, (object_id, class_id, offset, length) in enumerate(self.conn.execute('SELECT * FROM _hprof_instances')):
            if index % 1000 == 0:
                check_cancel(self.cancel)
            size, fields = self.layout(class_id)
            name = self.class_name(class_id)
            self.conn.execute("UPDATE heap_objects SET name=?,class_name=?,shallow_size=?,size_basis='recorded_instance_size' WHERE object_id=?",
                              (name, name, size, object_id))
            expected = sum(r.id_size if type_id == 2 else VALUE_SIZES[type_id] for _, _, type_id in fields)
            if expected != length:
                raise ProfilingError(f'HPROF 实例字段长度与类布局不一致：{object_id}（{length} != {expected}）')
            r.stream.seek(offset)
            r.limit = offset + length
            self.edge(object_id, class_id, '<class>', edge_type='class metadata')
            for declaring, field, type_id in fields:
                value = r.value(type_id)
                if type_id == 2:
                    # The Reference.referent slot is VM-managed rather than a
                    # normal strong reference (weak/soft/phantom share the slot).
                    strong = not (declaring == 'java.lang.ref.Reference' and field == 'referent')
                    self.edge(object_id, value, declaring + '.' + field, edge_type='instance field', strong=strong)
        self.writer.flush_edges()
        self.conn.executescript('''
            DROP TABLE _hprof_strings; DROP TABLE _hprof_loads; DROP TABLE _hprof_classes;
            DROP TABLE _hprof_fields; DROP TABLE _hprof_instances; DROP TABLE _hprof_arrays;
        ''')


def read_hprof(raw, writer):
    with raw.open('rb') as stream:
        r = HprofReader(stream, raw.stat().st_size)
        header = bytearray()
        while len(header) < 64:
            byte = r.read(1)
            if byte == b'\x00':
                break
            header.extend(byte)
        if bytes(header) not in (b'JAVA PROFILE 1.0.1', b'JAVA PROFILE 1.0.2', b'JAVA PROFILE 1.0.3'):
            raise ProfilingError('HPROF 版本不受支持；支持 JAVA PROFILE 1.0.1/1.0.2/1.0.3')
        r.id_size = r.uint(4)
        if r.id_size not in (4, 8):
            raise ProfilingError('HPROF 标识符大小必须为 4 或 8 字节')
        r.skip(8)
        importer = HprofImport(r, writer)
        ended = importer.records()
        importer.resolve()
        return {'format': 'hprof', 'hprof_version': header.decode('ascii'), 'identifier_bytes': r.id_size,
                'segment_end_marker': ended,
                'size_semantics': '实例使用 HPROF instance_size；数组仅元素载荷字节，不含对象头和对齐；类对象大小未知记 0。未计算 retained size。',
                'limitations': 'HPROF 数组和类对象浅大小不完整；仅显示已记录的强引用链，java.lang.ref.Reference.referent 不视为强引用。增长及引用链均不能单独确诊泄漏。'}
