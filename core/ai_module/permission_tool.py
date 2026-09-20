"""Attach the host permission bridge to SDK options."""
from claude_agent_sdk import ClaudeAgentOptions
from core.bridge.permission import (
    PermissionBridge, get_bridge, register_bridge, unregister_bridge,
    resolve_any, format_tool_input,
)
from .logger import logger


def register_permission_callback(
    options: ClaudeAgentOptions,
    config,
    bridge: PermissionBridge | None = None,
) -> None:
    """config.on_permission_request 存在时，把桥接器挂到 options.can_use_tool。

    由 client.py 在每次构建/重建 options 后调用（hook 重建与 resume 降级
    重建的路径都要带上，否则权限卡片在那些路径下失效）。

    Args:
        bridge: 本 run 专属桥（多项目并行，_allow_all/回调随实例隔离）；
            None 时走 legacy 全局单例（tests/旧调用方兼容）。
    """
    if not getattr(config, "on_permission_request", None):
        return
    target = bridge if bridge is not None else get_bridge()
    target.configure(config.on_permission_request)
    options.can_use_tool = target.ask
    logger.info("已注册 can_use_tool 权限桥%s", "（per-run）" if bridge is not None else "")
