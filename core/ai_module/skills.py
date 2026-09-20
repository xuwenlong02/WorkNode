"""技能注册表 — 提示词模板扩展。

skill = 命名的提示词模板（.md 文本），宿主程序注册后在调用时按名注入，
支持 ``{{变量}}`` 占位符渲染。纯标准库，无 SDK 依赖。

用法::

    from ai_module.skills import get_skill_registry

    reg = get_skill_registry()
    reg.register_file("db/skills/recognize_chain/SKILL.md")   # 技能名 = 目录名
    prompt = reg.build_prompt(["recognize_chain"], variables={"code": "600036"})
    # prompt 拼在 user_prompt 前部（client.py 的 ClaudeConfig.skills 自动完成）
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

_VAR_PATTERN = re.compile(r"\{\{\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*\}\}")
_FRONTMATTER_PATTERN = re.compile(r"\A---\s*\n(.*?)\n---\s*\n", re.DOTALL)


@dataclass
class Skill:
    """一个技能：命名提示词模板 + 简述"""

    name: str
    template: str
    description: str = ""
    source: str = ""                    # 来源文件路径（代码注册为空）


class SkillRegistry:
    """技能注册表（注册 / 渲染 / 组装提示词段）"""

    def __init__(self) -> None:
        self._skills: Dict[str, Skill] = {}

    # ---------------- 注册 ----------------

    def register(self, name: str, template: str, description: str = "",
                 source: str = "") -> Skill:
        """注册（同名覆盖）一个技能模板"""
        if not name or not name.strip():
            raise ValueError("技能名不能为空")
        skill = Skill(
            name=name.strip(),
            template=str(template or ""),
            description=str(description or "").strip(),
            source=str(source or ""),
        )
        self._skills[skill.name] = skill
        return skill

    def register_file(self, path: str | Path, name: str = None) -> Skill:
        """从 .md 文件注册：文件名（去后缀）为技能名。

        目录约定 ``<skill_name>/SKILL.md``：文件名为 SKILL.md 时取父目录名
        为技能名，同目录其余文件视为附件（不注册、不被此方法触及）。

        支持可选的 ``---`` frontmatter（name/description 字段）；
        没有 frontmatter 时 description 取首个非空行。
        """
        file_path = Path(path)
        text = file_path.read_text(encoding="utf-8").strip()
        if not text:
            raise ValueError(f"技能文件为空: {file_path}")

        stem_name = file_path.parent.name if file_path.stem == "SKILL" else file_path.stem
        skill_name = name or stem_name
        description = ""
        match = _FRONTMATTER_PATTERN.match(text)
        if match:
            for line in match.group(1).splitlines():
                if ":" not in line:
                    continue
                key, _, value = line.partition(":")
                key, value = key.strip().lower(), value.strip()
                if key == "name" and not name:
                    skill_name = value
                elif key == "description":
                    description = value
            text = text[match.end():].strip()
        if not description:
            for line in text.splitlines():
                if line.strip():
                    description = line.strip()[:80]
                    break
        return self.register(skill_name, text, description, source=str(file_path))

    def register_dir(self, dir_path: str | Path, pattern: str = "*/SKILL.md") -> List[str]:
        """批量注册目录下全部技能文件，返回注册成功的技能名列表

        默认 pattern ``*/SKILL.md`` 对应目录约定 ``<skill_name>/SKILL.md``
        （技能名 = 子目录名，SKILL.md 同级的其他文件为附件不注册）；
        传 ``*.md`` 等旧 pattern 仍可注册平铺文件。
        """
        registered = []
        for file_path in sorted(Path(dir_path).glob(pattern)):
            try:
                registered.append(self.register_file(file_path).name)
            except (OSError, ValueError) as e:
                # 单个文件损坏不影响其余技能注册
                from .logger import logger
                logger.warning("技能文件注册失败 %s: %s", file_path, e)
        return registered

    def unregister(self, name: str) -> None:
        self._skills.pop(name, None)

    # ---------------- 查询 ----------------

    def get(self, name: str) -> Optional[Skill]:
        return self._skills.get(name)

    def list_skills(self) -> List[Dict[str, str]]:
        return [
            {"name": s.name, "description": s.description, "source": s.source}
            for s in self._skills.values()
        ]

    # ---------------- 渲染 ----------------

    @staticmethod
    def render_template(template: str, variables: Dict[str, object] | None) -> str:
        """``{{var}}`` 占位符替换；未提供的变量保留原样（提示词里常有示例占位符）"""
        if not variables:
            return template

        def _replace(match: "re.Match") -> str:
            key = match.group(1)
            value = variables.get(key)
            if value is None:
                return match.group(0)
            return str(value)

        return _VAR_PATTERN.sub(_replace, template)

    def render(self, name: str, variables: Dict[str, object] | None = None) -> str:
        """渲染单个技能，未注册抛 KeyError"""
        skill = self._skills.get(name)
        if skill is None:
            raise KeyError(f"技能未注册: {name}")
        return self.render_template(skill.template, variables)

    def build_prompt(self, names: List[str] | None = None,
                     variables: Dict[str, object] | None = None,
                     descriptions: Dict[str, str] | None = None) -> str:
        """组装技能提示词段（未注册的技能名以提示行跳过，不中断）。

        Args:
            descriptions: 技能名 → 自定义简述覆写（每项目 AI 配置「技能」页用户编辑的注释）。
                不覆写的技能用 SKILL.md 自带简述；该字典不改动全局注册表（多项目并行安全）。
        """
        if names is None:
            names = list(self._skills.keys())
        sections = []
        for skill_name in names:
            skill = self._skills.get(skill_name)
            if skill is None:
                sections.append(f"### 技能: {skill_name}（未注册，已跳过）")
                continue
            body = self.render_template(skill.template, variables)
            header = f"### 技能: {skill.name}"
            desc = (descriptions or {}).get(skill_name)
            if not desc:  # 未覆写 / 覆写为空 → 用 SKILL.md 自带简述
                desc = skill.description
            if desc:
                header += f"\n# {desc}"
            sections.append(f"{header}\n\n{body}")
        if not sections:
            return ""
        return "【技能定义】按以下技能模板的说明处理输入：\n\n" + "\n\n".join(sections)


# 全局单例
_registry = SkillRegistry()


def get_skill_registry() -> SkillRegistry:
    """获取全局技能注册表单例"""
    return _registry
