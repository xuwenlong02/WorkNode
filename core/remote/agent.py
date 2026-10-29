"""Standalone stdlib-only agent. JSON-lines on stdio, protocol version 1.

The launcher may send this file as source to an existing Python interpreter.
All stdout belongs to the protocol. Child output is polled from disk, never
allowed to fill the protocol pipe. EOF closes the agent's child processes.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import uuid

PROTOCOL = 1


class Agent:
    def __init__(self, root):
        self.root = Path(root).expanduser().resolve(strict=True)
        if not self.root.is_dir():
            raise ValueError("root must be an existing directory")
        self.jobs = {}
        self.terminals = {}

    def path(self, value):
        path = Path(value)
        path = (self.root / path).resolve() if not path.is_absolute() else path.resolve()
        if not path.is_relative_to(self.root):
            raise ValueError("Resource is outside the connected workspace")
        return path

    @staticmethod
    def revision(data):
        return hashlib.sha256(data).hexdigest()

    def dispatch(self, method, params):
        if method == "hello":
            return dict(protocol=PROTOCOL, instance_id=getattr(self, "instance_id", ""),
                        root=str(self.root), platform=sys.platform, case_sensitive=os.name != "nt",
                        capabilities=["files", "tasks"] + (["pty"] if os.name == "posix" else []))
        if method == "files.list":
            path = self.path(params.get("path", "."))
            entries = []
            for entry in sorted(path.iterdir(), key=lambda p: (not p.is_dir(), p.name.casefold())):
                # Do not expose links that escape the root.
                if not entry.resolve().is_relative_to(self.root):
                    continue
                entries.append(dict(name=entry.name, path=str(entry), directory=entry.is_dir()))
                if len(entries) >= 5000:
                    break
            return entries
        if method == "files.read":
            path = self.path(params["path"])
            if path.stat().st_size > 8 * 1024 * 1024:
                raise ValueError("Editor file limit is 8 MiB")
            data = path.read_bytes()
            return dict(data=base64.b64encode(data).decode(), revision=self.revision(data))
        if method == "files.write":
            path = self.path(params["path"])
            data = base64.b64decode(params["data"], validate=True)
            if len(data) > 8 * 1024 * 1024:
                raise ValueError("Editor file limit is 8 MiB")
            expected = params["expected_revision"]
            actual = self.revision(path.read_bytes()) if path.exists() else "missing"
            if actual != expected:
                raise ValueError("SAVE_CONFLICT: remote file changed")
            mode = path.stat().st_mode if path.exists() else None
            fd, name = tempfile.mkstemp(prefix=".worknode-save-", dir=path.parent)
            try:
                with os.fdopen(fd, "wb") as stream:
                    stream.write(data)
                    stream.flush()
                    os.fsync(stream.fileno())
                if mode is not None:
                    os.chmod(name, mode)
                actual = self.revision(path.read_bytes()) if path.exists() else "missing"
                if actual != expected:
                    raise ValueError("SAVE_CONFLICT: remote file changed during save")
                os.replace(name, path)
            finally:
                if os.path.exists(name):
                    os.unlink(name)
            return dict(revision=self.revision(data))
        if method == "tasks.start":
            job_id = params["run_id"]
            if job_id in self.jobs:
                # A retry cannot silently execute an existing job twice.
                raise ValueError("Duplicate job id")
            cwd = self.path(params.get("cwd", "."))
            argv = params["argv"]
            if not isinstance(argv, list) or not argv or not all(isinstance(x, str) for x in argv):
                raise ValueError("argv must be a nonempty string array")
            env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
            env.update(params.get("env", {}))
            log = tempfile.TemporaryFile()
            try:
                process = subprocess.Popen(argv, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                                           stdout=log, stderr=subprocess.STDOUT, start_new_session=os.name == "posix")
            except Exception:
                log.close()
                raise
            self.jobs[job_id] = (process, log)
            return dict(pid=process.pid)
        if method == "tasks.poll":
            process, log = self.jobs[params["run_id"]]
            offset = max(0, int(params.get("offset", 0)))
            data = os.pread(log.fileno(), 65536, offset) if hasattr(os, "pread") else self._read_at(log, offset)
            return dict(data=base64.b64encode(data).decode(), offset=offset + len(data), exit_code=process.poll())
        if method == "tasks.stop":
            process, _ = self.jobs[params["run_id"]]
            self.terminate(process)
            return True
        if method == "tasks.release":
            process, log = self.jobs.pop(params["run_id"])
            self.terminate(process)
            log.close()
            return True
        if method == "pty.open":
            if os.name != "posix":
                raise ValueError("PTY requires a POSIX WSL/SSH agent")
            import pty
            import fcntl
            import termios
            master, slave = pty.openpty()
            shell = os.environ.get("SHELL") or "/bin/sh"
            def prepare_terminal():
                os.setsid()
                fcntl.ioctl(slave, termios.TIOCSCTTY, 0)
            try:
                process = subprocess.Popen([shell, "-l"], cwd=self.path(params.get("cwd", ".")),
                                           stdin=slave, stdout=slave, stderr=slave,
                                           env=dict(os.environ, TERM="xterm-256color"), preexec_fn=prepare_terminal)
            except Exception:
                os.close(master)
                raise
            finally:
                os.close(slave)
            key = uuid.uuid4().hex
            os.set_blocking(master, False)
            self.terminals[key] = (process, master)
            return dict(id=key)
        if method.startswith("pty."):
            process, master = self.terminals[params["id"]]
            if method == "pty.read":
                try:
                    data = os.read(master, 65536)
                except (BlockingIOError, OSError):
                    data = b""
                return dict(data=base64.b64encode(data).decode(), exit_code=process.poll())
            if method == "pty.write":
                data = base64.b64decode(params["data"], validate=True)
                if len(data) > 65536:
                    raise ValueError("PTY input chunk is too large")
                try:
                    return os.write(master, data)
                except BlockingIOError:
                    return 0
            if method == "pty.resize":
                import fcntl
                import struct
                import termios
                rows, cols = max(1, min(1000, params["rows"])), max(1, min(1000, params["cols"]))
                fcntl.ioctl(master, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))
                return True
            if method == "pty.close":
                self.terminals.pop(params["id"])
                self.terminate(process)
                os.close(master)
                return True
        raise ValueError(f"Unsupported method: {method}")

    @staticmethod
    def _read_at(stream, offset):
        stream.seek(offset)
        return stream.read(65536)

    @staticmethod
    def terminate(process):
        if process.poll() is None:
            try:
                if os.name == "posix":
                    os.killpg(process.pid, signal.SIGKILL)
                else:
                    process.kill()
                process.wait(timeout=3)
            except (ProcessLookupError, subprocess.TimeoutExpired):
                pass

    def close(self):
        for process, log in self.jobs.values():
            self.terminate(process)
            log.close()
        for process, master in self.terminals.values():
            self.terminate(process)
            os.close(master)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True)
    args = parser.parse_args()
    agent = Agent(args.root)
    agent.instance_id = uuid.uuid4().hex
    try:
        for line in sys.stdin:
            request = {}
            try:
                request = json.loads(line)
                result = agent.dispatch(request["method"], request.get("params", {}))
                reply = dict(id=request["id"], result=result)
            except Exception as exc:
                reply = dict(id=request.get("id"), error=str(exc))
            print(json.dumps(reply, ensure_ascii=True), flush=True)
    finally:
        agent.close()


if __name__ == "__main__":
    main()
