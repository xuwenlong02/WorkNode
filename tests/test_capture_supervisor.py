"""Run real local shell supervisors; never start a collector on a user device."""
import shutil
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

from core.profiling.supervisor import detached_capture_script


@unittest.skipUnless(shutil.which('sh'), 'A POSIX shell is needed for supervisor checks')
class CaptureSupervisorTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='worknode supervisor ')
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.shell = Path(shutil.which('sh')).as_posix()

    def wait_for(self, path):
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            if path.is_file() and path.stat().st_size:
                return path.read_text(encoding='utf8').strip()
            time.sleep(.05)
        self.fail('Supervisor did not write ' + path.name)

    def run_supervisor(self, prefix=''):
        release = self.directory / 'release'
        command = [self.shell, '-c',
                   'printf "%s\\n" "$1"; while [ ! -f "$2" ]; do sleep .1; done; exit 7',
                   'collector', 'capture text with spaces', release.as_posix()]
        script = prefix + detached_capture_script(command, self.directory.as_posix())
        try:
            result = subprocess.run([self.shell, '-c', script], stdin=subprocess.DEVNULL,
                                    capture_output=True, timeout=5, check=False)
            self.assertEqual(result.returncode, 0, result.stderr.decode('utf8', errors='replace'))
            pid = self.wait_for(self.directory / 'pid')
            self.assertTrue(pid.isdigit())
            self.assertFalse((self.directory / 'exit').exists(), 'Launch must return before the collector exits')
        finally:
            release.touch()
        self.assertEqual(self.wait_for(self.directory / 'exit'), '7')
        self.assertEqual((self.directory / 'capture.log').read_text(encoding='utf8').strip(),
                         'capture text with spaces')

    def test_launch_returns_before_capture_finishes_and_persists_real_exit_code(self):
        self.run_supervisor()

    def test_nohup_fallback_still_persists_pid_log_and_failure_status(self):
        result = subprocess.run([self.shell, '-c', 'command -v nohup'], capture_output=True, timeout=5, check=False)
        if result.returncode:
            self.skipTest('nohup is unavailable')
        # Hide setsid from the feature probe without changing the host PATH.
        prefix = 'command() { case "$2" in setsid) return 1;; nohup) return 0;; esac; }; '
        self.run_supervisor(prefix)

    def test_missing_detach_tools_fail_explicitly_without_launching_a_collector(self):
        script = 'command() { return 1; }; ' + detached_capture_script(['echo', 'unused'], self.directory.as_posix())
        result = subprocess.run([self.shell, '-c', script], capture_output=True, timeout=5, check=False)
        self.assertEqual(result.returncode, 127)
        self.assertIn(b'setsid or nohup', result.stderr)
        self.assertEqual(list(self.directory.iterdir()), [])


if __name__ == '__main__':
    unittest.main()
