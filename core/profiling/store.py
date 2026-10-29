"""Project-owned raw traces and atomic session metadata."""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import uuid

from .models import ProfilingError, OperationCancelled

MAX_TRACE_BYTES = 1024 * 1024 * 1024


def atomic_json(path, value):
    path = Path(path)
    temporary = path.with_name(path.name + '.' + uuid.uuid4().hex + '.tmp')
    try:
        with temporary.open('x', encoding='utf-8', newline='\n') as stream:
            json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def file_digest(path, cancel=None):
    digest = hashlib.sha256()
    size = 0
    with Path(path).open('rb') as stream:
        while chunk := stream.read(1024 * 1024):
            if cancel and cancel.is_set():
                raise OperationCancelled('已取消')
            size += len(chunk)
            if size > MAX_TRACE_BYTES:
                raise ProfilingError('原始记录超过 1 GiB 上限')
            digest.update(chunk)
    if not size:
        raise ProfilingError('记录文件为空，设备没有产生采样数据')
    return digest.hexdigest(), size


class ArtifactStore:
    def __init__(self, workspace):
        self.workspace = Path(workspace).resolve()
        if not self.workspace.is_dir():
            raise ProfilingError('请选择存在的项目目录')
        self.root = self.workspace / '.worknode' / 'profiler'

    def directory(self, session_id):
        if not re.fullmatch('[0-9a-f]{32}', session_id):
            raise ProfilingError('记录 ID 无效')
        directory = self.root / session_id
        if not directory.resolve().is_relative_to(self.workspace):
            raise ProfilingError('记录路径越过项目目录')
        return directory

    def create(self, **metadata):
        session_id = uuid.uuid4().hex
        directory = self.directory(session_id)
        directory.mkdir(parents=True, exist_ok=False)
        value = dict(version=1, id=session_id, created_at=datetime.now(timezone.utc).isoformat(),
                     status='preparing', commands=[], warnings=[], **metadata)
        atomic_json(directory / 'session.json', value)
        return value

    def read(self, session_id):
        path = self.directory(session_id) / 'session.json'
        if not path.resolve().is_relative_to(self.directory(session_id).resolve()):
            raise ProfilingError('记录元数据路径越界')
        if path.stat().st_size > 1024 * 1024:
            raise ProfilingError('记录元数据超过上限')
        value = json.loads(path.read_text(encoding='utf-8'))
        if value.get('id') != session_id or value.get('version') != 1:
            raise ProfilingError('记录元数据无效')
        for field in ('summary', 'comparison'):
            name = value.get(field + '_file')
            if name:
                content = self.file(session_id, name)
                if content.stat().st_size > 8 * 1024 * 1024:
                    raise ProfilingError('分析摘要超过 8 MiB 上限')
                data = json.loads(content.read_text(encoding='utf8'))
                if not isinstance(data, dict):
                    raise ProfilingError('分析摘要结构无效')
                value[field] = data
        return value

    def update(self, session_id, **changes):
        value = self.read(session_id)
        value.update(changes)
        for field in ('summary', 'comparison'):
            data = value.pop(field, None)
            if data is not None:
                name = field + '.json'
                if field in changes or not value.get(field + '_file'):
                    if len(json.dumps(data, ensure_ascii=False).encode('utf8')) > 8 * 1024 * 1024:
                        raise ProfilingError('分析摘要超过 8 MiB 上限')
                    atomic_json(self.directory(session_id) / name, data)
                value[field + '_file'] = name
        atomic_json(self.directory(session_id) / 'session.json', value)
        return self.read(session_id)

    def list(self, limit=200):
        if not self.root.is_dir():
            return []
        values = []
        # Ignore unrelated files and bound metadata reads, including a damaged directory.
        candidates = sorted((p for p in self.root.iterdir() if re.fullmatch('[0-9a-f]{32}', p.name)),
                            key=lambda p: p.stat().st_mtime, reverse=True)[:max(1, min(limit, 500))]
        for directory in candidates:
            try:
                values.append(self.read(directory.name))
            except (OSError, ValueError, ProfilingError):
                continue
        return values

    def ingest(self, session_id, source, cancel=None):
        source = Path(source).resolve()
        if not source.is_file() or source.stat().st_size > MAX_TRACE_BYTES:
            raise ProfilingError('请选择不超过 1 GiB 的本地记录文件')
        before = source.stat()
        with source.open('rb') as stream:
            sqlite_file = stream.read(16) == b'SQLite format 3\x00'
        wal = source.with_name(source.name + '-wal')
        if sqlite_file and wal.exists() and wal.stat().st_size:
            raise ProfilingError('数据库有活动 WAL，请先关闭写入或导出独立数据库后再导入')
        suffix = source.suffix.lower()
        if not re.fullmatch(r'\.[a-z0-9_-]{1,24}', suffix):
            suffix = '.trace'
        destination = self.directory(session_id) / ('raw' + suffix)
        temporary = destination.with_suffix(destination.suffix + '.part')
        digest, size = hashlib.sha256(), 0
        try:
            with source.open('rb') as incoming, temporary.open('xb') as outgoing:
                while chunk := incoming.read(1024 * 1024):
                    if cancel and cancel.is_set():
                        raise OperationCancelled('已取消导入')
                    size += len(chunk)
                    if size > MAX_TRACE_BYTES:
                        raise ProfilingError('原始记录超过 1 GiB 上限')
                    digest.update(chunk)
                    outgoing.write(chunk)
            if not size:
                raise ProfilingError('不能导入空文件')
            after = source.stat()
            if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
                raise ProfilingError('原始记录在导入期间发生变化，请重试')
            os.replace(temporary, destination)
        finally:
            temporary.unlink(missing_ok=True)
        self.update(session_id, raw_file=destination.name, sha256=digest.hexdigest(), size=size)
        return destination

    def file(self, session_id, name):
        if not isinstance(name, str) or Path(name).name != name or name in ('', '.', '..'):
            raise ProfilingError('记录文件路径无效')
        directory = self.directory(session_id)
        path = directory / name
        if not path.resolve().is_relative_to(directory.resolve()):
            raise ProfilingError('记录文件越界')
        return path
