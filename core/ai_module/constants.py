"""AI 模块常量定义"""

# 默认允许的工具列表
# 注意：
# - 裸 "Bash" = 允许**任意** Bash 命令（不只 git/npm/pip/python 前缀）；
#   下方的 Bash(git:*) 等作用域变体保留为冗余兜底（更宽泛规则已覆盖，但旧配置不含裸 Bash）。
# - AskUserQuestion 由 client.py 按需动态注册为 MCP 工具（mcp__worknode__AskUserQuestion），
#   配置了 on_ask_user 回调时自动追加其完整名进 allowed_tools；此处放裸名仅作为
#   「默认勾选 + 对话框展示」的常驻入口（functionally 由 client.py 负责真正放行）。
DEFAULT_ALLOWED_TOOLS = [
    "Bash", "Read", "Write", "Edit", "Glob", "Grep",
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

# 主流模型的默认上下文窗口（token）：上下文镜「📊 Token 占用」堆叠横条用它当比例分母，
# 直观展示「这次的载荷在模型窗口里占多少」。真实窗口以收到 model_usage.contextWindow 为准，
# 未配置/未收到时回退该默认值（glm-5.2 实测 contextWindow=200000，Claude 同档）。
DEFAULT_CONTEXT_WINDOW = 200_000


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


# SDK 读 CLI stdout 的单条消息缓冲上限（SDK 默认仅 1MB，勿回退到默认）。
# 批量工具的结果会聚合进同一条 user 消息流回来：实测模型一口气 Read 4 张旧截图，
# base64 后单条 ≈1.36MB，直接把 run 打死（Failed to decode JSON: JSON message
# exceeded maximum buffer size of 1048576 bytes）。上下文膨胀另有拦截
# （图片 Read deny + hypium_view_shot 预算），传输层不该成为失败点，放到 16MB。
MAX_TRANSPORT_BUFFER_BYTES = 16 * 1024 * 1024


def is_buffer_overflow(text: str) -> bool:
    """判断错误文本是否「单条消息超过传输缓冲上限」（SDK 读 CLI stdout 的 1MB 限制）。"""
    return "exceeded maximum buffer size" in (text or "")


def buffer_overflow_message() -> str:
    """「传输缓冲超限」给用户的可执行提示（区别于晦涩的 SDK 原始报错）。"""
    return (
        "[提示] 单条消息超过传输缓冲上限（Failed to decode JSON: JSON message\n"
        "exceeded maximum buffer size）。\n"
        "最常见原因：一次批量读取多张大文件/图片，结果聚合进同一条消息超大。\n"
        "建议：\n"
        "  • 图片一律走 hypium_view_shot（按路径看小图，勿用 Read 直接读图片）；\n"
        "  • 大文件分次读（Read 指定 offset/limit，不要一口气批量读多个大文件）；\n"
        "  • 重试时减少单次批量并发的工具数量，或先精简后再继续。"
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
