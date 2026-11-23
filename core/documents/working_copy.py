"""Text buffers own a version independently of the revision currently on disk."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import os
from pathlib import Path
import stat
import tempfile
from urllib.parse import urlsplit
from urllib.request import url2pathname


class SaveConflict(OSError):
    """The resource changed since this working copy was read/saved."""


def document_uri(path: str) -> str:
    if "://" in path:
        return path
    return Path(os.path.normcase(os.path.realpath(path))).as_uri()


def local_path(uri: str) -> str:
    parts = urlsplit(uri)
    if parts.scheme != "file":
        raise ValueError("This resource requires its remote file provider")
    path = url2pathname(parts.path)
    return f"//{parts.netloc}{path}" if parts.netloc else path


def revision(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_revision(path: str) -> tuple[bytes, str]:
    try:
        data = Path(path).read_bytes()
    except FileNotFoundError:
        return b"", "missing"
    return data, revision(data)


def atomic_write(path: str, data: bytes, expected: str) -> str:
    """Check immediately before replacement; preserve permissions and original on failure.

    Cooperative writers get conflict detection. An unrelated process can still race
    the final OS replace; no portable filesystem compare-and-swap exists.
    """
    path = os.path.realpath(path)
    _, actual = read_revision(path)
    if actual != expected:
        raise SaveConflict(f"File changed outside the editor: {path}")
    mode = stat.S_IMODE(os.stat(path).st_mode) if actual != "missing" else None
    fd, tmp = tempfile.mkstemp(prefix=".worknode-save-", dir=os.path.dirname(path))
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        if mode is not None:
            os.chmod(tmp, mode)
        if read_revision(path)[1] != expected:
            raise SaveConflict(f"File changed during save: {path}")
        _replace_with_retry(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
    return revision(data)


def _replace_with_retry(tmp: str, path: str, *, attempts: int = 3, delay: float = 0.25) -> None:
    """``os.replace`` 带有界重试：Windows 上目标被杀毒/索引器/同步盘**瞬时**占用时
    报 WinError 5（拒绝访问），短退避重试即可自愈；长持锁（如 Word 打开中）重试
    耗尽后照常上抛，由调用方提示用户关闭占用方。"""
    import time
    for attempt in range(attempts):
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            if attempt == attempts - 1:
                raise
            time.sleep(delay)


@dataclass
class WorkingCopy:
    uri: str
    text: str
    baseline: str
    disk_revision: str
    version: int = 1
    encoding: str = "utf-8"
    eol: str = "\n"
    conflicted: bool = False

    @classmethod
    def from_bytes(cls, uri: str, data: bytes, disk_revision: str | None = None):
        encoding = "utf-8-sig" if data.startswith(b"\xef\xbb\xbf") else "utf-8"
        text = data.decode(encoding)
        eol = "\r\n" if "\r\n" in text else "\r" if "\r" in text else "\n"
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        return cls(uri, text, text, disk_revision or revision(data), encoding=encoding, eol=eol)

    @classmethod
    def open(cls, path: str):
        return cls.from_bytes(document_uri(path), Path(path).read_bytes())

    @property
    def dirty(self) -> bool:
        return self.text != self.baseline

    def edit(self, text: str) -> bool:
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        if text == self.text:
            return False
        self.text = text
        self.version += 1
        return True

    def encoded(self) -> bytes:
        return self.text.replace("\n", self.eol).encode(self.encoding)

    def accept_saved(self, text: str, disk_revision: str):
        # A newer edit while an asynchronous save was running must remain dirty.
        self.baseline = text
        self.disk_revision = disk_revision
        self.conflicted = False

    def save(self) -> str:
        text = self.text
        saved_revision = atomic_write(local_path(self.uri), self.encoded(), self.disk_revision)
        self.accept_saved(text, saved_revision)
        return saved_revision

    def reload_bytes(self, data: bytes, disk_revision: str | None = None):
        fresh = self.from_bytes(self.uri, data, disk_revision)
        self.edit(fresh.text)
        self.baseline, self.disk_revision = fresh.baseline, fresh.disk_revision
        self.encoding, self.eol, self.conflicted = fresh.encoding, fresh.eol, False
