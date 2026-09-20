"""SDK 消息处理"""

import difflib
import json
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

from .logger import logger, _truncate


# 类型别名
EmitOutput = Callable[[str, str], None]
EmitError = Callable[[str], None]


def build_usage_summary(message: ResultMessage) -> dict:
    """把 ResultMessage 的用量精简成 UI 需要的字段集（不再一股脑把所有键塞进 a 表格）。

    优先读 ``model_usage``（每个模型的明细，含 cache 与 costUSD）；缺失时回退到
    ``usage``（按 ``input_tokens`` 下划线形式命名）。返回键：
      model / input_tokens / output_tokens / cache_read_tokens /
      cache_creation_tokens / cost_usd
    无可用数据时返回 {}（调用方不展示）。
    """
    mu = getattr(message, "model_usage", None)
    usage = getattr(message, "usage", None) or {}
    total_cost = getattr(message, "total_cost_usd", None)

    inp = out = cr = cc = 0
    models: list[str] = []
    if mu and isinstance(mu, dict):
        for mname, mv in mu.items():
            if not isinstance(mv, dict):
                continue
            models.append(str(mv.get("canonicalModel") or mname))
            inp += int(mv.get("inputTokens") or 0)
            out += int(mv.get("outputTokens") or 0)
            cr += int(mv.get("cacheReadInputTokens") or 0)
            cc += int(mv.get("cacheCreationInputTokens") or 0)
        if total_cost is None:
            for mv in mu.values():
                if isinstance(mv, dict) and mv.get("costUSD"):
                    total_cost = mv.get("costUSD")
                    break
    else:
        inp = int(usage.get("input_tokens", 0) or 0)
        out = int(usage.get("output_tokens", 0) or 0)
        cr = int(usage.get("cache_read_input_tokens", 0) or 0)
        cc = int(usage.get("cache_creation_input_tokens", 0) or 0)

    summary: dict = {}
    if models:
        # 多个模型（如发生 fallback）时用「 + 」连接，避免丢掉用了哪个模型的真实信息
        unique = list(dict.fromkeys(models))
        summary["model"] = " + ".join(unique) if len(unique) > 1 else unique[0]
    if inp or out or cr or cc or total_cost is not None:
        summary["input_tokens"] = inp
        summary["output_tokens"] = out
        summary["cache_read_tokens"] = cr
        summary["cache_creation_tokens"] = cc
        if total_cost is not None:
            summary["cost_usd"] = float(total_cost)
        # 轮数（num_turns）：代表整轮 exchange 的往返数；失败/空 run 为 0，不展示
        nt = getattr(message, "num_turns", 0) or 0
        if nt:
            summary["num_turns"] = int(nt)
    return summary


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


def _fmt_usage_compact(data: dict) -> str:
    """从 progress/usage 的 data 里提取简洁的费用/令牌摘要（无可展示内容返回空串）。"""
    parts = []
    cost = data.get("cost") or data.get("total_cost")
    if isinstance(cost, dict):
        cost = cost.get("total_cost_usd") or cost.get("value")
    if isinstance(cost, (int, float)) and cost:
        parts.append(f"cost=${float(cost):.4f}")
    tokens = data.get("tokens") or {}
    if isinstance(tokens, dict):
        inp = tokens.get("input")
        out = tokens.get("output")
        if inp is not None or out is not None:
            parts.append(f"in={inp or 0} out={out or 0}")
    return " ".join(parts)


def handle_system_message(message: SystemMessage, emit_output: EmitOutput) -> None:
    """处理 SystemMessage（含其子类 TaskStarted/TaskProgress/TaskNotification/
    TaskUpdated/MirrorError/HookEvent：都带 subtype + data 字段）。

    SDK dataclass: subtype: str, data: dict[str, Any]
    原则：任何 SystemMessage 都要在 AI 输出面板可见，未知 subtype 兜底打印 data。
    """
    subtype = getattr(message, "subtype", None) or ""
    data = getattr(message, "data", {})
    if not isinstance(data, dict):
        data = {}

    if subtype == "init":
        sid = data.get("session_id")
        if sid:
            logger.info("SystemMessage init: session_id=%s", sid)
            # 让用户看到会话已建立（否则长时间无输出会被误以为没信息）
            emit_output(f"📡 会话已建立: {sid}", f"system:{subtype}")
        # 初始化系统信息文本
        cwd = data.get("cwd", "")
        model = data.get("model", "")
        if cwd or model:
            info_parts = [f"cwd: {cwd}" if cwd else "", f"model: {model}" if model else ""]
            emit_output("\n".join(p for p in info_parts if p), f"system:{subtype}")
    elif subtype == "status":
        # 关键"活着"信号：AI 处理进度（如 Sampling / Processing），UI 去重展示
        status = data.get("status", "")
        if status:
            logger.debug("SystemMessage status: %s", status)
            emit_output(f"⏳ {status}", f"system:{subtype}")
    elif subtype == "compact":
        compact_text = data.get("text", "")
        if compact_text:
            emit_output(compact_text, f"system:{subtype}")
    elif subtype == "informational":
        # 信息性消息（如模型无法恢复、自动压缩通知），字段可能是 message/content
        info = data.get("message") or data.get("content") or data.get("text", "")
        if info:
            logger.debug("SystemMessage informational: %s", _truncate(str(info), 200))
            emit_output(f"ℹ️ {info}", f"system:{subtype}")
    elif subtype == "progress":
        # 流式进度（费用/令牌），频率高，UI 侧节流展示
        summary = _fmt_usage_compact(data)
        if summary:
            emit_output(f"📈 {summary}", f"system:{subtype}")
    elif subtype == "usage":
        # 会话用量汇总（费用/令牌）
        summary = _fmt_usage_compact(data)
        if summary:
            emit_output(f"📊 {summary}", f"system:{subtype}")
    elif subtype == "input":
        # Claude 正在执行的输入（工具输入 / 提示词），截断展示
        prompt = data.get("prompt", "")
        if prompt:
            emit_output(f"✏️ 输入: {_truncate(str(prompt), 300)}", f"system:{subtype}")
    elif subtype == "mirror_error":
        # SessionStore 镜像失败（非致命）
        key = data.get("key") or getattr(message, "key", "")
        error = data.get("error") or getattr(message, "error", "")
        if error:
            emit_output(f"⚠️ SessionStore 镜像失败: key={key} {error}", f"system:{subtype}")
    elif subtype.startswith("task_"):
        # 后台任务系统消息（task_started/task_progress/task_notification/task_updated）
        desc = data.get("description") or data.get("text", "")
        if desc:
            logger.debug("SystemMessage task: subtype=%s desc=%s", subtype, _truncate(str(desc), 100))
            emit_output(f"⏳ 后台任务: {desc}", f"system:{subtype}")
    elif subtype == "thinking_tokens":
        # 高频思考令牌遥测（每 ~1 token 一条，estimated_tokens_delta≈1）：
        # 不展示原始 JSON。只发射紧凑单行，由 UI 侧节流 + 原地更新
        # （同一位置内容变化，不换行堆积，见 main_window._handle_ai_output）
        tokens = data.get("estimated_tokens")
        if tokens:
            logger.debug("SystemMessage thinking_tokens: estimated=%s", tokens)
            emit_output(f"💭 思考中 ({tokens} tokens)", f"system:{subtype}")
    else:
        # 未知 subtype：取常见文本字段；都没有则兜底打印整个 data，保证信息不丢
        text = (data.get("text") or data.get("message") or data.get("content")
                or data.get("description") or "")
        if text:
            logger.debug("分发 system: subtype=%s text=%s", subtype, _truncate(str(text), 100))
            emit_output(str(text), f"system:{subtype}")
        elif data:
            dump = json.dumps(data, ensure_ascii=False, default=str)
            logger.debug("分发 system(unknown): subtype=%s data=%s", subtype, _truncate(dump, 200))
            emit_output(f"[system:{subtype}] {_truncate(dump, 300)}", f"system:{subtype}")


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


def _extract_file_diff(tool_use_result) -> Optional[tuple]:
    """从工具结果中提取文件修改内容 (path, old, new)；非文件修改返回 None。

    兼容 Edit/MultiEdit（oldString/newString）与 Write（type=create / content）：
    - Edit: {'filePath': ..., 'oldString': ..., 'newString': ...}
    - Write: {'type': 'create', 'filePath': ..., 'content': ...}
    """
    if not isinstance(tool_use_result, dict):
        return None
    path = tool_use_result.get("filePath") or tool_use_result.get("file_path") or ""
    old = tool_use_result.get("oldString") or tool_use_result.get("old_string")
    new = tool_use_result.get("newString") or tool_use_result.get("new_string")
    if isinstance(old, str) and isinstance(new, str):
        return path, old, new
    # Write 新建文件：type == "create"，或带 filePath+content
    if tool_use_result.get("type") == "create":
        content = tool_use_result.get("content")
        if isinstance(content, str):
            return path, "", content
    if path and isinstance(tool_use_result.get("content"), str):
        return path, "", tool_use_result["content"]
    return None


def _build_diff_text(old_str: str, new_str: str) -> str:
    """基于 difflib 生成 unified diff 文本（去掉 ---/+++ 文件名行，限制行数）。"""
    diff = difflib.unified_diff(
        old_str.splitlines(),
        new_str.splitlines(),
        lineterm="",
        n=1,
    )
    lines = [ln for ln in diff if not ln.startswith(("---", "+++"))]
    MAX_LINES = 150
    if len(lines) > MAX_LINES:
        lines = lines[:MAX_LINES] + [f"... (差异超过 {MAX_LINES} 行，已截断)"]
    return "\n".join(lines)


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

    # 尝试提取结构化文件修改（Edit/Write），用差异替代通用结果文本
    file_diff = _extract_file_diff(getattr(message, "tool_use_result", None))
    diff_text = _build_diff_text(file_diff[1], file_diff[2]) if file_diff else None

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
                if diff_text is not None:
                    # 文件修改类工具：展示代码差异（只发一次）
                    logger.debug("分发 tool_diff: id=%s", tool_use_id)
                    emit_output(diff_text, f"tool_diff({tool_use_id})")
                    diff_text = None
                    continue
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
    model_usage = getattr(message, "model_usage", None) or {}
    # 同时 log usage 与 model_usage：build_usage_summary 优先读 model_usage，
    # 网关（如 glm 走 Anthropic 兼容）可能两者语义不一致，须留原始值排查口径。
    logger.info(
        "ResultMessage: subtype=%s is_error=%s result=%s usage=%s model_usage=%s",
        subtype, is_err, _truncate(result, 200), usage, model_usage,
    )
    if result:
        if is_err:
            # 网关 400 "Prompt exceeds max length" 以 ResultMessage 错误抛给宿主
            # （非异常），原样透传用户看不懂。识别后换成可执行的中文提示。
            # 传输缓冲超限（单条消息 > max_buffer_size）同理，走同一识别模式。
            from .constants import (
                buffer_overflow_message,
                is_buffer_overflow,
                is_prompt_too_long,
                prompt_too_long_message,
            )

            if is_prompt_too_long(result):
                emit_error(prompt_too_long_message())
            elif is_buffer_overflow(result):
                emit_error(buffer_overflow_message())
            else:
                emit_error(result)
        else:
            emit_output(result, subtype)
    # 只把 UI 需要的精简字段上报（模型/输入输出 token/缓存/费用），
    # 不再把原始 usage dict 里的大量内部键一股脑浮给面板。
    summary = build_usage_summary(message)
    if summary and emit_usage:
        emit_usage(summary)
