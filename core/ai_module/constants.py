"""AI 模块常量定义"""

# 默认允许的工具列表
DEFAULT_ALLOWED_TOOLS = [
    "Read", "Write", "Edit", "Glob", "Grep",
    "Bash(git:*)", "Bash(npm:*)", "Bash(pip:*)", "Bash(python:*)",
    "WebSearch", "WebFetch",
    "TaskCreate", "TaskGet", "TaskList", "TaskUpdate", "TaskStop",
    "AskUserQuestion",
]

# 严格模式允许的工具列表（不含 WebSearch/WebFetch）
STRICT_ALLOWED_TOOLS = [
    "Read", "Write", "Edit", "Glob", "Grep",
    "Bash(git:*)", "Bash(npm:*)", "Bash(pip:*)", "Bash(python:*)",
    "TaskCreate", "TaskGet", "TaskList", "TaskUpdate", "TaskStop",
    "AskUserQuestion",
]

# 最大输入长度限制
MAX_INPUT_LENGTH = 262144
