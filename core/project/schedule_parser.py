"""schedule.md 解析与管理模块"""

import os
import re
import unicodedata
from dataclasses import dataclass, field
from typing import Optional

from core.md_plugins.fences import FenceState as _FenceState
from models.data_models import WorkStep, WorkStatus


@dataclass
class PRInfo:
    """从 schedule.md 中提取的 PR 信息"""
    raw_line: str           # 原始行内容
    url: str = ""           # PR 链接
    number: int = 0         # PR 编号
    owner: str = ""         # 仓库所有者（gitcode）
    repo: str = ""          # 仓库名（gitcode）
    is_gitcode: bool = False  # 是否为 gitcode 上的 PR
    title: str = ""         # PR 标题（从 API 获取）
    author: str = ""        # 作者（从 API 获取）
    state: str = ""         # 状态（从 API 获取）
    created_at: str = ""    # 创建时间（从 API 获取）
    merged_at: Optional[str] = None  # 合入时间（从 API 获取）
    mergeable: Optional[bool] = None  # 是否可合入
    error: str = ""         # 获取详情时的错误信息


def normalize_title(title: str) -> str:
    """归一化标题：去除首尾空白、合并连续空格、全角转半角"""
    # 全角转半角（NFKC 归一化）
    normalized = unicodedata.normalize('NFKC', title)
    # 合并连续空格
    normalized = ' '.join(normalized.split())
    return normalized


def parse_schedule(file_path: str) -> Optional[WorkStep]:
    """解析 schedule.md 文件，返回工作树根节点"""
    if not os.path.exists(file_path):
        return None

    with open(file_path, "r", encoding="utf-8-sig") as f:
        return parse_schedule_lines(f.readlines())


def parse_schedule_lines(lines) -> WorkStep:
    """Parse the real task tree from a document or an in-memory draft."""
    root = WorkStep(level=0, title="root", source_path=())
    stack: list[WorkStep] = [root]

    # 围栏是**成对解析**的（勿回退）：开/闭围栏之间的任何内容都按围栏内部
    # 语法处理——```gitbash 里的 `# 其他` 是 shell 注释，不是一级标题步骤；
    # 围栏内的 `>` / `@SKILLS` / 空行同理都是代码内容，原样落进步骤 content。
    # 判界与 task_list._FenceState 同一条规则（等长同种反引号才关闭，嵌套不误判）。
    fence = _FenceState()

    for line in lines:
        stripped = line.rstrip("\n\r")

        # 围栏边界行（开/闭）与围栏内部的一切：跳过标题/指令解析，原样作工作内容
        fence_line = fence.update(stripped)
        if fence_line or fence.in_fence:
            if stack[-1] is not root:
                stack[-1].content.append(stripped)
            continue

        # 跳过空行
        if not stripped.strip():
            continue

        # 解析评论
        if stripped.startswith("> "):
            comment = stripped[2:]
            if stack[-1] is not root:
                stack[-1].comments.append(comment)
            continue

        # 解析标题中的状态 [未开始]、[正在进行] 等
        # 注意：标题行可能包含状态标记，如 "## 步骤标题 [未开始]"

        # 解析 @SKILLS 指令
        if stripped.upper().startswith("@SKILLS"):
            skills_str = stripped[7:].strip()
            if skills_str and stack[-1] is not root:
                for s in skills_str.split(","):
                    s = s.strip()
                    if s and s not in stack[-1].skills:
                        stack[-1].skills.append(s)
            continue

        # 解析 @LESSON 指令
        if stripped.upper().startswith("@LESSON"):
            lesson_str = stripped[7:].strip()
            if lesson_str and stack[-1] is not root:
                stack[-1].lessons.append(lesson_str)
            continue

        # 解析 @OUTPUT 指令
        if stripped.upper().startswith("@OUTPUT"):
            output_str = stripped[7:].strip()
            if output_str and stack[-1] is not root:
                stack[-1].output_files.append(output_str)
            continue

        # 解析标题（支持末尾状态标记 [未开始]、[正在进行] 等）
        heading_match = re.match(r"^(#{1,3})\s+(.+)", stripped)
        if heading_match:
            level = len(heading_match.group(1))
            raw_title = heading_match.group(2)
            # 提取末尾的状态标记，如 "步骤标题 [未开始]"
            status_match = re.match(r"(.+?)\s*\[(未开始|正在进行|已完成|阻塞)\]\s*$", raw_title)
            if status_match:
                title = normalize_title(status_match.group(1))
                status_str = status_match.group(2)
                status_map = {
                    "未开始": WorkStatus.NOT_STARTED,
                    "正在进行": WorkStatus.IN_PROGRESS,
                    "已完成": WorkStatus.COMPLETED,
                    "阻塞": WorkStatus.BLOCKED,
                }
                step_status = status_map.get(status_str, WorkStatus.NOT_STARTED)
            else:
                title = normalize_title(raw_title)
                step_status = WorkStatus.NOT_STARTED
            step = WorkStep(level=level, title=title, status=step_status)

            # 找到正确的父节点
            while len(stack) > 1 and stack[-1].level >= level:
                stack.pop()
            step.source_path = stack[-1].source_path + (len(stack[-1].children),)
            stack[-1].children.append(step)
            stack.append(step)
            continue

        # 其他内容作为工作内容
        if stack[-1] is not root:
            stack[-1].content.append(stripped)

    return root


def save_schedule(file_path: str, root: WorkStep) -> None:
    """将工作树写回 schedule.md，状态写在标题末尾 [未开始]"""
    lines: list[str] = []

    def write_step(step: WorkStep) -> None:
        if step.level > 0:
            # 状态写在标题末尾
            status_label = step.status.value
            lines.append(f"{'#' * step.level} {step.title} [{status_label}]")
        # 评论
        for c in step.comments:
            lines.append(f"> {c}")
        # 工作内容
        for content_line in step.content:
            lines.append(content_line)
        # 其他元数据放在末尾（不含 @STATUS）
        for s in step.skills:
            lines.append(f"@SKILLS {s}")
        for lesson in step.lessons:
            lines.append(f"@LESSON {lesson}")
        for output_file in step.output_files:
            lines.append(f"@OUTPUT {output_file}")
        lines.append("")  # 空行分隔
        # 子步骤
        for child in step.children:
            write_step(child)

    for child in root.children:
        write_step(child)

    with open(file_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def update_step_status(root: WorkStep, step_title: str, status: WorkStatus) -> bool:
    """根据步骤标题更新状态"""
    step = find_step_by_title(root, step_title)
    if step:
        step.status = status
        return True
    return False


def add_comment(root: WorkStep, step_title: str, comment: str) -> bool:
    """给指定步骤添加评论"""
    step = find_step_by_title(root, step_title)
    if step:
        step.comments.append(comment)
        return True
    return False


def add_output_file(root: WorkStep, step_title: str, file_path: str) -> bool:
    """给指定步骤添加产出文件路径"""
    step = find_step_by_title(root, step_title)
    if step:
        step.output_files.append(file_path)
        return True
    return False


def find_step_by_title(root: WorkStep, title: str) -> Optional[WorkStep]:
    """按标题查找步骤"""
    title = normalize_title(title)
    if normalize_title(root.title) == title:
        return root
    for child in root.children:
        result = find_step_by_title(child, title)
        if result:
            return result
    return None


def get_step_content_text(step: WorkStep) -> str:
    """获取步骤的完整内容文本（用于显示，不含 @STATUS）"""
    parts: list[str] = []
    if step.skills:
        parts.append("--- 技能 ---")
        for s in step.skills:
            parts.append(f"@SKILLS {s}")
    if step.lessons:
        parts.append("--- 经验教训 ---")
        for lesson in step.lessons:
            parts.append(f"@LESSON {lesson}")
    if step.output_files:
        parts.append("--- 产出文件 ---")
        for f in step.output_files:
            parts.append(f"@OUTPUT {f}")
    if step.comments:
        parts.append("--- 评论 ---")
        for c in step.comments:
            parts.append(f"> {c}")
    if step.content:
        parts.append("--- 工作内容 ---")
        for line in step.content:
            parts.append(line)
    return "\n".join(parts) if parts else "（无详细内容）"


# ============================================================
# PR 提取相关
# ============================================================

# 匹配 PR 链接的正则表达式：支持 gitcode.com / gitcode.net / github.com 等
_PR_URL_PATTERN = re.compile(
    r"(https?://[^\s/]+)/([^/\s]+)/([^/\s]+)/pull/(\d+)",
    re.IGNORECASE,
)


def extract_prs_from_schedule(file_path: str) -> list[PRInfo]:
    """从 schedule.md 文件中提取所有 PR 链接信息。

    扫描文件中所有行，匹配 `仓库地址/pull/{number}` 格式的链接。
    如果是 gitcode 上的 PR，解析出 owner 和 repo 供后续 API 查询。
    如果不是 gitcode 上的 PR，保留整行原始信息。

    代码围栏内部（成对解析）不扫——脚本里的 PR 链接是代码内容，不是文档声明。
    """
    prs: list[PRInfo] = []
    if not os.path.exists(file_path):
        return prs

    fence = _FenceState()
    with open(file_path, "r", encoding="utf-8") as f:
        for line in f:
            stripped = line.strip()
            if fence.update(stripped) or fence.in_fence:
                continue
            if not stripped:
                continue
            match = _PR_URL_PATTERN.search(stripped)
            if match:
                domain = match.group(1).lower()
                owner = match.group(2)
                repo = match.group(3)
                number = int(match.group(4))
                is_gitcode = "gitcode" in domain
                prs.append(
                    PRInfo(
                        raw_line=stripped,
                        url=match.group(0),
                        number=number,
                        owner=owner,
                        repo=repo,
                        is_gitcode=is_gitcode,
                    )
                )
    return prs


def extract_outputs_from_schedule(file_path: str) -> str:
    """从 schedule.md 中提取一级标题、二级标题和 @OUTPUT 行，返回 Markdown 文本。

    过滤掉三级标题、普通内容行、评论、@SKILLS、@LESSON 等，
    只保留 # 标题、## 标题 和 @OUTPUT 行。

    代码围栏内部（成对解析）不扫——围栏里的 `#`/`@OUTPUT` 是代码内容，不是标题/指令。
    """
    if not os.path.exists(file_path):
        return ""

    result_lines: list[str] = []
    fence = _FenceState()
    with open(file_path, "r", encoding="utf-8") as f:
        for line in f:
            stripped = line.rstrip("\n\r")
            if fence.update(stripped) or fence.in_fence:
                continue
            if not stripped.strip():
                continue
            # 保留一级和二级标题
            if re.match(r"^#{1,2}\s+", stripped):
                result_lines.append(stripped)
                continue
            # 保留 @OUTPUT 行
            if stripped.upper().startswith("@OUTPUT"):
                result_lines.append(stripped)
                continue
            # 其他行忽略

    return "\n".join(result_lines)
