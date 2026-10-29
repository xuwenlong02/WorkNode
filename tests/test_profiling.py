"""Real file/SQL/processor checks plus fake transport; never touch user devices."""
import hashlib
from contextlib import closing
import json
from pathlib import Path
import re
import shlex
import sqlite3
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

from core.devices.models import DeviceRef
from core.profiling.analysis import Analyzer, identify, query_database, run_native, MAX_QUERY_BYTES
from core.profiling.capture import CaptureControl, RemoteCapture, perfetto_config, hiprofiler_config
from core.profiling.models import CaptureOptions, ProfilingError, OperationCancelled
from core.profiling.service import ProfilerService
from core.profiling.store import ArtifactStore

FIXTURES = Path(__file__).parent / 'fixtures' / 'profiling'
REAL_PROCESSOR = Path.home() / '.local/share/perfetto/prebuilts/trace_processor_shell-adfa6bad3d72be3b.exe'


class FakeDevices:
    def __init__(self, deferred=False, changed_pid=False, fail_pull=False, daemons_exist=True):
        self.calls, self.active, self.remote = [], [], ''
        self.deferred, self.changed_pid, self.fail_pull = deferred, changed_pid, fail_pull
        self.exit_reads = 0
        self.daemons = {'hiprofilerd': [501], 'hiprofiler_plugins': [502]} if daemons_exist else {}
        self.kind = 'android'

    def tool(self, key):
        raise RuntimeError('missing tool ' + key)

    def acquire(self, device, owner, purpose):
        self.calls.append(('acquire', device.key, owner, purpose))
        lease = object()
        self.active.append(lease)
        self.kind = device.platform
        return lease

    def release(self, lease):
        self.calls.append(('release',))
        self.active.remove(lease)

    def shell(self, device, args, timeout=10):
        script = args[2] if args[:2] == ['sh', '-c'] else ''
        if '; _worknode_status=$?' in script:
            command = script.split('; _worknode_status=$?', 1)[0]
            marker = re.search(r'(__WN_PROFILER_RC_[0-9a-f]+=)', script).group(1)
            output = self._shell(device, shlex.split(command), timeout)
            return output + '\n' + marker + '0\n'
        return self._shell(device, args, timeout)

    def _shell(self, device, args, timeout=10):
        self.calls.append(('shell', tuple(args)))
        joined = ' '.join(args)
        if 'command -v' in joined:
            return '/system/bin/' + args[-1].split()[-1]
        if '--help' in args:
            return '--config -c --out -o --time -t --duration -d'
        if args[:2] == ['hiprofiler_cmd', '-s']:
            self.daemons = {'hiprofilerd': [501], 'hiprofiler_plugins': [502]}
            return 'ok'
        if args[:2] == ['hiprofiler_cmd', '-k']:
            self.daemons = {}
            return 'ok'
        if args[:2] == ['hiprofiler_cmd', '-l']:
            return 'ftrace-plugin'
        if args[0] == 'pidof':
            return '101' if args[1] == 'com.example.demo' else ' '.join(map(str, self.daemons.get(args[1], [])))
        if args[0] == 'mkdir':
            self.remote = args[-1]
        if args[:2] == ['sh', '-c'] and 'cat ' in args[2] and '/pid' in args[2]:
            return '444'
        if args[:2] == ['sh', '-c'] and 'cat ' in args[2] and '/exit' in args[2]:
            self.exit_reads += 1
            return '' if self.deferred and self.exit_reads == 1 else '0'
        if args[0] == 'cat' and args[-1].endswith('/cmdline'):
            if self.changed_pid:
                return '/system/bin/unrelated'
            pid = args[-1].split('/')[2]
            if pid == '101':
                return 'com.example.demo\x00'
            return '/system/bin/' + ('hiprofilerd' if pid == '501' else 'hiprofiler_plugins' if pid == '502' else 'perfetto -o ' + self.remote + '/raw')
        if args[0] == 'cat' and args[-1].endswith('/stat'):
            return '444 (capture) S ' + '0 ' * 18 + '123 0 0'
        if args[:2] == ['sh', '-c'] and 'wc -c' in args[2]:
            return '32'
        if args[:2] == ['hiperf', 'report']:
            return (FIXTURES / 'small.hiperf-report.txt').read_text()
        return ''

    def push(self, device, local, remote, timeout=120):
        self.calls.append(('push', str(local), remote))
        self.config = Path(local).read_bytes()

    def pull(self, device, remote, local, timeout=120):
        self.calls.append(('pull', remote))
        if self.fail_pull:
            raise RuntimeError('disconnected')
        Path(local).write_bytes(b'PERFILE2' + b'\x00' * 24 if '.perfdata' in remote else b'\x0a\x00' + b'\x00' * 30 if '.perfetto-trace' in remote else b'HTRACE' + b'\x00' * 26)


class ProfilingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.devices = FakeDevices()
        self.service = ProfilerService(self.root, self.devices)

    def sqlite_trace(self):
        path = self.root / 'source.db'
        with closing(sqlite3.connect(path)) as conn:
            conn.executescript("CREATE TABLE slice(ts INTEGER,dur INTEGER,name TEXT,track_id INTEGER); INSERT INTO slice VALUES(100,200,'render',1),(400,100,'paint',1);")
        return path

    def test_resolve_pid_falls_back_to_truncated_comm_for_long_package_names(self):
        from core.profiling.targets import resolve_pid
        class TruncatedCapture:
            """pidof 全名落空、15 字符截断 comm 命中唯一 pid 的设备行为桩。"""
            def __init__(self):
                self.pidof_queries = []
            def pids(self, application):
                self.pidof_queries.append(application)
                return [41] if application == 'com.example.mya' else []
            def _identity(self, pid):
                return 'com.example.myapplication', '123'
        capture = TruncatedCapture()
        options = CaptureOptions('system', 5, 'com.example.myapplication', 0)
        self.assertEqual(resolve_pid(capture, options), (41, '123'))
        self.assertEqual(capture.pidof_queries, ['com.example.myapplication', 'com.example.mya'])

    def test_harmony_launch_accepts_cloud_debug_profile_app_without_debug_boolean(self):
        """rea（deveco-autosign 云签 debug-profile）真机形态：bm dump 只报 appProvisionType=debug、无布尔 debug。"""
        from core.profiling.targets import launch_application
        dump = ('com.example.demo:\n' + json.dumps(dict(
            name='com.example.demo', entryModuleName='entry',
            applicationInfo=dict(appProvisionType='debug', enabled=True),
            hapModuleInfos=[dict(name='entry', moduleName='entry', moduleType=1, mainAbility='EntryAbility')])))
        calls = []

        def shell(device, args, timeout=10):
            calls.append(tuple(args))
            if args[:3] == ['bm', 'dump', '-n']:
                return dump
            if args[:2] == ['aa', 'start']:
                return 'start ability successfully.'
            return ''
        devices = FakeDevices()
        devices.shell = shell
        output = launch_application(devices, DeviceRef('harmony', 'one'), 'com.example.demo')
        self.assertIn('start ability successfully', output)
        self.assertIn(('aa', 'start', '-a', 'EntryAbility', '-b', 'com.example.demo', '-m', 'entry'), calls)

    def test_import_preserves_raw_digest_and_readonly_queries_real_sqlite(self):
        source = self.sqlite_trace()
        digest = hashlib.sha256(source.read_bytes()).hexdigest()
        record = self.service.import_trace(source)
        self.assertEqual(record['status'], 'ready', record)
        self.assertEqual(record['sha256'], digest)
        self.assertEqual(record['summary']['time_range_ns'], [100, 500])
        self.assertEqual(record['summary']['longest_slice_groups']['rows'][0], ['render', 1, 200])
        result = self.service.query(record['id'], 'SELECT name FROM slice ORDER BY dur DESC')
        self.assertEqual(result['rows'], [['render'], ['paint']])
        for sql in ("DELETE FROM slice", "ATTACH DATABASE ':memory:' AS other", 'PRAGMA journal_mode=WAL', "SELECT load_extension('missing')"):
            with self.assertRaises(ProfilingError):
                self.service.query(record['id'], sql)
        self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(), digest)
        self.assertEqual(self.devices.calls, [])

    def test_query_limits_rows_and_interrupts_unbounded_recursion(self):
        path = self.sqlite_trace()
        rows = query_database(path, 'WITH RECURSIVE n(v) AS (VALUES(1) UNION ALL SELECT v+1 FROM n WHERE v<1000) SELECT v FROM n', row_limit=7)
        self.assertEqual(len(rows['rows']), 7)
        self.assertTrue(rows['truncated'])
        with self.assertRaises(ProfilingError):
            query_database(path, 'WITH RECURSIVE n(v) AS (VALUES(1) UNION ALL SELECT v+1 FROM n) SELECT sum(v) FROM n', timeout=.01)

    def test_query_total_output_budget_and_column_bound(self):
        path = self.sqlite_trace()
        result = query_database(path, "WITH RECURSIVE n(v) AS (VALUES(1) UNION ALL SELECT v+1 FROM n WHERE v<500) SELECT printf('%05000d',v) FROM n")
        self.assertTrue(result['truncated'])
        self.assertLessEqual(result['output_bytes'], MAX_QUERY_BYTES)
        self.assertLess(len(result['rows']), 200)
        with self.assertRaises(ProfilingError):
            query_database(path, 'SELECT ' + ','.join('1 AS c'+str(i) for i in range(150)))

    def test_cancelled_import_never_creates_partial_raw(self):
        cancel = threading.Event()
        cancel.set()
        record = self.service.import_trace(self.sqlite_trace(), cancel)
        self.assertEqual(record['status'], 'cancelled')
        self.assertEqual(list(self.service.store.directory(record['id']).glob('*.part')), [])

    def test_unknown_format_retains_raw_with_actionable_analysis_error(self):
        raw = self.root / 'invalid.trace'
        raw.write_bytes(b'not a trace')
        record = self.service.import_trace(raw)
        self.assertEqual(record['status'], 'needs_analysis')
        self.assertTrue(self.service.store.file(record['id'], record['raw_file']).is_file())
        self.assertIn('格式', record['error'])

    def test_missing_native_tool_does_not_claim_analysis_success(self):
        record = self.service.import_trace(FIXTURES / 'small.chrome.json')
        self.assertEqual(record['status'], 'needs_analysis')
        self.assertIn('trace_processor', record['error'])

    def test_real_cpu_profile_samples_to_queryable_hotspots(self):
        record = self.service.import_trace(FIXTURES / 'small.cpuprofile')
        self.assertEqual(record['status'], 'ready', record)
        self.assertEqual(record['summary']['cpu_sample_hotspots']['rows'][0], ['render', 'src/main.ts', 9, 2, 300])

    def test_documented_hiperf_report_is_not_invented_cpu_utilization(self):
        record = self.service.import_trace(FIXTURES / 'small.hiperf-report.txt')
        self.assertEqual(record['status'], 'ready', record)
        self.assertEqual(record['summary']['native_hotspots']['rows'][0][:3], ['render', 60.0, 600])

    def test_project_isolation_and_untrusted_paths(self):
        record = self.service.import_trace(self.sqlite_trace())
        other = self.root / 'other'
        other.mkdir()
        store = ArtifactStore(other)
        self.assertEqual(store.list(), [])
        for identity in ('../evil', 'x'*32):
            with self.assertRaises(ProfilingError):
                store.directory(identity)
        with self.assertRaises(ProfilingError):
            self.service.store.file(record['id'], '../outside')

    def test_modified_raw_cannot_reuse_old_identity(self):
        record = self.service.import_trace(self.sqlite_trace())
        raw = self.service.store.file(record['id'], record['raw_file'])
        raw.write_bytes(raw.read_bytes() + b'modified')
        with self.assertRaises(ProfilingError):
            self.service.analyze_record(record['id'])

    def test_active_sqlite_wal_is_not_silently_dropped_on_import(self):
        path = self.root / 'live.db'
        with closing(sqlite3.connect(path)) as conn:
            conn.execute('PRAGMA journal_mode=WAL')
            conn.execute('CREATE TABLE samples(value INTEGER)')
            conn.execute('INSERT INTO samples VALUES(1)')
            conn.commit()
            record = self.service.import_trace(path)
        self.assertEqual(record['status'], 'failed')
        self.assertIn('WAL', record['error'])

    def test_android_capture_uses_own_config_directory_and_releases_lease(self):
        device = DeviceRef('android', 'serial-one')
        self.devices.tool = lambda key: 'fake-' + key
        record = self.service.capture(device, CaptureOptions(duration=2))
        self.assertEqual(record['status'], 'needs_analysis')
        self.assertTrue(record['raw_file'].endswith('.perfetto-trace'))
        self.assertFalse(self.devices.active)
        self.assertTrue(any(call[0] == 'push' for call in self.devices.calls))
        self.assertTrue(any(call[0] == 'shell' and call[1][:2] == ('rm', '-rf') and 'worknode-profiler-' in call[1][-1] for call in self.devices.calls))
        self.assertTrue(self.devices.config.startswith(b'\x0a'))

    def test_stop_interrupts_only_verified_owned_pid(self):
        devices = FakeDevices(deferred=True)
        devices.tool = lambda key: 'fake-' + key
        service = ProfilerService(self.root, devices)
        control = CaptureControl()
        control.stop.set()
        service.capture(DeviceRef('android', 'one'), CaptureOptions(duration=2), control)
        self.assertTrue(any(call == ('shell', ('kill', '-INT', '444')) for call in devices.calls))
        self.assertFalse(devices.active)

    def test_pid_reuse_is_not_killed(self):
        devices = FakeDevices(deferred=True, changed_pid=True)
        devices.tool = lambda key: 'fake-' + key
        control = CaptureControl()
        control.stop.set()
        record = ProfilerService(self.root, devices).capture(DeviceRef('android', 'one'), CaptureOptions(duration=2), control)
        self.assertFalse(any(call[0] == 'shell' and call[1][0] == 'kill' for call in devices.calls))
        self.assertTrue(record['warnings'])

    def test_disconnect_keeps_failure_and_releases_owned_resources(self):
        devices = FakeDevices(fail_pull=True)
        devices.tool = lambda key: 'fake-' + key
        record = ProfilerService(self.root, devices).capture(DeviceRef('android', 'one'), CaptureOptions(duration=2))
        self.assertEqual(record['status'], 'failed')
        self.assertIn('disconnected', record['error'])
        self.assertFalse(devices.active)

    def test_wait_polls_with_chunked_remote_sleep_to_avoid_hdc_flood(self):
        """真机事故：0.2 秒一轮远程轮询 ≈ 每秒 5 个 hdc.exe 客户端，长采集压垮本机 HDC 服务。"""
        self.devices.tool = lambda key: 'fake-' + key
        self.service.capture(DeviceRef('android', 'one'), CaptureOptions(duration=2))
        polls = [call[1][2] for call in self.devices.calls
                 if call[0] == 'shell' and call[1][:2] == ('sh', '-c') and call[1][2].startswith('i=0;')]
        self.assertTrue(polls)
        for script in polls:
            self.assertIn('sleep 1', script)
            self.assertIn('while', script)

    def test_capture_enters_recording_only_after_starting_and_confirming_pid(self):
        self.devices.tool = lambda key: 'fake-' + key
        events = []
        def emit(event):
            saved = self.service.store.read(event['session_id'])
            events.append((event['phase'], saved['status'], saved.get('collector_pid')))
        record = self.service.capture(DeviceRef('harmony', 'one'), CaptureOptions(duration=2), emit=emit)
        self.assertNotEqual(record['status'], 'failed', record.get('error'))
        self.assertIn(('starting', 'starting', None), events)
        self.assertIn(('recording', 'recording', 444), events)
        self.assertLess(next(i for i, event in enumerate(events) if event[0] == 'starting'),
                        next(i for i, event in enumerate(events) if event[0] == 'recording'))

    def test_missing_startup_pid_shows_supervisor_error_and_preserves_remote_logs(self):
        self.devices.tool = lambda key: 'fake-' + key
        real_shell = self.devices._shell
        def shell(device, args, timeout=10):
            if args[:2] == ['sh', '-c'] and args[2].startswith('cat ') and '/pid' in args[2]:
                return ''
            if args[:3] == ['tail', '-c', '2000']:
                return 'setsid: failed to start supervisor'
            return real_shell(device, args, timeout)
        self.devices._shell = shell
        with patch('core.profiling.capture.time.sleep'):
            record = self.service.capture(DeviceRef('harmony', 'one'), CaptureOptions(duration=2))
        self.assertEqual(record['status'], 'failed')
        self.assertIn('setsid: failed', record['error'])
        self.assertFalse(any(call[0] == 'shell' and call[1][:2] == ('rm', '-rf') for call in self.devices.calls))
        self.assertTrue(any('启动状态未确认' in warning for warning in record['warnings']))
        self.assertFalse(self.devices.active)

    def test_transport_timeout_stops_cleanup_and_releases_lease(self):
        """通道死亡后收尾不再发清理命令（会把刚恢复的 HDC 服务再次压垮），但租约必须释放。"""
        devices = FakeDevices()
        devices.tool = lambda key: 'fake-' + key
        real_shell = devices.shell

        def shell(device, args, timeout=10):
            # 只拦轮询脚本（设备端睡 2 秒的签名）：_launch 的监督脚本同样含 /exit 重定向，不能误伤。
            if args[:2] == ['sh', '-c'] and 'i=0; while' in args[2]:
                raise RuntimeError('设备命令超时（15 秒）：hdc.exe')
            return real_shell(device, args, timeout)
        devices.shell = shell
        record = ProfilerService(self.root, devices).capture(DeviceRef('android', 'one'), CaptureOptions(duration=2))
        self.assertEqual(record['status'], 'failed')
        self.assertIn('设备命令超时', record['error'])
        self.assertFalse(any(call[0] == 'shell' and call[1][:2] == ('rm', '-rf') for call in devices.calls))
        self.assertFalse(any(call[0] == 'pull' for call in devices.calls))
        self.assertTrue(any('设备通道无响应' in warning and devices.remote in warning
                            for warning in record['warnings']))
        self.assertFalse(devices.active)

    def test_harmony_native_cpu_uses_actual_report_route(self):
        self.devices.tool = lambda key: 'fake-' + key
        record = self.service.capture(DeviceRef('harmony', 'one'), CaptureOptions('native_cpu', 2, 'com.example.demo'))
        self.assertEqual(record['status'], 'ready', record)
        self.assertEqual(record['target_pid'], 101)
        self.assertEqual(record['summary']['native_hotspots']['rows'][0][0], 'render')
        self.assertTrue(any(call[0] == 'shell' and call[1][:2] == ('hiperf', 'report') for call in self.devices.calls))

    def test_harmony_system_reuses_existing_shared_daemons_without_killing(self):
        """DevEco 语义（OpenHarmonyDevice.startHiProfiler 逆向）：共享服务已在运行时直接复用采集，
        不登记归属、不发 -s、收尾绝不 -k/kill 既有守护进程。"""
        self.devices.tool = lambda key: 'fake-' + key
        control = CaptureControl()
        control.stop.set()
        record = self.service.capture(DeviceRef('harmony', 'one'), CaptureOptions(duration=2), control)
        shell = [call[1] for call in self.devices.calls if call[0] == 'shell']
        self.assertFalse(any(args == ('hiprofiler_cmd', '-k') or args[0] == 'kill' for args in shell))
        self.assertNotIn(('hiprofiler_cmd', '-s'), shell)
        self.assertNotEqual(record['status'], 'failed', record.get('error'))
        self.assertNotIn('未接管', record.get('error', ''))
        self.assertEqual(record.get('owned_daemons'), [])
        self.assertEqual(set(record.get('shared_daemons', {})), {'hiprofilerd', 'hiprofiler_plugins'})
        self.assertTrue(any('复用' in warning for warning in record['warnings']))
        self.assertEqual(self.devices.daemons, {'hiprofilerd': [501], 'hiprofiler_plugins': [502]})
        self.assertFalse(self.devices.active)

    def test_harmony_cleans_new_daemon_pids_by_identity(self):
        devices = FakeDevices(daemons_exist=False)
        devices.tool = lambda key: 'fake-' + key
        record = ProfilerService(self.root, devices).capture(DeviceRef('harmony', 'one'), CaptureOptions(duration=2))
        shell = [call[1] for call in devices.calls if call[0] == 'shell']
        self.assertIn(('hiprofiler_cmd', '-k'), shell)
        self.assertFalse(any(args[0] == 'killall' for args in shell))
        self.assertFalse(devices.active)

    def test_partial_existing_daemon_set_is_not_taken_over(self):
        devices = FakeDevices()
        devices.daemons = {'hiprofilerd': [501]}
        devices.tool = lambda key: 'fake-' + key
        record = ProfilerService(self.root, devices).capture(DeviceRef('harmony', 'one'), CaptureOptions(duration=2))
        self.assertEqual(record['status'], 'failed')
        self.assertIn('不能接管', record['error'])
        shell = [call[1] for call in devices.calls if call[0] == 'shell']
        self.assertNotIn(('hiprofiler_cmd', '-s'), shell)
        self.assertNotIn(('hiprofiler_cmd', '-k'), shell)
        self.assertFalse(devices.active)

    def test_hdc_transport_zero_without_remote_status_is_not_success(self):
        devices = FakeDevices()
        devices.shell = lambda *_args, **_kwargs: 'unverified transport output'
        devices.tool = lambda key: 'fake-' + key
        record = ProfilerService(self.root, devices).capture(DeviceRef('android', 'one'), CaptureOptions(duration=2))
        self.assertEqual(record['status'], 'failed')
        self.assertIn('远端退出码', record['error'])
        self.assertFalse(devices.active)

    def test_pid_permission_failure_is_not_treated_as_absent(self):
        record = self.service.store.create(origin='test')
        capture = RemoteCapture(self.devices, self.service.store, record['id'])
        capture.device = DeviceRef('harmony', 'one')
        def denied(_device, args, **kwargs):
            marker = re.search(r'(__WN_PROFILER_RC_[0-9a-f]+=)', args[-1]).group(1)
            return 'pidof: permission denied\n' + marker + '1'
        self.devices.shell = denied
        with self.assertRaises(ProfilingError):
            capture.pids('hiprofilerd')

    def test_harmony_stop_waits_for_bounded_owned_session(self):
        devices = FakeDevices(daemons_exist=False, deferred=True)
        devices.tool = lambda key: 'fake-' + key
        control = CaptureControl()
        control.stop.set()
        events = []
        record = ProfilerService(self.root, devices).capture(DeviceRef('harmony', 'one'), CaptureOptions(duration=2), control, events.append)
        self.assertTrue(any(e['phase'] == 'stopping' for e in events))
        self.assertIn('ftrace-plugin', devices.config.decode())
        self.assertFalse(devices.active)

    def test_bad_options_have_no_device_side_effects(self):
        for options in (CaptureOptions(duration=600), CaptureOptions(application='a;rm'), CaptureOptions('native_cpu')):
            with self.assertRaises(ProfilingError):
                self.service.capture(DeviceRef('android', 'one'), options)
        self.assertEqual(self.devices.calls, [])

    def test_subprocess_analysis_cancel_is_reaped(self):
        event = threading.Event()
        event.set()
        with self.assertRaises(OperationCancelled):
            run_native([sys.executable, '-c', 'import time; time.sleep(60)'], self.root, self.root/'child.log', timeout=5, cancel=event)

    @unittest.skipUnless(REAL_PROCESSOR.is_file(), 'official Perfetto processor is optional')
    def test_real_perfetto_processor_exports_trace_with_exact_slice_values(self):
        self.devices.tool = lambda key: str(REAL_PROCESSOR)
        record = self.service.import_trace(FIXTURES/'small.chrome.json')
        self.assertEqual(record['status'], 'ready', record)
        self.assertIn('Perfetto v58.2', record['summary']['tool_version'])
        self.assertEqual(record['summary']['longest_slice_groups']['rows'][0], ['layout', 2, 300000])
        self.assertEqual(record['summary']['time_range_ns'], [1000000, 2050000])
        rows = self.service.query(record['id'], 'SELECT name,dur FROM slice ORDER BY ts')
        self.assertEqual(rows['rows'], [['layout', 250000], ['paint', 100000], ['layout', 50000]])


if __name__ == '__main__':
    unittest.main()
