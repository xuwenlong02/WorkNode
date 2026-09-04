"""AskUserQuestion 自定义工具：AI 提问 → UI 展示 → 用户作答 → 结果回传 AI。

通过自定义 MCP SDK 工具实现：handler 在 SDK 的 asyncio 事件循环中 await 一个
Future，UI（Qt 主线程）拿到用户回答后用 call_soon_threadsafe 唤醒它，从而把
用户的选择作为工具结果返回给 AI，使其继续执行。

模块自包含、无 Qt 依赖，仅依赖 claude_agent_sdk 与本模块的 logger。
"""

from __future__ import annotations

import asyncio
import json
import uuid
from typing import Any, Callable, Optional

from claude_agent_sdk import create_sdk_mcp_server, tool

from .logger import logger

# 类型别名：(question_id, payload_dict) -> None，把问题推送到 UI
AskUserCallback = Callable[[str, dict], None]

# MCP 服务器与工具命名
MCP_SERVER_NAME = "workbuddy"
ASK_USER_TOOL_NAME = "AskUserQuestion"
# SDK 中 MCP 工具的完整调用名
ASK_USER_FULL_NAME = f"mcp__{MCP_SERVER_NAME}__{ASK_USER_TOOL_NAME}"

# 单个问题最长等待时间（秒）；超时后返回“未回答”结果，避免会话永久挂起
ASK_USER_TIMEOUT_SEC = 3600


class AskUserBridge:
    """桥接 SDK 工具处理器（asyncio 线程）与 UI（Qt 主线程）。

    - ``ask`` 在工具 handler 中调用：展示问题并 await 用户回答。
    - ``resolve`` 在 UI 线程中调用：提交用户答案，唤醒对应的 Future。
    - ``cancel_all`` 在停止/中断时调用：取消所有挂起的问题。
    """

    def __init__(self) -> None:
        self._on_ask: Optional[AskUserCallback] = None
        self._pending: dict[str, asyncio.Future] = {}

    def configure(self, on_ask: Optional[AskUserCallback]) -> None:
        """每次运行前由 client 调用，绑定本轮的问题推送回调。"""
        self._on_ask = on_ask

    async def ask(self, payload: dict) -> dict:
        """在工具 handler 中调用：展示问题并等待用户作答，返回答案字典。"""
        question_id = payload.get("_question_id") or str(uuid.uuid4())
        loop = asyncio.get_running_loop()
        future: asyncio.Future = loop.create_future()
        self._pending[question_id] = future

        logger.info("AskUserQuestion 触发: id=%s", question_id)
        if self._on_ask is not None:
            try:
                self._on_ask(question_id, payload)
            except Exception as e:  # UI 回调异常不应阻塞 AI
                logger.warning("AskUser on_ask 回调异常: %s", e)

        try:
            answer = await asyncio.wait_for(future, timeout=ASK_USER_TIMEOUT_SEC)
            return answer
        except asyncio.TimeoutError:
            logger.warning("AskUserQuestion 超时未回答: id=%s", question_id)
            return {"answered": False, "reason": "用户未在超时时间内回答"}
        except asyncio.CancelledError:
            logger.info("AskUserQuestion 被取消: id=%s", question_id)
            raise
        finally:
            self._pending.pop(question_id, None)

    def resolve(self, question_id: str, answer: dict) -> bool:
        """从 UI 线程调用：提交用户答案。返回是否成功唤醒。"""
        future = self._pending.get(question_id)
        if future is None or future.done():
            return False
        loop = future.get_loop()
        loop.call_soon_threadsafe(_set_future_result, future, answer)
        return True

    def cancel_all(self) -> None:
        """取消所有挂起的问题（用于停止/中断 AI 运行）。

        跨线程安全：future 属于 SDK 的 asyncio 循环，本方法从 UI 线程调用；
        直接 future.cancel() 不会唤醒阻塞中的循环（取消事件永远不被处理，
        handler 挂到 3600s 超时），必须经 call_soon_threadsafe 投递。
        """
        for future in list(self._pending.values()):
            if not future.done():
                loop = future.get_loop()
                if not loop.is_closed():
                    try:
                        loop.call_soon_threadsafe(_cancel_future, future)
                    except RuntimeError:
                        pass  # 竞态：循环刚好关闭，future 随循环作废
        self._pending.clear()


def _set_future_result(future: asyncio.Future, answer: dict) -> None:
    """在事件循环线程中安全地设置 Future 结果。"""
    if not future.done():
        future.set_result(answer)


def _cancel_future(future: asyncio.Future) -> None:
    """在事件循环线程中安全地取消 Future。"""
    if not future.done():
        future.cancel()


# 全局单例：SDK 工具 handler 与 UI 共享同一个桥接器（legacy 兼容口，
# 多项目并行的新链路走 per-run bridge + 注册表，见 resolve_any）
_bridge = AskUserBridge()


def get_bridge() -> AskUserBridge:
    """获取全局 AskUserBridge 单例（legacy 兼容口）。"""
    return _bridge


# ── 多实例桥注册表：多项目并行时每 run 一个 bridge，UI 按 question_id 路由 ──
# question_id 是 uuid4 全局唯一，resolve_any 遍历活跃桥找到持有该 id 的那个。
_active_bridges: list[AskUserBridge] = []


def register_bridge(bridge: AskUserBridge) -> None:
    """client 每 run 开始时登记自己的 bridge（幂等）。"""
    if bridge is not None and bridge not in _active_bridges:
        _active_bridges.append(bridge)


def unregister_bridge(bridge: AskUserBridge) -> None:
    """run 结束/异常时摘除（_run_async 的 finally 统一调用，防注册表漂移）。"""
    if bridge in _active_bridges:
        _active_bridges.remove(bridge)


def resolve_any(question_id: str, answer: dict) -> bool:
    """按 question_id 在所有活跃桥中提交答案，返回是否成功唤醒。

    UI 侧统一入口：无需知道答案属于哪个 run/项目。
    """
    for bridge in list(_active_bridges):
        if bridge.resolve(question_id, answer):
            return True
    # 兜底：老链路（未走 per-run bridge）仍打 legacy 单例
    return _bridge.resolve(question_id, answer)


# ── 工具输入 schema（参考 Claude Code AskUserQuestion）──

_ASK_USER_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "questions": {
            "type": "array",
            "description": "要向用户提出的问题列表（1-4 个）",
            "items": {
                "type": "object",
                "properties": {
                    "question": {
                        "type": "string",
                        "description": "完整的提问内容",
                    },
                    "header": {
                        "type": "string",
                        "description": "简短标签（≤12 字符），如“认证方式”",
                    },
                    "options": {
                        "type": "array",
                        "description": "2-4 个互斥选项",
                        "items": {
                            "type": "object",
                            "properties": {
                                "label": {"type": "string", "description": "选项文本（1-5 词）"},
                                "description": {"type": "string", "description": "选项说明"},
                            },
                            "required": ["label"],
                        },
                    },
                    "multiSelect": {
                        "type": "boolean",
                        "description": "是否允许多选，默认 false",
                    },
                },
                "required": ["question", "options"],
            },
        },
    },
    "required": ["questions"],
}


def _normalize_questions(questions: Any) -> list[dict]:
    """防御性地规整模型传入的 questions，保证 UI 渲染稳定。"""
    if not isinstance(questions, list):
        return []
    result: list[dict] = []
    for q in questions:
        if isinstance(q, dict):
            result.append(q)
        elif isinstance(q, str):
            # 容错：模型可能只传了问题字符串
            result.append({"question": q, "options": []})
    return result


@tool(
    ASK_USER_TOOL_NAME,
    "向用户提问并等待回答。用于需要用户确认、在方案间做选择或补充信息的场景。"
    "调用后会暂停执行直到用户在界面作答，作答结果会作为工具结果返回。",
    _ASK_USER_SCHEMA,
)
async def _ask_user_handler(args: dict[str, Any]) -> dict[str, Any]:
    """MCP 工具 handler（legacy 单例版）：展示问题、等待作答、返回答案。"""
    questions = _normalize_questions(args.get("questions", []))
    question_id = str(uuid.uuid4())
    payload = {"_question_id": question_id, "questions": questions}

    answer = await _bridge.ask(payload)

    # MCP 工具结果格式：{"content": [{"type": "text", "text": "..."}]}
    text = json.dumps(answer, ensure_ascii=False)
    return {"content": [{"type": "text", "text": text}]}


def _build_handler(bridge: AskUserBridge):
    """为指定 bridge 构建 MCP 工具 handler（多项目并行：每 run 一个独立 bridge）。"""
    @tool(
        ASK_USER_TOOL_NAME,
        "向用户提问并等待回答。用于需要用户确认、在方案间做选择或补充信息的场景。"
        "调用后会暂停执行直到用户在界面作答，作答结果会作为工具结果返回。",
        _ASK_USER_SCHEMA,
    )
    async def _handler(args: dict[str, Any]) -> dict[str, Any]:
        questions = _normalize_questions(args.get("questions", []))
        question_id = str(uuid.uuid4())
        payload = {"_question_id": question_id, "questions": questions}
        answer = await bridge.ask(payload)
        text = json.dumps(answer, ensure_ascii=False)
        return {"content": [{"type": "text", "text": text}]}
    return _handler


def build_ask_user_mcp_server(bridge: AskUserBridge | None = None):
    """构建 AskUserQuestion 的进程内 MCP 服务器配置。

    Args:
        bridge: 本 run 专属桥（多项目并行）；None 时走 legacy 全局单例
            （tests/旧调用方兼容）。
    """
    handler = _build_handler(bridge) if bridge is not None else _ask_user_handler
    return create_sdk_mcp_server(
        name=MCP_SERVER_NAME,
        version="1.0.0",
        tools=[handler],
    )
