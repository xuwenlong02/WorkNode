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
    on_task_event: Optional[Callable[[str, dict, str], None]] = None
