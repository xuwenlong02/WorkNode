"""Read-only projection of projects explicitly shared by the desktop user."""
from pathlib import Path
from hashlib import sha256
from dataclasses import dataclass
from secrets import token_hex
from threading import Lock

from core.ai_module.last_run import read_last_run
from core.ai_module.run_tracker import get_run_tracker
from core.project.project_stats import ProjectStats, project_status
from core.project.schedule_parser import get_step_content_text, parse_schedule
from models.data_models import WorkStatus


def contains(project: Path, relative: str) -> bool:
    try:
        return (project / relative).resolve().is_relative_to(project)
    except (OSError, RuntimeError):
        return False


def valid_project(root: Path, path: Path) -> bool:
    try:
        return (path.resolve() == path and path.parent == root
                and contains(path, '.worknode/schedule.md')
                and (path / '.worknode/schedule.md').is_file()
                and not (path / '.worknode/.base_dir_project').exists())
    except (OSError, RuntimeError):
        return False


def _valid_self_project(path: Path) -> bool:
    """The host checkout can be shared before it has a plan, unlike a packaged install."""
    try:
        meta = path / '.worknode'
        return (path.resolve(strict=True) == path and (path / 'main.py').is_file()
                and (path / '.git').exists()  # directory in a checkout, file in a worktree
                and (not meta.exists() or meta.is_dir()))
    except (OSError, RuntimeError):
        return False


def candidates(workspace: str, *, self_project: Path | None = None) -> list[Path]:
    projects = []
    if workspace:
        try:
            root = Path(workspace).resolve(strict=True)
            projects = [p for p in root.iterdir() if p != self_project and valid_project(root, p)]
            projects.sort(key=lambda path: path.name.casefold())
        except (OSError, RuntimeError):
            pass
    if self_project is not None and _valid_self_project(self_project):
        projects.insert(0, self_project)
    return projects


@dataclass(frozen=True)
class _Plan:
    steps: list[dict]
    tasks: list[tuple[dict, str]]


_STEPS: dict[Path, tuple[tuple, _Plan]] = {}
_STEPS_LOCK = Lock()
TASK_LIMIT = 200
MAX_CONTEXT = 64_000


def _plan(path: Path):
    """Share one parsed plan between progress, task selection and prompt construction."""
    schedule = path / '.worknode' / 'schedule.md'
    if not contains(path, '.worknode/schedule.md'):
        return None
    try:
        stat = schedule.stat()
        stamp = (stat.st_mtime_ns, stat.st_size)
        with _STEPS_LOCK:
            cached = _STEPS.get(path)
        if cached and cached[0] == stamp:
            return cached[1]
        if stat.st_size > 4 * 1024 * 1024:
            return None
        root = parse_schedule(str(schedule))
        plan = _Plan([dict(title=s.title[:160], status=s.status.value) for s in root.children],
                     list(task_entries(root))) if root else _Plan([], [])
        with _STEPS_LOCK:
            _STEPS[path] = (stamp, plan)
        return plan
    except (OSError, ValueError):
        return None


def step_titles(path: Path) -> list[dict]:
    plan = _plan(path)
    return [dict(step) for step in plan.steps] if plan else []


def task_entries(root):
    def walk(step, parents):
        titles = (*parents, step.title)
        context = f"{' / '.join(titles)} [{step.status.value}]\n{get_step_content_text(step)}"
        identity = sha256((str(step.source_path) + context).encode('utf-8')).hexdigest()[:32]
        yield dict(id=identity, title=step.title[:160], status=step.status.value,
                   depth=len(parents), path=list(step.source_path)), context
        for child in step.children:
            yield from walk(child, titles)

    if root:
        for step in root.children:
            yield from walk(step, ())


def task_context(path: Path, selected: tuple[str, ...]) -> str:
    """Resolve selected identities against current content; never silently target a moved task."""
    if not selected:
        return ''
    text = (path / '.worknode' / 'schedule.md').read_text(encoding='utf-8-sig')
    if selected == (root_task_id(text),):
        if len(text) > MAX_CONTEXT:
            raise ValueError('项目文档过长，请选择一个具体任务后使用 AI 协助')
        return '【当前任务上下文】\n' + text
    plan = _plan(path)
    entries = plan.tasks if plan else []
    wanted = set(selected)
    if wanted - {row['id'] for row, _ in entries}:
        raise ValueError('任务树已变更，请刷新后重新选择任务')
    context = '\n\n'.join(body for row, body in entries if row['id'] in wanted)
    if len(context) > MAX_CONTEXT:
        raise ValueError('所选任务内容过多，请选择一个更具体的任务')
    return '【当前任务上下文】\n' + context


def root_task_id(text):
    return sha256(('root' + text.replace('\r\n', '\n')).encode('utf-8')).hexdigest()[:32]


def progress(paths) -> dict[Path, tuple[int, int]]:
    """(finished, total) top-level steps of each project, for the desktop's sharing picker."""
    result = {}
    for path in paths:
        steps = step_titles(path)
        result[path] = (sum(step['status'] == WorkStatus.COMPLETED.value for step in steps), len(steps))
    return result


class SharedProjects:
    def __init__(self, paths: list[Path], tracker=None, trusted_paths=()):
        self._paths = {token_hex(16): p for p in paths}
        self._trusted_paths = {Path(path).resolve() for path in trusted_paths}
        self._tracker = tracker if tracker is not None else get_run_tracker()

    def path(self, key: str) -> Path | None:
        path = self._paths.get(key)
        if path is None:
            return None
        if path.resolve() in self._trusted_paths:
            return path if _valid_self_project(path) else None
        return path if valid_project(path.parent, path) else None

    def snapshots(self) -> list[dict]:
        return [snapshot for key in self._paths if (snapshot := self.snapshot(key))]

    def snapshot(self, key: str) -> dict | None:
        path = self.path(key)
        return self._snapshot(key, path) if path else None

    def _snapshot(self, key: str, path: Path) -> dict:
        plan = _plan(path)
        steps = [dict(step) for step in plan.steps] if plan else []
        running = self._tracker.active_for(str(path))
        last = read_last_run(str(path)) if contains(path, '.worknode/last_run.json') else {}
        done = sum(step['status'] == WorkStatus.COMPLETED.value for step in steps)
        stats = ProjectStats(steps_done=done, steps_total=len(steps),
                             steps_blocked=sum(step['status'] == WorkStatus.BLOCKED.value for step in steps),
                             last_run_ok=last.get('ok'))
        tasks = [dict(row) for row, _ in plan.tasks] if plan else []
        return dict(id=key, name=path.name, status=project_status(stats, bool(running)),
                    done=done, total=len(steps), steps=steps[:100], running=running[:30],
                    tasks=tasks[:TASK_LIMIT], tasks_total=len(tasks))
