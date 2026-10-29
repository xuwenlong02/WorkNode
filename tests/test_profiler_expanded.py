"""End-to-end imports and process capture with a deterministic device transport."""
import json
from pathlib import Path
import re
import tempfile
import unittest

from core.devices.models import DeviceRef
from core.profiling import ProfilerService, CaptureOptions, ProfilingError
from core.profiling.capture import CaptureControl, perfetto_config, hiprofiler_config
from core.profiling.process_capture import parse_memory, parse_proc_sections
from core.profiling.targets import list_targets
from tests.test_heap_snapshot import json_heap, hprof_fixture
from tests.test_profiling import FakeDevices


TSAN = '''WARNING: ThreadSanitizer: data race (pid=101)
  Write of size 4 at 0x7 by thread T1:
    #0 update src/cache.cpp:12
  Previous read of size 4 at 0x7 by main thread:
    #0 lookup src/cache.cpp:22
SUMMARY: ThreadSanitizer: data race src/cache.cpp:12 in update
'''


class ProcessDevices(FakeDevices):
    def __init__(self, changed=False):
        super().__init__()
        self.changed = changed

    def _shell(self, device, args, timeout=10):
        if args == ['cat', '/proc/101/cmdline']:
            return 'com.example.demo\x00'
        if args == ['cat', '/proc/101/stat']:
            return '101 (demo main) S ' + '0 ' * 18 + '123 0 0'
        if args[:2] == ['sh', '-c'] and '__WN_SAMPLE_' in args[2]:
            marker = re.search(r'__WN_SAMPLE_[a-f0-9]+__', args[2])[0]
            stat = '101 (demo main) S ' + '0 ' * 18 + ('999' if self.changed else '123') + ' 0'
            return (f'{marker} status\nVmRSS: 123 kB\nThreads: 5\n{marker} stat\n{stat}\n'
                    f'{marker} io\n{marker} system\ncpu 100 0 50 250 0 0 0 0 5 0\ncpu0 1 0 0 0\ncpu1 1 0 0 0')
        if args[:2] == ['dumpsys', 'meminfo']:
            return ' Native Heap 10 8 0 1 20 12 8\n TOTAL 100 55 0 8 40 20 20\nTOTAL PSS: 100'
        if args[0] == 'logcat':
            return TSAN
        return super()._shell(device, args, timeout)


class ExpandedProfilerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.devices = ProcessDevices()
        self.service = ProfilerService(self.root, self.devices)

    def write_heap(self, name, extra=False):
        path = self.root / name
        path.write_text(json.dumps(json_heap(extra)), encoding='utf8')
        return path

    def test_heap_import_gc_root_and_persisted_comparison_reach_service(self):
        before = self.service.import_trace(self.write_heap('before.heapsnapshot'))
        after = self.service.import_trace(self.write_heap('after.heapsnapshot', True))
        self.assertEqual(before['status'], 'ready', before.get('error'))
        self.assertEqual(after['summary']['heap_statistics']['objects'], 5)
        path = self.service.heap_path(after['id'], '5')
        self.assertTrue(path['found'])
        self.assertEqual([n['object_id'] for n in path['nodes']], ['1', '3', '5'])
        comparison = self.service.compare_records(before['id'], after['id'])
        self.assertEqual(comparison['comparison']['baseline']['sha256'], before['sha256'])
        self.assertEqual(comparison['summary']['heap_growth_candidates']['rows'][0][0], 'Entry')
        self.assertEqual(self.service.store.read(after['id'])['summary']['growth_candidate_count'], 1)
        with self.assertRaisesRegex(ProfilingError, '不能相同'):
            self.service.compare_records(after['id'], after['id'])
        raw = self.service.store.file(before['id'], before['raw_file'])
        raw.write_text('changed', encoding='utf8')
        with self.assertRaisesRegex(ProfilingError, '原始堆记录已变化'):
            self.service.compare_records(before['id'], after['id'])

    def test_android_hprof_import_uses_real_objects_not_suffix(self):
        source = self.root / 'heap.bin'
        source.write_bytes(hprof_fixture().bytes())
        record = self.service.import_trace(source)
        self.assertEqual(record['status'], 'ready', record.get('error'))
        self.assertEqual(record['summary']['heap_statistics']['format'], 'hprof')
        self.assertTrue(self.service.heap_path(record['id'], '201')['found'])

    def test_different_heap_runtimes_cannot_be_compared(self):
        first = self.service.import_trace(self.write_heap('a.heapsnapshot'))
        source = self.root / 'java.hprof'
        source.write_bytes(hprof_fixture().bytes())
        second = self.service.import_trace(source)
        with self.assertRaisesRegex(ProfilingError, '不同运行时'):
            self.service.compare_records(first['id'], second['id'])

    def test_memory_capture_dispatch_derives_real_metrics_and_preserves_denied_io(self):
        control = CaptureControl()
        control.stop.set()
        record = self.service.capture(DeviceRef('android', 'one'), CaptureOptions('memory', 2, 'com.example.demo'), control)
        self.assertEqual(record['status'], 'ready', record.get('error'))
        tracks = {t['name']: t for t in record['summary']['timeline']['tracks']}
        self.assertEqual(tracks['rss_bytes']['points'][0][1], 123 * 1024)
        self.assertEqual(tracks['pss_bytes']['points'][0][1], 100 * 1024)
        self.assertNotIn('read_bytes_per_second', tracks)
        self.assertTrue(any('I/O' in text for text in record['summary']['notes']))
        self.assertEqual(self.devices.active, [])
        self.assertFalse(any(call[0] == 'push' for call in self.devices.calls))

    def test_changed_pid_fails_before_sampling_without_killing_application(self):
        devices = ProcessDevices(changed=True)
        record = ProfilerService(self.root, devices).capture(DeviceRef('android', 'one'), CaptureOptions('io', 2, 'com.example.demo'))
        self.assertEqual(record['status'], 'failed')
        self.assertIn('身份变化', record['error'])
        self.assertNotIn('raw_file', record)
        self.assertEqual(devices.active, [])
        self.assertFalse(any(call[:1] == ('shell',) and call[1][0] == 'kill' for call in devices.calls))

    def test_diagnostic_log_capture_imports_tsan_accesses_and_source_frames(self):
        control = CaptureControl()
        control.stop.set()
        record = self.service.capture(DeviceRef('android', 'one'), CaptureOptions('race_log', 2, 'com.example.demo'), control)
        self.assertEqual(record['status'], 'ready', record.get('error'))
        finding = record['summary']['diagnostics']['findings'][0]
        self.assertEqual(finding['kind'], 'data_race')
        self.assertEqual(record['summary']['diagnostic_frames']['rows'][0][-2:], ['src/cache.cpp', 12])

    def test_detector_after_log_preamble_is_detected_by_contents(self):
        source = self.root / 'large-preamble.log'
        source.write_text('ordinary message\n' * 1000 + TSAN, encoding='utf8')
        record = self.service.import_trace(source)
        self.assertEqual(record['status'], 'ready', record.get('error'))
        self.assertEqual(record['summary']['diagnostics']['findings'][0]['kind'], 'data_race')

    def test_harmony_heap_capture_uses_owned_ark_stream_and_normal_analysis(self):
        from unittest.mock import patch
        def capture(devices, device, pid, output, cancel=None, emit=None, **kwargs):
            self.assertIs(devices, self.devices)
            self.assertEqual(pid, 101)
            self.assertEqual(kwargs['application'], 'com.example.demo')
            Path(output).write_text(json.dumps(json_heap()), encoding='utf8')
            return dict(chunks=2, commands=[['fport', 'test']], warnings=[])
        with patch('core.profiling.ark_heap_capture.capture_ark_heap', capture):
            record = self.service.capture(DeviceRef('harmony', 'one'), CaptureOptions('heap_snapshot', 2, 'com.example.demo'))
        self.assertEqual(record['status'], 'ready', record.get('error'))
        self.assertEqual(record['heap_transport'], 'ark_websocket')
        self.assertEqual(record['summary']['heap_statistics']['objects'], 4)

    def test_large_summary_is_externalized_and_still_readable(self):
        record = self.service.store.create()
        summary = {'diagnostic': 'x' * (1024 * 1024 + 10)}
        updated = self.service.store.update(record['id'], summary=summary)
        self.assertEqual(updated['summary'], summary)
        metadata = self.service.store.directory(record['id']) / 'session.json'
        self.assertLess(metadata.stat().st_size, 4096)
        self.assertEqual(self.service.list_records()[0]['summary'], summary)

    def test_actual_harmony_meminfo_crlf_lowercase_fields_and_android_alloc(self):
        output = ('  native heap 38102 41568 0 36292 0 0 0 73940 71077 2163 \r\r\n'
                  '  ark ts heap 6799 6612 0 6504 0 0 0 0 0 0 \r\r\n'
                  ' Total 301461 110988 37528 192924 99672 0 0 73940 71077 2163 \r\r\n')
        data = parse_memory(output, 'harmony')
        self.assertEqual(data['native_heap_bytes'], 71077 * 1024)
        self.assertEqual(data['pss_bytes'], 301461 * 1024)
        self.assertEqual(data['private_dirty_bytes'], 99672 * 1024)
        self.assertEqual(data['ark_heap_pss_bytes'], 6799 * 1024)
        self.assertEqual(parse_memory('Native Heap 10 2 0 1 1024 800 224\nTOTAL PSS: 80', 'android')['native_heap_bytes'], 800 * 1024)
        self.assertEqual(parse_memory('Permission denied', 'harmony'), {})

    def test_proc_ticks_do_not_double_count_guest_and_handle_spaces_in_comm(self):
        text = ('marker status\nVmRSS: 4 kB\nmarker stat\n101 (has ) spaces) S ' + '0 ' * 18 +
                '123 0\nmarker system\ncpu 100 1 2 3 4 5 6 7 999 999\ncpu0 1\n')
        parsed = parse_proc_sections(text, 'marker')
        self.assertEqual(parsed['start_ticks'], '123')
        self.assertEqual(parsed['system_ticks'], 128)

    def test_android_collectors_are_pid_scoped_and_harmony_categories_recorded(self):
        heap = perfetto_config(2, 'com.example.demo', 'native_heap', 101)
        cpu = perfetto_config(2, 'com.example.demo', 'native_cpu', 101)
        self.assertIn(b'android.heapprofd', heap)
        self.assertIn(b'linux.perf', cpu)
        self.assertIn(b'android.surfaceflinger.frametimeline', perfetto_config(2, mode='frames'))
        native = hiprofiler_config(2, '/tmp/profile', 'native_heap', 101, ['graphic'], 'com.example.demo')
        self.assertIn('plugin_name: "nativehook"', native)
        self.assertIn('hitrace_categories: "graphic"', native)
        self.assertIn('hitrace_apps: "com.example.demo"', native)

    def test_harmony_missing_debug_listing_keeps_installed_apps(self):
        class Device:
            def shell(self, _device, args):
                if args == ['bm', 'dump', '-a']:
                    return 'com.example.demo'
                raise RuntimeError('permission denied')
        targets = list_targets(Device(), DeviceRef('harmony', 'one'))
        self.assertEqual(targets['applications'][0]['application'], 'com.example.demo')
        self.assertEqual(len(targets['warnings']), 2)


if __name__ == '__main__':
    unittest.main()
