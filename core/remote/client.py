from __future__ import annotations

import base64
import hashlib
from dataclasses import dataclass, replace
import json
import os
from pathlib import Path
import posixpath
import queue
import re
import shlex
import subprocess
import threading
from urllib.parse import quote, unquote, urlsplit
import uuid

from core.documents.working_copy import SaveConflict


@dataclass(frozen=True)
class RemoteConfig:
    kind: str
    target: str
    root: str
    python: str = "python3"

    @property
    def environment_id(self):
        value = json.dumps([self.kind, self.target, posixpath.normpath(self.root)], ensure_ascii=True)
        return hashlib.sha256(value.encode()).hexdigest()[:24]

    def argv(self):
        source = Path(__file__).with_name("agent.py").read_bytes()
        code = "exec(__import__('base64').b64decode('" + base64.b64encode(source).decode() + "'))"
        agent = [self.python, "-u", "-c", code, "--root", self.root]
        if self.kind == "wsl":
            if not self.target or self.target.startswith("-"):
                raise ValueError("请选择 WSL 发行版")
            return ["wsl.exe", "--distribution", self.target, "--exec"] + agent
        if self.kind == "ssh":
            if not re.fullmatch(r"[\w.@:-]+", self.target) or self.target.startswith("-"):
                raise ValueError("SSH 目标应为已配置的 Host 别名或 user@host")
            return ["ssh", "-T", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10", self.target, shlex.join(agent)]
        raise ValueError("只支持手动选择的 WSL / SSH 环境")


class AgentClient:
    def __init__(self, argv, timeout=15, environment_id=None):
        options = {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}
        self.process = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                        bufsize=0, **options)
        self.timeout = timeout
        self._lock = threading.Lock()
        self._replies = queue.Queue()
        self._stderr = bytearray()
        self.closed = False
        self.session = environment_id or uuid.uuid4().hex
        self._reader = threading.Thread(target=self._read, daemon=True)
        self._errors_reader = threading.Thread(target=self._read_errors, daemon=True)
        self._reader.start()
        self._errors_reader.start()
        try:
            self.hello = self.call("hello")
            if self.hello.get("protocol") != 1:
                raise ValueError("WorkNode Agent 协议版本不兼容")
        except Exception:
            self.close()
            raise

    def _read(self):
        reader = None
        try:
            # stdout is a raw pipe; use a buffered reader for line framing.
            import io
            reader = io.BufferedReader(self.process.stdout)
            while True:
                line = reader.readline(24 * 1024 * 1024)
                if not line:
                    break
                self._replies.put(json.loads(line))
        except Exception as exc:
            self._replies.put(exc)
        finally:
            if reader is not None:
                reader.close()
            self._replies.put(ConnectionError("远程 Agent 已断开"))

    def _read_errors(self):
        try:
            while True:
                data = self.process.stderr.read(4096)
                if not data:
                    break
                self._stderr.extend(data)
                del self._stderr[:-8192]
        finally:
            self.process.stderr.close()

    def call(self, method, **params):
        with self._lock:
            if self.closed:
                raise ConnectionError("远程环境已关闭")
            request_id = uuid.uuid4().hex
            payload = (json.dumps(dict(id=request_id, method=method, params=params)) + "\n").encode()
            try:
                view = memoryview(payload)
                while view:
                    written = self.process.stdin.write(view)
                    if not written:
                        raise ConnectionError("Agent stdin closed")
                    view = view[written:]
                self.process.stdin.flush()
                reply = self._replies.get(timeout=self.timeout)
            except (OSError, queue.Empty) as exc:
                self.closed = True
                self.process.kill()
                raise ConnectionError("Agent 请求失败/超时：" + self._stderr.decode("utf-8", "replace")) from exc
            if isinstance(reply, Exception):
                raise reply
            if reply.get("id") != request_id:
                self.closed = True
                self.process.kill()
                raise ConnectionError("Agent 响应与请求不匹配")
            if "error" in reply:
                if "SAVE_CONFLICT" in reply["error"]:
                    raise SaveConflict(reply["error"])
                raise ValueError(reply["error"])
            return reply["result"]

    def uri(self, path):
        path = path.replace("\\", "/")
        if not path.startswith("/"):
            path = "/" + path
        return "worknode-remote://" + self.session + quote(path, safe="/")

    def path(self, uri):
        parsed = urlsplit(uri)
        if parsed.scheme != "worknode-remote" or parsed.netloc != self.session:
            raise ValueError("文档不属于当前远程连接；请保留修改后重新连接")
        path = unquote(parsed.path)
        if self.hello.get("platform") == "win32" and re.match(r"^/[A-Za-z]:", path):
            path = path[1:]
        return path

    def read(self, uri):
        result = self.call("files.read", path=self.path(uri))
        return base64.b64decode(result["data"]), result["revision"]

    def write(self, uri, data, expected):
        return self.call("files.write", path=self.path(uri), data=base64.b64encode(data).decode(), expected_revision=expected)["revision"]

    def close(self):
        self.closed = True
        try:
            self.process.stdin.close()
            self.process.wait(timeout=4)
        except (OSError, subprocess.TimeoutExpired):
            self.process.kill()
            self.process.wait(timeout=3)
        for reader in (self._reader, self._errors_reader):
            if reader is not threading.current_thread():
                reader.join(timeout=1)


class RemoteExecutor:
    def __init__(self, client, local_workspace):
        self.client = client
        self.local_workspace = os.path.realpath(local_workspace)
        self._jobs = {}
        self._lock = threading.Lock()

    def map_tasks(self, tasks):
        root = self.client.hello["root"].replace("\\", "/")
        mapped = []
        for task in tasks:
            relative = os.path.relpath(task.cwd, self.local_workspace)
            if relative == ".." or relative.startswith(".." + os.sep):
                raise ValueError("远程任务 cwd 必须在项目内")
            cwd = (task.remote_cwd.replace("${workspaceFolder}", root) if task.remote_cwd
                   else posixpath.normpath(root + "/" + relative.replace("\\", "/")))
            if not cwd.startswith("/"):
                cwd = posixpath.normpath(root + "/" + cwd)
            def convert(value):
                # Only the workspace prefix is mapped; machine executables need a remote argv.
                return value.replace(self.local_workspace, root).replace(self.local_workspace.replace("\\", "/"), root)
            argv = tuple(convert(arg).replace("${workspaceFolder}", root) for arg in (task.remote_argv or task.argv))
            if re.match(r"^[A-Za-z]:", argv[0]):
                raise ValueError("远程任务 argv[0] 请使用远程解释器/命令，例如 python3、flutter")
            mapped.append(replace(task, cwd=self.client.uri(cwd), argv=argv,
                                  env={key: convert(value) for key, value in task.env.items()}))
        return mapped

    def execute(self, task, run_id, output, cancelled):
        key = run_id + "-" + uuid.uuid4().hex
        self.client.call("tasks.start", run_id=key, argv=list(task.argv), cwd=self.client.path(task.cwd), env=task.env)
        with self._lock:
            self._jobs[run_id] = key
        offset = 0
        try:
            while True:
                if cancelled.is_set():
                    self.client.call("tasks.stop", run_id=key)
                result = self.client.call("tasks.poll", run_id=key, offset=offset)
                data = base64.b64decode(result["data"])
                offset = result["offset"]
                if data:
                    output(data)
                elif result["exit_code"] is not None:
                    return result["exit_code"]
                if not data:
                    cancelled.wait(.12)
        finally:
            with self._lock:
                self._jobs.pop(run_id, None)
            if not self.client.closed:
                self.client.call("tasks.release", run_id=key)

    def cancel(self, run_id):
        with self._lock:
            key = self._jobs.get(run_id)
        if key and not self.client.closed:
            self.client.call("tasks.stop", run_id=key)

    def close(self):
        self.client.close()
