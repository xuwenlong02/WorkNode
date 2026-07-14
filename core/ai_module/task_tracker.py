"""任务跟踪器：接收 AI 的 Task 事件，维护状态，刷新 UI"""

import json
from typing import Optional

from ui.markdown_preview import MarkdownPreview, StructuredListItem


class TaskTracker:
    """将 Task 工具事件转换为结构化列表数据，驱动 MarkdownPreview 更新"""

    def __init__(self, preview: MarkdownPreview):
        self._preview = preview
        self._items: dict[str, StructuredListItem] = {}

    def on_task_event(self, tool_name: str, resp: dict, agent_id: str = "") -> None:
        """接收 ai_module 发射的 task 事件"""
        # 打印原始数据，便于调试和了解实际格式
        print(f"[TaskTracker] on_task_event called:")
        print(f"  tool_name: {tool_name}")
        print(f"  agent_id: {agent_id}")
        print(f"  resp type: {type(resp)}")
        try:
            print(f"  resp content: {json.dumps(resp, ensure_ascii=False, indent=2, default=str)[:2000]}")
        except Exception as e:
            print(f"  resp (raw): {resp}")
            print(f"  serialize error: {e}")

        if tool_name == "TaskCreate":
            self._handle_create(resp, agent_id)
        elif tool_name == "TaskUpdate":
            self._handle_update(resp)
        elif tool_name == "TaskList":
            self._handle_list(resp)
        # TaskGet 可忽略，因为 Get 不改变状态
        self._refresh()

    def _handle_create(self, resp: dict, agent_id: str):
        t = resp.get("task", {})
        item = StructuredListItem(
            id=t.get("id", ""),
            label=t.get("subject", ""),
            status="pending",
            meta=f"agent:{agent_id}" if agent_id else "",
        )
        self._items[item.id] = item

    def _handle_update(self, resp: dict):
        tid = resp.get("taskId", "")
        if tid not in self._items:
            return
        item = self._items[tid]
        sc = resp.get("statusChange", {})
        if "to" in sc:
            item.status = sc["to"]
        if "subject" in resp and resp["subject"]:
            item.label = resp["subject"]
        if "owner" in resp and resp["owner"]:
            item.meta = f"owner:{resp['owner']}"

    def _handle_list(self, resp: dict):
        """全量同步 TaskList 结果"""
        incoming = {t["id"]: t for t in resp.get("tasks", [])}
        # 新增或更新
        for tid, t in incoming.items():
            if tid not in self._items:
                self._items[tid] = StructuredListItem(
                    id=tid,
                    label=t.get("subject", ""),
                    status=t.get("status", "pending"),
                    meta=f"agent:{t.get('owner','')}" if t.get('owner') else "",
                )
            else:
                it = self._items[tid]
                it.status = t.get("status", it.status)
                it.label = t.get("subject", it.label)
        # 删除已不存在的任务
        for stale in set(self._items.keys()) - set(incoming.keys()):
            del self._items[stale]

    def _refresh(self):
        """排序并刷新 UI"""
        items = sorted(self._items.values(), key=lambda x: x.sort_order)
        self._preview.update_structured_list(items)

    def clear(self):
        self._items.clear()
        self._preview.clear_structured_list()
