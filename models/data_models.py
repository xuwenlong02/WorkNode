"""数据模型定义"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class WorkStatus(Enum):
    NOT_STARTED = "未开始"
    IN_PROGRESS = "正在进行"
    COMPLETED = "已完成"
    BLOCKED = "阻塞"


@dataclass
class WorkStep:
    """工作步骤节点"""
    level: int  # 1=#, 2=##, 3=###
    title: str
    content: list[str] = field(default_factory=list)  # 工作内容行
    comments: list[str] = field(default_factory=list)  # > 开头的评论
    status: WorkStatus = WorkStatus.NOT_STARTED
    output_files: list[str] = field(default_factory=list)  # 产出文件路径
    skills: list[str] = field(default_factory=list)  # @SKILLS 使用的技能
    lessons: list[str] = field(default_factory=list)  # @LESSON 经验教训
    children: list["WorkStep"] = field(default_factory=list)
    source_path: Optional[tuple[int, ...]] = field(default=None, compare=False, repr=False)

    def get_full_title(self) -> str:
        return f"{'#' * self.level} {self.title}"

    def has_children(self) -> bool:
        return len(self.children) > 0


@dataclass
class Project:
    """项目数据模型"""
    name: str  # 英文名，也是目录名
    url: str  # git clone URL
    local_path: str  # 本地路径
    schedule_path: str  # schedule.md 路径
    root_step: Optional[WorkStep] = None  # 工作树根节点
    session_id: str = ""  # Claude 会话 ID，用于保持同一个项目的 AI 会话上下文


@dataclass
class LabelInfo:
    """PR 标签信息（带颜色）"""
    name: str
    color: str = ""        # 背景色（如 "#3498db" 或 "3498db"）
    text_color: str = ""   # 文字色


@dataclass
class MergeRequest:
    """MR/PR 信息"""
    iid: int
    title: str
    url: str
    author_name: str
    author_email: str
    state: str  # merged / opened / closed
    created_at: str
    merged_at: Optional[str] = None
    # 合并就绪状态（CI / 检查 / 冲突 / ff / 讨论），均可能为 None（API 未返回）
    ci_state_passed: Optional[bool] = None        # CI 状态是否通过
    can_merge_check: Optional[bool] = None        # 合并前置检查是否全过
    mergeable: Optional[bool] = None              # 是否无冲突可合并
    non_ff_passed: Optional[bool] = None          # fast-forward 检查
    resolve_discussion_passed: Optional[bool] = None  # 评审讨论是否都已解决
    labels: list = field(default_factory=list)  # PR 标签：list[LabelInfo]，含颜色


@dataclass
class Repository:
    """仓库信息"""
    id: int
    name: str
    path_with_namespace: str
    url: str
    description: Optional[str] = None


@dataclass
class SkillInfo:
    """SKILL 信息"""
    name: str
    path: str
    description: str = ""
    usage: str = ""
    parameters: list[str] = field(default_factory=list)


@dataclass
class AppSettings:
    """应用设置"""
    workspace_dir: str = ""  # 基本工作目录
    gitcode_token: str = ""
    email: str = ""
    organizations: list[str] = field(default_factory=list)  # GitCode 组织（多个）
    personal_org: str = ""  # 个人开发组织
    skill_path: str = ""  # SKILL 文件存放路径
    knowledge_path: str = ""  # 知识库路径（如鸿蒙接口文档）
    lesson_path: str = ""  # 经验教训/经验路径
    plugin_path: str = ""  # 全局插件包目录，内含 file-editors
    mcp_path: str = ""  # 全局可选 MCP 包目录
    pr_review_prompt: str = ("根据review的结果和建议修改代码。"
                             "如果认为没必要修改或建议不合理，可以回复不需要修改，并给出原因，20字以内。")  # PR检视AI提示词
    env_vars: list[dict] = field(default_factory=list)  # 运行环境变量 [{"key": "PATH", "value": "D:\\Git\\bin"}, ...]
    theme: str = "light"  # UI 主题（light/dark），由 ui.theme 应用
    language: str = "system"  # UI language preference, never a resolved system locale
