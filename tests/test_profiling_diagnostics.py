"""Deterministic detector reports and schema-faithful trace database fixtures."""
import json
from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
import threading
import unittest

from core.profiling.diagnostic_import import diagnostic_database, sample_database, report_kind
from core.profiling.timeline_analysis import enrich_summary
from core.profiling.models import OperationCancelled, ProfilingError


class DiagnosticImportTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.raw, self.db = self.root / 'report.txt', self.root / 'analysis.sqlite'

    def report(self, text):
        self.raw.write_text(text, encoding='utf8')
        return diagnostic_database(self.raw, self.db)

    def test_tsan_keeps_conflicting_threads_and_source_locations(self):
        result = self.report('''WARNING: ThreadSanitizer: data race (pid=19219)
  Write of size 4 at 0x1234 by thread T1:
    #0 0x7a in worker /src/race.cc:10:3
  Previous write of size 4 at 0x1234 by main thread:
    #0 0x7b in main /src/race.cc:21:2
SUMMARY: ThreadSanitizer: data race /src/race.cc:10 in worker
unrelated trailing secret text
''')
        self.assertEqual(result['diagnostic_issues']['rows'][0][1], 'data_race')
        self.assertNotIn('secret', result['diagnostic_issues']['rows'][0][-1])
        rows = result['diagnostic_frames']['rows']
        self.assertEqual(rows[0][1:], ['T1', 0, 'worker', '/src/race.cc', 10])
        self.assertEqual(rows[1][1], 'main')
        summary = enrich_summary(self.db, {})
        self.assertEqual(summary['diagnostics']['findings'][0]['kind'], 'data_race')

    def test_asan_and_lsan_distinguish_errors_and_leaks(self):
        result = self.report('''==42==ERROR: AddressSanitizer: heap-use-after-free on address 0x123
    #0 0xabc in main /test/use.c:9
SUMMARY: AddressSanitizer: heap-use-after-free
==42==ERROR: LeakSanitizer: detected memory leaks
Direct leak of 7 byte(s) in 1 object(s) allocated from:
    #0 0xabc in malloc /lib/malloc.c:52:3
    #1 0xdef in main /test/leak.c:4:7
SUMMARY: AddressSanitizer: 7 byte(s) leaked in 1 allocation(s).
''')
        self.assertEqual([row[1] for row in result['diagnostic_issues']['rows']], ['memory_error', 'memory_leak'])
        self.assertEqual(len(result['diagnostic_frames']['rows']), 3)

    def test_leakcanary_retention_chain_is_not_fabricated_stack(self):
        self.report('''LeakCanary analysis
┬───
│ GC Root: System class
├─ example.Application instance
│    ↓ Application.leakedView
╰→ example.DestroyedActivity instance
│    Leaking: YES (Activity destroyed)
''')
        summary = enrich_summary(self.db, {})
        self.assertEqual(summary['diagnostics']['findings'][0]['kind'], 'memory_leak')
        self.assertTrue(all(row[1] == 'reference_path' for row in summary['diagnostic_frames']['rows']))
        self.assertIn('Leaking: YES', summary['diagnostics']['findings'][0]['evidence']['message'])

    def test_no_detector_findings_does_not_claim_no_race(self):
        result = self.report('WorkNode diagnostic capture v1\nordinary device logs without detector findings')
        self.assertEqual(result['diagnostic_issues']['rows'], [])
        limitations = ' '.join(enrich_summary(self.db, {})['diagnostics']['limitations'])
        self.assertIn('无法证明有或没有数据竞争', limitations)
        self.assertIn('未提供泄漏检测器', limitations)

    def test_unsupported_text_and_cancel_are_explicit_errors(self):
        self.raw.write_text('normal application logs', encoding='utf8')
        with self.assertRaises(ProfilingError):
            diagnostic_database(self.raw, self.db)
        event = threading.Event()
        event.set()
        with self.assertRaises(OperationCancelled):
            diagnostic_database(self.raw, self.db, event)

    def test_recognition_supports_logcat_prefix_and_bytes(self):
        self.assertEqual(report_kind(b'2026 E stderr: WARNING: ThreadSanitizer: data race'), 'diagnostic_report')
        self.assertEqual(report_kind('unrelated'), '')
        self.assertEqual(report_kind('an article about LeakCanary'), '')
        self.assertEqual(report_kind(b'WorkNode diagnostic capture v1\nNo detector output'), 'diagnostic_report')
        self.assertEqual(report_kind('log prefix\nWorkNode diagnostic capture v1'), '')


class ProcessSampleTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.raw, self.db = self.root / 'samples.json', self.root / 'analysis.sqlite'

    def samples(self, samples, **metadata):
        self.raw.write_text(json.dumps(dict(worknode_profile=1, samples=samples, **metadata)), encoding='utf8')
        return sample_database(self.raw, self.db)

    def test_actual_delta_cpu_io_and_missing_values(self):
        result = self.samples([
            dict(ts_ns=0, cpu_ticks=100, system_ticks=1000, cores=4, read_bytes=100, write_bytes=30),
            dict(ts_ns=2_000_000_000, cpu_ticks=200, system_ticks=1400, cores=4, read_bytes=1100, write_bytes=230),
            dict(ts_ns=4_000_000_000, cpu_ticks=10, system_ticks=1800, cores=4, read_bytes=10),
        ])['process_samples']
        index = {name: i for i, name in enumerate(result['columns'])}
        self.assertIsNone(result['rows'][0][index['cpu_percent']])
        self.assertEqual(result['rows'][1][index['cpu_percent']], 100)
        self.assertEqual(result['rows'][1][index['read_bytes_per_second']], 500)
        self.assertEqual(result['rows'][1][index['write_bytes_per_second']], 100)
        self.assertIsNone(result['rows'][2][index['cpu_percent']])
        self.assertIsNone(result['rows'][2][index['read_bytes_per_second']])
        self.assertIsNone(result['rows'][1][index['rss_bytes']])

    def test_memory_growth_is_only_candidate_with_recorded_evidence(self):
        self.samples([dict(ts_ns=i*1_000_000_000, rss_bytes=(10+i)*1024*1024) for i in range(6)])
        summary = enrich_summary(self.db, {})
        finding = summary['diagnostics']['findings'][0]
        self.assertEqual(finding['kind'], 'memory_growth')
        self.assertIn('候选', finding['title'])
        self.assertEqual(finding['evidence']['growth_bytes'], 5*1024*1024)
        self.assertEqual(summary['timeline']['tracks'][0]['unit'], 'bytes')
        self.assertEqual(len(summary['timeline']['tracks'][0]['points']), 6)

    def test_full_range_downsampling_preserves_endpoints(self):
        self.samples([dict(ts_ns=i*1_000_000_000, rss_bytes=i*1024) for i in range(1000)])
        points = enrich_summary(self.db, {})['timeline']['tracks'][0]['points']
        self.assertLessEqual(len(points), 200)
        self.assertEqual(points[0], [0, 0])
        self.assertEqual(points[-1], [999_000_000_000, 999*1024])

    def test_empty_duplicate_timestamp_negative_and_huge_values_rejected(self):
        for samples in ([], [dict(ts_ns=1), dict(ts_ns=1)], [dict(ts_ns=1, rss_bytes=-1)],
                        [dict(ts_ns=1, rss_bytes=2**1000)], [dict(ts_ns=True)]):
            with self.subTest(samples=str(samples)[:80]):
                with self.assertRaises(ProfilingError):
                    self.samples(samples)

    def test_unstable_core_count_and_invalid_system_delta_leave_cpu_null(self):
        result = self.samples([dict(ts_ns=0, cpu_ticks=1, system_ticks=10, cores=4),
                               dict(ts_ns=1, cpu_ticks=2, system_ticks=20, cores=8),
                               dict(ts_ns=2, cpu_ticks=3, system_ticks=20, cores=8)])['process_samples']
        idx = result['columns'].index('cpu_percent')
        self.assertTrue(all(row[idx] is None for row in result['rows']))


class TimelineAnalysisTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.db = Path(self.temp.name) / 'trace.sqlite'

    def make(self, sql):
        with closing(sqlite3.connect(self.db)) as conn:
            conn.executescript(sql)
            conn.commit()

    def test_perfetto_states_counters_slices_and_actual_frame_jank(self):
        self.make('''CREATE TABLE sched(ts,dur,cpu,utid);
            INSERT INTO sched VALUES(100,30,0,7),(150,20,1,8);
            CREATE TABLE slice(ts,dur,name,track_id);
            INSERT INTO slice VALUES(100,100,'layout',4);
            CREATE TABLE counter(ts,value,track_id);
            INSERT INTO counter VALUES(100,10,3),(200,20,3);
            CREATE TABLE process_counter_track(id,name,unit);
            INSERT INTO process_counter_track VALUES(3,'mem.rss','bytes');
            CREATE TABLE thread_state(ts,dur,utid,state,blocked_function);
            INSERT INTO thread_state VALUES(1,30,7,'R',NULL),(31,20,7,'D','io_schedule');
            CREATE TABLE actual_frame_timeline_slice(ts,dur,jank_type);
            INSERT INTO actual_frame_timeline_slice VALUES(1,100,'None'),(200,900,'App Deadline Missed');''')
        before = self.db.read_bytes()
        result = enrich_summary(self.db, {})
        self.assertIn('mem.rss', {track['name'] for track in result['timeline']['tracks']})
        self.assertEqual(len(result['timeline']['events']), 3)
        self.assertEqual(result['thread_states']['rows'][0], ['R', 1, 30])
        self.assertEqual(result['blocked_functions']['rows'][0][0], 'io_schedule')
        self.assertEqual(result['diagnostics']['findings'][0]['kind'], 'frame_jank')
        self.assertEqual(self.db.read_bytes(), before)

    def test_harmony_real_column_variants_and_no_end_state_duration_guess(self):
        self.make('''CREATE TABLE sched_slice(ts,dur,cpu,itid,end_state);
            INSERT INTO sched_slice VALUES(1,100,2,33,'S');
            CREATE TABLE callstack(ts,dur,name,callid);
            INSERT INTO callstack VALUES(1,200,'Render',33);
            CREATE TABLE measure(ts,value,filter_id);
            INSERT INTO measure VALUES(1,10,2),(5,20,2);
            CREATE TABLE process_measure_filter(id,name);
            INSERT INTO process_measure_filter VALUES(2,'RssAnon');''')
        result = enrich_summary(self.db, {})
        self.assertEqual(result['timeline']['tracks'][0]['unit'], 'raw')
        self.assertEqual(result['timeline']['tracks'][0]['name'], 'RssAnon')
        self.assertNotIn('thread_states', result)
        self.assertIn('等待时长', result['thread_state_limitations'][0])
        self.assertFalse(any(x['kind'] == 'data_race' for x in result['diagnostics']['findings']))

    def test_native_cpu_and_heap_use_sample_values_and_actual_symbols(self):
        self.make('''CREATE TABLE stack_profile_frame(id,name);
            INSERT INTO stack_profile_frame VALUES(1,'malloc'),(2,'render');
            CREATE TABLE stack_profile_callsite(id,frame_id);
            INSERT INTO stack_profile_callsite VALUES(10,1),(20,2);
            CREATE TABLE perf_sample(ts,callsite_id);
            INSERT INTO perf_sample VALUES(1,20),(2,20),(3,10);
            CREATE TABLE heap_profile_allocation(ts,upid,callsite_id,count,size);
            INSERT INTO heap_profile_allocation VALUES(1,1,10,2,100),(2,1,10,-1,-40),(3,1,20,1,70);''')
        result = enrich_summary(self.db, {})
        self.assertEqual(result['cpu_sample_hotspots']['rows'][0], [20, 'render', 2])
        self.assertEqual(result['heap_statistics']['rows'][0], [3, 130, 2, 170, 40])
        self.assertEqual(result['timeline']['tracks'][0]['points'], [[1, 100], [2, 60], [3, 130]])
        self.assertEqual(result['diagnostics']['findings'], [])
        self.assertIn('不能据此确诊泄漏', result['heap_limitations'][0])

    def test_harmony_native_hook_matches_free_events_and_preserves_symbols(self):
        self.make('''CREATE TABLE native_hook(callchain_id,event_type,heap_size,start_ts,end_ts);
            INSERT INTO native_hook VALUES(1,'AllocEvent',100,1,3),(2,'AllocEvent',80,2,NULL),(1,'FreeEvent',100,3,NULL);
            CREATE TABLE native_hook_frame(callchain_id,depth,symbol_id,file_id);
            INSERT INTO native_hook_frame VALUES(1,0,10,20),(2,0,11,20);
            CREATE TABLE data_dict(id,data);
            INSERT INTO data_dict VALUES(10,'malloc'),(11,'FlutterAllocate'),(20,'libflutter.so');''')
        result = enrich_summary(self.db, {})
        self.assertEqual(result['heap_source'], 'native_hook')
        self.assertEqual(result['heap_allocation_sites']['rows'][0], [2, 'FlutterAllocate', 80, 1, 80])
        self.assertEqual(result['heap_statistics']['rows'][0], [2, 180, 80, 1])
        self.assertEqual(result['timeline']['tracks'][0]['points'], [[1, 100], [2, 180], [3, 80]])
        self.assertEqual(result['diagnostics']['findings'], [])

    def test_native_hook_statistics_are_cumulative_snapshots_not_summed(self):
        self.make('''CREATE TABLE native_hook(callchain_id,event_type,heap_size,start_ts,end_ts);
            CREATE TABLE native_hook_statistic(callchain_id,ipid,ts,type,apply_size,release_size,apply_count,release_count);
            INSERT INTO native_hook_statistic VALUES(1,1,1,0,100,0,1,0),(1,1,2,0,200,60,2,1),(1,1,3,0,300,80,3,1);
            INSERT INTO native_hook_statistic VALUES(2,1,1,1,9999,0,1,0);''')
        result = enrich_summary(self.db, {})
        self.assertEqual(result['heap_source'], 'native_hook_statistic')
        self.assertEqual(result['heap_statistics']['rows'][0], [1, 220, 300, 80, 2])
        self.assertEqual(result['timeline']['tracks'][0]['points'], [[1, 100], [2, 140], [3, 220]])

    def test_general_schema_summary_cap_does_not_hide_known_tables(self):
        self.make('CREATE TABLE counter(ts,value,track_id); INSERT INTO counter VALUES(1,23,5);')
        result = enrich_summary(self.db, {'tables': [{'name': 'unrelated', 'columns': ['x']}]})
        self.assertEqual(result['timeline']['tracks'][0]['points'], [[1, 23]])

    def test_harmony_process_memory_table_is_distinct_from_cpu_measure(self):
        self.make('''CREATE TABLE process_measure(ts,value,filter_id);
            INSERT INTO process_measure VALUES(1,100,2),(2,200,2);
            CREATE TABLE process_measure_filter(id,name);
            INSERT INTO process_measure_filter VALUES(2,'mem.rss');
            CREATE TABLE measure(ts,value,filter_id);
            INSERT INTO measure VALUES(1,700000,8);
            CREATE TABLE cpu_measure_filter(id,name);
            INSERT INTO cpu_measure_filter VALUES(8,'cpufreq');''')
        tracks = enrich_summary(self.db, {})['timeline']['tracks']
        self.assertEqual([track['name'] for track in tracks], ['mem.rss', 'cpufreq'])
        self.assertEqual(tracks[0]['source'], 'process_measure.filter_id=2')

    def test_harmony_frame_flags_use_recorded_deadline_not_16ms(self):
        self.make('''CREATE TABLE frame_slice(ts,dur,type,flag,ipid);
            INSERT INTO frame_slice VALUES(1,30000000,0,0,1),(2,5000000,0,1,1),
                (3,2000000,1,1,1),(4,90000000,0,2,1),(5,8000000,0,3,1);''')
        result = enrich_summary(self.db, {})
        self.assertEqual(result['frame_analysis']['duration_statistics']['rows'][0][0], 3)
        finding = result['diagnostics']['findings'][0]
        self.assertEqual(finding['evidence']['rows'][0][0], 1)
        self.assertEqual(finding['evidence']['rows'][0][2:], [1, 5000000])
        self.assertEqual(result['timeline']['tracks'][0]['points'], [[1, 30000000], [2, 5000000], [5, 8000000]])

    def test_unknown_schema_is_explicit_no_data_and_cancellation_is_respected(self):
        self.make('CREATE TABLE other(secret TEXT);')
        result = enrich_summary(self.db, {})
        self.assertEqual(result['timeline']['events'], [])
        self.assertIn('未发现可支持', ' '.join(result['diagnostics']['limitations']))
        cancel = threading.Event()
        cancel.set()
        with self.assertRaises(OperationCancelled):
            enrich_summary(self.db, {}, cancel)


if __name__ == '__main__':
    unittest.main()
