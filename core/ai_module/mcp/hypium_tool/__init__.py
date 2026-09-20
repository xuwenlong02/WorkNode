"""hypium-tool：鸿蒙设备 UI 自动化进程内 MCP 包。

对外只暴露三样（均不触发 hypium import，宿主没装 hypium 也能安全 import）：
- ``HYPIUM_SERVER_NAME``：进程内 MCP 服务器名（``mcp__hypium__*``）。
- ``HYPIUM_TOOL_NAMES``：SDK 完整工具名列表（注册到 allowed_tools 用）。
- ``build_hypium_mcp_server()``：构建服务器配置；hypium 未装时返回 None。

工具语义——MCP 不直接写测试用例，而是把设备操作封装成原语；SKILL 的
「防瞎跑 / safe_wait / 失败即停 / finally 释放」写死在 safe_ops 与
driver_manager 内部，agent 只管调用工具、拼测试流程。
"""

from .server import (
    HYPIUM_SERVER_NAME,
    HYPIUM_TOOL_NAMES,
    build_hypium_mcp_server,
)

__all__ = [
    "HYPIUM_SERVER_NAME",
    "HYPIUM_TOOL_NAMES",
    "build_hypium_mcp_server",
]
