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
- skills.py: 技能注册表（提示词模板扩展，宿主按名注入）
- actions.py: 动作注册表（宿主 Python 函数 → 进程内 MCP 工具）
"""

from importlib import import_module

# Reading configuration, history or usage must not initialize the SDK client.
_EXPORT_MODULES = {
    'ClaudeConfig': 'config',
    **dict.fromkeys(('run_claude', 'stop_claude', 'force_kill_claude',
                    'is_claude_running', 'remove_client', 'run_client_key'), 'client'),
    **dict.fromkeys(('SkillRegistry', 'Skill', 'get_skill_registry'), 'skills'),
    **dict.fromkeys(('ActionRegistry', 'ActionSpec', 'get_action_registry'), 'actions'),
}


def __getattr__(name):
    module = _EXPORT_MODULES.get(name)
    if module is None:
        raise AttributeError(f'module {__name__!r} has no attribute {name!r}')
    value = getattr(import_module(f'.{module}', __name__), name)
    globals()[name] = value
    return value

__all__ = [
    "ClaudeConfig",
    "run_claude",
    "stop_claude",
    "force_kill_claude",
    "is_claude_running",
    "remove_client",
    "run_client_key",
    # 技能扩展
    "SkillRegistry",
    "Skill",
    "get_skill_registry",
    # 动作扩展
    "ActionRegistry",
    "ActionSpec",
    "get_action_registry",
]
