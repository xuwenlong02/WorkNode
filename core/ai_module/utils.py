"""AI 模块工具函数"""

import json
import re as _re


def remove_ansi_escapes(text: str) -> str:
    """移除 ANSI 转义序列"""
    ansi_escape = _re.compile(
        r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])'
    )
    return ansi_escape.sub('', text)


def get_tools(allowed_tools: list[str] | None, strict: bool) -> list[str]:
    """获取工具白名单（返回副本，避免调用方 append 污染模块级常量）"""
    from .constants import (
        DEFAULT_ALLOWED_TOOLS,
        STRICT_ALLOWED_TOOLS,
    )
    if allowed_tools is not None:
        return list(allowed_tools)
    return list(STRICT_ALLOWED_TOOLS) if strict else list(DEFAULT_ALLOWED_TOOLS)


def format_api_error(error_str: str) -> str:
    """格式化 API 错误信息"""
    from .constants import (
        buffer_overflow_message,
        is_buffer_overflow,
        is_prompt_too_long,
        prompt_too_long_message,
    )

    if is_prompt_too_long(error_str):
        return prompt_too_long_message()
    if is_buffer_overflow(error_str):
        return buffer_overflow_message()
    parts = ["[SDK 错误] 调用失败"]
    json_match = _re.search(r'\{.*"error".*\}', error_str, _re.DOTALL)
    if json_match:
        try:
            data = json.loads(json_match.group())
            if isinstance(data, dict):
                status_match = _re.search(
                    r'status code:\s*(\d+)', error_str
                )
                if status_match:
                    parts.append(f"HTTP 状态码: {status_match.group(1)}")
                error_data = data.get("error", {})
                if isinstance(error_data, dict):
                    code = error_data.get("code")
                    msg = error_data.get("message", "")
                    if code:
                        parts.append(f"错误码: {code}")
                    if msg:
                        core_match = _re.search(
                            r'message:\s*<\d+>\s*([^"]+)', msg
                        )
                        if core_match:
                            parts.append(
                                f"原因: {core_match.group(1).strip()}"
                            )
                        else:
                            parts.append(f"原因: {msg[:200]}")
                req_id = data.get("id")
                if req_id:
                    parts.append(f"请求ID: {req_id}")
        except json.JSONDecodeError:
            pass
    if len(parts) == 1:
        parts.append(error_str[:500])
    return "\n".join(parts)
