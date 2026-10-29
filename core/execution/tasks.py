"""Explicit argv build tasks. No terminal prompt is used as an exit status."""
from __future__ import annotations

import codecs
from dataclasses import dataclass, field
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import threading
import time
import uuid
from typing import Callable

from core.diagnostics.problems import ProblemMatcher
from core.execution.environment import build_environment
from core.execution.output import ControlFilter

TAIL_LIMIT = 128 * 1024


@dataclass(frozen=True)
class TaskSpec:
    id: str
    label: str
    argv: tuple[str, ...]
    cwd: str
    env: dict[str, str] = field(default_factory=dict)
    depends_on: tuple[str, ...] = ()
    problem_patterns: tuple[str, ...] = ()
    encoding: str = "utf-8"
    remote_argv: tuple[str, ...] = ()
    remote_cwd: str = ""


def load_tasks(workspace: str) -> dict[str, TaskSpec]:
    path = Path(workspace, ".worknode", "tasks.json")
    if not path.exists():
        return {}
    value = json.loads(path.read_text(encoding="utf-8-sig"))
    if value.get("version") != 1 or not isinstance(value.get("tasks"), list):
        raise ValueError("tasks.json 需要 version: 1 和 tasks 数组")
    result = {}
    def expand(text):
        return str(text).replace("${workspaceFolder}", workspace).replace("${python}", sys.executable)
    for entry in value["tasks"]:
        key, argv = entry.get("id"), entry.get("argv")
        if not isinstance(key, str) or not key or key in result:
            raise ValueError("任务 id 必须非空且唯一")
        if not isinstance(argv, list) or not argv or not all(isinstance(x, str) for x in argv):
            raise ValueError(f"{key}: argv 必须是非空字符串数组")
        cwd = expand(entry.get("cwd", workspace))
        if not os.path.isabs(cwd):
            cwd = os.path.join(workspace, cwd)
        env = entry.get("env", {})
        if not isinstance(env, dict) or not all(isinstance(k, str) and isinstance(v, str) for k, v in env.items()):
            raise ValueError(f"{key}: env 必须是字符串映射")
        deps = entry.get("dependsOn", [])
        patterns = entry.get("problemPatterns", [])
        remote = entry.get("remote", {})
        if not isinstance(remote, dict):
            raise ValueError(f"{key}: remote 必须是对象")
        remote_argv = remote.get("argv", [])
        if not isinstance(remote_argv, list) or not all(isinstance(x, str) for x in remote_argv):
            raise ValueError(f"{key}: remote.argv 必须是字符串数组")
        remote_cwd = remote.get("cwd", "")
        if not isinstance(remote_cwd, str):
            raise ValueError(f"{key}: remote.cwd 必须是字符串")
        if not isinstance(deps, list) or not all(isinstance(x, str) for x in deps):
            raise ValueError(f"{key}: dependsOn 必须是 id 数组")
        if not isinstance(patterns, list) or not all(isinstance(x, str) for x in patterns):
            raise ValueError(f"{key}: problemPatterns 必须是正则数组")
        codecs.lookup(entry.get("encoding", "utf-8"))
        ProblemMatcher(cwd, key, patterns)
        result[key] = TaskSpec(key, entry.get("label", key), tuple(expand(x) for x in argv), cwd,
                               {k: expand(v) for k, v in env.items()}, tuple(deps), tuple(patterns), entry.get("encoding", "utf-8"),
                               tuple(remote_argv), remote_cwd)
    for key in result:
        task_order(result, key)
    return result


def task_order(tasks: dict[str, TaskSpec], target: str) -> list[TaskSpec]:
    ordered, done, visiting = [], set(), set()
    def visit(key):
        if key in visiting:
            raise ValueError(f"任务依赖存在循环: {key}")
        if key in done:
            return
        if key not in tasks:
            raise ValueError(f"未找到依赖任务: {key}")
        visiting.add(key)
        for dependency in tasks[key].depends_on:
            visit(dependency)
        visiting.remove(key)
        done.add(key)
        ordered.append(tasks[key])
    visit(target)
    return ordered


class TaskRun:
    def __init__(self, workspace: str, tasks: list[TaskSpec], emit: Callable[[dict], None],
                 executor=None):
        self.id = uuid.uuid4().hex
        self.workspace, self.tasks, self.emit = workspace, tasks, emit
        self.executor = executor
        self.cancelled = threading.Event()
        self.done = threading.Event()
        self._process = None
        self._lock = threading.Lock()
        self.state = "queued"
        self.exit_code = None
        self._active_task = None
        self._active_log = ""

    def start(self):
        threading.Thread(target=self._worker, daemon=True, name=f"build-{self.id[:8]}").start()
        return self.id

    def _event(self, kind, **data):
        self.emit(dict(kind=kind, run_id=self.id, **data))

    def cancel(self):
        self.cancelled.set()
        with self._lock:
            process = self._process
        if process is not None and process.poll() is None:
            if os.name == "nt":
                subprocess.run(["taskkill.exe", "/PID", str(process.pid), "/T", "/F"],
                               capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
            else:
                try:
                    os.killpg(process.pid, signal.SIGTERM)
                except ProcessLookupError:
                    pass
        if self.executor is not None:
            self.executor.cancel(self.id)

    def _worker(self):
        self.state = "running"
        self._event("state", state=self.state)
        code = 0
        try:
            for task in self.tasks:
                if self.cancelled.is_set():
                    break
                self._active_task = task
                code = self._execute(task)
                if code != 0:
                    break
            self.exit_code = code
            self.state = "cancelled" if self.cancelled.is_set() else "succeeded" if code == 0 else "failed"
        except Exception as exc:
            self.exit_code, self.state = 1, "cancelled" if self.cancelled.is_set() else "failed"
            task_id = self._active_task.id if self._active_task else ""
            try:
                if self._active_log:
                    with open(self._active_log, "ab") as stream:
                        stream.write((str(exc) + "\n").encode("utf-8"))
            except OSError:
                pass
            self._event("output", task_id=task_id, tail=str(exc))
            self._event("task_finished", task_id=task_id, exit_code=1, log_path=self._active_log)
        finally:
            try:
                self._event("finished", state=self.state, exit_code=self.exit_code)
            finally:
                self.done.set()

    def _execute(self, task):
        log_dir = Path(self.workspace, ".worknode", "output")
        log_dir.mkdir(parents=True, exist_ok=True)
        log_path = log_dir / f"task_{self.id}_{self.tasks.index(task)}.log"
        self._active_log = str(log_path)
        matcher = ProblemMatcher(task.cwd, task.label, list(task.problem_patterns))
        controls = ControlFilter()
        tail, last_emit = "", 0.0
        self._event("task_started", task_id=task.id, label=task.label, log_path=str(log_path))
        with log_path.open("wb") as log:
            decoder = codecs.getincrementaldecoder(task.encoding)(errors="replace")
            def output(chunk: bytes):
                nonlocal tail, last_emit
                log.write(chunk)
                text = decoder.decode(chunk)
                added = matcher.feed(text)
                tail = (tail + controls.feed(text))[-TAIL_LIMIT:]
                if added:
                    self._event("problems", task_id=task.id, problems=added)
                if time.monotonic() - last_emit > .12:
                    last_emit = time.monotonic()
                    self._event("output", task_id=task.id, tail=tail)
            if self.executor is not None:
                code = self.executor.execute(task, self.id, output, self.cancelled)
            else:
                env = dict(build_environment(), PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
                env.update(task.env)
                options = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {"start_new_session": True}
                with self._lock:
                    if self.cancelled.is_set():
                        self._event("task_finished", task_id=task.id, exit_code=-1, log_path=str(log_path))
                        return -1
                    self._process = subprocess.Popen(task.argv, cwd=task.cwd, env=env, stdin=subprocess.DEVNULL,
                                                     stdout=subprocess.PIPE, stderr=subprocess.STDOUT, **options)
                    process = self._process
                while True:
                    chunk = process.stdout.read1(16384)
                    if not chunk:
                        break
                    output(chunk)
                code = process.wait()
                process.stdout.close()
                with self._lock:
                    self._process = None
            final = decoder.decode(b"", final=True)
            added = matcher.feed(final, final=True)
            tail = (tail + controls.feed(final))[-TAIL_LIMIT:]
            if added:
                self._event("problems", task_id=task.id, problems=added)
            self._event("output", task_id=task.id, tail=tail)
            self._event("task_finished", task_id=task.id, exit_code=code, log_path=str(log_path))
            return code
