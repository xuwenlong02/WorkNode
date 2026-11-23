"""Real temporary files/processes and stdio agent; no paid AI or remote account."""
import base64
from dataclasses import replace
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

from core.documents.working_copy import WorkingCopy, SaveConflict, atomic_write, document_uri, revision
from core.documents.python_analysis import analyze_python
from core.diagnostics.problems import Problem, ProblemMatcher, DiagnosticStore
from core.execution.tasks import TaskSpec, TaskRun, load_tasks, task_order, TAIL_LIMIT
from core.execution.flow_control import OutputCredits
from core.execution.output import ControlFilter
from core.remote.client import AgentClient, RemoteConfig, RemoteExecutor


class FoundationTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="worknode dev ")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def test_document_preserves_bom_crlf_and_undo_clears_dirty(self):
        path = self.root / "中文.py"
        path.write_bytes(b"\xef\xbb\xbf" + "中文\r\n".encode())
        doc = WorkingCopy.open(str(path))
        self.assertEqual(doc.text, "中文\n")
        doc.edit("修改\n")
        self.assertTrue(doc.dirty)
        doc.edit("中文\n")
        self.assertFalse(doc.dirty)
        self.assertEqual(doc.version, 3)
        doc.edit("保存\n")
        doc.save()
        self.assertEqual(path.read_bytes(), b"\xef\xbb\xbf" + "保存\r\n".encode())
        self.assertFalse(doc.dirty)

    def test_external_change_and_deletion_never_get_overwritten(self):
        path = self.root / "text.txt"
        path.write_text("original", encoding="utf-8")
        doc = WorkingCopy.open(str(path))
        doc.edit("user edit")
        path.write_text("AI edit", encoding="utf-8")
        with self.assertRaises(SaveConflict):
            doc.save()
        self.assertEqual(path.read_text(), "AI edit")
        self.assertTrue(doc.dirty)
        path.unlink()
        with self.assertRaises(SaveConflict):
            doc.save()
        self.assertFalse(path.exists())

    def test_atomic_failure_retains_original_and_removes_temp(self):
        path = self.root / "text.txt"
        path.write_bytes(b"before")
        with patch("core.documents.working_copy.os.replace", side_effect=PermissionError("locked")):
            with self.assertRaises(PermissionError):
                atomic_write(str(path), b"after", revision(b"before"))
        self.assertEqual(path.read_bytes(), b"before")
        self.assertEqual(list(self.root.glob(".worknode-save-*")), [])

    def test_transient_permission_lock_recovers_within_retries(self):
        # Windows 真机：杀毒/索引器/同步盘瞬时占用目标 → replace 报 WinError 5，
        # 短退避重试应自愈（真机事故：docx 保存报「拒绝访问」）。
        path = self.root / "locked.txt"
        path.write_bytes(b"before")
        real_replace = os.replace
        calls = []
        def flaky(src, dst):
            calls.append(dst)
            if len(calls) < 3:
                raise PermissionError("transient")
            real_replace(src, dst)
        with patch("core.documents.working_copy.os.replace", side_effect=flaky), \
             patch("time.sleep"):
            atomic_write(str(path), b"after", revision(b"before"))
        self.assertEqual(len(calls), 3)
        self.assertEqual(path.read_bytes(), b"after")

    def test_persistent_permission_lock_raises_after_bounded_retries(self):
        path = self.root / "held.txt"
        path.write_bytes(b"before")
        with patch("core.documents.working_copy.os.replace", side_effect=PermissionError("held")) as replace, \
             patch("time.sleep") as sleep:
            with self.assertRaises(PermissionError):
                atomic_write(str(path), b"after", revision(b"before"))
        self.assertEqual(replace.call_count, 3, "有界重试后照常上抛（长持锁让用户处理）")
        self.assertEqual(sleep.call_count, 2)
        self.assertEqual(path.read_bytes(), b"before")

    def test_new_edit_during_async_save_remains_dirty(self):
        doc = WorkingCopy.from_bytes("worknode-remote://a/work/a.py", b"old")
        doc.edit("snapshot")
        snapshot = doc.text
        doc.edit("newer")
        doc.accept_saved(snapshot, revision(b"snapshot"))
        self.assertTrue(doc.dirty)
        self.assertEqual(doc.text, "newer")
        self.assertEqual(document_uri(doc.uri), doc.uri)

    def test_problem_matchers_split_ansi_windows_paths_flutter_and_python(self):
        matcher = ProblemMatcher(str(self.root), "build")
        self.assertFalse(matcher.feed("\x1b[3"))
        self.assertFalse(matcher.feed("1ma.py:4:2: error: 中文\x1b[0m"))
        found = matcher.feed("\nC:\\src\\a.ts(9,3): error TS1005: missing ;\n")
        self.assertEqual([(p.line, p.column) for p in found], [(4, 2), (9, 3)])
        self.assertEqual(found[0].message, "中文")
        self.assertEqual(found[1].code, "TS1005")
        found = matcher.feed(" warning • unused name • lib/main.dart:12:7 • unused_import\n")
        self.assertEqual(found[0].line, 12)
        matcher.feed('  File "bad.py", line 7, in <module>\n')
        found = matcher.feed("ValueError: bad value", final=True)
        self.assertEqual(found[0].line, 7)

    def test_remote_problem_uri_and_document_version_filter(self):
        matcher = ProblemMatcher("worknode-remote://session/home/me/project", "remote")
        found = matcher.feed("src/a.py:8:4: error: broken\n")
        self.assertEqual(found[0].uri, "worknode-remote://session/home/me/project/src/a.py")
        store = DiagnosticStore()
        uri = found[0].uri
        store.change_document(uri, 3)
        store.replace("python", [replace(found[0], version=2)])
        self.assertEqual(store.all(), [])
        store.replace("python", [replace(found[0], version=3)])
        self.assertEqual(len(store.all()), 1)
        store.change_document(uri, 4)
        self.assertEqual(store.all(), [])

    def test_task_dependency_validation_and_failure_prevents_dependents(self):
        directory = self.root / ".worknode"
        directory.mkdir()
        path = directory / "tasks.json"
        value = {"version": 1, "tasks": [
            {"id": "first", "argv": ["${python}", "-c", "raise SystemExit(7)"]},
            {"id": "second", "argv": ["${python}", "-c", "print('must not run')"], "dependsOn": ["first"]}]}
        path.write_text(json.dumps(value))
        tasks = load_tasks(str(self.root))
        events = []
        run = TaskRun(str(self.root), task_order(tasks, "second"), events.append)
        run.start()
        self.assertTrue(run.done.wait(10))
        self.assertEqual((run.state, run.exit_code), ("failed", 7))
        self.assertEqual([e["task_id"] for e in events if e["kind"] == "task_started"], ["first"])
        value["tasks"][0]["dependsOn"] = ["second"]
        path.write_text(json.dumps(value))
        with self.assertRaisesRegex(ValueError, "循环"):
            load_tasks(str(self.root))

    def test_task_real_argv_env_unicode_bounded_tail_and_complete_log(self):
        events = []
        task = TaskSpec("build", "build", (sys.executable, "-c",
            "import os,sys;print(sys.argv[1]);print(os.environ['TEST_VALUE']);print('x'*300000);print('a.py:3:2: error: 错误')", "space & literal"),
            str(self.root), env={"TEST_VALUE": "中文"})
        run = TaskRun(str(self.root), [task], events.append)
        run.start()
        self.assertTrue(run.done.wait(10))
        self.assertEqual(run.state, "succeeded")
        tails = [e["tail"] for e in events if e["kind"] == "output"]
        self.assertTrue(all(len(tail) <= TAIL_LIMIT for tail in tails))
        log = Path(next(e["log_path"] for e in events if e["kind"] == "task_finished")).read_text(encoding="utf-8")
        self.assertIn("space & literal\n中文", log)
        self.assertGreater(len(log), 300000)
        problems = [p for e in events if e["kind"] == "problems" for p in e["problems"]]
        self.assertEqual((problems[0].line, problems[0].message), (3, "错误"))

    def test_cancel_terminates_process_and_is_not_success(self):
        started = threading.Event()
        task = TaskSpec("long", "long", (sys.executable, "-u", "-c", "import time;print('ready',flush=True);time.sleep(30)"), str(self.root))
        def event(e):
            if e["kind"] == "output":
                started.set()
        run = TaskRun(str(self.root), [task], event)
        run.start()
        self.assertTrue(started.wait(10))
        run.cancel()
        self.assertTrue(run.done.wait(10))
        self.assertEqual(run.state, "cancelled")

    def test_output_credits_release_only_matching_ack_and_stop_wakes_reader(self):
        credits = OutputCredits(4)
        ticket = credits.reserve(4)
        finished = threading.Event()
        result = []
        def reserve():
            result.append(credits.reserve(1))
            finished.set()
        thread = threading.Thread(target=reserve)
        thread.start()
        self.assertFalse(finished.wait(.05))
        credits.acknowledge(ticket + 1)
        self.assertEqual(credits.pending, 4)
        credits.close()
        self.assertTrue(finished.wait(1))
        thread.join()
        self.assertEqual(result, [None])
        credits.acknowledge(ticket)
        credits.acknowledge(ticket)
        self.assertEqual(credits.pending, 0)

    def test_incremental_filter_does_not_leak_long_split_title(self):
        controls = ControlFilter()
        self.assertEqual(controls.feed("中文\x1b]0;"), "中文")
        self.assertEqual(controls.feed("hidden" * 100000), "")
        self.assertEqual(controls.feed("\x1b"), "")
        self.assertEqual(controls.feed("\\后\x1b[32m文"), "后文")

    def test_python_analysis_version_outline_and_unsaved_syntax(self):
        uri, version, problems, outline = analyze_python("file:///a.py", "class A:\n    def f(self): pass\n", 3)
        self.assertEqual([entry[0] for entry in outline], ["A", "A.f"])
        self.assertEqual(problems, [])
        _, _, problems, _ = analyze_python(uri, "def broken(:", 4)
        self.assertEqual(problems[0].version, 4)


class AgentIntegrationTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="worknode agent ")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.client = AgentClient([sys.executable, "-u", "core/remote/agent.py", "--root", str(self.root)])
        self.addCleanup(self.client.close)

    def test_handshake_files_unicode_conflict_and_root_boundary(self):
        self.assertEqual(self.client.hello["protocol"], 1)
        path = self.root / "中文 space.txt"
        path.write_bytes("旧\r\n".encode())
        uri = self.client.uri(str(path))
        data, expected = self.client.read(uri)
        self.assertEqual(data.decode(), "旧\r\n")
        self.client.write(uri, "新".encode(), expected)
        with self.assertRaises(SaveConflict):
            self.client.write(uri, b"lost", expected)
        self.assertEqual(path.read_text(encoding="utf-8"), "新")
        with self.assertRaises(ValueError):
            self.client.call("files.read", path=str(self.root.parent / "outside.txt"))
        with self.assertRaises(ValueError):
            self.client.path("worknode-remote://other/root")

    def test_remote_execution_real_exit_stream_and_release(self):
        executor = RemoteExecutor(self.client, str(self.root))
        task = TaskSpec("remote", "remote", (sys.executable, "-c", "print('中文 agent');raise SystemExit(6)"), self.client.uri(str(self.root)))
        events = []
        run = TaskRun(str(self.root), [task], events.append, executor)
        run.start()
        self.assertTrue(run.done.wait(15))
        self.assertEqual((run.state, run.exit_code), ("failed", 6))
        self.assertIn("中文 agent", [e["tail"] for e in events if e["kind"] == "output"][-1])

    def test_remote_launch_uses_argv_and_ssh_noninteractive_options(self):
        argv = RemoteConfig("ssh", "test-host", "/home/me/a b").argv()
        self.assertIn("BatchMode=yes", argv)
        self.assertEqual(argv[-2], "test-host")
        self.assertIn("'/home/me/a b'", argv[-1])
        with self.assertRaises(ValueError):
            RemoteConfig("ssh", "-oProxyCommand=bad", "/tmp").argv()


if __name__ == "__main__":
    unittest.main()
