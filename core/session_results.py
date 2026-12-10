"""Project-local, append-only task and conclusion journals, one per AI session."""
import hashlib
import threading
import uuid
from datetime import datetime
from pathlib import Path

_lock = threading.RLock()


def result_path(root, session_id):
    # Session IDs come from providers; never treat them as filesystem paths.
    name = str(session_id)
    if not name or any(c not in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_' for c in name) or len(name) > 160:
        name = hashlib.sha256(name.encode('utf-8')).hexdigest()
    return Path(root) / '.worknode' / 'results' / (name + '.md')


def append_result(root, session_id, run_id, *, task, conclusion, title='', status='', role='', error='', changes=''):
    """Atomically append one run; duplicate completion notifications are harmless."""
    if not root or not session_id or not run_id:
        return None
    path = result_path(root, session_id)
    marker = '<!-- run:' + hashlib.sha256(str(run_id).encode('utf-8')).hexdigest() + ' -->'
    with _lock:
        previous = path.read_text(encoding='utf-8') if path.exists() else (
            f'# AI 会话任务与结论\n\n会话：{session_id}\n')
        if marker in previous:
            return path
        entry = (f'\n---\n\n{marker}\n## {title or "AI 任务"}\n\n'
                 f'时间：{datetime.now().astimezone().isoformat(timespec="seconds")}\n\n'
                 f'状态：{status}；会话角色：{role or "独立"}\n\n'
                 f'### 任务\n\n{task}\n\n{changes}\n\n### 结论\n\n{conclusion.strip() or "（没有完整结论）"}\n')
        if error:
            entry += f'\n### 错误\n\n{error}\n'
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_name(path.name + '.' + uuid.uuid4().hex + '.tmp')
        try:
            temporary.write_text(previous + entry, encoding='utf-8')
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)
    return path
