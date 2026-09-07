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

# Claude 自带工具全集（来自 docs/claude-agent-sdk使用.md 的工具参考章节）。
# 供每项目 AI 配置对话框「工具」页展示：用户在全集里勾选本项目需要允许的工具。
# 含作用域变体（Bash(python:*)）与参考文档列举的全部工具名（BashOutput/Monitor/
# NotebookEdit/KillBash/ExitPlanMode/ListMcpResources/ReadMcpResource/Agent/Skill 等）。
# 说明：AskUserQuestion 由 client.py 按需动态注册，放在全集里仅供勾选。
ALL_BUILTIN_TOOLS: tuple[str, ...] = (
    "Bash", "Bash(git:*)", "Bash(npm:*)", "Bash(pip:*)", "Bash(python:*)", "BashOutput",
    "Read", "Write", "Edit", "Glob", "Grep",
    "NotebookEdit", "WebFetch", "WebSearch",
    "TodoWrite", "TaskCreate", "TaskUpdate", "TaskGet", "TaskList", "TaskStop",
    "KillBash", "ExitPlanMode",
    "ListMcpResources", "ReadMcpResource",
    "Monitor", "Agent", "Skill", "AskUserQuestion",
)

# 最大输入长度限制（字符级兜底：防病理化超长多字节输入）
MAX_INPUT_LENGTH = 262144

# 网关按 **token** 限长，字符级 262144 太宽松：中文每字≈1 token，262144 字符
# 可达 13 万+ token，再加 CLI 工具定义与 resume 会话历史必然超窗
# → "API Error: 400 Prompt exceeds max length"。
# 这里给「新 prompt（system+user+skill 注入）」一个保守令牌预算：128k 窗口下
# 预留工具定义（~1-2万）+ 会话历史 + 生成输出余量，超过即逐段裁剪最不关键的注入段。
MAX_INPUT_TOKENS = 64_000


def estimate_tokens(text: str) -> int:
    """粗略估算 token 数：CJK 每字≈1 token，其余按 ~4 字符/token。

    用于在发送前判断 prompt 是否逼近网关限长（不追求精确，取保守上界即可：
    宁可误判多裁一点，也不能放一个必超窗的请求出去）。
    """
    if not text:
        return 0
    cjk = other = 0
    for ch in text:
        cp = ord(ch)
        if (
            (0x4E00 <= cp <= 0x9FFF)  # CJK 统一表意文字（含扩展）
            or (0x3000 <= cp <= 0x303F)  # CJK 标点
            or (0xF900 <= cp <= 0xFAFF)  # CJK 兼容表意
            or (0xFE30 <= cp <= 0xFE4F)  # CJK 兼容形式
            or (0xFF00 <= cp <= 0xFFEF)  # 全角形式
        ):
            cjk += 1
        else:
            other += 1
    return cjk + other // 4 + 1


def is_prompt_too_long(text: str) -> bool:
    """判断错误文本是否提示「提示词超长」（网关 400 max length）。

    SDK 把它以 ``ResultMessage is_error=True`` 的形式抛给宿主（非异常），
    且真实原因在 ``result`` 字符串里，需据此识别并给出可执行的提示。
    """
    t = (text or "").lower()
    return ("exceeds max length" in t) or (
        "max length" in t and ("prompt" in t or "input" in t)
    ) or ("too long" in t and "prompt" in t)


def prompt_too_long_message() -> str:
    """「提示词过长」给用户的可执行提示（区别于晦涩的 API 原始报错）。

    触发源：新 prompt 超 token 预算 → 已在发送前被 check_input_length 拦截；
    能走到这里的通常是 resume 的**会话历史**撑爆了窗口（新 prompt 已裁剪）。
    """
    return (
        "[提示] 提示词过长（API 400: Prompt exceeds max length）。\n"
        "可能原因与建议：\n"
        "  • 本步骤工作内容 / 任务列表 / 项目规格过大 → 已自动裁剪尾部，若仍超限请精简后再试；\n"
        "  • 正在 resume 的会话历史太长 → 建议用「📄 新会话（继承结论）」开一个不带完整历史的新会话；\n"
        "  • 知识库 / 技能模板注入过多 → 取消「包含任务列表」或减少技能勾选后再试。"
    )


def clip_to_tokens(text: str, budget: int, marker: str = "\n…（内容过长已按篇幅截断，必要时分次提问）") -> str:
    """把 text 从尾部截断，使 token 估算不超过 budget（保留开头，末尾加截断标记）。

    确定性、单调（预算越小结果越短）；仅在确实超预算时才裁剪，正常内容原样返回。
    """
    if not text:
        return ""
    if estimate_tokens(text) <= budget:
        return text
    # 二分逼近最长前缀长度，使 estimate_tokens(prefix) <= budget
    low, high = 0, len(text)
    while low < high:
        mid = (low + high + 1) // 2
        if estimate_tokens(text[:mid]) <= budget:
            low = mid
        else:
            high = mid - 1
    return text[:low].rstrip() + marker
