"""Curated Context —— 用户人工审阅/编辑后的上下文清单。

对话框（``ui/context_editor_dialog.py``）编辑它；AI 提示词构建时优先读它，
替代自动推导的 project_spec / skills / lessons / inherited_context / in_scope 字段，
从而做到「临时或永久地删减 / 补充 / 修改上下文」。

落盘到 ``<项目>/.worknode/context.json``（永久）；会话内内存版做临时覆盖。

字段语义：
- ``None`` = 未设置 → 回退到自动推导（cfg.project_spec / cfg.skills / step.lessons /
  inherited_context.md / @OUTPUT+target）。
- 空字符串 / 空列表 = 显式清空（用户删掉了，注入时不带）。

纯逻辑，零 Qt / WebEngine 依赖。
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, asdict
from datetime import datetime

# 持久化为 JSON 的字段（排除 project_dir / updated_at 等派生字段）
_KNOWN_FIELDS = (
    "project_spec",
    "skills",
    "lessons",
    "inherited_context",
    "in_scope_files",
    "include_report",
)


@dataclass
class CuratedContext:
    """用户审阅后的上下文清单。"""

    project_dir: str = ""
    project_spec: str | None = None
    skills: list[str] | None = None
    lessons: list[str] | None = None
    inherited_context: str | None = None
    in_scope_files: list[str] | None = None
    include_report: bool = True
    updated_at: str = ""

    @staticmethod
    def context_path(project_dir: str) -> str:
        return os.path.join(project_dir, ".worknode", "context.json")

    @classmethod
    def load(cls, project_dir: str) -> "CuratedContext | None":
        """从磁盘加载；文件不存在或损坏返回 None。"""
        p = cls.context_path(project_dir)
        if not os.path.isfile(p):
            return None
        try:
            with open(p, "r", encoding="utf-8") as f:
                d = json.load(f)
            if not isinstance(d, dict):
                return None
            known = {k: d.get(k) for k in _KNOWN_FIELDS if k in d}
            return cls(project_dir=project_dir, **known)
        except Exception:  # noqa: BLE001
            return None

    def save(self) -> bool:
        """持久化到磁盘（永久）。"""
        self.updated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        p = self.context_path(self.project_dir)
        try:
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w", encoding="utf-8") as f:
                json.dump(asdict(self), f, ensure_ascii=False, indent=2)
            return True
        except Exception:  # noqa: BLE001
            return False

    def to_dict(self) -> dict:
        return asdict(self)
