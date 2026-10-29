from __future__ import annotations

from dataclasses import dataclass, asdict
import os
import re

from core.documents.working_copy import document_uri
from core.terminal_output import strip_terminal_output
from core.execution.output import ControlFilter


@dataclass(frozen=True)
class Problem:
    uri: str
    line: int
    column: int
    severity: str
    message: str
    source: str
    code: str = ""
    version: int | None = None

    def as_dict(self):
        return asdict(self)


class ProblemMatcher:
    """Line-based compiler matchers; locations are always one-based.

    Keep incomplete lines across arbitrary process reads, including split ANSI
    sequences and UTF-8 (the caller supplies an incremental decoder).
    """
    _patterns = (
        re.compile(r"^(?P<file>.+?)\((?P<line>\d+)(?:,(?P<column>\d+))?\)\s*:\s*(?P<severity>fatal error|error|warning|note)\s*(?P<code>[\w-]+)?\s*:\s*(?P<message>.*)$", re.I),
        re.compile(r"^(?P<file>.+?):(?P<line>\d+)(?::(?P<column>\d+))?\s*:\s*(?P<severity>fatal error|error|warning|note|info)(?:\s+(?P<code>[\w-]+))?\s*:\s*(?P<message>.*)$", re.I),
        # TypeScript / ArkTS / hvigor often separate the code from the message.
        re.compile(r"^(?:>\s*hvigor\s+)?(?P<severity>error|warn|warning)\s*(?:File:\s*)?(?P<file>.+?):(?P<line>\d+):(?P<column>\d+)\s*(?P<message>.*)$", re.I),
        # flutter analyze / dart analyze's human-readable format.
        re.compile(r"^\s*(?P<severity>error|warning|info)\s+[•-]\s+(?P<message>.+?)\s+[•-]\s+(?P<file>.+?):(?P<line>\d+):(?P<column>\d+)(?:\s+[•-]\s+(?P<code>\S+))?\s*$", re.I),
    )

    def __init__(self, cwd: str, source: str, patterns: list[str] | None = None):
        self.cwd, self.source = cwd, source
        self.patterns = tuple(re.compile(p) for p in patterns) if patterns else self._patterns
        self.pending = ""
        self.problems: list[Problem] = []
        self._seen = set()
        self._python_location = None
        self._controls = ControlFilter()
        self.truncated = False

    def uri_for(self, path: str) -> str:
        path = path.strip().strip('"')
        if "://" in path:
            return path
        if "://" in self.cwd and not self.cwd.startswith("file://"):
            from posixpath import normpath
            from urllib.parse import urlsplit, urlunsplit, quote, unquote
            base = urlsplit(self.cwd)
            full = normpath(path if path.startswith("/") else base.path.rstrip("/") + "/" + path)
            return urlunsplit((base.scheme, base.netloc, quote(unquote(full), safe="/"), "", ""))
        return document_uri(path if os.path.isabs(path) else os.path.join(self.cwd, path))

    def feed(self, text: str, final: bool = False) -> list[Problem]:
        self.pending += self._controls.feed(text)
        lines = self.pending.split("\n")
        self.pending = "" if final else lines.pop()
        if final and self.pending:
            lines.append(self.pending)
        # A single giant non-line log must not grow memory indefinitely.
        self.pending = self.pending[-65536:]
        added = []
        for raw in lines:
            line = strip_terminal_output(raw).strip()
            py = re.match(r'^File "(.+)", line (\d+)', line)
            if py:
                self._python_location = (py[1], int(py[2]))
            problem = None
            for pattern in self.patterns:
                match = pattern.match(line)
                if not match:
                    continue
                data = match.groupdict()
                if not all(data.get(key) for key in ("file", "line", "message")):
                    continue
                severity = (data.get("severity") or "error").lower()
                severity = "error" if "error" in severity else "warning" if severity.startswith("warn") else "info"
                problem = Problem(self.uri_for(data["file"]), max(1, int(data["line"])),
                                  max(1, int(data.get("column") or 1)), severity,
                                  data["message"], self.source, data.get("code") or "")
                break
            if not problem and self._python_location and re.match(r"^[\w.]+(?:Error|Exception):", line):
                path, number = self._python_location
                problem = Problem(self.uri_for(path), number, 1, "error", line, self.source)
                self._python_location = None
            if problem and problem not in self._seen:
                if len(self.problems) >= 10000:
                    self.truncated = True
                    continue
                self._seen.add(problem)
                self.problems.append(problem)
                added.append(problem)
        return added


class DiagnosticStore:
    """Owner replacement clears stale builds; old document versions cannot publish."""
    def __init__(self):
        self.owners: dict[str, list[Problem]] = {}
        self.versions: dict[str, int] = {}

    def change_document(self, uri: str, version: int):
        self.versions[uri] = version
        for owner, problems in self.owners.items():
            self.owners[owner] = [p for p in problems if p.uri != uri or p.version in (None, version)]

    def replace(self, owner: str, problems: list[Problem]):
        self.owners[owner] = [p for p in problems if p.version is None or self.versions.get(p.uri, p.version) == p.version]

    def all(self) -> list[Problem]:
        return list(dict.fromkeys(p for group in self.owners.values() for p in group))
