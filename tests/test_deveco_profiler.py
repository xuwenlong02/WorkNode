"""DevEco 助手的 Profiler 工具：记录发现、就地解析缓存、结构化下钻与工具接线。

不依赖本机的 DevEco Studio、真实 trace_streamer 或设备：分析库用按真实表结构手工构造的
SQLite，原生分析器用把模板库复制到目标的假件；cpuprofile 走宿主真实解析。
"""
import asyncio
from contextlib import closing
import json
import os
from pathlib import Path
import shutil
import sqlite3
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

from core.ai_module.config import AIConfig
from core.ai_module.providers import SPECS
from core.profiling.models import OperationCancelled, ProfilingError
from core.profiling.service import ProfilerService
from core.profiling.store import ArtifactStore


class FakeTools:
    def tool(self, key):
        return 'C:/fake tools/' + key + '.exe'


SCHEMA = '''
CREATE TABLE trace_range(start_ts INTEGER, end_ts INTEGER);
CREATE TABLE meta(name TEXT, value TEXT);
CREATE TABLE process(id INTEGER, ipid INTEGER, pid INTEGER, name TEXT, start_ts INTEGER, switch_count INTEGER,
                     thread_count INTEGER, slice_count INTEGER, mem_count INTEGER);
CREATE TABLE thread(id INTEGER, itid INTEGER, tid INTEGER, name TEXT, start_ts INTEGER, end_ts INTEGER,
                   ipid INTEGER, is_main_thread INTEGER, switch_count INTEGER);
CREATE TABLE callstack(id INTEGER PRIMARY KEY, ts INTEGER, dur INTEGER, callid INTEGER, cat TEXT, name TEXT,
                       depth INTEGER, cookie INTEGER, parent_id INTEGER, argsetid INTEGER, chainId INTEGER,
                       spanId INTEGER, parentSpanId INTEGER, flag INTEGER, trace_level INTEGER, trace_tag TEXT,
                       custom_category TEXT, custom_args TEXT, child_callid INTEGER);
CREATE TABLE thread_state(id INTEGER PRIMARY KEY, ts INTEGER, dur INTEGER, cpu INTEGER, itid INTEGER, tid INTEGER,
                         pid INTEGER, state TEXT, arg_setid INTEGER);
CREATE TABLE frame_slice(id INTEGER PRIMARY KEY, ts INTEGER, vsync INTEGER, ipid INTEGER, itid INTEGER,
                         callstack_id INTEGER, dur INTEGER, src TEXT, dst TEXT, type INTEGER, type_desc TEXT,
                         flag INTEGER, depth INTEGER, frame_no INTEGER);
CREATE TABLE measure(type TEXT, ts INTEGER, dur INTEGER, value INTEGER, filter_id INTEGER);
CREATE TABLE measure_filter(id INTEGER, type TEXT, name TEXT, source_arg_set_id INTEGER);
CREATE TABLE process_measure(type TEXT, ts INTEGER, dur INTEGER, value INTEGER, filter_id INTEGER);
CREATE TABLE process_measure_filter(id INTEGER, name TEXT, ipid INTEGER);
'''
APP, RS = 2, 1            # ipid of the application and of render_service
MAIN, RENDER = 4, 5      # itid of the application main thread and its render thread
FRAME_START, FRAME_DUR = 1000, 800
SLICES = [  # (callid, ts, dur, depth, name)
    (MAIN, FRAME_START, FRAME_DUR, 0, 'H:ReceiveVsync name:WM_59757 dataCount: 24bytes now:68269567451903 '
                                       'expectedEnd: 68269584027944 vsyncId:127562, fd:34|M0538'),
    (MAIN, 1010, 600, 1, 'H:ExecuteJS|I39'),
    (MAIN, 1020, 200, 2, 'H:Measure[Column][self:72][parent:69][key:]|I39'),
    (MAIN, 1020, 220, 1, 'H:CreateTaskMeasure[Column][self:72][parent:69][layoutPriority:0]|M0539'),
    (MAIN, 1250, 50, 2, 'H:Layout[Text][self:80][parent:72][key:]|I39'),
    (MAIN, 1650, 100, 1, 'binder transaction'),
    (MAIN, 5000, 400, 0, 'H:ReceiveVsync name:WM_59757 now:68269667451903 vsyncId:127563, fd:34|M0538'),
    (RENDER, FRAME_START, 400, 0, 'H:RiveFrame now:1|I39'),
    (RENDER, 1500, 400, 0, 'H:RiveFrame now:2|I39'),
]
STATES = [(1000, 300, MAIN, 'Running'), (1300, 1000, MAIN, 'S'), (1000, 1000, RENDER, 'Running')]
FRAMES = [  # (ts, dur, ipid, itid, type, flag)
    (FRAME_START, FRAME_DUR, APP, MAIN, 0, 1), (2000, 300, APP, MAIN, 0, 0),
    (3000, 9999, APP, MAIN, 0, 2), (FRAME_START, 500, APP, MAIN, 1, None), (FRAME_START, 700, RS, 1, 0, 0)]


def build_trace(path):
    """A small database with the columns trace_streamer 4.3.7 emits for a Frame recording."""
    conn = sqlite3.connect(path)
    try:
        conn.executescript(SCHEMA)
        conn.executemany('INSERT INTO trace_range VALUES (?, ?)', [(0, 6000)])
        conn.executemany('INSERT INTO meta VALUES (?, ?)', [('parse_tool', 'trace_streamer'), ('tool_version', '4.3.7'),
                                                            ('source_name', 'C:/secret/trace.htrace'), ('runtime', 'x')])
        conn.executemany('INSERT INTO process VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)', [
            (1, RS, 1464, 'render_service', 0, 9, 20, 14, 0), (2, APP, 59757, 'penharmony.rive', 0, 9, 12, 35, 0),
            (3, 6, 4234, 'ohos.sceneboard', 0, 55, 54, 40, 0)])
        conn.executemany('INSERT INTO thread VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)', [
            (1, MAIN, 59757, 'penharmony.rive', 0, 0, APP, 1, 0), (2, RENDER, 60119, 'Rive', 0, 0, APP, 0, 0),
            (3, 1, 1464, 'render_service', 0, 0, RS, 1, 0)])
        conn.executemany('INSERT INTO callstack(callid, ts, dur, depth, name) VALUES (?, ?, ?, ?, ?)', SLICES)
        conn.executemany('INSERT INTO thread_state(ts, dur, itid, state) VALUES (?, ?, ?, ?)', STATES)
        conn.executemany('INSERT INTO frame_slice(ts, dur, ipid, itid, type, flag) VALUES (?, ?, ?, ?, ?, ?)', FRAMES)
        conn.executemany('INSERT INTO measure_filter VALUES (?, ?, ?, ?)', [(1, 'cpu_measure_filter', 'cpu_idle', 0),
                                                                            (2, 'clock_rate_filter', 'cpu_frequency', 0)])
        conn.executemany('INSERT INTO measure VALUES (?, ?, ?, ?, ?)', [('x', 10, 1, 99, 1), ('x', 20, 1, 1500000, 2),
                                                                        ('x', 30, 1, 1600000, 2)])
        conn.executemany('INSERT INTO process_measure_filter VALUES (?, ?, ?)', [(7, 'H:Heap size (KB)', APP)])
        conn.executemany('INSERT INTO process_measure VALUES (?, ?, ?, ?, ?)', [('x', 10, 1, 17152, 7), ('x', 20, 1, 52480, 7)])
        conn.commit()
    finally:
        conn.close()
    return Path(path)


def fake_native(template, calls, blocker=None):
    """Stand-in for core.profiling.analysis.run_native: the analyzer "writes" the template database."""
    def run(argv, cwd, log_path, timeout=120, cancel=None, check=True):
        argv = [str(item) for item in argv]
        calls.append(argv)
        Path(log_path).write_text('analyzer output', encoding='utf-8')
        if blocker:
            blocker(cancel)
        if '-v' in argv or '--version' in argv:
            return '4.3.7 fake'
        shutil.copyfile(template, argv[-1])
        return ''
    return run


def write_store(local):
    """A DevEco Studio .insight store with a trace directory and one recorded session."""
    application = 'cn.openharmony.rive'
    store = Path(local) / 'Huawei/DevEcoStudio26.0/.insight'
    (store / 'trace').mkdir(parents=True)
    (store / 'trace/trace_20261127134322700.htrace').write_bytes(b'OHTRACE' + b'\0' * 64)
    time.sleep(.02)
    (store / 'trace/CPU-1795758263057-59757.cpuprofile').write_bytes(b'\0' * 16)
    (store / 'trace/notes.txt').write_text('unrelated', encoding='utf-8')
    (store / 'db').mkdir()
    (store / 'db/aaf5966b622040f3b3be802e6f72e511_cpu.db').write_bytes(b'SQLite format 3\x00' + b'\0' * 16)
    (store / 'db/HomePage_energy.db').write_bytes(b'')
    session = store / 'tmp/session_1795080647822'
    session.mkdir(parents=True)
    (session / 'trace_20261105174642560.htrace').write_bytes(b'OHTRACE' + b'\0' * 64)
    manifest = dict(id='b9161cb4726c4e3983f6c956e3c31ac2', template='Frame',
                    app={'bundleName': application, 'isDebug': True}, process={'pid': 26851, 'processName': application},
                    device={'deviceName': 'HUAWEI Mate 60 Pro[10.20.199.131:33449]', 'productName': 'HUAWEI Mate 60 Pro'},
                    time={'start': 1793872000401, 'duration': 59607000000},
                    units=[{'name': 'FrameUnit', 'data': [{'file': {'path': 'trace_20261105174642560.htrace', 'type': 'x'}},
                                                          {'database': {'path': 'b9161cb4_cpu.db', 'type': 'CPU'}}]}])
    (session / 'manifest.json').write_text(json.dumps(manifest), encoding='utf-8')
    return store


@unittest.skipUnless('deveco' in SPECS, 'Optional adapter not installed')
class StoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        from worknode_deveco import profiler_store
        self.stores = profiler_store

    def test_studio_store_discovery_reads_session_manifest_and_session_databases(self):
        store = write_store(self.root / 'local')
        self.assertEqual(self.stores.studio_stores(self.root / 'local'), [store])
        self.assertEqual(self.stores.studio_stores(self.root / 'nowhere'), [])
        records, databases = self.stores.discover_store(store)
        by_name = {record['name']: record for record in records}
        self.assertEqual(by_name['trace_20261127134322700.htrace']['format'], 'htrace')
        self.assertEqual(by_name['CPU-1795758263057-59757.cpuprofile']['process_id'], 59757)
        session = by_name['trace_20261105174642560.htrace']
        self.assertEqual((session['application'], session['process_id'], session['template'], session['duration_ns']),
                         ('cn.openharmony.rive', 26851, 'Frame', 59607000000))
        self.assertNotIn('notes.txt', by_name)
        self.assertEqual([(item['kind'], item['session_id'][:8]) for item in databases], [('cpu', 'aaf5966b')])
        self.assertTrue(all('path' in record for record in records))

    def test_directory_scan_skips_databases_and_unrecognized_files(self):
        (self.root / 'dir').mkdir()
        (self.root / 'dir/a.htrace').write_bytes(b'\0' * 8)
        (self.root / 'dir/parsed.sqlite').write_bytes(b'SQLite format 3\x00')
        (self.root / 'dir/readme.txt').write_text('x', encoding='utf-8')
        (self.root / 'dir/keep.trace').write_bytes(b'\x0a' + b'\0' * 8)
        names = [record['name'] for record in self.stores.scan_directory(self.root / 'dir')]
        self.assertEqual(sorted(names), ['a.htrace', 'keep.trace'])

    def test_cache_reuses_unchanged_files_only(self):
        cache = self.stores.AnalysisCache(self.root / 'cache')
        record = self.root / 'record.htrace'
        record.write_bytes(b'OHTRACE' + b'\0' * 8)
        sha, size = self.stores.digest(record)
        self.assertIsNone(cache.lookup(record))
        self.assertIsNone(cache.record(sha))            # nothing stored yet
        self.assertIsNone(cache.record('../escape'))
        entry = cache.root / cache.directory(sha)
        entry.mkdir(parents=True)
        (entry / 'analysis.sqlite').write_bytes(b'SQLite format 3\x00')
        (entry / 'summary.json').write_text('{}', encoding='utf-8')
        stored = dict(id=sha, status='ready', database='analysis.sqlite', format='htrace', size=size,
                      mtime_ns=record.stat().st_mtime_ns, analyzed_at='2026-11-27T15:00:00+08:00',
                      cache_directory=str(entry))
        (entry / 'record.json').write_text(json.dumps(stored), encoding='utf-8')
        cache.remember(record, sha, record.stat(), stored)
        self.assertEqual(cache.lookup(record)['id'], sha)
        self.assertEqual(cache.database(stored), entry / 'analysis.sqlite')
        self.assertEqual(cache.entries(), [dict(path=str(record), format='htrace', sha256=sha,
                                                analyzed_at='2026-11-27T15:00:00+08:00')])
        time.sleep(.02)
        record.write_bytes(b'OHTRACE changed')        # a modified file must be analysed again
        self.assertIsNone(cache.lookup(record))
        (entry / 'analysis.sqlite').unlink()           # an entry without its database is not reusable
        self.assertIsNone(cache.record(sha))

    def test_digest_rejects_empty_and_oversized_files(self):
        (self.root / 'empty.htrace').write_bytes(b'')
        (self.root / 'big.htrace').write_bytes(b'\0' * 4096)
        with self.assertRaisesRegex(ProfilingError, '为空'):
            self.stores.digest(self.root / 'empty.htrace')
        with patch.object(self.stores, 'MAX_RECORD_BYTES', 1024), self.assertRaisesRegex(ProfilingError, '超过 0 GiB'):
            self.stores.digest(self.root / 'big.htrace')
        cancel = threading.Event()
        cancel.set()
        with self.assertRaises(OperationCancelled):
            self.stores.digest(self.root / 'big.htrace', cancel)


@unittest.skipUnless('deveco' in SPECS, 'Optional adapter not installed')
class AnalysisTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        from worknode_deveco import profiler_store
        self.template = build_trace(self.root / 'template.sqlite')
        self.cache = profiler_store.AnalysisCache(self.root / 'cache')
        self.source = self.root / 'trace_2026.htrace'
        self.source.write_bytes(b'OHTRACE' + b'\0' * 64)
        self.calls = []

    def analyze(self, source=None, **overrides):
        from worknode_deveco import profiler_analysis
        arguments = dict(cancel=None, emit=None)
        arguments.update(overrides)
        with patch('worknode_deveco.profiler_analysis.run_native', fake_native(self.template, self.calls)):
            return profiler_analysis.analyze(source or self.source, self.cache, FakeTools().tool, **arguments)

    def test_trace_is_parsed_in_place_indexed_and_cached(self):
        from worknode_deveco import profiler_analysis, profiler_store
        progress = []
        record, cached = self.analyze(emit=lambda text, kind='': progress.append(text))
        self.assertFalse(cached)
        self.assertEqual((record['format'], record['status'], record['analyzer']), ('htrace', 'ready', 'trace_streamer'))
        self.assertEqual((record['tool_version'], record['analyzer_path']), ('4.3.7 fake', 'C:/fake tools/trace_streamer.exe'))
        self.assertEqual(record['id'], profiler_store.digest(self.source)[0])
        entry = Path(record['cache_directory'])
        self.assertEqual(Path(record['database']), entry / 'analysis.sqlite')
        # A gigabyte-class original is referenced, never copied: the entry holds derived files only.
        self.assertEqual(sorted(path.name for path in entry.iterdir()),
                         ['analysis.log', 'analysis.sqlite', 'analyzer-version.log', 'record.json', 'summary.json'])
        self.assertEqual(self.calls[0][-1], '-v')
        self.assertEqual(self.calls[1][1:5], ['-l', 'I', str(self.source), '-e'])
        with closing(sqlite3.connect(record['database'])) as conn:
            indexes = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='index' AND name LIKE 'wb_%'")}
        self.assertIn('wb_callstack_callid_ts', indexes)
        self.assertIn('wb_frame_slice_ipid_type_ts', indexes)
        summary = profiler_analysis.summary_of(record)
        self.assertEqual(summary['focus']['ipid'], APP)     # the app runs ExecuteJS; render_service only composites
        self.assertEqual(summary['focus']['name'], 'penharmony.rive')
        self.assertEqual(summary['frames']['frame_counts'], [dict(ipid=APP, frames=2, over_deadline=1)])
        self.assertEqual(summary['arkui_components']['component_count'], 2)
        self.assertEqual({thread['itid'] for thread in summary['threads']['threads']}, {MAIN, RENDER})
        self.assertEqual(summary['process_counters'], [dict(name='H:Heap size (KB)', samples=2, min=17152, max=52480)])
        self.assertEqual([(state['state'], state['ms'], state['share']) for state in summary['thread_states']],
                         [('Running', 0.0013, 0.5652), ('S', 0.001, 0.4348)])
        self.assertEqual([counter['name'] for counter in summary['counters']], ['cpu_frequency'])
        self.assertEqual(summary['notes'], [])
        self.assertLessEqual(len(json.dumps(summary, ensure_ascii=False)), profiler_analysis.SUMMARY_BYTES)
        self.assertEqual([text[:4] for text in progress], ['正在计算', '正在解析'])
        # The same unchanged file is served from the cache without hashing or parsing again.
        calls = len(self.calls)
        again, cached = self.analyze()
        self.assertTrue(cached)
        self.assertEqual(again['id'], record['id'])
        self.assertEqual(len(self.calls), calls)
        self.assertEqual([item['path'] for item in self.cache.entries()], [str(self.source)])

    def test_same_content_at_another_path_is_parsed_only_once(self):
        first, _ = self.analyze()
        other = self.root / 'copied.htrace'
        shutil.copyfile(self.source, other)
        record, cached = self.analyze(source=other)
        self.assertTrue(cached)
        self.assertEqual(record['id'], first['id'])
        self.assertEqual(len(self.calls), 2)
        self.assertEqual(self.cache.lookup(other)['id'], first['id'])

    def test_summary_survives_a_slow_block_and_stays_bounded(self):
        from worknode_deveco import profiler_analysis
        database = build_trace(self.root / 'slow.sqlite')
        real = profiler_analysis.query_database
        def slow(path, sql, *args, **kwargs):
            if 'FROM thread_state WHERE dur>0 GROUP BY state' in sql:
                raise ProfilingError('查询已到达时间或取消限制')
            return real(path, sql, *args, **kwargs)
        with patch.object(profiler_analysis, 'query_database', slow), \
             patch.object(profiler_analysis, 'SUMMARY_BYTES', 2600):
            summary = profiler_analysis.summarize_trace(database)
        self.assertTrue(any('全局线程状态未能统计：查询已到达时间或取消限制' in note for note in summary['notes']))
        self.assertEqual(summary['focus']['ipid'], APP)
        self.assertLessEqual(len(json.dumps(summary, ensure_ascii=False)), 2600)
        self.assertTrue(any('因摘要篇幅未纳入' in note for note in summary['notes']))

    def test_unusable_inputs_report_the_reason(self):
        from worknode_deveco import profiler_analysis
        with self.assertRaisesRegex(ProfilingError, '不存在'):
            profiler_analysis.analyze(self.root / 'absent.htrace', self.cache, FakeTools().tool)
        (self.root / 'mystery.bin').write_bytes(b'\x01\x02\x03')
        with self.assertRaisesRegex(ProfilingError, '无法识别记录格式'):
            profiler_analysis.analyze(self.root / 'mystery.bin', self.cache, FakeTools().tool)
        def missing(key):
            raise RuntimeError('missing tool ' + key)
        with patch('worknode_deveco.profiler_analysis.run_native', fake_native(self.template, self.calls)), \
             self.assertRaisesRegex(ProfilingError, 'trace_streamer.*DevEco Studio 自带'):
            profiler_analysis.analyze(self.source, self.cache, missing)
        with patch('worknode_deveco.profiler_analysis.run_native', fake_native(self.template, self.calls)), \
             self.assertRaisesRegex(ProfilingError, '不自动运行下载包装脚本'):
            profiler_analysis.analyze(self.source, self.cache, lambda key: 'tools/trace_streamer.py')
        self.assertEqual(self.calls, [])

    def test_a_record_still_being_written_is_not_analysed(self):
        from worknode_deveco import profiler_analysis, profiler_store
        real = profiler_store.digest
        def growing(path, cancel=None):
            result = real(path, cancel)
            with open(path, 'ab') as stream:
                stream.write(b'more')
            return result
        with patch.object(profiler_store, 'digest', growing), self.assertRaisesRegex(ProfilingError, '仍在录制'):
            profiler_analysis.analyze(self.source, self.cache, FakeTools().tool)
        self.assertEqual(list(self.cache.root.glob('*/record.json')), [])

    def test_cancellation_stops_before_the_analyzer_runs(self):
        from worknode_deveco import profiler_analysis
        cancel = threading.Event()
        cancel.set()
        with self.assertRaises(OperationCancelled):
            profiler_analysis.analyze(self.source, self.cache, FakeTools().tool, cancel=cancel)
        self.assertEqual(self.calls, [])

    def test_cpuprofile_and_sqlite_use_the_host_parsers(self):
        from worknode_deveco import profiler_analysis
        nodes = [{'id': 1, 'callFrame': {'functionName': 'onPageShow', 'url': 'Index.ets', 'lineNumber': 3}},
                 {'id': 2, 'callFrame': {'functionName': '(root)', 'url': '', 'lineNumber': -1}, 'children': [1]}]
        profile = self.root / 'CPU-1-2.cpuprofile'
        profile.write_text(json.dumps(dict(nodes=nodes, samples=[2, 1, 1, 1], timeDeltas=[0, 100, 400, 500])), encoding='utf-8')
        record, _ = profiler_analysis.analyze(profile, self.cache, FakeTools().tool)
        summary = profiler_analysis.summary_of(record)
        self.assertEqual((record['format'], Path(record['database']).name), ('cpu_profile', 'analysis.sqlite'))
        self.assertEqual(summary['cpu_sample_hotspots']['rows'][0][:4], ['onPageShow', 'Index.ets', 4, 3])
        database = build_trace(self.root / 'already.sqlite')
        record, _ = profiler_analysis.analyze(database, self.cache, FakeTools().tool)
        self.assertEqual(Path(record['database']), database.resolve())   # queries the user's database, never copies it
        with closing(sqlite3.connect(database)) as conn:
            self.assertFalse(conn.execute("SELECT 1 FROM sqlite_master WHERE type='index' AND name LIKE 'wb_%'").fetchall())
        self.assertEqual(self.calls, [])


@unittest.skipUnless('deveco' in SPECS, 'Optional adapter not installed')
class ViewTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        from worknode_deveco import profiler_views
        self.views = profiler_views
        self.db = build_trace(Path(self.temp.name) / 'trace.sqlite')

    def inspect(self, view, **arguments):
        return self.views.inspect_database(self.db, view, arguments)

    def test_overview_puts_frame_producing_processes_first_and_hides_local_paths(self):
        result = self.inspect('overview')
        self.assertTrue(result['supported'])
        self.assertEqual(result['trace_range_ns'], dict(start=0, end=6000, duration=6000))
        self.assertEqual(result['meta'], {'parse_tool': 'trace_streamer', 'tool_version': '4.3.7'})
        self.assertEqual([process['ipid'] for process in result['processes'][:2]], [APP, RS])
        app = next(process for process in result['processes'] if process['ipid'] == APP)
        # The 800 ns and 300 ns frames count; the erased row (flag 2) and the expected row (type 1) do not.
        self.assertEqual(app['frames'], dict(count=2, average_ms=0.00055, max_ms=0.0008, over_deadline=1))
        self.assertEqual((app['main_thread_tid'], app['pid'], app['slice_count']), (59757, 59757, 35))

    def test_jank_frames_lists_longest_and_over_deadline_frames_in_the_requested_scope(self):
        result = self.inspect('jank_frames', ipid=APP)
        self.assertEqual([(frame['ts'], frame['dur'], frame['dur_ms']) for frame in result['longest_frames']],
                         [(FRAME_START, FRAME_DUR, 0.0008), (2000, 300, 0.0003)])
        self.assertEqual([frame['flag'] for frame in result['over_deadline_frames']], [1])
        self.assertEqual(result['frame_counts'], [dict(ipid=APP, frames=2, over_deadline=1)])
        scoped = self.inspect('jank_frames', ipid=APP, start_ns='1500', end_ns='9000', limit=1)
        self.assertEqual([frame['ts'] for frame in scoped['longest_frames']], [2000])
        self.assertTrue(self.inspect('jank_frames', ipid=99)['supported'])

    def test_frame_detail_returns_window_slices_and_clipped_thread_states(self):
        result = self.inspect('frame_detail', ipid=APP, ts=str(FRAME_START), limit=4)
        self.assertEqual(result['frame']['itid'], MAIN)
        self.assertEqual([(item['ts'], item['depth'], item['name']) for item in result['slices']], [
            (FRAME_START, 0, SLICES[0][4]), (1010, 1, 'H:ExecuteJS|I39'),
            (1020, 1, 'H:CreateTaskMeasure[Column][self:72][parent:69][layoutPriority:0]|M0539'),
            (1020, 2, 'H:Measure[Column][self:72][parent:69][key:]|I39')])
        self.assertEqual([(state['state'], state['ns'], state['share']) for state in result['thread_states']],
                         [('S', 500, 0.625), ('Running', 300, 0.375)])
        # render_service's frame: that thread has no state rows, which is stated rather than shown as zeros.
        foreign = self.inspect('frame_detail', ipid=RS, ts=FRAME_START)
        self.assertEqual(foreign['thread_states'], [])
        self.assertIn('没有这个线程的状态记录', foreign['thread_states_note'])

    def test_thread_states_pivots_per_thread_and_expands_one_thread(self):
        result = self.inspect('thread_states', ipid=APP)
        main, render = result['threads']
        self.assertEqual((main['itid'], main['is_main_thread'], main['observed_ms'], main['running_share']),
                         (MAIN, True, 0.0013, 0.2308))
        self.assertEqual((main['running_ms'], main['sleeping_ms']), (0.0003, 0.001))
        self.assertEqual((render['itid'], render['running_share'], render['sleeping_ms']), (RENDER, 1.0, 0.0))
        self.assertEqual(result['thread_count'], 2)
        one = self.inspect('thread_states', ipid=APP, itid=MAIN)['threads']
        self.assertEqual([(state['state'], state['ms']) for state in one[0]['states']], [('S', 0.001), ('Running', 0.0003)])
        window = self.inspect('thread_states', ipid=APP, itid=MAIN, start_ns=1200, end_ns=1500)['threads'][0]
        self.assertEqual({state['state']: state['ms'] for state in window['states']}, {'S': 0.0002, 'Running': 0.0001})
        self.assertEqual(self.inspect('thread_states', ipid=APP, limit=1)['threads'], [main])

    def test_arkui_components_are_aggregated_per_component(self):
        result = self.inspect('arkui_components', ipid=APP)
        self.assertEqual(result['component_count'], 2)
        column, text = result['components']
        self.assertEqual((column['component'], column['id'], column['parent_id'], column['total_ms']), ('Column', 72, 69, 0.00042))
        self.assertEqual((column['measure_ms'], column['measure_count'], column['task_measure_ms'], column.get('task_layout_ms')),
                         (0.0002, 1, 0.00022, None))
        self.assertEqual((text['component'], text['layout_ms'], text.get('measure_ms')), ('Text', 0.00005, None))
        unsupported = self.inspect('arkui_components', ipid=RS)
        self.assertEqual(unsupported['supported'], False)
        self.assertIn('没有 ArkUI 组件', unsupported['reason'])

    def test_hot_slices_merge_per_occurrence_names(self):
        result = self.inspect('hot_slices', ipid=APP)
        ranked = [(item['name'], item['count'], item['total_ms']) for item in result['slices']]
        self.assertEqual(ranked[:3], [('H:ReceiveVsync', 2, 0.0012), ('H:RiveFrame', 2, 0.0008), ('H:ExecuteJS', 1, 0.0006)])
        self.assertIn(('binder transaction', 1, 0.0001), ranked)
        self.assertEqual(self.inspect('hot_slices', ipid=APP, itid=RENDER, min_dur_ns=500)['slices'], [])
        self.assertEqual(len(self.inspect('hot_slices', ipid=APP, limit=2)['slices']), 2)

    def test_records_without_the_needed_tables_answer_unsupported(self):
        cpu = Path(self.temp.name) / 'cpu.sqlite'
        with closing(sqlite3.connect(cpu)) as conn:
            conn.executescript('CREATE TABLE cpu_nodes(id INTEGER, function_name TEXT);')
            conn.commit()
        for view, fragment in (('jank_frames', 'frame_slice'), ('thread_states', 'thread_state'),
                              ('arkui_components', 'callstack'), ('hot_slices', 'callstack'),
                              ('heap_path', '堆快照'), ('heap_compare', '堆快照')):
            with self.subTest(view=view):
                result = self.views.inspect_database(cpu, view, {'ipid': 1})
                self.assertFalse(result['supported'])
                self.assertIn(fragment, result['reason'])

    def test_argument_errors_are_explicit(self):
        for view, arguments, message in (('frame_detail', {'ipid': APP}, '请提供 ts'),
                                        ('frame_detail', {'ts': 99999}, '没有找到帧记录'),
                                        ('jank_frames', {'limit': 'x'}, '必须是整数'),
                                        ('thread_states', {'itid': MAIN}, '请提供 ipid'),
                                        ('thread_states', {'ipid': 1.5}, '必须是整数')):
            with self.subTest(view=view, arguments=arguments), self.assertRaisesRegex(ProfilingError, message):
                self.inspect(view, **arguments)
        with self.assertRaisesRegex(ProfilingError, '未知的下钻视图'):
            self.inspect('flame_graph')
        with self.assertRaisesRegex(ProfilingError, '分析数据库不存在'):
            self.views.inspect_database(Path(self.temp.name) / 'absent.sqlite', 'overview')
        broken = Path(self.temp.name) / 'broken.sqlite'          # SQLite header, no valid pages
        broken.write_bytes(b'SQLite format 3\x00' + b'\x00' * 64)
        with self.assertRaisesRegex(ProfilingError, '无法读取'):
            self.views.inspect_database(broken, 'overview')
        # Omitting the arguments altogether is the same as an empty object.
        self.assertTrue(self.views.inspect_database(self.db, 'overview')['supported'])
        self.assertTrue(self.views.inspect_database(self.db, 'overview', None)['supported'])


@unittest.skipUnless('deveco' in SPECS, 'Optional adapter not installed')
class ToolTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / 'build-profile.json5').write_text('{}', 'utf-8')
        self.template = build_trace(self.root / 'template.sqlite')
        self.store = write_store(self.root / 'local')
        self.trace = self.store / 'trace/trace_20261127134322700.htrace'
        environment = patch.dict(os.environ, {'LOCALAPPDATA': str(self.root / 'local'),
                                              'WORKNODE_PROFILER_CACHE': str(self.root / 'cache')})
        environment.start()
        self.addCleanup(environment.stop)
        self.config = AIConfig(cwd=str(self.root), permission_mode='plan', enable_hypium=False,
                              enable_harmony_docs=False, enable_actions=False, enable_ask_user=False,
                              enable_user_tool=False, enable_history=False,
                              extensions={'deveco': {'enabled': True, 'tools': {'enabled': True}}})
        self.calls, self.progress = [], []
        native = patch('worknode_deveco.profiler_analysis.run_native', fake_native(self.template, self.calls))
        native.start()
        self.addCleanup(native.stop)

    def service(self):
        from worknode_deveco.tools import HarmonyTools
        tools = HarmonyTools(self.config, self.config.extensions['deveco'], lambda text, kind='': self.progress.append(text))
        tools._profiler = ProfilerService(self.root, FakeTools())   # never resolves real analyzer paths
        return tools

    async def invoke(self, name, **arguments):
        result = await self.service().invoke(name, arguments)
        return result['is_error'], result['content'][0]['text']

    async def test_records_analysis_drill_down_and_query_work_in_plan_mode_without_any_cli(self):
        error, text = await self.invoke('profiler_records')
        self.assertFalse(error, text)
        listed = json.loads(text)
        self.assertEqual(listed['stores'], [str(self.store)])
        names = [record['name'] for record in listed['records']]
        self.assertEqual(names[:2], ['trace_20261105174642560.htrace', 'CPU-1795758263057-59757.cpuprofile'])
        self.assertIn('trace_20261127134322700.htrace', names)
        self.assertNotIn('notes.txt', names)
        self.assertEqual(listed['databases'][0]['kind'], 'cpu')
        self.assertEqual(listed['project_records'], [])
        self.assertEqual(listed['analyzed'], [])
        error, text = await self.invoke('profiler_analyze', path=str(self.trace))
        self.assertFalse(error, text)
        analysed = json.loads(text)
        self.assertEqual((analysed['record']['format'], analysed['record']['cached']), ('htrace', False))
        self.assertEqual(analysed['summary']['focus']['ipid'], APP)
        self.assertTrue(any(line.startswith('正在解析') for line in self.progress))
        error, text = await self.invoke('profiler_analyze', path=str(self.trace))
        self.assertTrue(json.loads(text)['record']['cached'])
        error, text = await self.invoke('profiler_inspect', path=str(self.trace), view='arkui_components', ipid=APP)
        self.assertEqual(json.loads(text)['component_count'], 2)
        error, text = await self.invoke('profiler_query', path=str(self.trace), sql='SELECT COUNT(*) AS n FROM frame_slice')
        self.assertEqual(json.loads(text)['rows'], [[5]])
        error, text = await self.invoke('profiler_query', path=str(self.trace), sql='DELETE FROM frame_slice WHERE 1=1')
        self.assertTrue(error)
        self.assertIn('只读', text)
        error, text = await self.invoke('profiler_query', path=str(self.trace), sql="SELECT load_extension('x')")
        self.assertTrue(error)
        # The original is neither modified nor copied into the project or the cache.
        self.assertEqual(self.trace.read_bytes(), b'OHTRACE' + b'\0' * 64)
        self.assertEqual(list(self.root.glob('*.htrace')), [])
        self.assertFalse((self.root / '.worknode/profiler').exists())
        self.assertEqual(sorted(path.name for path in self.store.joinpath('trace').iterdir()),
                         ['CPU-1795758263057-59757.cpuprofile', 'notes.txt', 'trace_20261127134322700.htrace'])

    async def test_records_can_target_one_directory_and_list_project_records(self):
        (self.root / 'elsewhere').mkdir()
        (self.root / 'elsewhere/session.perfetto-trace').write_bytes(b'\x0a' + b'\0' * 8)
        error, text = await self.invoke('profiler_records', directory=str(self.root / 'elsewhere'))
        listed = json.loads(text)
        self.assertEqual([record['name'] for record in listed['records']], ['session.perfetto-trace'])
        self.assertEqual(listed['databases'], [])
        error, text = await self.invoke('profiler_records', directory=str(self.root / 'missing'))
        self.assertTrue(error)
        self.assertIn('不是存在的目录', text)
        store = ArtifactStore(self.root)
        record = store.update(store.create(origin='import', source_name='old.htrace')['id'],
                              status='needs_analysis', error='x')
        error, text = await self.invoke('profiler_records')
        self.assertEqual(json.loads(text)['project_records'],
                         [dict(record_id=record['id'], status='needs_analysis', source_name='old.htrace', format='',
                               created_at=record['created_at'], size=None, application=None, error='x')])

    async def test_invalid_arguments_return_explanations(self):
        error, text = await self.invoke('profiler_analyze')
        self.assertTrue(error)
        self.assertIn('请提供 path', text)
        error, text = await self.invoke('profiler_analyze', path=str(self.root / 'absent.htrace'))
        self.assertIn('不存在', text)
        error, text = await self.invoke('profiler_inspect', view='jank_frames')
        self.assertIn('二选一', text)
        error, text = await self.invoke('profiler_inspect', view='jank_frames', path=str(self.trace), record='abc')
        self.assertIn('二选一', text)
        error, text = await self.invoke('profiler_inspect', view='jank_frames', path=str(self.trace))
        self.assertIn('尚未解析', text)
        error, text = await self.invoke('profiler_query', path=str(self.trace), sql='SELECT 1')
        self.assertIn('尚未解析', text)
        record = ArtifactStore(self.root).create(origin='import', source_name='old.htrace')
        error, text = await self.invoke('profiler_query', record=record['id'], sql='SELECT 1')
        self.assertIn('尚未解析完成', text)
        error, text = await self.invoke('profiler_query', record='../escape', sql='SELECT 1')
        self.assertTrue(error)
        error, text = await self.invoke('profiler_query', path=str(self.trace))
        self.assertIn('请提供 sql', text)
        self.assertEqual(self.calls, [])

    async def test_a_second_analysis_while_one_is_running_is_refused(self):
        from worknode_deveco import profiler
        profiler._LOCK.acquire()
        try:
            result = await self.service().invoke('profiler_analyze', {'path': str(self.trace)})
        finally:
            profiler._LOCK.release()
        self.assertTrue(result['is_error'])
        self.assertIn('正在解析', result['content'][0]['text'])
        self.assertEqual(self.calls, [])

    async def test_cancelling_the_tool_call_stops_the_worker(self):
        started, finished, asked = threading.Event(), threading.Event(), []
        def wait_for_cancel(cancel):
            try:
                started.set()
                deadline = time.monotonic() + 5
                while not cancel.is_set():
                    if time.monotonic() > deadline:
                        raise AssertionError('the worker was never asked to stop')
                    time.sleep(.01)
                asked.append(cancel.is_set())
                raise OperationCancelled('已取消解析')
            finally:
                finished.set()
        with patch('worknode_deveco.profiler_analysis.run_native', fake_native(self.template, self.calls, wait_for_cancel)):
            task = asyncio.create_task(self.service().invoke('profiler_analyze', {'path': str(self.trace)}))
            await asyncio.to_thread(started.wait, 5)
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await task
            self.assertTrue(await asyncio.to_thread(finished.wait, 5))
        self.assertEqual(asked, [True])
        self.assertEqual(list(self.root.joinpath('cache').glob('*/record.json')), [])

    async def test_tools_are_published_with_their_schemas_and_need_describe_first(self):
        from worknode_deveco import profiler_views
        from worknode_deveco.tools import PROFILER_TOOLS, SPECS as specs, build_servers
        from core.ai_module.toolkit import tool_backend
        with tool_backend('host'):
            server = build_servers(self.config, self.config.extensions['deveco'])['deveco']
        # The lazy server publishes two entry points only; the tools sit behind describe / call.
        entries = {entry.name: entry for entry in server['instance'].tools}
        self.assertEqual(set(entries), {'describe', 'call'})
        catalog = json.loads((await entries['describe'].handler({'name': ''}))['content'][0]['text'])
        self.assertTrue(PROFILER_TOOLS <= set(catalog['tools']))
        definition = json.loads((await entries['describe'].handler({'name': 'profiler_inspect'}))['content'][0]['text'])
        self.assertEqual(definition['inputSchema']['properties']['view']['enum'], list(profiler_views.VIEWS))
        self.assertEqual(definition['inputSchema'].get('additionalProperties'), False)
        refused = await entries['call'].handler({'name': 'profiler_query', 'arguments': {'sql': 'SELECT 1', 'path': 'x'}})
        self.assertTrue(refused['is_error'])   # a tool is read (describe) before it may run
        self.assertIn('本次未执行', refused['content'][0]['text'])
        self.assertEqual(self.calls, [])
        for name, description, schema in specs:
            if name in PROFILER_TOOLS:
                with self.subTest(tool=name):
                    self.assertTrue(description)
                    self.assertEqual(schema.get('additionalProperties'), False)
                    self.assertTrue(set(schema['required']) <= set(schema['properties']))


if __name__ == '__main__':
    unittest.main()
