"""Opt-in WSL end-to-end smoke test. Uses a temporary workspace only.

WSL: python scripts/verify_remote_agent.py --wsl Ubuntu-24.04
"""
from __future__ import annotations
import argparse
import base64
import json
from pathlib import Path
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.remote.client import RemoteConfig, AgentClient, RemoteExecutor
from core.execution.tasks import TaskRun, TaskSpec
from core.documents.working_copy import SaveConflict


def verify(config, local_workspace):
    client = AgentClient(config.argv(), environment_id=config.environment_id)
    checks = []
    try:
        assert client.hello["protocol"] == 1
        checks.append("handshake")
        uri = client.uri(client.hello["root"] + "/agent-smoke-unicode.txt")
        value = "中文 WorkNode\r\n".encode()
        saved = client.write(uri, value, "missing")
        assert client.read(uri) == (value, saved)
        try:
            client.write(uri, b"stale", "missing")
        except SaveConflict:
            checks.append("save-conflict")
        else:
            raise AssertionError("stale write unexpectedly succeeded")
        checks.append("unicode-files")
        task = TaskSpec("smoke", "smoke", ("python3", "-c", "print('agent 中文');raise SystemExit(7)"), client.uri(client.hello["root"]))
        events = []
        executor = RemoteExecutor(client, local_workspace)
        run = TaskRun(local_workspace, [task], events.append, executor)
        run.start()
        assert run.done.wait(15), "task timed out"
        assert run.exit_code == 7 and run.state == "failed", (run.state, run.exit_code)
        assert "agent 中文" in [e["tail"] for e in events if e["kind"] == "output"][-1]
        checks.append("process-exit-output")
        if "pty" in client.hello["capabilities"]:
            pty = client.call("pty.open", cwd=client.hello["root"])["id"]
            try:
                client.call("pty.resize", id=pty, rows=30, cols=100)
                # Split the echoed input's token so only actual command output matches.
                command = "printf 'worknode_%s_中文\\n' PTY_OK\n"
                client.call("pty.write", id=pty, data=base64.b64encode(command.encode()).decode())
                output = b""
                deadline = time.monotonic() + 8
                while time.monotonic() < deadline:
                    chunk = client.call("pty.read", id=pty)
                    output += base64.b64decode(chunk["data"])
                    if "worknode_PTY_OK_中文" in output.decode("utf-8", "replace"):
                        break
                    time.sleep(.06)
                assert "worknode_PTY_OK_中文" in output.decode("utf-8", "replace"), output[-2000:]
                checks.append("pty-unicode-resize")
            finally:
                client.call("pty.close", id=pty)
        return dict(transport=config.kind, target=config.target, protocol=client.hello["protocol"],
                    platform=client.hello["platform"], checks=checks)
    finally:
        client.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--wsl", required=True, help="installed WSL distribution; never selects one automatically")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="worknode-agent-smoke-") as directory:
        path = Path(directory).as_posix()
        remote = "/mnt/" + path[0].lower() + path[2:] if len(path) > 1 and path[1] == ":" else path
        result = verify(RemoteConfig("wsl", args.wsl, remote), directory)
        print(json.dumps(result, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()
