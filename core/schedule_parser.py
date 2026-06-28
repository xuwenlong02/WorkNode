"""schedule.md 解析与管理模块"""

import os
import re
import unicodedata
from typing import Optional

from models.data_models import WorkStep, WorkStatus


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

    with open(file_path, "r", encoding="utf-8") as f:
        lines = f.readlines()

    root = WorkStep(level=0, title="root")
    stack: list[WorkStep] = [root]

    for line in lines:
        stripped = line.rstrip("\n\r")

        # 跳过空行
        if not stripped.strip():
            continue

        # 解析评论
        if stripped.startswith("> "):
            comment = stripped[2:]
            if stack[-1] is not root:
                stack[-1].comments.append(comment)
            continue

        # 解析 @STATUS 指令（新格式优先）
        if stripped.upper().startswith("@STATUS"):
            status_str = stripped[7:].strip()
            status_map = {
                "未开始": WorkStatus.NOT_STARTED,
                "正在进行": WorkStatus.IN_PROGRESS,
                "已完成": WorkStatus.COMPLETED,
                "阻塞": WorkStatus.BLOCKED,
            }
            if status_str in status_map and stack[-1] is not root:
                stack[-1].status = status_map[status_str]
            continue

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

        # 解析标题
        heading_match = re.match(r"^(#{1,3})\s+(.+)", stripped)
        if heading_match:
            level = len(heading_match.group(1))
            title = normalize_title(heading_match.group(2))
            step = WorkStep(level=level, title=title)

            # 找到正确的父节点
            while len(stack) > 1 and stack[-1].level >= level:
                stack.pop()
            stack[-1].children.append(step)
            stack.append(step)
            continue

        # 其他内容作为工作内容
        if stack[-1] is not root:
            stack[-1].content.append(stripped)

    return root


def save_schedule(file_path: str, root: WorkStep) -> None:
    """将工作树写回 schedule.md，元数据统一放在末尾"""
    lines: list[str] = []

    def write_step(step: WorkStep) -> None:
        if step.level > 0:
            lines.append(f"{'#' * step.level} {step.title}")
        # 评论
        for c in step.comments:
            lines.append(f"> {c}")
        # 工作内容
        for content_line in step.content:
            lines.append(content_line)
        # 元数据统一放在末尾
        lines.append(f"@STATUS {step.status.value}")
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
    """获取步骤的完整内容文本（用于显示）"""
    parts: list[str] = []
    parts.append(f"@STATUS {step.status.value}")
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
