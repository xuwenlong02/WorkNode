"""SDK 消息处理"""

from typing import Callable, Optional

from claude_agent_sdk import (
    AssistantMessage,
    ResultMessage,
    SystemMessage,
    TextBlock,
    ThinkingBlock,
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
    """处理 SystemMessage

    SDK dataclass: subtype: str, data: dict[str, Any]
    """
    subtype = getattr(message, "subtype", None)
    data = getattr(message, "data", {})
    if not isinstance(data, dict):
        data = {}

    if subtype == "init":
        sid = data.get("session_id")
        if sid:
            logger.info("SystemMessage init: session_id=%s", sid)
        # 初始化系统信息文本
        cwd = data.get("cwd", "")
        model = data.get("model", "")
        if cwd or model:
            info_parts = [f"cwd: {cwd}" if cwd else "", f"model: {model}" if model else ""]
            emit_output("\n".join(p for p in info_parts if p), f"system:{subtype}")
    elif subtype == "status":
        status = data.get("status", "")
        if status:
            logger.debug("SystemMessage status: %s", status)
    elif subtype == "compact":
        compact_text = data.get("text", "")
        if compact_text:
            emit_output(compact_text, f"system:{subtype}")
    else:
        text = data.get("text", "")
        if text:
            logger.debug("分发 system: subtype=%s text=%s", subtype, _truncate(text, 100))
            emit_output(text, f"system:{subtype}")


def handle_assistant_message(
    message: AssistantMessage,
    emit_output: EmitOutput,
) -> None:
    """处理 AssistantMessage"""
    # 先完整 dump 消息结构，确认 SDK 实际返回的字段
    try:
        # 只 dump content 类型的摘要，避免 TextBlock 全量文本
        block_types = [type(b).__name__ for b in (getattr(message, "content", None) or [])]
        logger.info("AssistantMessage raw: model=%s content_types=%s",
                     getattr(message, "model", "?"), block_types)
    except Exception:
        logger.info("AssistantMessage raw: (无法读取结构)")

    for block in message.content:
        if isinstance(block, TextBlock):
            logger.debug("分发 assistant 文本: %s", _truncate(block.text, 200))
            emit_output(block.text, "assistant")
        elif isinstance(block, ThinkingBlock):
            thinking_text = getattr(block, "thinking", "")
            if thinking_text:
                logger.debug("分发 assistant 思考过程: %s", _truncate(thinking_text, 200))
                emit_output(f"\n💭 {thinking_text}\n", "thinking")
        elif isinstance(block, ToolUseBlock):
            _emit_tool_use_summary(block, emit_output)
        else:
            # 未知 block 类型，打印出来看
            logger.warning("AssistantMessage 未知 block 类型: %s", type(block).__name__)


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
    # 先完整 dump 消息结构，确认 SDK 实际返回的字段名
    try:
        raw = {
            k: _truncate(str(v), 200)
            for k, v in message.__dict__.items()
        }
    except Exception:
        raw = {"_error": "无法读取 __dict__"}
    logger.info("UserMessage raw: %s", raw)

    # 处理 ToolResultBlock（SDK 直接返回的 block 对象）
    content = getattr(message, "content", None)
    if isinstance(content, list):
        for block in content:
            if isinstance(block, dict):
                block_dict = block
            else:
                # 可能是 ToolResultBlock 对象，提取其属性
                block_dict = getattr(block, "__dict__", {})
                if not block_dict:
                    continue
            # 支持 ToolResultBlock 的字段名
            tool_use_id = (
                block_dict.get("tool_use_id", "")
                or block_dict.get("tool_use_id", "")
            )
            content_val = block_dict.get("content", "")
            is_err = block_dict.get("is_error", False)
            if tool_use_id:
                formatted = _format_tool_result(tool_use_id, content_val, is_err)
                logger.debug("分发 tool_result: id=%s is_err=%s", tool_use_id, is_err)
                emit_output(formatted, f"tool_result({tool_use_id})")


def handle_result_message(
    message: ResultMessage,
    emit_output: EmitOutput,
    emit_error: EmitError,
    emit_usage=None,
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
    if usage and emit_usage:
        emit_usage(usage)
