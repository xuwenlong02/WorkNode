"""ClaudeAgentOptions 构建器"""

import json
import os
from pathlib import Path
from typing import Optional

from claude_agent_sdk import ClaudeAgentOptions, list_sessions, list_sessions_from_store

from .config import ClaudeConfig
from .constants import MAX_INPUT_LENGTH
from .utils import get_tools
from .logger import logger

# 会话镜像存储为可选插件（宿主项目提供 core.session_store.build_session_store；
# 未安装时功能自动关闭，不影响库本身运行）
try:
    from core.session_store import build_session_store as _build_session_store
except ImportError:
    _build_session_store = None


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


async def check_session_exists(
    config: ClaudeConfig,
    emit_output,
) -> tuple[Optional[bool], list]:
    """检查 session 是否存在，返回 (exists, sessions)。

    同时检查本地磁盘（~/.claude/projects）与自定义 SessionStore
    （<项目>/.workbuddy/sessions），store 里的老会话同样可 resume。
    """
    if not (config.resume and config.session_id):
        logger.debug("session 检查跳过: resume=%s session_id=%s", config.resume, config.session_id)
        return None, []
    project_dir = config.cwd or os.getcwd()

    # 1. 本地磁盘会话
    sessions = []
    session_exists = False
    try:
        sessions = list_sessions(directory=project_dir, limit=100)
        session_exists = any(
            getattr(s, 'session_id', None) == config.session_id
            for s in sessions
        )
    except Exception as e:
        logger.warning("session 检查异常 (list_sessions 失败): %s", e, exc_info=True)
        if emit_output:
            emit_output(
                f"[WARN] list_sessions 失败，将尝试 resume 并降级: {e}",
                "system:warn"
            )

    # 2. SessionStore 镜像（本地被清理后仍可从 store 恢复）
    if not session_exists and config.enable_session_store and config.cwd and _build_session_store:
        try:
            store = _build_session_store(config.cwd)
            store_sessions = await list_sessions_from_store(
                store, directory=config.cwd, limit=100
            )
            if any(
                getattr(s, 'session_id', None) == config.session_id
                for s in store_sessions
            ):
                session_exists = True
                logger.info("SessionStore 命中会话: %s", config.session_id)
        except Exception as e:
            logger.warning("SessionStore 检查失败: %s", e)

    logger.info(
        "session 检查: dir=%s 目标=%s 结果=%s (本地 %d 个 session)",
        project_dir, config.session_id, '存在' if session_exists else '不存在', len(sessions),
    )
    if emit_output:
        emit_output(
            f"[INFO] 检查 session {config.session_id}: "
            f"{'存在' if session_exists else '不存在'}",
            "system:info"
        )
    return session_exists, sessions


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


def _user_settings_env() -> dict[str, str]:
    """读取 CLI 用户 settings.json 的 env 块。

    Claude Code 用 settings.json 的 env 块向运行时进程注入环境变量（典型如
    ANTHROPIC_AUTH_TOKEN / ANTHROPIC_BASE_URL 网关认证，该机器无 OAuth
    .credentials.json，全部认证都在这里）。SDK 在 resume+session_store 时会用
    临时 CLAUDE_CONFIG_DIR 物化会话，`_copy_auth_files` 只复制
    .credentials.json/.claude.json、**不复制 settings.json**，子进程读不到
    env 块 → 报 "Not logged in · Please run /login"。这里把 env 块提前取出，
    经 opts["env"] 注入后无论配置目录是否被重定向，子进程都能拿到认证变量。
    """
    config_dir = os.environ.get("CLAUDE_CONFIG_DIR") or str(Path.home() / ".claude")
    settings_path = os.path.join(config_dir, "settings.json")
    try:
        with open(settings_path, "r", encoding="utf-8") as f:
            env_block = json.load(f).get("env") or {}
        if isinstance(env_block, dict):
            return {str(k): str(v) for k, v in env_block.items()}
    except Exception:
        pass
    return {}


def apply_auth_env(opts: dict, config: ClaudeConfig) -> None:
    """把用户 settings.json 的 env 块注入 opts，保证认证变量不丢失。"""
    if opts.get("env"):
        return  # 已显式设置，不覆盖
    env_block = _user_settings_env()
    if env_block:
        opts["env"] = env_block
        logger.info("已注入 settings.json env 块 (%d 个变量)", len(env_block))


def apply_session_store(opts: dict, config: ClaudeConfig) -> None:
    """把自定义 SessionStore 挂到 opts（镜像转录到 <项目>/.workbuddy/sessions/）"""
    if not (config.enable_session_store and config.cwd and _build_session_store):
        return
    try:
        opts["session_store"] = _build_session_store(config.cwd)
        opts["session_store_flush"] = "batched"
        logger.info("已启用自定义 SessionStore: %s", config.cwd)
    except Exception as e:
        logger.warning("注册 SessionStore 失败: %s", e)


def build_options(
    config: ClaudeConfig,
    session_exists: Optional[bool],
    emit_output=None,
) -> ClaudeAgentOptions:
    """构建完整的 ClaudeAgentOptions"""
    opts = build_base_opts(config)
    add_optional_opts(opts, config)
    apply_auth_env(opts, config)
    apply_session_store(opts, config)
    resolve_session_control(opts, config, session_exists, emit_output)
    return ClaudeAgentOptions(**opts)
