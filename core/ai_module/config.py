"""Claude AI 调用配置类"""

from dataclasses import dataclass, field
from typing import Callable, Optional


@dataclass
class ClaudeConfig:
    """Claude 调用配置。所有可选参数都在这里，run_claude 签名不再膨胀。"""

    system_prompt: str = ""
    session_id: Optional[str] = None
    resume: bool = False
    cwd: Optional[str] = None
    add_dirs: Optional[list[str]] = None
    model: Optional[str] = "glm-5.2"
    compact: bool = False
    init: bool = False
    clear: bool = False
    output_format: str = "stream-json"
    max_turns: Optional[int] = None
    allowed_tools: Optional[list[str]] = None
    strict: bool = False
    permission_mode: str = "bypassPermissions"
    settings: Optional[str] = None
    setting_sources: Optional[list[str]] = field(default_factory=lambda: ["user", "project"])
    fork_session: bool = False
    # 会话镜像持久化：把转录写到 <项目>/.worknode/sessions/（可关）
    enable_session_store: bool = True
    # ——— 每项目 AI 配置字段（P0+P1，来自 core.ai_module.ai_config.AIProjectConfig）———
    # 默认 None/空，不影响现有调用；sdk 不支持时 options_builder 不写入 opts
    fallback_model: Optional[str] = None
    tier_models: Optional[dict] = None
    disallowed_tools: Optional[list[str]] = None
    permission_prompt_tool_name: Optional[str] = None
    system_prompt_preset: Optional[str] = None
    system_prompt_append: str = ""
    mcp_servers: Optional[list[dict]] = None
    env_vars: Optional[list[dict]] = None
    max_budget_usd: Optional[float] = None
    continue_conversation: bool = False
    max_thinking_tokens: Optional[int] = None
    thinking: bool = False
    effort: Optional[str] = None
    session_store_flush: Optional[str] = None
    # 技能扩展：按名注入 SkillRegistry 中注册的提示词模板（拼在 user_prompt 前部）
    skills: Optional[list[str]] = None
    # 技能 {{变量}} 占位符渲染值
    skill_variables: Optional[dict] = None
    # 技能名 → 自定义简述覆写（每项目 AI 配置「技能」页用户编辑的注释）；
    # build_prompt 用它替代 SKILL.md 自带简述，不改全局注册表。
    skill_descriptions: Optional[dict] = None
    # 附加目录注释（随配置保存，仅展示/留档，不注入提示词）
    add_dirs_note: Optional[str] = None
    # 动作扩展：ActionRegistry 非空时挂载进程内 MCP 工具（mcp__ai_actions__*）
    enable_actions: bool = True
    # hypium 扩展：鸿蒙设备 UI 自动化进程内 MCP 工具（mcp__hypium__*）。
    # 默认开；仅当宿主机装了 hypium（连得了设备）时才会真正挂载，否则自动跳过。
    enable_hypium: bool = True
    # user 扩展：AI↔用户互动进程内 MCP 工具（mcp__user__confirm 非阻塞确认）。
    # 默认开；依赖 on_ask_user 回调（未设置时不挂载）。
    enable_user_tool: bool = True
    # 内建 MCP 的「工具提示词」（**已解析的生效文本**，{mcp名: 提示词}）：
    # user 的文本作为 confirm 工具描述；其余由 start_work 注入系统提示词。
    # 默认值在 config/mcp_prompt_defaults.yaml（勿写进代码），每项目可覆写。
    mcp_prompts: Optional[dict] = None
    # 任务队列快照回调：(items: list[dict]) -> None，每次任务变更后发射完整列表
    on_task_list: Optional[Callable[[list[dict]], None]] = None
    on_ask_user: Optional[Callable[[str, dict], None]] = None
    # 权限请求回调：(request_id, payload_dict) -> None。设置后 client.py 会注册
    # can_use_tool，把白名单外的工具调用转发给 UI 批准（不设置则按 CLI 自动拒绝）
    on_permission_request: Optional[Callable[[str, dict], None]] = None
