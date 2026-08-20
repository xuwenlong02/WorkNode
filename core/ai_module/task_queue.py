"""AI 任务队列：接收 TaskCreate/TaskUpdate/TaskList 工具事件，维护全量任务列表。

由 client.py 持有并在 PostToolUse hook 中喂数据；每次变更后把完整快照
（含每项状态：pending/running/done/failed）通过回调发射给 UI。
纯逻辑模块，无 Qt 依赖。
"""

from __future__ import annotations

import threading
from dataclasses import dataclass, field
from typing import Callable, Optional

from core.ai_module.logger import logger

# 快照回调：(items: list[dict]) -> None
TaskListCallback = Callable[[list[dict]], None]

# 任务相关工具名（PostToolUse hook 的 matcher 同步使用）
TASK_TOOLS = ("TaskCreate", "TaskUpdate", "TaskGet", "TaskList", "TaskStop")

# 原始状态 → 内部状态 + 中文标签
_STATUS_MAP: dict[str, tuple[str, str]] = {
    "pending": ("pending", "未开始"),
    "queued": ("pending", "未开始"),
    "in_progress": ("running", "进行中"),
    "inprogress": ("running", "进行中"),
    "running": ("running", "进行中"),
    "active": ("running", "进行中"),
    "completed": ("done", "已完成"),
    "complete": ("done", "已完成"),
    "done": ("done", "已完成"),
    "failed": ("failed", "失败"),
    "error": ("failed", "失败"),
    "cancelled": ("failed", "已取消"),
    "canceled": ("failed", "已取消"),
    "stopped": ("failed", "已停止"),
}


def normalize_status(raw: str) -> tuple[str, str]:
    """把 SDK 的原始状态字符串规整为 (内部状态, 中文标签)。未知值按未开始处理。"""
    return _STATUS_MAP.get(str(raw or "").strip().lower(), ("pending", "未开始"))


@dataclass
class TaskItem:
    """单个任务条目"""
    id: str
    subject: str = ""
    status: str = "pending"      # pending / running / done / failed
    status_label: str = "未开始"
    order: int = 0               # 创建顺序，用于稳定排序


@dataclass
class _QueueState:
    """队列内部状态（受锁保护）"""
    tasks: dict[str, TaskItem] = field(default_factory=dict)
    seq: int = 0


class TaskQueue:
    """线程安全的任务队列：工具事件进队，快照出队。

    事件来自 SDK 的 PostToolUse hook（asyncio 线程），快照回调可能跨线程
    投递到 Qt 主线程，因此内部用锁保护状态。
    """

    def __init__(self) -> None:
        self._state = _QueueState()
        self._lock = threading.Lock()
        self._on_change: Optional[TaskListCallback] = None

    def set_callback(self, on_change: Optional[TaskListCallback]) -> None:
        """绑定快照回调（每次运行前由 client 配置）。"""
        self._on_change = on_change

    # ------------------------------------------------------------------
    # 事件入口（client.py 的 PostToolUse hook 调用）
    # ------------------------------------------------------------------
    def handle_event(
        self,
        tool_name: str,
        tool_input: Optional[dict],
        tool_response: Optional[dict],
    ) -> None:
        """处理一个任务工具事件，随后发射完整快照。"""
        if not isinstance(tool_input, dict):
            tool_input = {}
        if not isinstance(tool_response, dict):
            tool_response = {}

        with self._lock:
            if tool_name == "TaskCreate":
                self._on_create(tool_input, tool_response)
            elif tool_name == "TaskUpdate":
                self._on_update(tool_input, tool_response)
            elif tool_name == "TaskList":
                self._on_list(tool_response)
            # TaskGet 只读不改状态；TaskStop 语义与后台任务相关，不映射
            snapshot = self._snapshot_locked()

        logger.debug("TaskQueue %s: %d 个任务", tool_name, len(snapshot))
        self._emit(snapshot)

    # ------------------------------------------------------------------
    # 内部事件处理（调用方需持有锁）
    # ------------------------------------------------------------------
    def _on_create(self, tool_input: dict, tool_response: dict) -> None:
        task = tool_response.get("task")
        if not isinstance(task, dict):
            task = tool_input
        tid = str(task.get("id") or tool_input.get("id") or "")
        if not tid:
            return
        self._state.seq += 1
        # 已存在的 id 不重复创建（保留原状态）
        if tid in self._state.tasks:
            item = self._state.tasks[tid]
            if not item.subject:
                item.subject = str(task.get("subject") or "")
            return
        status, label = normalize_status(str(task.get("status") or "pending"))
        self._state.tasks[tid] = TaskItem(
            id=tid,
            subject=str(task.get("subject") or ""),
            status=status,
            status_label=label,
            order=self._state.seq,
        )

    def _on_update(self, tool_input: dict, tool_response: dict) -> None:
        tid = str(
            tool_response.get("taskId")
            or tool_input.get("taskId")
            or tool_input.get("task_id")
            or ""
        )
        item = self._state.tasks.get(tid)
        if item is None:
            return
        change = tool_response.get("statusChange")
        raw_status = (
            (change.get("to") if isinstance(change, dict) else None)
            or tool_response.get("status")
            or tool_input.get("status")
        )
        if raw_status:
            item.status, item.status_label = normalize_status(str(raw_status))
        new_subject = tool_response.get("subject") or tool_input.get("subject")
        if new_subject:
            item.subject = str(new_subject)

    def _on_list(self, tool_response: dict) -> None:
        """TaskList 全量同步：新增/更新已知任务，保留创建顺序。"""
        incoming = tool_response.get("tasks")
        if not isinstance(incoming, list):
            return
        for t in incoming:
            if not isinstance(t, dict):
                continue
            tid = str(t.get("id") or "")
            if not tid:
                continue
            status, label = normalize_status(str(t.get("status") or "pending"))
            subject = str(t.get("subject") or "")
            if tid in self._state.tasks:
                item = self._state.tasks[tid]
                item.status, item.status_label = status, label
                if subject:
                    item.subject = subject
            else:
                self._state.seq += 1
                self._state.tasks[tid] = TaskItem(
                    id=tid,
                    subject=subject,
                    status=status,
                    status_label=label,
                    order=self._state.seq,
                )
        # 移除已不存在的任务（AI 侧已清理）
        incoming_ids = {str(t.get("id")) for t in incoming if isinstance(t, dict) and t.get("id")}
        for stale in set(self._state.tasks) - incoming_ids:
            del self._state.tasks[stale]

    # ------------------------------------------------------------------
    # 快照
    # ------------------------------------------------------------------
    def _snapshot_locked(self) -> list[dict]:
        """按创建顺序导出全量快照（含汇总统计）。"""
        items = sorted(self._state.tasks.values(), key=lambda x: x.order)
        return [
            {
                "id": it.id,
                "subject": it.subject,
                "status": it.status,
                "status_label": it.status_label,
                "order": it.order,
            }
            for it in items
        ]

    def snapshot(self) -> list[dict]:
        """线程安全地获取当前快照。"""
        with self._lock:
            return self._snapshot_locked()

    def _emit(self, snapshot: list[dict]) -> None:
        if self._on_change is not None:
            try:
                self._on_change(snapshot)
            except Exception as e:
                logger.warning("TaskQueue 快照回调异常: %s", e)

    def clear(self) -> None:
        """清空任务队列。"""
        with self._lock:
            self._state.tasks.clear()
            self._state.seq = 0


# 模块级单例：client.py 的 PostToolUse hook 与外部读取共享
_task_queue = TaskQueue()


def get_task_queue() -> TaskQueue:
    """获取全局 TaskQueue 单例。"""
    return _task_queue
