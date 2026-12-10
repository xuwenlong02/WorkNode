"""Mirroring lifecycle/protocol tests. No ADB/HDC or user device is executed."""
import io
import json
import os
from pathlib import Path
import struct
import subprocess
import tempfile
import threading
import time
from contextlib import contextmanager
import unittest
from unittest.mock import patch

from core.devices.models import DeviceRef
from core.devices.mirroring import Frame, MirrorError, MirrorManager, MirrorOptions
from core.devices.mirroring.ownership import assert_unoccupied
from core.devices.mirroring.harmony import bridge_paths
from core.devices.mirroring.models import MAX_PACKET, read_packet


def packet(kind, payload):
    body = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
    return b'WBMR' + bytes([kind]) + struct.pack('>I', len(body)) + body


def wait_for(predicate, timeout=3):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return
        time.sleep(.005)
    raise AssertionError('condition did not become true')


class Chunked(io.BytesIO):
    def read(self, count=-1):
        return super().read(min(count, 2))


class FakeService:
    def __init__(self, root):
        self.root = root
        self.leases = []
        self.calls = []
        self.ps = 'UID PID PPID C STIME TTY TIME CMD\nroot 1 0 0 00:00 ? 0:00 /init'
        self.operations = {}
        self.cancelled_owners = []

    @contextmanager
    def operation(self, owner):
        cancelled = threading.Event()
        self.operations[owner] = cancelled
        try:
            yield cancelled
        finally:
            self.operations.pop(owner, None)

    def cancel_owner(self, owner):
        self.cancelled_owners.append(owner)
        if owner in self.operations:
            self.operations[owner].set()

    def tool(self, kind):
        return str(self.root / (kind + '.exe'))

    def acquire(self, device, owner, purpose):
        if self.leases:
            raise MirrorError('occupied')
        lease = (device, owner, purpose)
        self.leases.append(lease)
        return lease

    def release(self, lease):
        if lease in self.leases:
            self.leases.remove(lease)

    def shell(self, device, args, timeout=20):
        self.calls.append(('shell', device.serial, args))
        return self.ps

    def run(self, args, timeout=20):
        self.calls.append(('run', args))
        return ''

    def screenshot(self, device, destination):
        self.calls.append(('screenshot', device.serial))
        return Frame(1, 1, 3, b'\x00\x01\x02').save_png(destination)


class FakeProcess:
    def __init__(self, argv, **kwargs):
        self.argv = argv
        self.kwargs = kwargs
        self.returncode = None
        self.pid = 99999999  # Never a real process.
        reader, writer = os.pipe()
        self.stdout = os.fdopen(reader, 'rb', buffering=0)
        self._writer = os.fdopen(writer, 'wb', buffering=0)
        self.stderr = io.BytesIO()
        self.finished = threading.Event()
        self.commands = []
        self.terminated = False
        parent = self

        class Input(io.BytesIO):
            def write(self, value):
                parent.commands.append(json.loads(value))
                if parent.commands[-1].get('type') == 'stop':
                    parent.finish(0)
                return len(value)
        self.stdin = Input()

    def emit(self, kind, payload):
        self._writer.write(packet(kind, payload))

    def poll(self):
        return self.returncode

    def wait(self, timeout=None):
        if not self.finished.wait(timeout):
            raise subprocess.TimeoutExpired(self.argv, timeout)
        return self.returncode

    def finish(self, code):
        if not self.finished.is_set():
            self.returncode = code
            self._writer.close()
            self.finished.set()

    def terminate(self):
        self.terminated = True
        self.finish(0)

    kill = terminate


class ProtocolTests(unittest.TestCase):
    def test_runtime_copy_uses_shaded_providers_without_changing_vendor_classes_or_install(self):
        import zipfile
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            screen=root/'plugins/screen-mirroring/lib'
            harmony=root/'plugins/harmony/lib'
            screen.mkdir(parents=True);harmony.mkdir(parents=True)
            (root/'lib').mkdir();(root/'jbr/bin').mkdir(parents=True)
            for name in ('java.exe','javac.exe') if os.name=='nt' else ('java','javac'):
                (root/'jbr/bin'/name).write_bytes(b'fixture')
            for name in ('intellij.libraries.guava.jar','intellij.libraries.gson.jar','intellij.platform.ide.impl.jar'):
                (root/'lib'/name).write_bytes(b'fixture')
            original=screen/'hosScrcpy-test.jar'
            with zipfile.ZipFile(original,'w') as archive:
                archive.writestr('com/huawei/Device.class',b'original-bytecode')
                archive.writestr('libscrcpy/native.so',b'original-native')
                archive.writestr('META-INF/services/io.grpc.ManagedChannelProvider',b'io.grpc.netty.NettyChannelProvider')
            before=original.read_bytes()
            with patch.dict(os.environ,{'LOCALAPPDATA':str(root/'cache')}):
                java,_,classpath,cache=bridge_paths(FakeService(root),MirrorOptions(deveco_home=str(root)))
            self.assertEqual(original.read_bytes(),before)
            self.assertEqual(java.parent,root/'jbr/bin')
            self.assertNotIn('screen-mirroring/lib/*',classpath.replace('\\','/'))
            with zipfile.ZipFile(cache/'hosScrcpy-runtime.jar') as archive:
                self.assertEqual(archive.read('com/huawei/Device.class'),b'original-bytecode')
                self.assertEqual(archive.read('libscrcpy/native.so'),b'original-native')
                self.assertNotIn('META-INF/services/io.grpc.ManagedChannelProvider',archive.namelist())

    def test_fragmented_frame_preserves_stride(self):
        body = struct.pack('>III', 1, 2, 4) + b'\x11\x22\x33\0\x44\x55\x66\0'
        kind, frame = read_packet(Chunked(packet(2, body)))
        self.assertEqual((kind, frame.width, frame.height, frame.stride), (2, 1, 2, 4))
        self.assertEqual(frame.rgb[:3], b'\x11\x22\x33')

    def test_truncation_and_packet_limits(self):
        for data in [b'WBMR\2\0', b'OTHER' + b'\0'*5,
                     b'WBMR\2' + struct.pack('>I', MAX_PACKET+1),
                     packet(2, b'\0'*10), packet(1, b'[]'), packet(3, b'\xff')]:
            with self.subTest(data=data[:12]), self.assertRaises(MirrorError):
                read_packet(io.BytesIO(data))

    def test_frame_rejects_invalid_geometry_and_size(self):
        for args in [(0,1,3,b'123'), (8193,1,24579,b''), (2,1,3,b'123'),
                     (1,1,3,b'12'), (1,1,300,b'0'*300)]:
            with self.subTest(args=args[:3]), self.assertRaises(MirrorError):
                Frame(*args)

    def test_png_uses_real_pixels_and_omits_stride_padding(self):
        import zlib
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'frame.png'
            Frame(1,2,4,b'\x01\x02\x03X\x04\x05\x06Y').save_png(path)
            data = path.read_bytes()
            self.assertEqual(data[:8], b'\x89PNG\r\n\x1a\n')
            pos = 8
            while data[pos+4:pos+8] != b'IDAT':
                pos += struct.unpack('>I',data[pos:pos+4])[0]+12
            size,=struct.unpack('>I',data[pos:pos+4])
            self.assertEqual(zlib.decompress(data[pos+8:pos+8+size]), b'\0\x01\x02\x03\0\x04\x05\x06')

    def test_options_validation(self):
        for kwargs in [{'frame_rate':0}, {'hdc_port':70000}, {'connect_timeout':float('nan')},
                       {'bit_rate_mbps':True}, {'hdc_host':'host\n-o'}, {'max_size':10}]:
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                MirrorOptions(**kwargs)


class SessionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="mirror's $fixture ")
        self.root = Path(self.temp.name)
        for name in ('scrcpy','android','harmony'):
            (self.root/(name+'.exe')).write_bytes(b'not executable')
        self.service = FakeService(self.root)
        self.processes = []
        self.events = []
        self.manager = MirrorManager(self.service, self.events.append, popen=self.spawn)
        self.compiler = patch('core.devices.mirroring.manager.compile_bridge', return_value=['fake-java'])
        self.compiler.start()

    def tearDown(self):
        self.manager.shutdown()
        for session in self.manager.sessions():
            session.wait(3)
        self.compiler.stop()
        self.temp.cleanup()

    def spawn(self, argv, **kwargs):
        process = FakeProcess(argv, **kwargs)
        self.processes.append(process)
        return process

    def harmony(self):
        session = self.manager.start(DeviceRef('harmony','SERIAL'), 'workspace A')
        wait_for(lambda: bool(self.processes))
        return session, self.processes[-1]

    def frame(self, process):
        process.emit(2, struct.pack('>III',2,2,6)+bytes(range(12)))

    def test_harmony_stream_input_screenshot_and_stop_releases_lease(self):
        session, process = self.harmony()
        process.emit(1, {'state':'connected'})
        self.frame(process)
        wait_for(lambda: session.state=='streaming')
        session.send_input('touch_down', x=1,y=1)
        session.send_input('touch_up', x=1,y=1)
        session.send_input('key', key='home')
        wait_for(lambda: len(process.commands)==3)
        self.assertEqual(process.commands[-1], {'type':'key','key_code':1})
        self.assertTrue(Path(session.screenshot(self.root/'actual.png')).is_file())
        session.stop()
        self.assertTrue(session.wait(3))
        self.assertFalse(self.service.leases)
        self.assertEqual(session.state,'stopped')
        self.assertEqual(process.commands[-1],{'type':'stop'})
        self.assertTrue(any(e.frame and e.session_id==session.id for e in self.events))

    def test_external_daemon_is_never_launched_or_stopped(self):
        self.service.ps += '\nroot 22 1 0 00:00 ? 0:00 /system/bin/uitest start-daemon singleness &'
        session = self.manager.start(DeviceRef('harmony','SERIAL'), 'workspace A')
        self.assertTrue(session.wait(3))
        self.assertEqual(session.state,'failed')
        self.assertIn('Hypium',session.error)
        self.assertFalse(self.processes)
        self.assertFalse(self.service.leases)
        self.assertFalse(any('kill' in str(call) for call in self.service.calls))

    def test_unreadable_process_list_blocks_safely(self):
        self.service.ps = ''
        with self.assertRaises(MirrorError):
            assert_unoccupied(self.service,DeviceRef('harmony','X'))

    def test_stop_during_compile_does_not_launch_and_releases(self):
        entered, leave = threading.Event(), threading.Event()
        def compile_slow(*args, **kwargs):
            entered.set()
            leave.wait(2)
            return ['fake-java']
        with patch('core.devices.mirroring.manager.compile_bridge',side_effect=compile_slow):
            session=self.manager.start(DeviceRef('harmony','X'),'owner')
            self.assertTrue(entered.wait(1))
            started=time.monotonic()
            session.stop()
            self.assertLess(time.monotonic()-started,.2)
            leave.set()
            self.assertTrue(session.wait(3))
        self.assertFalse(self.processes)
        self.assertFalse(self.service.leases)

    def test_shell_timeout_identifies_the_preflight_and_does_not_launch_bridge(self):
        def timeout(*args, **kwargs):
            try:
                raise subprocess.TimeoutExpired(['hdc','shell','ps -ef'],12)
            except subprocess.TimeoutExpired as exc:
                raise RuntimeError('设备命令超时（12 秒）：hdc.exe') from exc
        with patch.object(self.service,'shell',side_effect=timeout):
            session=self.manager.start(DeviceRef('harmony','10.20.199.131:33449'),'owner')
            self.assertTrue(session.wait(3))
        self.assertEqual(session.state,'failed')
        self.assertIn('HDC 命令通道无响应',session.error)
        self.assertIn('10.20.199.131:33449',session.error)
        self.assertIn('uitest',session.error)
        self.assertIn('重新连接',session.error)
        self.assertFalse(self.processes)
        self.assertFalse(self.service.leases)
        self.assertFalse(self.service.operations)

    def test_stop_cancels_only_its_own_stuck_preflight_and_releases_promptly(self):
        entered=threading.Event()
        foreign_cancelled=threading.Event()
        self.service.operations['unrelated-upload']=foreign_cancelled
        def stalled(device,args,timeout=20):
            cancelled=next(value for owner,value in self.service.operations.items() if owner.startswith('mirror-start-'))
            entered.set()
            if cancelled.wait(2):
                raise RuntimeError('设备操作已取消')
            raise AssertionError('Stuck preflight was not cancelled')
        with patch.object(self.service,'shell',side_effect=stalled):
            session=self.manager.start(DeviceRef('harmony','SERIAL'),'owner')
            self.assertTrue(entered.wait(1))
            started=time.monotonic()
            session.stop()
            self.assertTrue(session.wait(1))
            self.assertLess(time.monotonic()-started,1)
        self.assertEqual(session.state,'stopped')
        self.assertFalse(session.error)
        self.assertFalse(self.processes)
        self.assertFalse(self.service.leases)
        self.assertFalse(foreign_cancelled.is_set())
        self.assertIn('mirror-start-'+session.id,self.service.cancelled_owners)
        self.assertEqual(list(self.service.operations),['unrelated-upload'])
        self.service.operations.clear()

    def test_failure_report_releases_lease_and_closes_owned_bridge(self):
        session, process = self.harmony()
        process.emit(3, {'message':'device version unsupported'})
        self.assertTrue(session.wait(3))
        self.assertEqual(session.state,'failed')
        self.assertIn('unsupported',session.error)
        self.assertFalse(self.service.leases)
        self.assertEqual(process.commands[-1],{'type':'stop'})

    def test_duplicate_session_refused_until_stop_finishes(self):
        session, process = self.harmony()
        with self.assertRaises(MirrorError):
            self.manager.start(session.device,'other')
        self.manager.stop_owner('workspace A')
        self.assertTrue(session.wait(3))
        fresh=self.manager.start(session.device,'other')
        self.assertNotEqual(fresh.id,session.id)
        fresh.stop()
        self.assertTrue(fresh.wait(3))

    def test_input_rejects_outside_frame_and_invalid_text(self):
        session, process = self.harmony()
        self.frame(process)
        wait_for(lambda:session.state=='streaming')
        for kind,args in [('touch_down',{'x':2,'y':0}), ('key',{'key':'invented'}),
                          ('text',{'text':'\x00'}), ('key',{'key_code':True})]:
            with self.subTest(kind=kind),self.assertRaises(MirrorError):
                session.send_input(kind,**args)

    def test_inspection_response_and_unicode_use_existing_bridge(self):
        session,process = self.harmony()
        self.frame(process)
        wait_for(lambda:session.state=='streaming')
        result = []
        thread = threading.Thread(target=lambda:result.append(session.inspect_controls(timeout=2)))
        thread.start()
        wait_for(lambda:any(command['type']=='inspect' for command in process.commands))
        request = next(command['request_id'] for command in process.commands if command['type']=='inspect')
        process.emit(4,{'request_id':request,'source_size':[200,200],
            'layout':'<hierarchy><node class="TextInput" bounds="[0,0][200,200]" /></hierarchy>'})
        thread.join(3)
        self.assertFalse(thread.is_alive())
        self.assertTrue(result[0][0].editable)
        session.send_input('text',text='中文🙂')
        wait_for(lambda:any(command.get('text')=='中文🙂' for command in process.commands))

    def test_android_real_command_paths_serial_env_and_shutdown(self):
        session=self.manager.start(DeviceRef('android','S:5555','a device'),'owner')
        wait_for(lambda:session.state=='external_window')
        process=self.processes[0]
        self.assertEqual(process.argv[process.argv.index('--serial')+1],'S:5555')
        self.assertEqual(process.kwargs['env']['ADB'],self.service.tool('android'))
        self.assertIn('--no-audio',process.argv)
        self.assertEqual(session.mode,'external_window')
        session.send_input('key',key='back')
        wait_for(lambda:any(c[0]=='shell' and c[2]==['input','keyevent','4'] for c in self.service.calls))
        self.manager.shutdown()
        self.assertTrue(session.wait(3))
        self.assertTrue(process.terminated)
        self.assertFalse(self.service.leases)
        with self.assertRaises(MirrorError):
            self.manager.start(DeviceRef('android','X'),'owner')

    def test_bad_frame_fails_instead_of_reaching_ui(self):
        session, process = self.harmony()
        process.emit(2,struct.pack('>III',2,2,6)+b'bad')
        self.assertTrue(session.wait(3))
        self.assertEqual(session.state,'failed')
        self.assertFalse(any(e.kind=='frame' for e in self.events))

    def test_stop_drains_inflight_frame_so_bridge_can_exit_gracefully(self):
        session, process = self.harmony()
        self.frame(process)
        wait_for(lambda: session.state=='streaming')
        stopping=threading.Event()
        class StopInput(io.BytesIO):
            def write(self, data):
                process.commands.append(json.loads(data))
                stopping.set()
                return len(data)
        process.stdin=StopInput()
        def final_frame():
            stopping.wait(1)
            try:
                # Larger than an OS pipe: old reader loop exited on cancel and
                # deadlocked the JVM's final RGB write / synchronized shutdown.
                process.emit(2,struct.pack('>III',512,512,1536)+b'\0'*(1536*512))
            finally:
                process.finish(0)
        writer=threading.Thread(target=final_frame,daemon=True)
        writer.start()
        session.stop()
        self.assertTrue(session.wait(3))
        self.assertFalse(process.terminated)
        self.assertFalse(self.service.leases)

    def test_cleanup_removes_only_reported_mappings_and_matching_pids(self):
        session, process = self.harmony()
        session._resources = {'forwards':[{'local':'tcp:36010','remote':'localabstract:uitest_socket'},
                                          {'local':'all','remote':'tcp:8012'}],
                              'processes':{'22':'uitest start-daemon singleness',
                                           '33':'uitest start-daemon singleness'}}
        self.service.ps += ('\nroot 22 1 0 0 ? 0 /system/bin/uitest start-daemon singleness'
                            '\nroot 33 1 0 0 ? 0 /system/bin/uitest start-daemon singleness --extension-name foreign')
        session._cleanup_resources()
        run=[c for c in self.service.calls if c[0]=='run']
        self.assertEqual(len(run),1)
        self.assertEqual(run[0][1][-4:],['fport','rm','tcp:36010','localabstract:uitest_socket'])
        self.assertTrue(any(c[0]=='shell' and c[2]==['kill','-9','22'] for c in self.service.calls))
        self.assertFalse(any(c[0]=='shell' and c[2]==['kill','-9','33'] for c in self.service.calls))

    def test_cleanup_never_adopts_an_application_test_daemon(self):
        session,_=self.harmony()
        app='uitest start-daemon com.hxa.flutter.patrol@28925@20020357@1'
        own='uitest start-daemon singleness --extension-name '+session._extension
        session._resources={'processes':{'29243':app,'22':own}}
        self.service.ps+='\nshell 29243 1 0 0 ? 0 '+app+'\nshell 22 1 0 0 ? 0 '+own
        session._cleanup_resources()
        stopped=[call[2] for call in self.service.calls if call[0]=='shell' and call[2][0]=='kill']
        self.assertEqual(stopped,[['kill','-9','22']])


if __name__ == '__main__':
    unittest.main()
