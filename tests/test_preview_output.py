"""PowerShell/Flutter output must retain Chinese and hide terminal controls."""
import base64
import itertools
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from core.terminal_output import remove_terminal_controls
from ui.preview_exec import (
    _ExecJob, PreviewCommandRunner, compose_argv, strip_output, write_exec_log, write_temp_script,
)


class PreviewOutputTests(unittest.TestCase):
    def test_powershell_titles_do_not_leak_into_chinese_errors(self):
        for end in ('\x07', '\x1b\\'):
            with self.subTest(terminator=repr(end)):
                output = '中文日志\r\n\x1b]0;C:\\Windows\\powershell.exe' + end + 'Flutter command failed (1)\r\n'
                self.assertEqual(strip_output(output), '中文日志\nFlutter command failed (1)\n')

    def test_hyperlink_controls_keep_the_visible_text(self):
        output = '\x1b]8;;https://example.test/\x1b\\中文链接\x1b]8;;\x1b\\'
        self.assertEqual(strip_output(output), '中文链接')

    def test_control_string_payloads_are_hidden(self):
        for start in ('\x1bP', '\x1bX', '\x1b^', '\x1b_', '\x90', '\x98', '\x9e', '\x9f'):
            with self.subTest(start=repr(start)):
                self.assertEqual(remove_terminal_controls('前' + start + 'hidden\nbytes\x1b\\后'), '前后')
        self.assertEqual(strip_output('\x9d0;title\x9c\x9b32m中文\x9b0m'), '中文')

    def test_incomplete_controls_remain_hidden_until_the_next_read(self):
        for suffix in ('\x1b', '\x1b[', '\x1b[32', '\x1b]', '\x1b]0;C:\\Windows', '\x1bPpayload'):
            with self.subTest(suffix=repr(suffix)):
                self.assertEqual(strip_output('中文\n' + suffix), '中文\n')

    def test_flutter_spinner_backspaces_overwrite_without_losing_chinese(self):
        output = '正在构建...  |\b/\b-\b\\\b \b\b\b\b\b\b\b   21.6s\r\n请配置调试签名\r\n'
        clean = strip_output(output)
        self.assertNotIn('\b', clean)
        self.assertNotIn('|', clean)
        self.assertIn('21.6s', clean)
        self.assertIn('请配置调试签名\n', clean)
        self.assertEqual(strip_output('中文ABC\b\bXY'), '中文AXY')
        self.assertEqual(strip_output('abc\b'), 'abc')
        self.assertEqual(strip_output('\b\b中文'), '中文')

    def test_progress_replacement_keeps_normal_logs_and_blank_lines(self):
        output = '普通日志\r\n进度1%\r进度100%\r\n错误信息\n\n'
        self.assertEqual(strip_output(output), '普通日志\n进度100%\n错误信息\n\n')
        self.assertEqual(strip_output('进度100%\r'), '进度100%')

    def test_split_pty_reads_produce_clean_snapshots_and_keep_failure_exit_code(self):
        chunks = iter(['中文\r\n\x1b]', '0;C:\\Windows\\powershell.exe', '\x07签名失败\r\n'])
        class Process:
            exitstatus = 1
            def read(self, _):
                try:
                    return next(chunks)
                except StopIteration:
                    raise EOFError
        snapshots = []
        runner = PreviewCommandRunner()
        runner.job_output.connect(lambda _, text: snapshots.append(text))
        with patch('ui.preview_exec.time.monotonic', side_effect=itertools.count(1)):
            output, code = runner._read_all(_ExecJob('test', 'powershell', 'command'), Process())
        self.assertEqual(output, '中文\n签名失败\n')
        self.assertEqual(code, 1)
        self.assertTrue(snapshots)
        self.assertTrue(all('powershell.exe' not in text and '0;C:' not in text for text in snapshots))

    def test_clean_output_roundtrips_through_the_utf8_log_file(self):
        output = strip_output('\x1b]0;title\x07\x1b[31m中文错误\x1b[0m\r\n')
        with tempfile.TemporaryDirectory() as root:
            path = write_exec_log(root, 'sample.log', 'powershell', 'Write-Error 中文', output, 1)
            self.assertTrue(Path(path).read_text(encoding='utf-8').endswith('中文错误\n'))

    def test_large_preview_is_bounded_but_raw_log_is_complete(self):
        parts = ['start\n', 'x' * 65536] * 8 + ['\x1b]0;', 'hidden' * 50000, '\x07中文结束\n']
        chunks = iter(parts)
        class Process:
            exitstatus = 0
            def read(self, _):
                try:
                    return next(chunks)
                except StopIteration:
                    raise EOFError
        with tempfile.TemporaryDirectory() as root:
            runner = PreviewCommandRunner(cwd=root)
            job = _ExecJob('large', 'powershell', 'command')
            output, code = runner._read_all(job, Process())
            self.assertEqual(code, 0)
            self.assertLessEqual(len(output), 131072)
            self.assertTrue(output.endswith('中文结束\n'))
            self.assertNotIn('hidden', output)
            with open(job.raw_log_path, encoding='utf-8', newline='') as raw:
                self.assertEqual(raw.read(), ''.join(parts))

    def test_cancel_during_spawn_closes_new_process_and_reports_cancelled(self):
        class Process:
            exitstatus = 0
            closed = False
            def close(self, force=False):
                self.closed = force
            def read(self, _):
                if not self.closed:
                    raise AssertionError('cancelled process was left running')
                raise EOFError
        process = Process()
        def spawn(*_):
            runner.stop_current()
            return process
        runner = PreviewCommandRunner(pty_spawn=spawn)
        job = _ExecJob('cancel-spawn', 'powershell', 'command')
        runner._current = job
        finished = []
        runner.job_finished.connect(lambda *args: finished.append(args))
        runner._worker(job)
        self.assertTrue(process.closed)
        self.assertEqual(finished[0][1], -1)


@unittest.skipUnless(os.name == 'nt' and shutil.which('powershell.exe'), 'Windows PowerShell required')
class PowerShellEncodingTests(unittest.TestCase):
    def test_native_python_stdout_stderr_and_pipeline_input_are_utf8(self):
        with tempfile.TemporaryDirectory() as root:
            program = Path(root, 'emit.py')
            program.write_text(
                "import sys\nprint('stdout=' + '\\u4e2d\\u6587')\n"
                "print('stderr=' + '\\u9519\\u8bef', file=sys.stderr)\n"
                "if '--input' in sys.argv: print('stdin=' + sys.stdin.read().strip())\n",
                encoding='ascii',
            )
            quote = lambda value: "'" + str(value).replace("'", "''") + "'"
            native = '& ' + quote(sys._base_executable) + ' ' + quote(program)
            child = base64.b64encode(native.encode('utf-16le')).decode('ascii')
            command = ("Write-Output ('CP=' + [Console]::InputEncoding.CodePage + '/' + [Console]::OutputEncoding.CodePage);"
                       "'输入中文' | " + native + " --input;"
                       '& powershell.exe -NoProfile -NonInteractive -EncodedCommand ' + child)
            for script_mode in (False, True):
                with self.subTest(script_mode=script_mode):
                    path = write_temp_script('powershell', command) if script_mode else ''
                    try:
                        result = subprocess.run(compose_argv('powershell', command, script_path=path),
                            cwd=root, capture_output=True, timeout=20,
                            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
                    finally:
                        if path:
                            Path(path).unlink()
                    stdout = result.stdout.decode('utf-8-sig')
                    stderr = result.stderr.decode('utf-8-sig')
                    self.assertEqual(result.returncode, 0, stderr)
                    self.assertIn('CP=65001/65001', stdout)
                    self.assertIn('stdin=输入中文', stdout)
                    self.assertEqual(stdout.count('stdout=中文'), 2)
                    # PowerShell may serialize child error records as CLIXML;
                    # its text and the native stderr must both remain Unicode.
                    self.assertIn('错误', stderr)
                    self.assertNotIn('\ufffd', stdout + stderr)


if __name__ == '__main__':
    unittest.main()
