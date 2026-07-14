"""ClaudeAgentOptions 构建器"""

import os
from typing import Optional

from claude_agent_sdk import ClaudeAgentOptions, list_sessions

from core.ai_module.config import ClaudeConfig
from core.ai_module.constants import MAX_INPUT_LENGTH
from core.ai_module.utils import get_tools
from core.ai_module.logger import logger


def check_input_length(user_prompt: str, system_prompt: str) -> tuple[bool, str]:
    """检查输入长度是否超限"""
    total_length = len(user_prompt) + len(system_prompt)
    if total_length <= MAX_INPUT_LENGTH:
        return True, ""
    error_msg = (
        f"[ERROR] 输入长度超过限制 ({total_length} > {MAX_INPUT_LENGTH})\n"
        f"  - user_prompt: {len(user_prompt)} 字符\n"
        f"  - system_prompt: {len(system_prompt)} 字符\n"
        f"  - 总计: {total_length} 字符\n"
        f"请缩短输入内容或分多次调用。"
    )
    return False, error_msg


def check_session_exists(
    config: ClaudeConfig,
    emit_output,
) -> tuple[Optional[bool], list]:
    """检查 session 是否存在，返回 (exists, sessions)"""
    if not (config.resume and config.session_id):
        logger.debug("session 检查跳过: resume=%s session_id=%s", config.resume, config.session_id)
        return None, []
    try:
        project_dir = config.cwd or os.getcwd()
        sessions = list_sessions(directory=project_dir, limit=100)
        session_exists = any(
            getattr(s, 'session_id', None) == config.session_id
            for s in sessions
        )
        logger.info(
            "session 检查: dir=%s 目标=%s 结果=%s (共 %d 个 session)",
            project_dir, config.session_id, '存在' if session_exists else '不存在', len(sessions),
        )
        if emit_output:
            emit_output(
                f"[INFO] 检查 session {config.session_id}: "
                f"{'存在' if session_exists else '不存在'}",
                "system:info"
            )
        return session_exists, sessions
    except Exception as e:
        logger.warning("session 检查异常 (list_sessions 失败): %s", e, exc_info=True)
        if emit_output:
            emit_output(
                f"[WARN] list_sessions 失败，将尝试 resume 并降级: {e}",
                "system:warn"
            )
        return None, []


def build_system_prompt_config(config: ClaudeConfig) -> dict:
    """构建 system_prompt 配置"""
    if config.system_prompt:
        return {
            "type": "preset",
            "preset": "claude_code",
            "append": config.system_prompt,
        }
    return {
        "type": "preset",
        "preset": "claude_code",
    }


def build_base_opts(config: ClaudeConfig) -> dict:
    """构建基础 opts 字典"""
    opts: dict = {
        "allowed_tools": get_tools(config.allowed_tools, config.strict),
        "permission_mode": config.permission_mode,
    }
    if config.max_turns is not None:
        opts["max_turns"] = config.max_turns
    if config.strict:
        opts["disallowed_tools"] = ["WebSearch", "WebFetch"]
    opts["system_prompt"] = build_system_prompt_config(config)
    return opts


def add_optional_opts(opts: dict, config: ClaudeConfig) -> None:
    """添加可选参数到 opts"""
    if config.model:
        opts["model"] = config.model
    if config.cwd:
        opts["cwd"] = config.cwd
    if config.add_dirs:
        opts["add_dirs"] = config.add_dirs
    if config.settings:
        opts["settings"] = config.settings
    if config.setting_sources is not None:
        opts["setting_sources"] = config.setting_sources


def resolve_session_control(
    opts: dict,
    config: ClaudeConfig,
    session_exists: Optional[bool],
    emit_output,
) -> None:
    """根据 session 存在性决定会话控制参数"""
    if not config.session_id:
        return
    if config.resume and session_exists is True:
        opts["resume"] = config.session_id
        if config.fork_session:
            opts["fork_session"] = True
    elif config.resume and session_exists is False:
        opts["session_id"] = config.session_id
        if emit_output:
            emit_output(
                f"[INFO] 会话 {config.session_id} 不存在，创建新会话",
                "system:info"
            )
    elif config.resume and session_exists is None:
        opts["resume"] = config.session_id
        if config.fork_session:
            opts["fork_session"] = True
    else:
        opts["session_id"] = config.session_id


def build_options(
    config: ClaudeConfig,
    session_exists: Optional[bool],
    emit_output=None,
) -> ClaudeAgentOptions:
    """构建完整的 ClaudeAgentOptions"""
    opts = build_base_opts(config)
    add_optional_opts(opts, config)
    resolve_session_control(opts, config, session_exists, emit_output)
    return ClaudeAgentOptions(**opts)
