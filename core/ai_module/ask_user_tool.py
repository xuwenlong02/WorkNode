"""AskUserQuestion 自定义工具：AI 提问 → UI 展示 → 用户作答 → 结果回传 AI。

通过自定义 MCP SDK 工具实现：handler 在 SDK 的 asyncio 事件循环中 await 一个
Future，UI（Qt 主线程）拿到用户回答后用 call_soon_threadsafe 唤醒它，从而把
用户的选择作为工具结果返回给 AI，使其继续执行。

本模块只处理 MCP schema、输入归一化和工具注册；问题生命周期由 core.bridge.ask_user 管理。
"""

from __future__ import annotations

import json
import uuid
from typing import Any

from claude_agent_sdk import create_sdk_mcp_server, tool

from core.bridge.ask_user import AskUserBridge, get_bridge

# MCP 服务器与工具命名
MCP_SERVER_NAME = "worknode"
ASK_USER_TOOL_NAME = "AskUserQuestion"
# SDK 中 MCP 工具的完整调用名
ASK_USER_FULL_NAME = f"mcp__{MCP_SERVER_NAME}__{ASK_USER_TOOL_NAME}"

# ── 工具输入 schema（参考 Claude Code AskUserQuestion）──

_IMAGES_SCHEMA: dict[str, Any] = {
    "type": "array",
    "description": (
        "截图证据（可选）。元素是**图片文件路径**（相对项目根或绝对路径），"
        "或 ``data:image/png;base64,...`` 形式的内联图片。"
        "自动化测试场景把结果截图放这里，会显示在确认卡片上。"
    ),
    "items": {"type": "string"},
}

_ASK_USER_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "blocking": {
            "type": "boolean",
            "description": (
                "提问模式，默认 true。\n"
                "- true（阻塞式）：调用后暂停，等你作答才继续。"
                "需要立刻拿到答复才能决定下一步时用这种。\n"
                "- false（非阻塞式）：调用后**立刻返回**，问题登记到「待确认卡片」"
                "窗口，用户什么时候处理什么时候再处理，你继续做自己的事。"
                "自动化测试、长流程里「先留证据、回头再确认」时用这种——"
                "配 images 存截图，不要把整轮测试卡在等确认上。"
            ),
        },
        "images": _IMAGES_SCHEMA,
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
                    "images": _IMAGES_SCHEMA,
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


# 模型唯一能看到的说明书：两种模式的取舍必须写清楚，否则模型不会主动用非阻塞式。
_ASK_USER_DESCRIPTION = (
    "向用户提问。用于需要用户确认、在方案间做选择或补充信息的场景。两种模式：\n"
    "1. 阻塞式（blocking=true，默认）：调用后暂停执行，直到用户在界面作答，"
    "作答结果作为工具结果返回。需要立刻拿到答复才能决定下一步时用这种。\n"
    "2. 非阻塞式（blocking=false）：调用后**立刻返回**，问题登记到「待确认卡片」"
    "窗口，用户什么时候处理什么时候再处理，你不等待、继续做自己的事。"
    "自动化测试、长时间跑批等「先留证据、回头再确认」的场景用这种——"
    "用 images 附带结果截图作为证据，避免把整轮工作卡在等确认上。"
)


def _make_payload(args: dict[str, Any]) -> tuple[dict, bool]:
    """从工具入参组装推给 UI 的 payload，并取出提问模式。

    ``_blocking``/``_images`` 是 UI 侧分派用字段，沿用 ``_question_id`` 的
    同款下划线约定（不属于模型可见的语义参数）。
    """
    questions = _normalize_questions(args.get("questions", []))
    question_id = str(uuid.uuid4())
    blocking = bool(args.get("blocking", True))
    images = args.get("images")
    payload: dict[str, Any] = {
        "_question_id": question_id,
        "_blocking": blocking,
        "questions": questions,
    }
    if isinstance(images, list) and images:
        payload["_images"] = [str(x) for x in images]
    return payload, blocking


@tool(ASK_USER_TOOL_NAME, _ASK_USER_DESCRIPTION, _ASK_USER_SCHEMA)
async def _ask_user_handler(args: dict[str, Any]) -> dict[str, Any]:
    """MCP 工具 handler（legacy 单例版）：展示问题、返回答案（或非阻塞登记回执）。"""
    payload, blocking = _make_payload(args)
    answer = await get_bridge().ask(payload, blocking=blocking)

    # MCP 工具结果格式：{"content": [{"type": "text", "text": "..."}]}
    text = json.dumps(answer, ensure_ascii=False)
    return {"content": [{"type": "text", "text": text}]}


def _build_handler(bridge: AskUserBridge):
    """为指定 bridge 构建 MCP 工具 handler（多项目并行：每 run 一个独立 bridge）。"""
    @tool(ASK_USER_TOOL_NAME, _ASK_USER_DESCRIPTION, _ASK_USER_SCHEMA)
    async def _handler(args: dict[str, Any]) -> dict[str, Any]:
        payload, blocking = _make_payload(args)
        answer = await bridge.ask(payload, blocking=blocking)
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
