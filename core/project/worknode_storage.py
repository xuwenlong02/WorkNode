"""``.worknode`` 的占用统计与清理（纯逻辑，零 Qt）。

**统计**：按 ``.worknode`` 的一级子目录归类（ai_work / tmp / sessions / ai_out / files / …）
给出字节数，``ai_work`` 另列出其中最大的几项。一个项目目录下的子项目各有自己的 ``.worknode``
（``E:\\second\\patrol\\.worknode`` 这种），:func:`discover_worknode_owners` 向下有限层把它们找全。

**清理**只碰两类可以放心删除的内容：

- ``ai_work``：AI 辅助目录——草稿、命令输出、临时日志、修改前备份。辅助文件规则让 AI 把这些
  都放进来并且不删除，没有任何保留期，是 ``.worknode`` 占用的大头（2026-12-01 真机：
  78 GB 里它占 59 GB，其中 5 个 hilog 抓取文本就 37 GB）。
- ``tmp``：续接会话的临时配置目录里已经用完的残留（判定见
  :mod:`core.ai_module.claude.resume_temp`，正在使用的不算）。

会话、输出、文件快照、代码图谱等是 WorkNode 的运行数据，这里只展示、不清理。
删除不进回收站；项目有 AI 正在运行时不动它的辅助目录。
"""
from dataclasses import dataclass, field
import os
from pathlib import Path
import time

from core.ai_module.auxiliary_files import ai_work_directory
from core.ai_module.claude.resume_temp import (
    extended_path, leftover_dirs, remove_tree, sweep_resume_temp, tree_stats,
)
from core.ai_module.path_utils import resolved_path

AI_WORK = "ai_work"
TMP = "tmp"
#: ``ai_work`` 里永久保留的文件（清理时跳过，也不算可清理）
AI_WORK_IGNORE = ".gitignore"
#: 可以清理的两类；其余类别只展示
CLEANABLE = (AI_WORK, TMP)
#: 一级子目录的中文名；表里没有的名字原样显示
LABELS = {
    AI_WORK: "AI 辅助文件",
    TMP: "临时目录",
    "sessions": "会话记录",
    "ai_out": "AI 输出",
    "files": "文件快照",
    "claude": "CLI 配置",
    "codegraph": "代码图谱",
    "memory": "记忆",
    "context_history": "交接归档",
    "handoffs": "交接摘要",
    "output": "命令输出",
    "results": "执行结果",
    "flow_runs": "流水线会话",
    "office_backups": "Office 文档改写前的备份",
    "loop_runs": "循环执行",
    "session_reports": "会话回报",
    "cache": "缓存",
}
LOOSE_FILES = "(文件)"
#: ``ai_work`` 里列出最大的几项
TOP_ITEMS = 5
#: 找子项目的 ``.worknode`` 时最多向下几层、不进入哪些目录（只列目录名，不读文件）
MAX_DEPTH = 3
SKIP_DIRS = frozenset({"node_modules", "oh_modules", "build", "out", "dist", "externals", "__pycache__"})
DAY = 86400


@dataclass(frozen=True)
class ProjectUsage:
    """一个 ``.worknode`` 的占用。"""

    project_dir: str
    #: 一级子目录名（散落在 ``.worknode`` 根下的文件记作 ``LOOSE_FILES``）→ 字节
    sizes: dict[str, int]
    files: int
    #: ``ai_work`` 里最大的几项 ``(名字, 字节)``
    ai_work_top: tuple[tuple[str, int], ...] = ()
    #: 现在就能删掉的字节数：``ai_work`` 全部、``tmp`` 里已用完的残留
    cleanable: dict[str, int] = field(default_factory=dict)
    errors: int = 0

    @property
    def total(self) -> int:
        return sum(self.sizes.values())

    @property
    def cleanable_total(self) -> int:
        return sum(self.cleanable.values())

    @property
    def other(self) -> int:
        """既不是 ``ai_work`` 也不是 ``tmp`` 的部分（WorkNode 的运行数据）。"""
        return self.total - self.sizes.get(AI_WORK, 0) - self.sizes.get(TMP, 0)


@dataclass(frozen=True)
class CleanupResult:
    """一次清理的账目。"""

    project_dir: str
    freed_bytes: int = 0
    #: 因「保留最近 N 天」而留下的条目数
    kept_recent: int = 0
    #: 没有清理的类别与原因
    skipped: tuple[str, ...] = ()
    failed: tuple[str, ...] = ()

    @property
    def ok(self) -> bool:
        return not self.failed


# ---------------------------------------------------------------- 统计


def measure(project_dir) -> ProjectUsage | None:
    """统计 ``<project_dir>/.worknode`` 的占用；没有这个目录返回 None。读不到的条目跳过并计数。"""
    root = Path(project_dir) / ".worknode"
    if not root.is_dir():
        return None
    sizes, top, cleanable_ai_work, files, errors = {}, (), 0, 0, 0
    try:
        entries = list(os.scandir(root))
    except OSError:
        return ProjectUsage(str(project_dir), {}, 0, errors=1)
    for entry in entries:
        try:
            if entry.is_symlink() or entry.is_junction():
                continue
            if entry.is_dir(follow_symlinks=False):
                size, count, children = _directory_breakdown(entry.path)
                sizes[entry.name] = sizes.get(entry.name, 0) + size
                files += count
                if entry.name == AI_WORK:
                    # .gitignore 是为了让 ai_work 不进 git 而永久保留的，不算占用、也不在明细里啰嗦
                    removable = [(name, bytes_) for name, bytes_ in children if name != AI_WORK_IGNORE]
                    top = tuple(sorted(removable, key=lambda item: -item[1])[:TOP_ITEMS])
                    cleanable_ai_work = sum(bytes_ for _, bytes_ in removable)
            else:
                sizes[LOOSE_FILES] = sizes.get(LOOSE_FILES, 0) + entry.stat(follow_symlinks=False).st_size
                files += 1
        except OSError:
            errors += 1
    tmp_cleanable = sum(size for _, size in leftover_dirs(root / TMP))
    return ProjectUsage(
        str(project_dir), sizes, files, top,
        {AI_WORK: cleanable_ai_work, TMP: tmp_cleanable}, errors,
    )


def newest_mtime(path) -> float:
    """目录（或文件）里最新的修改时间；读不到返回 0。

    只用 ``os.scandir`` 的条目信息（同一次目录读取），不逐个 stat；走扩展路径写法，
    深层目录超过 MAX_PATH 也能读。
    """
    newest = 0.0
    pending = [extended_path(path)]
    while pending:
        current = pending.pop()
        try:
            with os.scandir(current) as entries:
                for entry in entries:
                    try:
                        if entry.is_symlink() or entry.is_junction():
                            continue
                        newest = max(newest, entry.stat(follow_symlinks=False).st_mtime)
                        if entry.is_dir(follow_symlinks=False):
                            pending.append(entry.path)
                    except OSError:
                        continue
        except OSError:
            try:
                newest = max(newest, os.lstat(current).st_mtime)  # 调用方传了单个文件
            except OSError:
                pass
    return newest


def discover_worknode_owners(project_dir, *, max_depth: int = MAX_DEPTH) -> list[str]:
    """``project_dir`` 及其子项目里所有带 ``.worknode`` 的目录（绝对路径，按路径排序）。

    只列目录名、最多向下 ``max_depth`` 层。项目自己有 ``.worknode`` 时**继续**找它的子项目——
    ``E:\\second`` 自己有一份，``E:\\second\\patrol`` 这种子项目还各有更大的一份；但从不进入
    ``.worknode`` 目录里面（那是运行数据，不是项目）。
    """
    found: dict[str, str] = {}
    pending = [(os.path.abspath(project_dir), 0)]
    while pending:
        current, depth = pending.pop()
        if os.path.isdir(os.path.join(current, ".worknode")):
            found.setdefault(os.path.normcase(current), current)
        if depth >= max_depth:
            continue
        try:
            with os.scandir(current) as entries:
                pending.extend((entry.path, depth + 1) for entry in entries if _descend(entry))
        except OSError:
            continue
    return sorted(found.values(), key=str.lower)


def scan(workspace_dir, entries, on_progress=None) -> list[ProjectUsage]:
    """逐个统计项目（含子项目）的 ``.worknode``，按占用从大到小。

    ``entries`` 是项目选择页给出的名字或绝对路径；``on_progress(done)`` 每统计完一个目录回调一次。
    """
    result = []
    for entry in entries:
        project_dir = os.path.join(workspace_dir or "", entry)
        if not os.path.isdir(project_dir):
            continue
        for owner in discover_worknode_owners(project_dir):
            usage = measure(owner)
            if usage is None:
                continue
            result.append(usage)
            if on_progress is not None:
                on_progress(len(result))
    return sorted(result, key=lambda usage: (-usage.total, usage.project_dir.lower()))


# ---------------------------------------------------------------- 清理


def cleanup(project_dir, *, categories=CLEANABLE, keep_days: int = 0, active: bool = False,
            now: float | None = None) -> CleanupResult:
    """清理一个项目的 ``.worknode``，返回账目。

    - ``ai_work``：删除其中全部内容（保留目录本身和 ``.gitignore``）；``keep_days`` 大于 0 时
      保留最近 ``keep_days`` 天内有过修改的条目；``active``（该项目有 AI 在跑）时不动它。
    - ``tmp``：只删已经用完的续接残留——正在使用的本来就不在清理范围内，所以不受 ``active`` 影响。

    目录通过链接指到项目外时抛 ValueError，不删任何东西。
    """
    project_dir = os.path.abspath(project_dir)
    root = resolved_path(Path(project_dir) / ".worknode")
    if not root.is_relative_to(resolved_path(project_dir)):
        raise ValueError(".worknode 通过链接指到了项目之外，未清理")
    if not root.is_dir():
        return CleanupResult(project_dir)
    ai_work = root / AI_WORK
    if ai_work.exists():
        ai_work_directory(project_dir)  # 链接越界时在这里抛 ValueError
    tmp = resolved_path(root / TMP)
    if not tmp.is_relative_to(root):
        raise ValueError("临时目录通过链接指到了 .worknode 之外，未清理")

    now = time.time() if now is None else now
    cutoff = now - max(0, int(keep_days)) * DAY
    freed = kept_recent = 0
    skipped, failed = [], []
    if AI_WORK in categories:
        if active:
            skipped.append("AI 辅助文件：该项目 AI 正在运行，结束后再清理")
        elif ai_work.is_dir():
            freed, kept_recent, errors = _clear_directory(ai_work, keep={AI_WORK_IGNORE}, cutoff=cutoff)
            failed.extend(f"AI 辅助文件 {text}" for text in errors)
    if TMP in categories:
        keep_recent = []
        if keep_days > 0:
            keep_recent = [path for path, _ in leftover_dirs(tmp, now=now) if _mtime(path) > cutoff]
        swept = sweep_resume_temp(tmp, keep=keep_recent, now=now)
        freed += swept.removed_bytes
        kept_recent += len(keep_recent)
        failed.extend(f"临时目录 {text}" for text in swept.failed)
    return CleanupResult(project_dir, freed, kept_recent, tuple(skipped), tuple(failed))


def cleanup_many(project_dirs, *, active=(), on_progress=None, **options) -> list[CleanupResult]:
    """逐个清理；单个项目出错（目录越界等）记为失败，不影响其余项目。

    ``active`` 是当前有 AI 在跑的项目目录（这些项目不动辅助文件）；判定要在界面线程做，
    后台线程里只查表。
    """
    busy = {os.path.normcase(os.path.abspath(path)) for path in active}
    result = []
    for project_dir in project_dirs:
        try:
            outcome = cleanup(project_dir, active=os.path.normcase(os.path.abspath(project_dir)) in busy,
                              **options)
        except (OSError, ValueError) as exc:
            outcome = CleanupResult(project_dir, failed=(f"{type(exc).__name__}: {exc}",))
        result.append(outcome)
        if on_progress is not None:
            on_progress(len(result))
    return result


# ---------------------------------------------------------------- 展示


def display_name(project_dir, workspace_dir="") -> str:
    """工作区内的项目显示相对路径（子项目带层级），否则显示绝对路径。"""
    project_dir = os.path.abspath(project_dir)
    if workspace_dir:
        try:
            return os.path.relpath(project_dir, os.path.abspath(workspace_dir))
        except ValueError:  # 不同盘符
            pass
    return project_dir


def format_size(count) -> str:
    """字节数 → 人读得懂的大小（"39.0 GB"、"12.3 MB"、"512 B"、"2.0 TB"）。"""
    try:
        size = max(0, int(count))
    except (TypeError, ValueError):
        size = 0
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if size < 1024 or unit == "TB":
            return f"{size:,} {unit}" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} TB"


def category_label(name: str) -> str:
    return LABELS.get(name, name)


# ---------------------------------------------------------------- 内部


def _directory_breakdown(path) -> tuple[int, int, list[tuple[str, int]]]:
    """目录的字节总数、文件数，以及它每个直接子项的字节数（子目录含全部内容）。"""
    total = files = 0
    children = []
    with os.scandir(path) as entries:
        for entry in entries:
            if entry.is_symlink() or entry.is_junction():
                continue
            if entry.is_dir(follow_symlinks=False):
                size, count = tree_stats(entry.path)
            else:
                size, count = entry.stat(follow_symlinks=False).st_size, 1
            total += size
            files += count
            children.append((entry.name, size))
    return total, files, children


def _clear_directory(directory, *, keep=(), cutoff: float = 0.0) -> tuple[int, int, list[str]]:
    """删除目录里的全部内容（目录本身和 ``keep`` 里的名字除外）。

    返回 (释放字节, 因太新而保留的条目数, 失败原因)。单个条目删不掉不影响其余条目。
    """
    freed = kept = 0
    failed = []
    with os.scandir(directory) as entries:
        for entry in entries:
            if entry.name in keep:
                continue
            try:
                if cutoff and newest_mtime(entry.path) > cutoff:
                    kept += 1
                    continue
                size, _ = tree_stats(entry.path)
                error = remove_tree(entry.path)
            except OSError as exc:
                error = str(exc)
                size = 0
            if error:
                failed.append(f"{entry.name}: {error}")
            else:
                freed += size
    return freed, kept, failed


def _descend(entry) -> bool:
    """找子项目时要不要进入这个目录：只进普通目录，跳过隐藏目录、依赖和构建产物。"""
    try:
        if not entry.is_dir(follow_symlinks=False) or entry.is_symlink() or entry.is_junction():
            return False
        name = entry.name.lower()
        return not name.startswith(".") and name not in SKIP_DIRS
    except OSError:
        return False


def _mtime(path) -> float:
    try:
        return os.path.getmtime(path)
    except OSError:
        return 0.0
