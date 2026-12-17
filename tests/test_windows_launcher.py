"""Run the actual Windows bootstrapper, including a console child with no special flags."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
import unittest
import venv

from tools.packaging.build import ROOT, compile_launcher


_PROBE = r"""
import ctypes, json, os, subprocess, sys
from pathlib import Path

kernel = ctypes.WinDLL('kernel32')
kernel.GetConsoleWindow.restype = ctypes.c_void_p
user = ctypes.WinDLL('user32')
user.IsWindowVisible.argtypes = [ctypes.c_void_p]
clients = (ctypes.c_uint32 * 32)()
count = kernel.GetConsoleProcessList(clients, len(clients))
report = dict(pid=os.getpid(), attached=list(clients)[:count],
              visible=bool(user.IsWindowVisible(kernel.GetConsoleWindow())))
if sys.argv[1] == 'child':
    print(json.dumps(report))
    print('stderr works', file=sys.stderr)
else:
    # Never flash a real console on a developer's desktop if the regression returns.
    if count and not report['visible']:
        child = subprocess.run([sys.executable, __file__, 'child'], capture_output=True,
                               text=True, check=True, timeout=10)
        report.update(child=json.loads(child.stdout), stderr=child.stderr.strip())
    target = Path(sys.argv[1])
    target.with_suffix('.tmp').write_text(json.dumps(report))
    target.with_suffix('.tmp').replace(target)
"""


@unittest.skipUnless(os.name == 'nt', 'Windows console inheritance')
class WindowsLauncherTests(unittest.TestCase):
    def test_windowless_console_is_inherited_by_background_commands(self):
        with tempfile.TemporaryDirectory(prefix='WorkNode launch ') as tmp:
            root = Path(tmp)
            (root/'app/assets').mkdir(parents=True)
            shutil.copyfile(ROOT/'assets/icon.ico', root/'app/assets/icon.ico')
            compile_launcher(root, 'WorkNode')
            venv.create(root/'runtime', with_pip=False)
            installer = root/'installer'
            installer.mkdir()
            (installer/'launch.py').write_text(_PROBE, encoding='utf-8')
            (installer/'product.txt').write_text('WorkNode')
            (installer/'release-id.txt').write_text('test')
            (root/'runtime/runtime.ready').write_text('test')
            for kind in ('exe', 'msix'):
                with self.subTest(package=kind):
                    if kind == 'msix':
                        (root/'AppxManifest.xml').touch()
                    report = root / (kind + ' console.json')
                    subprocess.run([root/'WorkNode.exe', report], check=True, timeout=10)
                    deadline = time.monotonic() + 15
                    while not report.exists() and time.monotonic() < deadline:
                        time.sleep(.05)
                    self.assertTrue(report.exists(), 'packaged runtime did not run the probe')
                    result = json.loads(report.read_text())
                    self.assertIn(result['pid'], result['attached'])
                    self.assertFalse(result['visible'])
                    self.assertIn(result['pid'], result['child']['attached'])
                    self.assertFalse(result['child']['visible'])
                    self.assertEqual(result['stderr'], 'stderr works')
