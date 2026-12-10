"""Occupation messages identify actual daemons; cleanup cannot adopt app tests."""
import base64
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from core.devices import DeviceRef
from core.devices.mirroring.ownership import assert_unoccupied
from core.devices.mirroring.models import MirrorError
from core.devices.mirroring.ownership import uitest_daemons
from tests.test_device_mirroring import FakeService

ROOT=Path(__file__).resolve().parents[1]
EXTENSION='libworknode_screen_casting_fixture.z.so'
SNAPSHOT='''UID PID PPID C STIME TTY TIME CMD
20020357 28925 606 4 11:21:25 ? 0:44 com.hxa.flutter.patrol
shell 29115 1900 0 11:21:59 ? 0:00 aa test -b com.hxa.flutter.patrol -m entry_test
shell 29243 1 0 11:22:00 ? 0:00 uitest start-daemon com.hxa.flutter.patrol@28925@20020357@1
shell 30 1 0 11:22:00 ? 0:00 /system/bin/uitest start-daemon singleness
shell 31 1 0 11:22:00 ? 0:00 /data/uitest-tools/uitest start-daemon singleness --extension-name libworknode_screen_casting_fixture.z.so
shell 32 1 0 11:22:00 ? 0:00 uitest start-daemon singleness --extension-name foreign
shell 33 1 0 11:22:00 ? 0:00 sh -c uitest start-daemon singleness
shell 34 1 0 11:22:00 ? 0:00 grep uitest start-daemon singleness
shell 35 1 0 11:22:00 ? 0:00 /system/bin/myuitest start-daemon singleness
shell 36 1 0 11:22:00 ? 0:00 uitest dumpLayout
'''


class OwnershipTests(unittest.TestCase):
    def test_only_daemons_are_classified_and_app_tests_are_not_adopted(self):
        daemons=uitest_daemons(SNAPSHOT)
        self.assertEqual([daemon.pid for daemon in daemons],['29243','30','31','32'])
        self.assertEqual([daemon.owned_by(EXTENSION) for daemon in daemons],[False,True,True,False])
        self.assertEqual(daemons[2].command,
            'uitest start-daemon singleness --extension-name '+EXTENSION)
        self.assertIn('com.hxa.flutter.patrol',daemons[0].description)
        self.assertIn('29243',daemons[0].description)

    def test_live_style_app_test_is_reported_instead_of_a_generic_deveco_claim(self):
        service=FakeService(ROOT)
        service.ps='\n'.join(SNAPSHOT.splitlines()[:4])
        with self.assertRaises(MirrorError) as caught:
            assert_unoccupied(service,DeviceRef('harmony','10.20.199.131:33449'))
        message=str(caught.exception)
        for value in ('10.20.199.131:33449','com.hxa.flutter.patrol','29243','停止对应测试'):
            self.assertIn(value,message)
        self.assertFalse(any('kill' in str(call) for call in service.calls))

    @unittest.skipUnless(shutil.which('javac'),'JDK required for bridge classifier parity')
    def test_java_startup_and_cleanup_match_the_python_classification(self):
        with tempfile.TemporaryDirectory(prefix='worknode-ownership-test-') as folder:
            folder=Path(folder)
            harness=folder/'OwnershipHarness.java'
            harness.write_text('''import java.nio.charset.StandardCharsets;
import java.util.Base64;
public class OwnershipHarness {
 public static void main(String[] args) throws Exception {
  String text=new String(System.in.readAllBytes(),StandardCharsets.UTF_8);
  for (MirrorProcessOwnership.Daemon d:MirrorProcessOwnership.parse(text))
   System.out.println(d.pid()+"\\t"+Base64.getEncoder().encodeToString(d.command().getBytes(StandardCharsets.UTF_8))
    +"\\t"+d.ownedBy(args[0])+"\\t"+Base64.getEncoder().encodeToString(d.description().getBytes(StandardCharsets.UTF_8)));
 }
}''',encoding='utf-8')
            subprocess.run([shutil.which('javac'),'-encoding','UTF-8','-d',str(folder),
                str(ROOT/'tools/device_bridge/MirrorProcessOwnership.java'),str(harness)],
                check=True,capture_output=True,timeout=30)
            java=Path(shutil.which('javac')).with_name('java.exe' if __import__('os').name=='nt' else 'java')
            result=subprocess.run([str(java),'-cp',str(folder),'OwnershipHarness',EXTENSION],
                input=SNAPSHOT.encode('utf-8'),capture_output=True,check=True,timeout=10)
            actual=[]
            for line in result.stdout.decode('ascii').splitlines():
                pid,command,owned,description=line.split('\t')
                actual.append((pid,base64.b64decode(command).decode('utf-8'),owned=='true',
                               base64.b64decode(description).decode('utf-8')))
            self.assertEqual(actual,[(d.pid,d.command,d.owned_by(EXTENSION),d.description) for d in uitest_daemons(SNAPSHOT)])


if __name__=='__main__':
    unittest.main()
