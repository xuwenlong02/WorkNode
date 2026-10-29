"""Probe an installed OpenCode server in isolated storage, without model requests."""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
import secrets
import shutil
import subprocess
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def executable(value: str | None) -> str:
    if value:
        path = Path(value).expanduser().resolve()
    elif os.name == "nt":
        # npm's PowerShell shim cannot be launched with shell=False.
        path = Path(os.environ.get("APPDATA", "")) / "npm/node_modules/opencode-ai/bin/opencode.exe"
        if not path.is_file():
            path = Path(shutil.which("opencode.exe") or "")
    else:
        path = Path(shutil.which("opencode") or "")
    if not path.is_file():
        raise RuntimeError("OpenCode executable not found; pass --executable with its native path")
    return str(path)


def isolated_environment(root: Path) -> dict[str, str]:
    env = {key: value for key, value in os.environ.items()
           if not key.upper().startswith("OPENCODE_")
           and not any(part in key.upper() for part in ("TOKEN", "SECRET", "API_KEY", "PASSWORD", "AUTH"))}
    for key, folder in (("XDG_CONFIG_HOME", "config"), ("XDG_DATA_HOME", "data"),
                        ("XDG_CACHE_HOME", "cache"), ("XDG_STATE_HOME", "state"),
                        ("OPENCODE_CONFIG_DIR", "extra")):
        path = root / folder
        path.mkdir()
        env[key] = str(path)
    env["OPENCODE_CONFIG_CONTENT"] = json.dumps({
        "autoupdate": False, "share": "disabled", "plugin": [], "mcp": {}, "enabled_providers": [],
    })
    return env


class Server:
    def __init__(self, url: str, password: str, project: Path):
        self.url = url
        self.headers = {"Authorization": "Basic " + base64.b64encode(("opencode:" + password).encode()).decode()}
        self.query = "?" + urllib.parse.urlencode({"directory": str(project)})
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def request(self, path: str, method: str = "GET", body=None):
        headers = {**self.headers, "Content-Type": "application/json"}
        data = json.dumps(body).encode() if body is not None else None
        request = urllib.request.Request(self.url + path, data=data, headers=headers, method=method)
        with self.opener.open(request, timeout=10) as response:
            raw = response.read()
            return json.loads(raw) if raw else None

    def stream(self):
        request = urllib.request.Request(self.url + "/event" + self.query, headers=self.headers)
        return self.opener.open(request, timeout=10)


@contextmanager
def owned_server(binary: str, env: dict, project: Path, log_path: Path):
    password = secrets.token_urlsafe(24)
    child_env = {**env, "OPENCODE_SERVER_PASSWORD": password, "OPENCODE_SERVER_USERNAME": "opencode"}
    with log_path.open("wb") as log:
        process = subprocess.Popen([binary, "serve", "--hostname", "127.0.0.1", "--port", "0"],
                                   cwd=project, env=child_env, stdout=log, stderr=log,
                                   creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
        try:
            deadline = time.monotonic() + 25
            server = None
            while time.monotonic() < deadline and process.poll() is None:
                match = re.search(r"opencode server listening on (http://127\.0\.0\.1:\d+)",
                                  log_path.read_text(encoding="utf-8", errors="replace"))
                if match:
                    candidate = Server(match[1], password, project)
                    try:
                        if candidate.request("/global/health").get("healthy"):
                            server = candidate
                            break
                    except (OSError, urllib.error.URLError):
                        pass
                time.sleep(.1)
            if server is None:
                raise RuntimeError("Isolated OpenCode server did not become healthy within 25 seconds")
            yield server
        finally:
            if process.poll() is None:
                process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)


def event_until(stream, kind: str) -> dict:
    data = []
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        raw = stream.readline()
        if not raw:
            break
        line = raw.decode("utf-8").rstrip("\r\n")
        if line.startswith("data:"):
            data.append(line[5:].lstrip(" "))
        elif not line and data:
            event = json.loads("\n".join(data))
            data = []
            if event.get("type") == kind:
                return event
    raise RuntimeError("SSE did not deliver " + kind)


def verify(binary: str, output: Path, expected_version: str) -> dict:
    output.mkdir(parents=True, exist_ok=True)
    checks = []
    with tempfile.TemporaryDirectory(prefix="worknode-opencode-contract-") as folder:
        root = Path(folder)
        project = root / "project"
        project.mkdir()
        (project / ".git").mkdir()  # Stop upward project-config discovery at this empty probe project.
        env = isolated_environment(root)
        with owned_server(binary, env, project, root / "first.log") as first:
            health = first.request("/global/health")
            if health.get("version") != expected_version:
                raise RuntimeError(f"Expected {expected_version}, found {health.get('version')}; review its schema first")
            checks.append("Windows/native server startup and health" if os.name == "nt" else "Native server startup and health")
            spec = first.request("/doc")
            assert spec["openapi"] == "3.1.0"
            paths = spec["paths"]
            permission = paths["/permission/{requestID}/reply"]["post"]
            permission_body = permission["requestBody"]["content"]["application/json"]["schema"]
            assert permission_body["properties"]["reply"]["enum"] == ["once", "always", "reject"]
            assert paths["/session/{sessionID}/permissions/{permissionID}"]["post"]["deprecated"]
            assert "/question/{requestID}/reply" in paths and "/session/{sessionID}/todo" in paths
            schemas = spec["components"]["schemas"]
            assert schemas["EventTodoUpdated"]["properties"]["type"]["enum"] == ["todo.updated"]
            checks.append("Pinned OpenAPI permission, question and todo contracts")
            with first.stream() as stream:
                event_until(stream, "server.connected")
                session = first.request("/session" + first.query, "POST", {"title": "WorkNode contract probe"})
                created = event_until(stream, "session.created")
                assert created["properties"]["info"]["id"] == session["id"]
            checks.append("SSE connected and session.created delivery")
            sid = session["id"]
            path = "/session/" + sid
            renamed = first.request(path + first.query, "PATCH", {"title": "WorkNode renamed probe"})
            assert renamed["title"] == "WorkNode renamed probe"
            assert first.request(path + "/message" + first.query) == []
            assert first.request(path + "/todo" + first.query) == []
            assert first.request(path + "/diff" + first.query) == []
            checks.append("Session CRUD, empty history, todo and diff")
            with owned_server(binary, env, project, root / "second.log") as second:
                assert second.url != first.url
                assert second.request(path + second.query)["id"] == sid
                assert second.request(path + "/abort" + second.query, "POST") is True
                assert first.request("/global/health")["healthy"]
                fork = second.request(path + "/fork" + second.query, "POST", {})
                assert fork["id"] != sid
                second.request("/session/" + fork["id"] + second.query, "DELETE")
                checks.append("Two concurrent native servers, shared isolated storage, empty fork and idle abort")
        with owned_server(binary, env, project, root / "restart.log") as restarted:
            assert restarted.request(path + restarted.query)["title"] == "WorkNode renamed probe"
            restarted.request(path + restarted.query, "DELETE")
            checks.append("Session persistence across owned server restart")
        checks.append("All three owned processes exited through context cleanup")
        canonical = json.dumps(spec, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        (output / "openapi.json").write_text(canonical, encoding="utf-8")
        report = {"version": health["version"], "platform": os.name,
                  "schema_sha256": hashlib.sha256(canonical.encode()).hexdigest(), "checks": checks,
                  "model_requests": 0,
                  "not_verified": ["Gateway authentication and provider usage", "Live model/tool/question/permission execution",
                                   "Long-running stability and performance", "WorkNode UI integration"]}
        (output / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--executable")
    parser.add_argument("--expected-version", default="1.18.18")
    parser.add_argument("--output", type=Path, default=ROOT / ".worknode/tmp/opencode-contract")
    args = parser.parse_args()
    print(json.dumps(verify(executable(args.executable), args.output.resolve(), args.expected_version),
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
