"""ClaudeAgentOptions 构建器"""

import json
import os
from pathlib import Path
from typing import Optional

from claude_agent_sdk import ClaudeAgentOptions, list_sessions, list_sessions_from_store

from .config import ClaudeConfig
from .constants import MAX_INPUT_LENGTH, MAX_INPUT_TOKENS, MAX_TRANSPORT_BUFFER_BYTES, estimate_tokens
from .utils import get_tools
from .logger import logger

# ClaudeAgentOptions 实际支持的字段集（防止写入 SDK 不认识的键导致 TypeError）。
# tier_models / system_prompt_preset 等虽在 ClaudeConfig 上有，但 SDK 无对应选项——
# 前者只是标注留档，后者由 build_system_prompt_config 落地，均不写入 opts。
_SUPPORTED_OPTIONS = frozenset(
    getattr(ClaudeAgentOptions, "__dataclass_fields__", {}).keys()
)


def _set_if_supported(opts: dict, name: str, value) -> None:
    """只有当 ClaudeAgentOptions 真的有该字段时才写入 opts，否则静默跳过。"""
    if name in _SUPPORTED_OPTIONS:
        opts[name] = value

# 会话镜像存储为可选插件（宿主项目提供 core.ai_module.session_store.build_session_store；
# 未安装时功能自动关闭，不影响库本身运行）
try:
    from core.ai_module.session_store import build_session_store as _build_session_store
except ImportError:
    _build_session_store = None


def check_input_length(user_prompt: str, system_prompt: str) -> tuple[bool, str]:
    """检查输入长度是否超限。

    双重门槛：
    1.  字符级兜底（MAX_INPUT_LENGTH=262144）：防病理化超长输入。
    2.  令牌级预算（MAX_INPUT_TOKENS）：网关按 token 限长，中文每字≈1 token，
        字符数会低估真实 token（尤其再加 CLI 工具定义 + resume 会话历史后更易超窗）。
        这里对「新 prompt」先做令牌预估，超预算即中止（由调用方在上游已尽量裁剪，
        仍超则说明用户输入本身过大，给出明确可执行提示）。
    """
    total_length = len(user_prompt) + len(system_prompt)
    if total_length > MAX_INPUT_LENGTH:
        error_msg = (
            f"[ERROR] 输入长度超过限制 ({total_length} > {MAX_INPUT_LENGTH})\n"
            f"  - user_prompt: {len(user_prompt)} 字符\n"
            f"  - system_prompt: {len(system_prompt)} 字符\n"
            f"  - 总计: {total_length} 字符\n"
            f"请缩短输入内容或分多次调用。"
        )
        return False, error_msg

    total_tokens = estimate_tokens(user_prompt) + estimate_tokens(system_prompt)
    if total_tokens > MAX_INPUT_TOKENS:
        error_msg = (
            f"[ERROR] 输入 token 数超过限制 ({total_tokens} > {MAX_INPUT_TOKENS})\n"
            f"  - user_prompt: {len(user_prompt)} 字符 (~{estimate_tokens(user_prompt)} token)\n"
            f"  - system_prompt: {len(system_prompt)} 字符 (~{estimate_tokens(system_prompt)} token)\n"
            f"  - CLI 还会额外注入工具定义与历史会话，实际占用更大\n"
            f"请缩短当前步骤内容 / 任务列表 / 项目规格，或开新会话（摘要续接）后重试。"
        )
        return False, error_msg

    return True, ""


async def check_session_exists(
    config: ClaudeConfig,
    emit_output,
) -> tuple[Optional[bool], list]:
    """检查 session 是否存在，返回 (exists, sessions)。

    同时检查本地磁盘（~/.claude/projects）与自定义 SessionStore
    （<项目>/.worknode/sessions），store 里的老会话同样可 resume。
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
    """构建 system_prompt 配置，preset 由配置字段决定（缺省 claude_code）。"""
    preset = config.system_prompt_preset or "claude_code"
    if config.system_prompt or config.system_prompt_append:
        return {
            "type": "preset",
            "preset": preset,
            "append": (config.system_prompt + ("\n" if config.system_prompt else "") + config.system_prompt_append),
        }
    return {
        "type": "preset",
        "preset": preset,
    }


def build_base_opts(config: ClaudeConfig) -> dict:
    """构建基础 opts 字典"""
    opts: dict = {
        "allowed_tools": get_tools(config.allowed_tools, config.strict),
        "permission_mode": config.permission_mode,
    }
    if config.max_turns is not None:
        opts["max_turns"] = config.max_turns
    # disallowed_tools：显式配置为主；strict 时默认补 WebSearch/WebFetch（不重复）
    disallowed = list(config.disallowed_tools or [])
    if config.strict:
        for extra in ("WebSearch", "WebFetch"):
            if extra not in disallowed:
                disallowed.append(extra)
    if disallowed:
        _set_if_supported(opts, "disallowed_tools", disallowed)
    if config.mcp_servers:
        _set_if_supported(opts, "mcp_servers", config.mcp_servers)
    if config.permission_prompt_tool_name:
        _set_if_supported(opts, "permission_prompt_tool_name", config.permission_prompt_tool_name)
    opts["system_prompt"] = build_system_prompt_config(config)
    # 传输缓冲上限（勿回退到 SDK 默认 1MB）：批量工具结果聚合进单条消息实测会超
    # （4 张旧截图 base64 ≈1.36MB 直接打死 run），详见 constants.MAX_TRANSPORT_BUFFER_BYTES
    _set_if_supported(opts, "max_buffer_size", MAX_TRANSPORT_BUFFER_BYTES)
    return opts


def add_optional_opts(opts: dict, config: ClaudeConfig) -> None:
    """添加可选参数到 opts（模型/预算/思考/输出格式等，全部经 hasattr 守卫）"""
    if config.model:
        opts["model"] = config.model
    if config.fallback_model:
        _set_if_supported(opts, "fallback_model", config.fallback_model)
    if config.cwd:
        opts["cwd"] = config.cwd
    if config.add_dirs:
        opts["add_dirs"] = config.add_dirs
    if config.settings:
        opts["settings"] = config.settings
    if config.setting_sources is not None:
        opts["setting_sources"] = config.setting_sources
    if config.max_budget_usd is not None:
        _set_if_supported(opts, "max_budget_usd", config.max_budget_usd)
    if config.max_thinking_tokens is not None:
        _set_if_supported(opts, "max_thinking_tokens", config.max_thinking_tokens)
    if config.thinking:
        _set_if_supported(opts, "thinking", True)
    if config.effort:
        _set_if_supported(opts, "effort", config.effort)
    if config.output_format:
        _set_if_supported(opts, "output_format", config.output_format)
    if config.continue_conversation:
        _set_if_supported(opts, "continue_conversation", True)
    if config.session_store_flush:
        _set_if_supported(opts, "session_store_flush", config.session_store_flush)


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


def apply_ai_env(opts: dict, config: ClaudeConfig) -> None:
    """把项目配置的 env_vars 合并进 opts["env"]。

    在 apply_auth_env 之后调用：opts["env"] 已含 settings.json 的认证变量。
    合并只覆盖项目**显式设置**的键，其余（含 ANTHROPIC_AUTH_TOKEN/ANTHROPIC_BASE_URL
    等认证）原样保留，不用项目配置整表替换掉认证。
    """
    if not config.env_vars:
        return
    project_env: dict[str, str] = {}
    for item in config.env_vars or []:
        if isinstance(item, dict) and item.get("key"):
            project_env[str(item["key"])] = str(item.get("value", ""))
    if not project_env:
        return
    merged = dict(opts.get("env") or {})
    merged.update(project_env)
    opts["env"] = merged
    logger.info("已注入项目 env_vars (%d 个变量)", len(project_env))


def apply_session_store(opts: dict, config: ClaudeConfig) -> None:
    """把自定义 SessionStore 挂到 opts（镜像转录到 <项目>/.worknode/sessions/）"""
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
    apply_ai_env(opts, config)
    apply_session_store(opts, config)
    resolve_session_control(opts, config, session_exists, emit_output)
    return ClaudeAgentOptions(**opts)
