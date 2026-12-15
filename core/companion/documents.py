"""Revision-checked edits of the real schedule.md, preserving unrelated task text."""
import hashlib
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import RLock

from core.project.schedule_edit import heading_spans
from core.project.schedule_parser import parse_schedule_lines
from .accounts import AccountError
from .projects import contains, task_entries, root_task_id

MAX_DOCUMENT = 4 * 1024 * 1024


def checked_path(value):
    if (not isinstance(value, list) or len(value) > 3
            or any(type(i) is not int or i < 0 or i > 1_000_000 for i in value)):
        raise ValueError('任务路径不正确')
    return tuple(value)


class ScheduleDocuments:
    def __init__(self, renderer=None):
        self.renderer = renderer
        self._lock = RLock()

    def _load(self, project):
        if not contains(project, '.worknode/schedule.md'):
            raise ValueError('任务文件不在共享项目内')
        path = project / '.worknode' / 'schedule.md'
        data = path.read_bytes() if path.exists() else b''
        if len(data) > MAX_DOCUMENT:
            raise ValueError('任务文件超过 4 MB，请先在电脑端拆分')
        return path, data, data.decode('utf-8-sig'), hashlib.sha256(data).hexdigest()

    def handle(self, project, value, **_context):
        with self._lock:
            op = value.get('op', 'read')
            selected = checked_path(value.get('path', []))
            if op == 'save':
                self._save(project, selected, value.get('revision'), value.get('source'))
            elif op != 'read':
                raise ValueError('未知文档操作')
            return self.read(project, selected, value.get('revision') if op == 'read' else None)

    def read(self, project, selected=(), revision=None):
        _path, _data, text, current = self._load(project)
        spans = heading_spans(text)
        if selected not in spans:
            raise AccountError(409, '所选任务已变化，请重新选择任务')
        if current == revision:
            return dict(revision=current, unchanged=True)
        lines = text.splitlines(keepends=True)
        start, end, _level = spans[selected]
        source = ''.join(lines[start:end])
        root = parse_schedule_lines(text.splitlines(keepends=True))
        tasks = [row for row, _context in task_entries(root)]
        row = next((r for r in tasks if tuple(r['path']) == selected), None)
        result = dict(revision=current, path=list(selected), source=source, tasks=tasks,
                      title=row['title'] if row else project.name,
                      task_id=row['id'] if row else root_task_id(text))
        if self.renderer:
            result['html'] = self.renderer(project, source, text)
        return result

    def _save(self, project, selected, revision, source):
        path, data, text, current = self._load(project)
        if not isinstance(revision, str) or revision != current:
            raise AccountError(409, 'schedule.md 已被电脑或其他手机修改，草稿已保留，请同步后再保存')
        if not isinstance(source, str) or '\x00' in source or len(source.encode('utf-8')) > MAX_DOCUMENT:
            raise ValueError('任务内容无效或超过 4 MB')
        spans = heading_spans(text)
        if selected not in spans:
            raise AccountError(409, '所选任务已变化，请重新选择任务')
        start, end, level = spans[selected]
        source = source.replace('\r\n', '\n')
        if selected:
            new_spans = heading_spans(source)
            headings = [span for key, span in new_spans.items() if key]
            if (not headings or min(span[0] for span in headings) != 0
                    or sum(span[2] <= level for span in headings) != 1
                    or new_spans.get((0,), (None, None, None))[2] != level):
                raise ValueError('当前任务须保留同级标题；新增内容和插件请放在这个任务内部')
        newline = '\r\n' if '\r\n' in text else '\n'
        if source and not source.endswith('\n'):
            source += '\n'
        source = source.replace('\n', newline)
        lines = text.splitlines(keepends=True)
        updated = ''.join(lines[:start]) + source + ''.join(lines[end:])
        encoded = (b'\xef\xbb\xbf' if data.startswith(b'\xef\xbb\xbf') else b'') + updated.encode('utf-8')
        if len(encoded) > MAX_DOCUMENT:
            raise ValueError('任务文件超过 4 MB')
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = None
        try:
            with NamedTemporaryFile(dir=path.parent, prefix='.schedule-', suffix='.tmp', delete=False) as stream:
                temporary = Path(stream.name)
                stream.write(encoded)
            # Recheck after preparing the new file; never replace a changed revision.
            latest = path.read_bytes() if path.exists() else b''
            if hashlib.sha256(latest).hexdigest() != revision:
                raise AccountError(409, 'schedule.md 已变化，未覆盖现有内容')
            os.replace(temporary, path)
        finally:
            if temporary:
                temporary.unlink(missing_ok=True)
