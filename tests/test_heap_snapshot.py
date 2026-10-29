"""Reproducible heap graph fixtures; no devices, JVM, or WebEngine required."""
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import struct
import tempfile
import threading
import unittest
from unittest.mock import patch

from core.profiling.heap_snapshot import parse_heap, heap_path, compare_heaps
from core.profiling.models import ProfilingError, OperationCancelled


def json_heap(extra=False):
    """IDs: 1 root -> 3 Holder -> 5 Entry; weak-only 7 is not retained."""
    names = ['', '(GC roots)', 'Holder', 'Entry', 'WeakOnly', 'holder', 'entry', 'weak', 'second']
    fields = ['type', 'name', 'id', 'self_size', 'edge_count', 'trace_node_id']
    node_types = ['synthetic', 'object', 'string']
    edge_types = ['context', 'element', 'property', 'internal', 'hidden', 'shortcut', 'weak']
    nodes = [0, 1, 1, 0, 2, 0, 1, 2, 3, 24, 1 + int(extra), 0,
             1, 3, 5, 40, 0, 0, 1, 4, 7, 8, 0, 0]
    edges = [2, 5, 6, 6, 7, 18, 2, 6, 12]
    if extra:
        nodes.extend([1, 3, 9, 48, 0, 0])
        edges.extend([2, 8, 24])
    return {'snapshot': {'meta': {'node_fields': fields,
                'node_types': [node_types, 'string', 'number', 'number', 'number', 'number'],
                'edge_fields': ['type', 'name_or_index', 'to_node'],
                'edge_types': [edge_types, 'string_or_number', 'node']},
                'node_count': 4 + int(extra), 'edge_count': 3 + int(extra)},
            'nodes': nodes, 'edges': edges, 'strings': names}


class HprofFixture:
    """A complete HPROF writer small enough to audit against the format tables."""
    def __init__(self, id_size=4):
        self.id_size = id_size
        self.records = []
        self.heap = bytearray()

    def id(self, value):
        return int(value).to_bytes(self.id_size, 'big')

    @staticmethod
    def u4(value):
        return struct.pack('>I', value)

    @staticmethod
    def u2(value):
        return struct.pack('>H', value)

    def record(self, tag, data):
        self.records.append(bytes([tag]) + self.u4(0) + self.u4(len(data)) + data)

    def string(self, string_id, value):
        self.record(1, self.id(string_id) + value.encode('utf8'))

    def load(self, class_id, name_id):
        self.record(2, self.u4(class_id) + self.id(class_id) + self.u4(0) + self.id(name_id))

    def class_dump(self, class_id, instance_size, fields=(), statics=(), superclass=0):
        data = self.id(class_id) + self.u4(0) + self.id(superclass) + self.id(0) * 5 + self.u4(instance_size)
        data += self.u2(0) + self.u2(len(statics))
        for name_id, target in statics:
            data += self.id(name_id) + bytes([2]) + self.id(target)
        data += self.u2(len(fields))
        for name_id, type_id in fields:
            data += self.id(name_id) + bytes([type_id])
        self.heap += b'\x20' + data

    def instance(self, object_id, class_id, values):
        self.heap += b'\x21' + self.id(object_id) + self.u4(0) + self.id(class_id) + self.u4(len(values)) + values

    def object_array(self, object_id, class_id, elements):
        self.heap += b'\x22' + self.id(object_id) + self.u4(0) + self.u4(len(elements)) + self.id(class_id)
        self.heap += b''.join(self.id(value) for value in elements)

    def primitive_array(self, object_id, count, type_id=8, payload=None, no_data=False):
        self.heap += bytes([0xc3 if no_data else 0x23]) + self.id(object_id) + self.u4(0) + self.u4(count) + bytes([type_id])
        if not no_data:
            self.heap += payload if payload is not None else bytes(count)

    def bytes(self, segmented=True, version='1.0.3'):
        tag = 0x1c if segmented else 0x0c
        record = bytes([tag]) + self.u4(0) + self.u4(len(self.heap)) + self.heap
        end = b'\x2c' + self.u4(0) + self.u4(0) if segmented else b''
        return b'JAVA PROFILE ' + version.encode() + b'\x00' + self.u4(self.id_size) + bytes(8) + b''.join(self.records) + record + end


def hprof_fixture(id_size=4):
    f = HprofFixture(id_size)
    for string_id, value in ((1, 'example/Node'), (2, '[Ljava/lang/Object;'),
                             (3, 'next'), (4, 'counter'), (5, 'singleton')):
        f.string(string_id, value)
    f.load(100, 1)
    f.load(101, 2)
    # Static root -> object 200 -> object 201; primitive values are not edges.
    f.heap += b'\x05' + f.id(100)
    f.class_dump(100, 24, [(3, 2), (4, 10)], [(5, 200)])
    f.class_dump(101, 16)
    f.instance(200, 100, f.id(201) + f.u4(123))
    f.instance(201, 100, f.id(0) + f.u4(7))
    f.object_array(300, 101, [200, 201])
    f.primitive_array(400, 4)
    return f


class HeapTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.raw, self.db = self.root / 'fixture.heapsnapshot', self.root / 'heap.sqlite'

    def write_json(self, data):
        self.raw.write_text(json.dumps(data, ensure_ascii=False), encoding='utf8')

    def rows(self, sql):
        with closing(sqlite3.connect(self.db)) as conn:
            return conn.execute(sql).fetchall()

    def assert_clean(self):
        self.assertFalse(list(self.root.glob('.heap-import-*')))

    def test_json_counts_classes_and_largest_objects_are_real(self):
        self.write_json(json_heap())
        result = parse_heap(self.raw, self.db)
        stats = result['heap_statistics']
        self.assertEqual((stats['objects'], stats['references'], stats['roots'], stats['shallow_bytes']), (4, 3, 1, 72))
        self.assertFalse(stats['retained_size_computed'])
        self.assertEqual(result['heap_largest_objects']['rows'][0][:4], ['5', 'Entry', 'object', 40])
        self.assertIn(['Entry', 1, 40], result['heap_classes']['rows'])
        self.assertEqual(self.rows('SELECT COUNT(*) FROM heap_objects'), [(4,)])
        self.assertEqual(self.rows("SELECT strong FROM heap_edges WHERE target='7'"), [(0,)])
        self.assert_clean()

    def test_gc_root_chain_excludes_weak_edges_and_handles_cycles(self):
        data = json_heap()
        data['nodes'][2 * 6 + 4] = 1
        data['edges'] += [2, 5, 6]  # Entry -> Holder, cycle in reverse traversal.
        data['snapshot']['edge_count'] += 1
        self.write_json(data)
        parse_heap(self.raw, self.db)
        path = heap_path(self.db, '5')
        self.assertTrue(path['found'])
        self.assertEqual([row['object_id'] for row in path['nodes']], ['1', '3', '5'])
        self.assertEqual([row['name'] for row in path['edges']], ['holder', 'entry'])
        self.assertFalse(heap_path(self.db, '7')['found'])
        self.assertEqual(heap_path(self.db, '1')['rows'][0][0], '1')
        with self.assertRaises(ProfilingError):
            heap_path(self.db, '999')

    def test_json_property_order_and_chunk_boundary_and_64bit_ids(self):
        data = json_heap()
        data['strings'][3] = '中' * 70_000  # Cross several input chunks.
        data['nodes'][2 * 6 + 2] = 2**64 - 1
        reordered = {name: data[name] for name in ('strings', 'edges', 'nodes', 'snapshot')}
        self.write_json(reordered)
        result = parse_heap(self.raw, self.db)
        self.assertEqual(result['heap_statistics']['objects'], 4)
        self.assertTrue(heap_path(self.db, str(2**64 - 1))['found'])

    def test_current_v8_metadata_extra_type_and_large_auxiliary_array(self):
        data = json_heap()
        # Current V8 removed trace_node_id from node_fields while retaining an
        # extra primitive node_types entry. The graph layout follows fields.
        data['snapshot']['meta']['node_types'].append('number')
        data['trace_function_infos'] = [0] * 400_000
        self.write_json(data)
        self.assertGreater(self.raw.stat().st_size, 1024 * 1024)
        self.assertEqual(parse_heap(self.raw, self.db)['heap_statistics']['objects'], 4)

    def test_ark_duplicate_raw_ids_keep_distinct_offsets_and_correct_references(self):
        data = json_heap()
        meta = data['snapshot']['meta']
        meta['node_fields'] += ['detachedness', 'native_size']
        meta['node_types'] += ['number', 'number']
        meta['node_types'][0].append('slicedstring')
        old = data['nodes']
        data['nodes'] = [value for offset in range(0, len(old), 6) for value in old[offset:offset+6] + [0, 0]]
        # Holder and Entry share raw ID 3, but their offset targets differ.
        data['nodes'][2 * 8 + 2] = 3
        for index in range(2, len(data['edges']), 3):
            data['edges'][index] = data['edges'][index] // 6 * 8
        self.write_json(data)
        result = parse_heap(self.raw, self.db)
        self.assertEqual(result['heap_statistics']['objects'], 4)
        self.assertEqual(self.rows("SELECT object_id,node_offset FROM heap_node_ids WHERE raw_object_id='3' ORDER BY node_offset"),
                         [('ark:8:3', 8), ('ark:16:3', 16)])
        chain = heap_path(self.db, 'ark:16:3')
        self.assertEqual([node['object_id'] for node in chain['nodes']], ['ark:0:1', 'ark:8:3', 'ark:16:3'])
        with self.assertRaisesRegex(ProfilingError, '多个 Ark'):
            heap_path(self.db, '3')
        self.assertEqual(heap_path(self.db, '1')['root_id'], 'ark:0:1')

    def test_zero_id_is_a_real_json_node_not_a_null_hprof_reference(self):
        data = json_heap()
        data['nodes'][2] = 0
        # Add Holder -> synthetic root id 0; zero is a valid JSON ID.
        data['nodes'][10] += 1
        data['edges'].extend([2, 5, 0])
        data['snapshot']['edge_count'] += 1
        self.write_json(data)
        parse_heap(self.raw, self.db)
        self.assertEqual(heap_path(self.db, '5')['root_id'], '0')
        self.assertEqual(self.rows("SELECT target FROM heap_edges WHERE target='0'"), [('0',)])

    def test_json_rejects_bad_metadata_offsets_lengths_and_duplicate_ids(self):
        cases = []
        data = json_heap(); data['snapshot']['node_count'] = 9; cases.append(data)
        data = json_heap(); data['edges'][2] = 7; cases.append(data)
        data = json_heap(); data['edges'][2] = 999; cases.append(data)
        data = json_heap(); data['nodes'][8] = 1; cases.append(data)
        data = json_heap(); data['nodes'].append(0); cases.append(data)
        data = json_heap(); data['snapshot']['meta']['node_fields'][0] = 'missing'; cases.append(data)
        data = json_heap(); data['nodes'][0] = 99; cases.append(data)
        data = json_heap(); data['edges'][1] = 99; cases.append(data)
        data = json_heap(); data['nodes'][3] = -1; cases.append(data)
        data = json_heap(); data['nodes'][3] = True; cases.append(data)
        data = json_heap(); data['nodes'][3] = 1.5; cases.append(data)
        for data in cases:
            with self.subTest(data=data):
                self.write_json(data)
                with self.assertRaises(ProfilingError):
                    parse_heap(self.raw, self.db)
                self.assertFalse(self.db.exists())
                self.assert_clean()

    def test_json_single_value_size_is_bounded(self):
        data = json_heap()
        data['strings'][3] = 'x' * (1024 * 1024 + 1)
        self.write_json(data)
        with self.assertRaisesRegex(ProfilingError, '1 MiB'):
            parse_heap(self.raw, self.db)
        self.assertFalse(self.db.exists())
        self.assert_clean()

    def test_json_duplicate_keys_trailing_and_truncated_rejected(self):
        text = json.dumps(json_heap())
        for malformed in (text + '{}', text[:-3], '{"snapshot":{},"snapshot":{}}', text.replace('24', 'NaN', 1)):
            self.raw.write_text(malformed)
            with self.assertRaises(ProfilingError):
                parse_heap(self.raw, self.db)
            self.assertFalse(self.db.exists())

    def test_atomic_failure_cancellation_limits_and_existing_output_preserved(self):
        self.db.write_bytes(b'original output')
        self.write_json(json_heap())
        cancel = threading.Event(); cancel.set()
        with self.assertRaises(OperationCancelled):
            parse_heap(self.raw, self.db, cancel)
        with patch('core.profiling.heap_snapshot.MAX_OBJECTS', 2):
            with self.assertRaisesRegex(ProfilingError, '上限'):
                parse_heap(self.raw, self.db)
        self.raw.write_text('{broken')
        with self.assertRaises(ProfilingError):
            parse_heap(self.raw, self.db)
        self.assertEqual(self.db.read_bytes(), b'original output')
        self.assert_clean()

    def test_cancel_mid_import_removes_partial_database(self):
        self.write_json(json_heap())
        class CancelAfter:
            calls = 0
            def is_set(self):
                self.calls += 1
                return self.calls > 5
        with self.assertRaises(OperationCancelled):
            parse_heap(self.raw, self.db, CancelAfter())
        self.assertFalse(self.db.exists())
        self.assert_clean()

    def test_file_and_output_limits(self):
        self.write_json(json_heap())
        with patch('core.profiling.heap_snapshot.MAX_FILE_BYTES', 5):
            with self.assertRaisesRegex(ProfilingError, '2 GiB'):
                parse_heap(self.raw, self.db)
        with self.assertRaises(ProfilingError):
            parse_heap(self.raw, self.raw)

    def test_class_deltas_are_growth_candidates_not_leak_verdicts(self):
        self.write_json(json_heap())
        parse_heap(self.raw, self.db)
        after = self.root / 'after.sqlite'
        self.write_json(json_heap(extra=True))
        parse_heap(self.raw, after)
        result = compare_heaps(self.db, after)
        self.assertEqual(result['heap_growth_candidates']['rows'], [['Entry', 1, 2, 1, 40, 88, 48]])
        self.assertIn('不能直接确诊', result['explanation'])
        reverse = compare_heaps(after, self.db)
        self.assertEqual(reverse['growth_candidate_count'], 0)

    def test_hprof_4_and_8_byte_identifiers_counts_statics_arrays_and_paths(self):
        for id_size in (4, 8):
            with self.subTest(id_size=id_size):
                self.raw.write_bytes(hprof_fixture(id_size).bytes())
                result = parse_heap(self.raw, self.db)
                stats = result['heap_statistics']
                self.assertEqual((stats['objects'], stats['roots'], stats['shallow_bytes']), (6, 1, 52 + 2 * id_size))
                self.assertIn(['example.Node', 2, 48], result['heap_classes']['rows'])
                self.assertIn(['java.lang.Object[]', 1, 2 * id_size], result['heap_classes']['rows'])
                self.assertEqual(self.rows("SELECT shallow_size,size_basis FROM heap_objects WHERE object_id='400'"),
                                 [(4, 'array_payload_excludes_header_alignment')])
                path = heap_path(self.db, '201')
                self.assertEqual([node['object_id'] for node in path['nodes']], ['100', '200', '201'])
                self.assertEqual([edge['name'] for edge in path['edges']], ['singleton', 'example.Node.next'])
        self.assert_clean()

    def test_hprof_inherited_field_layout_is_subclass_then_superclass(self):
        f = HprofFixture()
        for key, value in ((1, 'example/Base'), (2, 'example/Child'), (3, 'parent'), (4, 'own')):
            f.string(key, value)
        f.load(100, 1); f.load(101, 2)
        f.class_dump(100, 16, [(3, 2)])
        f.class_dump(101, 24, [(4, 10)], superclass=100)
        f.heap += b'\xff' + f.id(200)
        f.instance(200, 101, f.u4(123) + f.id(201))
        f.instance(201, 100, f.id(0))
        self.raw.write_bytes(f.bytes())
        parse_heap(self.raw, self.db)
        self.assertEqual(heap_path(self.db, '201')['edges'][0]['name'], 'example.Base.parent')
        self.assertEqual(self.rows("SELECT shallow_size FROM heap_objects WHERE object_id='200'"), [(24,)])

    def test_hprof_weak_referent_and_android_unreachable_not_strong_roots(self):
        f = HprofFixture()
        for key, value in ((1, 'java/lang/ref/Reference'), (2, 'referent')):
            f.string(key, value)
        f.load(100, 1)
        f.class_dump(100, 16, [(2, 2)])
        f.heap += b'\xfe' + f.u4(65) + f.id(1)  # Android heap selector.
        f.heap += b'\x89' + f.id(200)  # Android interned-string root.
        f.heap += b'\x90' + f.id(201)  # Unreachable marker, not a root.
        f.instance(200, 100, f.id(201))
        f.instance(201, 100, f.id(0))
        self.raw.write_bytes(f.bytes())
        parse_heap(self.raw, self.db)
        self.assertFalse(heap_path(self.db, '201')['found'])
        self.assertEqual(self.rows("SELECT strong FROM heap_edges WHERE target='201'"), [(0,)])
        self.assertEqual(self.rows('SELECT object_id FROM heap_roots'), [('200',)])

    def test_hprof_obsolete_android_nodata_arrays_have_payload_size(self):
        f = HprofFixture()
        f.primitive_array(100, 20, type_id=10, no_data=True)
        self.raw.write_bytes(f.bytes())
        result = parse_heap(self.raw, self.db)
        self.assertEqual(result['heap_statistics']['shallow_bytes'], 80)
        self.assertFalse(heap_path(self.db, '100')['found'])

    def test_hprof_truncation_unknown_subrecord_layout_and_multiple_dumps_rejected(self):
        valid = hprof_fixture().bytes()
        f = hprof_fixture(); f.heap += b'\x55'
        wrong = hprof_fixture(); wrong.heap[-7:] = b''
        layout = hprof_fixture(); layout.heap += b'\x21' + layout.id(500) + layout.u4(0) + layout.id(100) + layout.u4(0)
        multiple = hprof_fixture(); multiple.record(0x0c, bytes(multiple.heap))
        for data in (valid[:-1], valid[:-9], valid[:35], f.bytes(), wrong.bytes(), layout.bytes(), multiple.bytes()):
            with self.subTest(length=len(data)):
                self.raw.write_bytes(data)
                with self.assertRaises(ProfilingError):
                    parse_heap(self.raw, self.db)
                self.assertFalse(self.db.exists())
                self.assert_clean()

    def test_hprof_header_and_identifier_sizes_are_validated(self):
        for data in (b'JAVA PROFILE 9.9.9\x00' + bytes(20),
                     b'JAVA PROFILE 1.0.2\x00' + struct.pack('>I', 16) + bytes(8)):
            self.raw.write_bytes(data)
            with self.assertRaises(ProfilingError):
                parse_heap(self.raw, self.db)

    def test_hprof_strings_after_heap_and_unsigned_64bit_object_ids(self):
        f = HprofFixture(8)
        f.string(1, 'example/Late')
        f.load(100, 1)
        f.class_dump(100, 16)
        huge_id = 2**64 - 16
        f.instance(huge_id, 100, b'')
        f.heap += b'\x8e' + f.id(huge_id) + f.u4(1) + f.u4(0)
        # Metadata records are permitted after heap segments. The second pass
        # resolves class names/layouts without requiring producer ordering.
        header_len = len(b'JAVA PROFILE 1.0.3\x00') + 12
        prefix = f.bytes()[:header_len]
        records = b''.join(f.records)
        heap_segment = b'\x1c' + f.u4(0) + f.u4(len(f.heap)) + bytes(f.heap)
        self.raw.write_bytes(prefix + heap_segment + records + b'\x2c' + bytes(8))
        parse_heap(self.raw, self.db)
        self.assertEqual(heap_path(self.db, str(huge_id))['root_id'], str(huge_id))
        self.assertEqual(self.rows(f"SELECT name FROM heap_objects WHERE object_id='{huge_id}'"), [('example.Late',)])

    def test_path_search_bound_is_explicit(self):
        self.write_json(json_heap())
        parse_heap(self.raw, self.db)
        with patch('core.profiling.heap_snapshot.MAX_PATH_DEPTH', 1):
            result = heap_path(self.db, '5')
        self.assertFalse(result['found'])
        self.assertTrue(result['truncated'])

    def test_queries_honor_cancellation_and_open_input_readonly(self):
        self.write_json(json_heap())
        parse_heap(self.raw, self.db)
        original = self.db.read_bytes()
        cancel = threading.Event(); cancel.set()
        for action in (lambda: heap_path(self.db, '5', cancel), lambda: compare_heaps(self.db, self.db, cancel)):
            with self.assertRaises(OperationCancelled):
                action()
        self.assertEqual(original, self.db.read_bytes())


if __name__ == '__main__':
    unittest.main()
