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
    # 会话镜像持久化：把转录写到 <项目>/.workbuddy/sessions/（可关）
    enable_session_store: bool = True
    # ——— 每项目 AI 配置字段（P0+P1，来自 core.ai_config.AIProjectConfig）———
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
    # 动作扩展：ActionRegistry 非空时挂载进程内 MCP 工具（mcp__ai_actions__*）
    enable_actions: bool = True
    # 任务队列快照回调：(items: list[dict]) -> None，每次任务变更后发射完整列表
    on_task_list: Optional[Callable[[list[dict]], None]] = None
    on_ask_user: Optional[Callable[[str, dict], None]] = None
    # 权限请求回调：(request_id, payload_dict) -> None。设置后 client.py 会注册
    # can_use_tool，把白名单外的工具调用转发给 UI 批准（不设置则按 CLI 自动拒绝）
    on_permission_request: Optional[Callable[[str, dict], None]] = None
