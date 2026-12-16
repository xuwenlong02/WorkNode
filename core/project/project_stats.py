"""项目统计聚合（「首页」项目卡片的数据源，纯逻辑零 Qt）。

把三处既有落盘汇成一张卡片要的几个数字：

- 用量：``<项目>/.worknode/usage.jsonl`` → ``core.ai_module.ai_usage.aggregate``
  （runs / total_tokens / 首末时间戳）；
- 会话数：``<项目>/.worknode/ai_out/`` 下 ``kind == "sid"`` 的会话文件数
  （``_legacy``/``_main`` 伪文件不算，``core.ai_module.ai_output.list_session_outputs``）；
- 进度：``schedule.md`` 顶级 ``#`` 步骤的状态计数（已完成/进行中/阻塞，
  ``parse_schedule`` 的 ``root.children``）；
- 最近 run 结果：``<项目>/.worknode/last_run.json`` → ``core.ai_module.last_run``
  （``last_run_ok`` False = 🟠报错 徽章数据源）。

对齐 ``core/ai_module/ai_output.py`` / ``core/ai_module/ai_usage.py`` 风格：每个数据源独立
try/except、失败给安全零值，**绝不抛**（首页卡片不因某个文件坏了打不开）。

``ProjectStatsCache`` 按 mtime 指纹缓存：``_on_menu_changed`` 每次进开始工作
页都会 ``refresh()``，缓存后每次只是 N×4 个 ``os.stat``，usage.jsonl 只在
mtime 变了才重读（last_run.json 进指纹 → 首页 5s 轮询能拿到报错态）。

``project_status`` 是状态徽章/筛选胶囊/运行态轮询共用的单一事实源；
``relative_time`` 供卡片「最近更新 X前」行。
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import datetime

from core.ai_module.ai_output import list_session_outputs
from core.ai_module.ai_usage import aggregate, read_usage, usage_path
from core.ai_module.last_run import last_run_path, read_last_run
from core.project.schedule_parser import parse_schedule
from models.data_models import WorkStatus


@dataclass(frozen=True)
class ProjectStats:
    """一张项目卡片要展示的全部统计。"""

    name: str = ""
    runs: int = 0
    total_tokens: int = 0
    sessions: int = 0
    first_ts: str = ""
    last_ts: str = ""
    steps_done: int = 0
    steps_total: int = 0
    steps_in_progress: int = 0
    steps_blocked: int = 0
    last_run_ok: bool | None = None
    last_run_ts: str = ""


def humanize_tokens(n: int) -> str:
    """token 数人性化：≥1M → ``1.24M``/``1M``；≥1K → ``356K``；否则原数。"""
    n = max(0, int(n))
    if n >= 1_000_000:
        value = n / 1_000_000
        text = f"{value:.2f}".rstrip("0").rstrip(".")
        return f"{text}M"
    if n >= 1_000:
        value = n / 1_000
        text = f"{value:.2f}".rstrip("0").rstrip(".")
        return f"{text}K"
    return str(n)


def ts_date(ts: str) -> str:
    """时间戳取日期部分（``YYYY-MM-DD HH:MM:SS`` → ``YYYY-MM-DD``；空 → ""）。"""
    ts = str(ts or "").strip()
    return ts[:10] if len(ts) >= 10 else ""


def relative_time(ts: str, now: datetime | None = None, *, translate=str) -> str:
    """时间戳 → 相对时间文案（卡片「最近更新 X前」行）。

    空/解析不了 → ``—``；<60s ``刚刚``；<60min ``N分钟前``；<24h ``N小时前``；
    <30d ``N天前``；更早回落日期 ``YYYY-MM-DD``。``now`` 供确定性测试。
    """
    ts = str(ts or "").strip()
    if not ts:
        return "—"
    try:
        t = datetime.strptime(ts, "%Y-%m-%d %H:%M:%S")
    except ValueError:
        return "—"
    ref = now or datetime.now()
    seconds = (ref - t).total_seconds()
    if seconds < 60:  # 负数（时钟偏差/未来时间）也当「刚刚」
        return translate("刚刚")
    if seconds < 3600:
        return translate("{n}分钟前").format(n=int(seconds // 60))
    if seconds < 86400:
        return translate("{n}小时前").format(n=int(seconds // 3600))
    if seconds < 30 * 86400:
        return translate("{n}天前").format(n=int(seconds // 86400))
    return ts_date(ts) or "—"


def project_status(stats: ProjectStats, running: bool = False) -> str:
    """项目状态分类器（徽章/筛选胶囊/运行态轮询共用的单一事实源）。

    返回 ``running / error / blocked / in_progress / done / idle`` 之一，
    优先级：运行中（实时参数，不落盘）> 报错（last_run.ok False）> 阻塞 >
    进行中（有步骤未全完）> 已完成（步骤全完）> 空闲。
    """
    if running:
        return "running"
    if stats.last_run_ok is False:
        return "error"
    if stats.steps_blocked > 0:
        return "blocked"
    if stats.steps_total > 0 and stats.steps_done < stats.steps_total:
        return "in_progress"
    if stats.steps_total > 0 and stats.steps_done >= stats.steps_total:
        return "done"
    return "idle"


def _schedule_progress(project_dir: str) -> tuple[int, int, int, int]:
    """schedule.md 顶级步骤的 (已完成, 进行中, 阻塞, 总数)；失败 → (0, 0, 0, 0)。"""
    try:
        path = os.path.join(project_dir, ".worknode", "schedule.md")
        root = parse_schedule(path)
        if root is None:
            return (0, 0, 0, 0)
        top = list(root.children)
        done = sum(1 for s in top if s.status == WorkStatus.COMPLETED)
        in_progress = sum(1 for s in top if s.status == WorkStatus.IN_PROGRESS)
        blocked = sum(1 for s in top if s.status == WorkStatus.BLOCKED)
        return (done, in_progress, blocked, len(top))
    except Exception:  # noqa: BLE001  进度只是展示，坏了给零值
        return (0, 0, 0, 0)


def gather_stats(project_dir: str, name: str = "") -> ProjectStats:
    """聚合一个项目的统计（任何数据源失败都只给该源的零值，绝不抛）。"""
    stats = ProjectStats(name=name or "")
    try:
        agg = aggregate(read_usage(project_dir))
        stats = ProjectStats(
            name=stats.name,
            runs=int(agg.get("runs") or 0),
            total_tokens=(
                int(agg.get("total_input_tokens") or 0)
                + int(agg.get("output_tokens") or 0)
            ),
            sessions=stats.sessions,
            first_ts=str(agg.get("first_ts") or ""),
            last_ts=str(agg.get("last_ts") or ""),
            steps_done=stats.steps_done,
            steps_total=stats.steps_total,
        )
    except Exception:  # noqa: BLE001
        pass
    try:
        stats = ProjectStats(
            name=stats.name,
            runs=stats.runs,
            total_tokens=stats.total_tokens,
            sessions=sum(
                1 for e in list_session_outputs(project_dir) if e.kind == "sid"
            ),
            first_ts=stats.first_ts,
            last_ts=stats.last_ts,
            steps_done=stats.steps_done,
            steps_total=stats.steps_total,
        )
    except Exception:  # noqa: BLE001
        pass
    done, in_progress, blocked, total = _schedule_progress(project_dir)
    last_run_ok: bool | None = None
    last_run_ts = ""
    try:
        lr = read_last_run(project_dir)
        if "ok" in lr:
            last_run_ok = bool(lr["ok"])
        last_run_ts = str(lr.get("ts") or "")
    except Exception:  # noqa: BLE001
        pass
    return ProjectStats(
        name=stats.name,
        runs=stats.runs,
        total_tokens=stats.total_tokens,
        sessions=stats.sessions,
        first_ts=stats.first_ts,
        last_ts=stats.last_ts,
        steps_done=done,
        steps_total=total,
        steps_in_progress=in_progress,
        steps_blocked=blocked,
        last_run_ok=last_run_ok,
        last_run_ts=last_run_ts,
    )


def _mtime(path: str) -> float:
    """文件/目录 mtime（不存在返回 0.0）。"""
    try:
        return os.path.getmtime(path)
    except OSError:
        return 0.0


class ProjectStatsCache:
    """按 mtime 指纹缓存的 ``gather_stats`` 包装（每 Picker 一份，进程内即够）。"""

    def __init__(self) -> None:
        self._cache: dict[str, tuple[tuple, ProjectStats]] = {}

    @staticmethod
    def _fingerprint(project_dir: str) -> tuple:
        """四个数据源的 mtime 四元组（哪个变了才重算哪个聚合）。

        last_run.json 进指纹 → run 收尾落盘后，首页 5s 轮询拿到 🟠报错/新态。
        """
        return (
            _mtime(usage_path(project_dir)),
            _mtime(os.path.join(project_dir, ".worknode", "ai_out")),
            _mtime(os.path.join(project_dir, ".worknode", "schedule.md")),
            _mtime(last_run_path(project_dir)),
        )

    def get(self, project_dir: str, name: str = "") -> ProjectStats:
        key = os.path.normcase(os.path.abspath(project_dir or ""))
        if not key:
            return gather_stats(project_dir, name)
        fp = self._fingerprint(key)
        hit = self._cache.get(key)
        if hit is not None and hit[0] == fp:
            return hit[1]
        stats = gather_stats(key, name)
        self._cache[key] = (fp, stats)
        return stats
