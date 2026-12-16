"""Bounded, in-memory inbox for phone requests. Only the desktop can approve."""
from dataclasses import dataclass, field
from threading import Lock
from copy import deepcopy

ACTIVE = frozenset({'pending', 'running'})
LIMIT = 100
PENDING_LIMIT = 10
LOG_LIMIT = 64_000
CONCLUSION_LIMIT = 32_000


@dataclass
class _Request:
    project_id: str
    prompt: str
    owner: str           # the account that submitted it
    state: str = 'pending'
    task_ids: tuple[str, ...] = ()
    context: str = ''
    run_options: dict = field(default_factory=dict)
    kind: str = 'task'
    action: dict = field(default_factory=dict)
    logs: str = ''
    conclusion: str = ''
    logs_truncated: bool = False
    conclusion_truncated: bool = False


class Requests:
    def __init__(self):
        self._items: dict[str, _Request] = {}
        self._lock = Lock()

    def submit(self, key: str, project: str, prompt: str, owner: str,
               task_ids=(), context_factory=None, run_options=None, kind='task', action=None) -> str:
        run_options = dict(run_options or {})
        with self._lock:
            existing = self._items.get(key)
            if existing:
                if ((existing.project_id, existing.prompt, existing.owner, existing.task_ids,
                     existing.run_options, existing.kind, existing.action) != (project, prompt, owner, task_ids, run_options, kind, action or {})):
                    raise ValueError('请求编号已被另一条任务使用')
                return existing.state
            if len(self._items) >= LIMIT or sum(r.state in ACTIVE for r in self._items.values()) >= PENDING_LIMIT:
                raise ValueError('手机任务收件箱已满，请在电脑处理，或重新开启连接')
            context = context_factory() if context_factory else ''
            self._items[key] = _Request(project, prompt, owner, task_ids=task_ids, context=context,
                                        run_options=run_options, kind=kind, action=deepcopy(action or {}))
            return 'pending'

    def pending(self) -> list[tuple[str, str, str, str]]:
        with self._lock:
            return [(k, r.project_id, '\n\n'.join(filter(None, (r.prompt, r.context))), r.owner)
                    for k, r in self._items.items() if r.state == 'pending']

    def output(self, key: str, text: str, subtype: str = '') -> None:
        with self._lock:
            item = self._items.get(key)
            if not item or item.state in ('pending', 'rejected') or not text:
                return
            # The UI emits stream fragments without line breaks; preserve their exact order.
            item.logs_truncated |= len(item.logs) + len(text) > LOG_LIMIT
            item.logs = (item.logs + text)[-LOG_LIMIT:]

    def conclude(self, key: str, text: str) -> None:
        with self._lock:
            item = self._items.get(key)
            if item and item.state not in ('pending', 'rejected'):
                item.conclusion = text[:CONCLUSION_LIMIT]
                item.conclusion_truncated = len(text) > CONCLUSION_LIMIT

    def detail(self, key: str, owner: str) -> dict | None:
        with self._lock:
            item = self._items.get(key)
            if item is None or item.owner != owner:
                return None
            return dict(id=key, project_id=item.project_id, state=item.state, prompt=item.prompt,
                        context=item.context, task_ids=list(item.task_ids), logs=item.logs,
                        conclusion=item.conclusion, logs_truncated=item.logs_truncated,
                        conclusion_truncated=item.conclusion_truncated,
                        run_options=dict(item.run_options), kind=item.kind, action=deepcopy(item.action))

    def transition(self, key: str, expected: str, state: str) -> bool:
        with self._lock:
            item = self._items.get(key)
            if not item or item.state != expected:
                return False
            item.state = state
            return True

    def snapshots(self, owner=None) -> list[dict]:
        """Newest first; a phone only ever sees what its own account submitted."""
        with self._lock:
            return [dict(id=k, project_id=r.project_id, state=r.state, prompt=r.prompt)
                    for k, r in reversed(self._items.items()) if owner is None or r.owner == owner]
