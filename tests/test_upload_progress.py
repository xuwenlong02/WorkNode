"""Live upload observations with real owned subprocesses and temporary files."""
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from unittest.mock import Mock

from core.devices import DeviceRef, DeviceService
from core.devices.upload_progress import push_with_progress


UPLOADER = '''import sys,time
from pathlib import Path
source,target=map(Path,sys.argv[-2:])
data=source.read_bytes()
with target.open('wb') as output:
    for offset in range(0,len(data),65536):
        output.write(data[offset:offset+65536])
        output.flush()
        time.sleep(.08)
print('FileTransfer finish, Size:'+str(len(data))+', File count = 1, time:1ms',flush=True)
'''


class LocalTransferService(DeviceService):
    """Retain the actual process lifecycle, replace only device-specific I/O."""
    def __init__(self, script):
        super().__init__(Mock())
        self.script = script

    def argv(self, device):
        return [sys.executable, str(self.script)]

    def shell(self, device, args, timeout=20, **kwargs):
        path = Path(args[-2])
        if not path.is_file():
            return ''
        stat = path.stat()
        return f'{stat.st_size} {stat.st_mtime_ns} {stat.st_ino}'


class UploadProgressTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='worknode-upload-test-')
        self.addCleanup(self.temporary.cleanup)
        self.folder = Path(self.temporary.name)
        self.source = self.folder/'中文 空格 $().bin'
        self.source.write_bytes(b'fixture! '*131072)
        self.device = DeviceRef('harmony', 'fixture')

    def test_real_transfer_reports_partial_bytes_before_the_client_finishes(self):
        script = self.folder/'uploader.py'
        script.write_text(UPLOADER,encoding='utf-8')
        target = self.folder/'destination.bin'
        service = LocalTransferService(script)
        events = []
        with service.operation('progress-test'):
            push_with_progress(service,self.device,self.source,target,events.append)
        total = self.source.stat().st_size
        partial = [e['transferred'] for e in events if e['phase']=='sending' and e['transferred'] is not None]
        self.assertTrue(any(0 < value < total for value in partial),events)
        self.assertEqual(partial,sorted(partial))
        self.assertEqual(events[-1],dict(transferred=total,total=total,phase='verifying'))
        self.assertEqual(target.read_bytes(),self.source.read_bytes())
        self.assertEqual(service._commands,{})
        self.assertEqual(service._operations,{})

    def test_old_destination_size_is_not_counted_as_new_upload_data(self):
        service, events = Mock(), []
        size = self.source.stat().st_size
        service.shell.side_effect = [f'{size} unchanged 1',f'{size} unchanged 1','65536 writing 1']
        def push(*args,**kwargs):
            kwargs['on_tick'](10)
            kwargs['on_tick'](9)
            return 'completed'
        service.push.side_effect = push
        push_with_progress(service,self.device,self.source,'/data/old.bin',events.append)
        self.assertEqual([e['transferred'] for e in events],[0,None,65536,size])

    def test_unreadable_progress_does_not_block_writing_and_never_invents_a_percentage(self):
        service, events = Mock(), []
        service.shell.side_effect = RuntimeError('Permission denied')
        def push(*args,**kwargs):
            kwargs['on_tick'](10)
            return 'completed'
        service.push.side_effect = push
        push_with_progress(service,self.device,self.source,'/write-only/file',events.append)
        self.assertIsNone(events[1]['transferred'])
        self.assertEqual(events[-1]['phase'],'verifying')
        self.assertEqual(service.push.call_count,1)

    def test_transfer_failure_never_emits_verifying_or_completion(self):
        service, events = Mock(), []
        service.shell.return_value = ''
        service.push.side_effect = RuntimeError('connection lost')
        with self.assertRaisesRegex(RuntimeError,'connection lost'):
            push_with_progress(service,self.device,self.source,'/data/file',events.append)
        self.assertEqual(len(events),1)
        self.assertEqual(events[0]['phase'],'sending')

    def test_progress_timeout_reaps_the_owned_client(self):
        service = DeviceService(Mock())
        with self.assertRaisesRegex(RuntimeError,'超时'):
            service.run([sys.executable,'-c','import time; time.sleep(10)'],timeout=.1,on_tick=lambda remaining:None)
        self.assertEqual(service._commands,{})

    def test_project_cancel_stops_a_transfer_with_progress_without_losing_ownership(self):
        service = DeviceService(Mock())
        ready = threading.Event()
        errors = []
        def upload():
            try:
                with service.operation('cancel-upload'):
                    service.run([sys.executable,'-c','import time; time.sleep(10)'],timeout=12,
                        on_tick=lambda remaining:ready.set())
            except RuntimeError as exc:
                errors.append(str(exc))
        worker = threading.Thread(target=upload)
        worker.start()
        try:
            self.assertTrue(ready.wait(3))
        finally:
            service.cancel_owner('cancel-upload')
            worker.join(3)
        self.assertFalse(worker.is_alive())
        self.assertTrue(any('取消' in error for error in errors),errors)
        self.assertEqual(service._commands,{})
        self.assertEqual(service._operations,{})


if __name__ == '__main__':
    unittest.main()
