"""SKILL 管理逻辑模块"""

import json
import os
from typing import Optional

from models.data_models import SkillInfo
from utils.helpers import to_posix_path


def load_skill_list(skill_dir: str, list_file: str) -> list[SkillInfo]:
    """
    加载 SKILL 列表，检测 skill_list.json 与实际目录的一致性。
    如果 SKILL 被删了或新增了，自动同步。
    """
    # 读取已记录的 SKILL
    recorded: dict[str, SkillInfo] = {}
    if os.path.exists(list_file):
        try:
            with open(list_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            for item in data:
                info = SkillInfo(
                    name=item.get("name", ""),
                    path=item.get("path", ""),
                    description=item.get("description", ""),
                    usage=item.get("usage", ""),
                    parameters=item.get("parameters", []),
                )
                recorded[info.name] = info
        except (json.JSONDecodeError, KeyError):
            pass

    # 扫描实际 SKILL 子目录（子目录名 = 技能名）
    actual_names: set[str] = set()
    if os.path.isdir(skill_dir):
        for entry in os.scandir(skill_dir):
            if entry.is_dir():
                actual_names.add(entry.name)

    # 同步：删除已不存在的，添加新发现的
    result: list[SkillInfo] = []
    for name, info in recorded.items():
        if name in actual_names:
            result.append(info)

    for name in actual_names:
        if name not in recorded:
            path = os.path.join(skill_dir, name)
            result.append(SkillInfo(name=name, path=path))

    return result


def scan_skills_from_path(skill_dir: str) -> list[SkillInfo]:
    """从指定路径扫描所有 SKILL（子目录名 = 技能名，子目录 = 技能内容）"""
    skills: list[SkillInfo] = []
    if not os.path.isdir(skill_dir):
        return skills
    for entry in os.scandir(skill_dir):
        if entry.is_dir():
            skills.append(SkillInfo(name=entry.name, path=to_posix_path(entry.path)))
    # 按名称排序
    skills.sort(key=lambda s: s.name)
    return skills


def save_skill_list(skills: list[SkillInfo], list_file: str) -> None:
    """保存 SKILL 列表到 JSON 文件"""
    data = []
    for s in skills:
        data.append({
            "name": s.name,
            "path": s.path,
            "description": s.description,
            "usage": s.usage,
            "parameters": s.parameters,
        })
    parent = os.path.dirname(list_file)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(list_file, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def get_skill_content(skill_path: str) -> Optional[str]:
    """读取 SKILL 内容。如果是目录，读取目录下所有 .md 文件的内容拼接返回"""
    if not os.path.exists(skill_path):
        return None

    if os.path.isfile(skill_path):
        with open(skill_path, "r", encoding="utf-8") as f:
            return f.read()

    if os.path.isdir(skill_path):
        contents = []
        for root, _, files in os.walk(skill_path):
            for fname in sorted(files):
                if fname.endswith(".md"):
                    file_path = os.path.join(root, fname)
                    try:
                        with open(file_path, "r", encoding="utf-8") as f:
                            contents.append(f"# {fname}\n{f.read()}")
                    except Exception:
                        pass
        return "\n\n".join(contents) if contents else None

    return None


def find_skill_by_name(skills: list[SkillInfo], name: str) -> Optional[SkillInfo]:
    """按名称查找 SKILL"""
    for s in skills:
        if s.name == name:
            return s
    return None


def scan_lessons(lesson_dir: str) -> list[str]:
    """从经验路径扫描所有经验条目（每个 .md 文件的第一行标题作为条目）"""
    lessons: list[str] = []
    if not os.path.isdir(lesson_dir):
        return lessons
    for root, _, files in os.walk(lesson_dir):
        for fname in files:
            if fname.endswith(".md"):
                path = os.path.join(root, fname)
                try:
                    with open(path, "r", encoding="utf-8") as f:
                        first_line = f.readline().strip()
                        if first_line.startswith("#"):
                            title = first_line.lstrip("#").strip()
                        else:
                            title = first_line or fname
                        lessons.append(title)
                except Exception:
                    lessons.append(fname)
    return lessons
