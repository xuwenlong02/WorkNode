"""Independent window, activation and packaging contracts; no physical devices."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import Mock, patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PyQt6.QtCore import QCoreApplication, QSettings, Qt
from PyQt6.QtTest import QSignalSpy, QTest
from PyQt6.QtWidgets import QApplication, QLabel, QPushButton, QWidget

from core.devices import DeviceRef, DeviceService, DeviceBusyError
from core.devices.leases import DeviceLeaseRegistry
from ui.mirror_process import MirrorInstance, launch_mirror
from ui.mirror_window import MirrorWindow
from tools.packaging.payload import inventory

ROOT = Path(__file__).resolve().parents[1]


class Panel(QWidget):
    def __init__(self, parent):
        super().__init__(parent)
        self.service = Mock()
        self.service.leases.return_value = []
        self.status = QLabel(self)
        self.controls_panel = QWidget(self)
        self.mirror_button = QPushButton('Start mirror', self)
        self.mirror_button_extra = None
        self.toggle_mirror = Mock()
        self.connect_device = Mock()
        self.shutdown = Mock(return_value=True)
        self.set_workspace = Mock()


class StandaloneMirrorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if QApplication.instance() is None:
            QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='mirror window ')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def test_modeless_window_pin_activation_and_async_owned_cleanup(self):
        settings = QSettings(str(self.root/'window.ini'), QSettings.Format.IniFormat)
        window = MirrorWindow('project-a', panel_factory=Panel, settings=settings)
        self.addCleanup(window.deleteLater)
        other = QWidget()
        self.addCleanup(other.deleteLater)
        other.show()
        window.activate()
        self.assertFalse(window.isModal())
        self.assertTrue(other.isEnabled())
        # 2026-11-21：默认不置顶（勿遮挡主窗口）；置顶是用户显式选择
        self.assertFalse(window.windowFlags() & Qt.WindowType.WindowStaysOnTopHint)
        window.pin.setChecked(True)
        self.assertTrue(window.windowFlags() & Qt.WindowType.WindowStaysOnTopHint)
        window.pin.setChecked(False)
        self.assertFalse(window.windowFlags() & Qt.WindowType.WindowStaysOnTopHint)
        window.activate('project-b')
        window.panel.set_workspace.assert_called_with('project-b')
        window.panel.service.leases.return_value = [object()]
        window.activate('project-c')
        window.panel.set_workspace.assert_called_with('project-b')
        window.panel.shutdown.side_effect = [False, True]
        self.assertFalse(window.close())
        self.assertTrue(window.isVisible())
        QTest.qWait(150)
        self.assertFalse(window.isVisible())
        self.assertEqual(window.panel.shutdown.call_count, 2)
        self.assertEqual(settings.value('pinned', type=bool), False)
        # 2026-11-21：默认不置顶（勿遮挡主窗口），持久化换新键 pin_on_top
        self.assertFalse(window.pin.isChecked())
        self.assertEqual(settings.value('pin_on_top', type=bool), False)

    def test_native_ipc_activates_one_instance_and_lock_is_reusable(self):
        first, second = MirrorInstance(root=self.root), MirrorInstance(root=self.root)
        self.addCleanup(first.close)
        self.addCleanup(second.close)
        self.assertTrue(first.claim())
        self.assertFalse(second.claim())
        activated = QSignalSpy(first.activated)
        with ThreadPoolExecutor(1) as worker:
            sent = worker.submit(second.notify, 'project with spaces', 1000)
            while not sent.done():
                QTest.qWait(10)
            self.assertTrue(sent.result())
        QTest.qWait(30)
        self.assertEqual(list(activated), [['project with spaces']])
        first.close()
        self.assertTrue(second.claim())

    def test_launch_passes_literal_project_path_and_reports_spawn_failure(self):
        with patch('ui.mirror_process.QProcess') as factory, \
             patch('ui.mirror_process.state_dir', return_value=self.root):
            factory.return_value.startDetached.return_value = (True, 4321)
            path = str(self.root/'project with spaces')
            self.assertEqual(launch_mirror(path), 4321)
            args = factory.return_value.setArguments.call_args.args[0]
            self.assertEqual(args[-2:], ['--project', path])
            self.assertEqual(Path(args[2]).name, 'mirror_main.py')
            factory.return_value.startDetached.return_value = (False, 0)
            with self.assertRaises(OSError):
                launch_mirror(path)

    def test_native_detached_child_survives_its_launcher_process(self):
        (self.root/'mirror_main.py').write_text(
            'import json,os,sys,time\nfrom pathlib import Path\n'
            'time.sleep(.5)\n'
            'Path(__file__).with_name("detached.json").write_text(json.dumps({"pid":os.getpid(),'
            '"project":sys.argv[-1]}),encoding="utf-8")\n', encoding='utf-8')
        code = '''import sys,json,os
from pathlib import Path
from unittest.mock import patch
from PyQt6.QtCore import QCoreApplication
from ui.mirror_process import launch_mirror
app=QCoreApplication([])
root=Path(sys.argv[1])
with patch('ui.mirror_process.APP_ROOT',root),patch('ui.mirror_process.state_dir',return_value=root):
    print(json.dumps(dict(started=launch_mirror('project with spaces'),launcher=os.getpid())),flush=True)
'''
        result = subprocess.run([sys.executable, '-X', 'utf8', '-c', code, str(self.root)], cwd=ROOT,
            capture_output=True, text=True, encoding='utf-8', timeout=10,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        self.assertEqual(result.returncode, 0, result.stderr)
        marker = self.root/'detached.json'
        deadline = time.monotonic()+5
        while not marker.is_file() and time.monotonic() < deadline:
            time.sleep(.02)
        self.assertTrue(marker.is_file())
        row = json.loads(marker.read_text(encoding='utf-8'))
        self.assertEqual(row['project'], 'project with spaces')
        launched = json.loads(result.stdout)
        self.assertGreater(launched['started'], 0)
        # A Windows venv's pythonw shim can spawn the actual interpreter under a different PID.
        self.assertNotEqual(row['pid'], launched['launcher'])
        time.sleep(.1)  # Let the windowless child's inherited log handle close before cleanup.

    def test_start_work_button_routes_selected_project_without_navigating(self):
        from ui.start_work import StartWorkPanel
        panel = SimpleNamespace(_project=SimpleNamespace(local_path=str(self.root)))
        with patch('ui.mirror_process.launch_mirror') as launch:
            StartWorkPanel.open_device_mirror(panel)
        launch.assert_called_once_with(str(self.root))

    def test_standalone_inventory_has_shared_panel_and_no_ai_runtime(self):
        files = {path.as_posix() for path in inventory(ROOT, 'mirror')}
        for path in ('mirror_main.py','ui/components/device_mirror_panel.py','core/devices/mirroring/manager.py',
                     'ui/app_identity.py','ui/terminal/xterm.html','tools/device_bridge/HarmonyMirrorBridge.java'):
            self.assertIn(path, files)
        self.assertNotIn('main.py', files)
        self.assertFalse(any(path.startswith('core/ai_module/') for path in files))
        self.assertFalse(any('/.worknode/' in path or path.endswith('.p12') for path in files))

    def test_release_carries_every_module_the_entry_point_can_reach(self):
        """独立投屏只带一部分源码：入口走得到的模块（函数里的 import 也算）都得在包里。
        2026-12-05 真机：config/settings.py 顶层 import 了没打包的 AI 模块，装得上、起不来。"""
        import re
        from importlib.metadata import distribution, PackageNotFoundError
        from tools.packaging.payload import unshipped_dependencies
        # 安装脚本按 requirements-mirror.txt 装依赖：这里按同一份清单和它们声明的依赖，算出装得到的发行版
        def name_of(requirement):
            match = re.match(r'^([A-Za-z0-9][A-Za-z0-9_.-]*)', requirement.strip())
            return match.group(1).lower().replace('_', '-') if match else ''
        installed, queue = set(), [name_of(line) for line in
                                   (ROOT/'requirements-mirror.txt').read_text(encoding='utf-8').splitlines()]
        while queue:
            name = queue.pop()
            if not name or name in installed:
                continue
            installed.add(name)
            try:
                requires = distribution(name).requires or []
            except PackageNotFoundError:
                continue
            queue += [name_of(requirement) for requirement in requires]
        files = [path.as_posix() for path in inventory(ROOT, 'mirror')]
        self.assertEqual(unshipped_dependencies(ROOT, 'mirror_main', files, installed), [])

    def test_settings_load_without_the_ai_module(self):
        """独立投屏没有 AI 模块，却要读设置：设置模块不能因为少了 AI 模块就 import 失败；
        AI 模块在的时候照常把目录交给它。"""
        code = "import sys; sys.modules['core.ai_module'] = None\nimport config.settings\nprint('ok')\n"
        result = subprocess.run([sys.executable, '-X', 'utf8', '-c', code], cwd=ROOT, capture_output=True, text=True,
                                encoding='utf-8', timeout=60, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        self.assertEqual((result.returncode, result.stdout.strip()), (0, 'ok'), result.stderr)
        from core.ai_module import extensions
        import config.settings
        self.assertIs(extensions._package_directory_resolver, config.settings.mcp_directory)


class DeviceProcessLeaseTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='device lease ')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.service = DeviceService(lease_registry=DeviceLeaseRegistry(self.root))
        self.device = DeviceRef('harmony', 'standalone-test-device')

    def child(self, serial='standalone-test-device', crash=False):
        code = '''import sys, os
from core.devices import DeviceRef, DeviceService
from core.devices.leases import DeviceLeaseRegistry
s=DeviceService(lease_registry=DeviceLeaseRegistry(sys.argv[1]))
l=s.acquire(DeviceRef('harmony',sys.argv[2]),'independent window','device mirror')
print('READY',flush=True)
if sys.argv[3]=='crash': os._exit(0)
sys.stdin.readline()
s.release(l)
'''
        process = subprocess.Popen([sys.executable, '-X', 'utf8', '-c', code, str(self.root), serial,
                                    'crash' if crash else 'wait'], cwd=ROOT, stdin=subprocess.PIPE,
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding='utf-8',
                                    creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        def finish():
            if process.poll() is None:
                process.communicate('\n', timeout=10)
            else:
                process.communicate(timeout=10)
        self.addCleanup(finish)
        self.assertEqual(process.stdout.readline().strip(), 'READY')
        return process

    def test_real_process_conflict_preserves_other_sessions_and_releases(self):
        process = self.child()
        with self.assertRaises(DeviceBusyError):
            self.service.acquire(self.device, 'main window', '设备投屏')
        separate = self.service.acquire(DeviceRef('android', self.device.serial), 'main window', '设备投屏')
        self.service.release(separate)
        self.assertIsNone(process.poll())
        process.communicate('\n', timeout=10)
        lease = self.service.acquire(self.device, 'main window', '设备投屏')
        self.service.release(lease)

    def test_crashed_process_lock_and_wildcard_are_handled_by_os(self):
        process = self.child('*')
        with self.assertRaises(DeviceBusyError):
            self.service.acquire(self.device, 'main window', '设备投屏')
        process.communicate('\n', timeout=10)
        crashed = self.child(crash=True)
        crashed.wait(timeout=10)
        lease = self.service.acquire(self.device, 'main window', '设备投屏')
        self.service.release(lease)

    def test_only_same_client_can_share_terminal_with_mirror(self):
        lease = self.service.acquire(self.device, 'project', '设备投屏')
        self.addCleanup(self.service.release, lease)
        terminal = self.service.acquire(self.device, 'project', '设备终端')
        self.service.release(terminal)
        other = DeviceService(lease_registry=DeviceLeaseRegistry(self.root))
        with self.assertRaises(DeviceBusyError):
            other.acquire(self.device, 'project', '设备终端')


if __name__ == '__main__':
    unittest.main()
