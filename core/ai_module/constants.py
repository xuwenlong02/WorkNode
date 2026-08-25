"""AI 模块常量定义"""

# 默认允许的工具列表
# 注意：AskUserQuestion 由 client.py 动态注册为 MCP 工具（mcp__workbuddy__AskUserQuestion），
# 仅在配置了 on_ask_user 回调时才会加入 allowed_tools，避免引用未注册的工具。
DEFAULT_ALLOWED_TOOLS = [
    "Read", "Write", "Edit", "Glob", "Grep",
    "Bash(git:*)", "Bash(npm:*)", "Bash(pip:*)", "Bash(python:*)",
    "WebSearch", "WebFetch",
    "TaskCreate", "TaskGet", "TaskList", "TaskUpdate", "TaskStop",
]

# 严格模式允许的工具列表（不含 WebSearch/WebFetch）
STRICT_ALLOWED_TOOLS = [
    "Read", "Write", "Edit", "Glob", "Grep",
    "Bash(git:*)", "Bash(npm:*)", "Bash(pip:*)", "Bash(python:*)",
    "TaskCreate", "TaskGet", "TaskList", "TaskUpdate", "TaskStop",
]

# 最大输入长度限制
MAX_INPUT_LENGTH = 262144
