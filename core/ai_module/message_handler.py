"""SDK 消息处理"""

from typing import Callable, Optional

from claude_agent_sdk import (
    AssistantMessage,
    ResultMessage,
    SystemMessage,
    TextBlock,
    ToolUseBlock,
    UserMessage,
)

from core.ai_module.logger import logger, _truncate


# 类型别名
EmitOutput = Callable[[str, str], None]
EmitError = Callable[[str], None]


def _emit_tool_use_summary(block: ToolUseBlock, emit_output: EmitOutput) -> None:
    """发射工具使用摘要"""
    tool_name = block.name
    tool_input = getattr(block, "input", {})
    input_summary = ""
    if isinstance(tool_input, dict):
        if "command" in tool_input:
            input_summary = tool_input["command"]
        elif "description" in tool_input:
            input_summary = tool_input["description"]
        else:
            for v in tool_input.values():
                if isinstance(v, str):
                    input_summary = v
                    break
    summary = f"{tool_name}: {input_summary}" if input_summary else tool_name
    logger.debug("分发 tool_use: id=%s summary=%s", block.id, _truncate(summary, 100))
    emit_output(f"\n🔧 {summary}\n", f"tool_use({block.id})")


def handle_system_message(message: SystemMessage, emit_output: EmitOutput) -> None:
    """处理 SystemMessage"""
    subtype = getattr(message, "subtype", None)
    if subtype == "init":
        sid = getattr(message, "session_id", None)
        if not sid:
            data = getattr(message, "data", {})
            if isinstance(data, dict):
                sid = data.get("session_id")
        # session_id 通过 on_session_id 回调传递，这里不处理
        if sid:
            logger.info("SystemMessage init: session_id=%s", sid)
    elif subtype == "status":
        status = getattr(message, "status", None)
        if status:
            logger.debug("SystemMessage status: %s", status)
    text = getattr(message, "text", "")
    if text:
        logger.debug("分发 system: subtype=%s text=%s", subtype, _truncate(text, 100))
        emit_output(text, f"system:{subtype}")


def handle_assistant_message(
    message: AssistantMessage,
    emit_output: EmitOutput,
) -> None:
    """处理 AssistantMessage"""
    for block in message.content:
        if isinstance(block, TextBlock):
            logger.debug("分发 assistant 文本: %s", _truncate(block.text, 200))
            emit_output(block.text, "assistant")
        elif isinstance(block, ToolUseBlock):
            _emit_tool_use_summary(block, emit_output)


def _extract_tool_result_content(msg: dict) -> tuple[str, bool]:
    """从 UserMessage 中提取工具结果内容"""
    content = msg.get("content", "")
    is_err = msg.get("is_error", False)
    return content, is_err


def _format_tool_result(tool_use_id: str, content: str, is_err: bool) -> str:
    """格式化工具结果"""
    icon = "❌" if is_err else "✅"
    dc = content[:500] + "... (已截断)" if len(content) > 500 else content
    return f"\n{icon} 工具结果\n{dc}\n"


def handle_user_message(
    message: UserMessage,
    emit_output: EmitOutput,
) -> None:
    """处理 UserMessage（工具结果）"""
    msg = getattr(message, "message", {})
    if not isinstance(msg, dict):
        return
    for block in msg.get("content", []):
        if not isinstance(block, dict):
            continue
        if block.get("type") != "tool_result":
            continue
        tool_use_id = block.get("tool_use_id", "")
        content = block.get("content", "")
        is_err = block.get("is_error", False)
        formatted = _format_tool_result(tool_use_id, content, is_err)
        logger.debug(
            "分发 tool_result: id=%s is_err=%s content=%s",
            tool_use_id, is_err, _truncate(content, 100),
        )
        emit_output(formatted, f"tool_result({tool_use_id})")


def handle_result_message(
    message: ResultMessage,
    emit_output: EmitOutput,
    emit_error: EmitError,
) -> None:
    """处理 ResultMessage"""
    result = getattr(message, "result", "")
    is_err = getattr(message, "is_error", False)
    subtype = getattr(message, "subtype", "")
    usage = getattr(message, "usage", {})
    logger.info(
        "ResultMessage: subtype=%s is_error=%s result=%s usage=%s",
        subtype, is_err, _truncate(result, 200), usage,
    )
    if result:
        if is_err:
            emit_error(result)
        else:
            emit_output(result, subtype)
    if usage:
        # usage 通过 on_usage 回调传递，这里不处理
        pass
