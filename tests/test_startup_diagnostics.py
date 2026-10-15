"""Distinguish handled Windows exceptions from actual process termination."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class StartupDiagnosticsTests(unittest.TestCase):
    def run_probe(self, body):
        directory = tempfile.TemporaryDirectory(prefix='worknode native diagnostics ')
        self.addCleanup(directory.cleanup)
        root = Path(directory.name)
        code = (
            'import sys\n'
            'from utils.startup_diagnostics import start_diagnostics, enable_native_diagnostics\n'
            'logger = start_diagnostics(sys.argv[1])\n'
            'enable_native_diagnostics(sys.argv[1], logger)\n' + body
        )
        result = subprocess.run(
            [sys.executable, '-c', code, str(root)],
            cwd=Path(__file__).resolve().parents[1],
            capture_output=True, encoding='utf-8', errors='replace', timeout=20,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
        )
        return result, root

    @unittest.skipUnless(sys.platform == 'win32', 'Windows SEH behavior required')
    def test_handled_com_exception_is_saved_without_a_false_console_crash_report(self):
        result, root = self.run_probe(
            'import ctypes\n'
            'try:\n'
            '    ctypes.windll.kernel32.RaiseException(0x8001010D, 0, 0, None)\n'
            'except OSError:\n'
            '    print("exception caught")\n'
            'logger.info("event_loop_exit code=0")\n'
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('exception caught', result.stdout)
        self.assertNotIn('Windows fatal exception', result.stderr)
        trace = (root / '.worknode/logs/native-fault.log').read_text(encoding='utf-8')
        self.assertIn('0x8001010d', trace)
        self.assertIn('first-chance', trace)
        self.assertIn('event_loop_exit code=0', (root / '.worknode/logs/startup.log').read_text(encoding='utf-8'))

    @unittest.skipUnless(sys.platform == 'win32', 'Windows SEH behavior required')
    def test_real_access_violation_still_terminates_and_saves_its_trace(self):
        result, root = self.run_probe(
            'import ctypes, faulthandler\n'
            'ctypes.windll.kernel32.SetErrorMode(0x0002 | 0x8000)\n'
            'faulthandler._read_null()\n'
            'print("must not continue")\n'
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn('must not continue', result.stdout)
        self.assertIn('access violation', (root / '.worknode/logs/native-fault.log').read_text(encoding='utf-8'))

    def test_python_exception_remains_visible_and_logged(self):
        result, root = self.run_probe('raise RuntimeError("startup-probe-failure")\n')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('RuntimeError: startup-probe-failure', result.stderr)
        self.assertIn('startup-probe-failure', (root / '.worknode/logs/startup.log').read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
