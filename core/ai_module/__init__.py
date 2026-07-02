"""AI 调用模块 - 基于 Claude Agent SDK 的异步封装

使用 claude_agent_sdk 替代 subprocess 方案，提供更优雅的异步 API 调用。
内部使用 asyncio + ClaudeSDKClient 实现实时流式输出，对外保持接口兼容。

模块结构：
- config.py: ClaudeConfig 配置类
- constants.py: 常量定义
- utils.py: 工具函数
- options_builder.py: ClaudeAgentOptions 构建
- message_handler.py: SDK 消息处理
- client.py: ClaudeAIClient 客户端及 run_claude 入口
"""

from core.ai_module.config import ClaudeConfig
from core.ai_module.client import (
    run_claude,
    stop_claude,
    force_kill_claude,
    is_claude_running,
)

__all__ = [
    "ClaudeConfig",
    "run_claude",
    "stop_claude",
    "force_kill_claude",
    "is_claude_running",
]
