"""AI 输出持久化模块 — 每个项目独立的 AI 分析过程记录文件。

纯逻辑模块，无 Qt 依赖。

每个项目把「开始工作」界面的 AI 分析过程记录到
`<项目>/.workbuddy/ai_out.md`；切换项目时由上层重新加载该文件。
"""

from __future__ import annotations

import os

_AI_OUT_FILENAME = "ai_out.md"


def ai_output_path(project_dir: str) -> str:
    """返回项目 AI 输出记录文件的路径（`<project_dir>/.workbuddy/ai_out.md`）。"""
    return os.path.join(project_dir, ".workbuddy", _AI_OUT_FILENAME)


def read_ai_output(project_dir: str) -> str:
    """读取项目的 AI 输出记录；文件不存在或读取失败返回空字符串。"""
    path = ai_output_path(project_dir)
    if not os.path.exists(path):
        return ""
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    except OSError:
        return ""


def append_ai_output(project_dir: str, text: str) -> None:
    """把一段 AI 分析文本追加到项目的 ai_out.md（自动建目录，失败静默）。"""
    if not text:
        return
    path = ai_output_path(project_dir)
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "a", encoding="utf-8") as f:
            f.write(text)
    except OSError:
        pass
