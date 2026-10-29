"""上下文清单（Context Inventory）—— 纯逻辑，零 Qt。

把「AI 动工前将拥有什么」显性化：项目已有知识（规格/技能/任务/教训/继承结论/输出）、
本次范围内文件、（可能缺失但相关）的提醒。供 ``/context-mirror`` 展示。

复用：
- ``graph._iter_source_files``（源码遍历 + 跳过目录/软上限）
- ``graph._resolve_spec / _specs_from_text``（从步骤/目标内容抽未解析的 import → 缺失文件建议）
- ``core.ai_module.skills.get_skill_registry``（判断技能是否已注册）
- ``core.md_plugins.task_list.parse_task_sections``（任务状态计数）
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from datetime import datetime

from .graph import _SOURCE_EXTS, _iter_source_files, _resolve_spec, _rel_posix, _specs_from_text


@dataclass
class FileInScope:
    """本次范围内的一个文件。"""

    path: str
    reason: str
    exists: bool


@dataclass
class MissingSuggestion:
    """「可能缺失但相关」的文件/技能建议。"""

    path: str
    reason: str
    severity: str  # high / medium


@dataclass
class ContextManifest:
    """上下文清单。"""

    project_dir: str
    generated_at: str
    task_title: str = ""
    in_scope: list[FileInScope] = field(default_factory=list)
    injected_knowledge: dict = field(default_factory=dict)
    missing_suggested: list[MissingSuggestion] = field(default_factory=list)
    project_files_count: int = 0
    lang_counts: dict = field(default_factory=dict)


# —— 知识库/技能/教训路径（从 settings.json 或 `.worknode` 约定读取） ——
def _settings_paths(settings) -> dict:
    """尽量读 settings 里的 knowledge/skill/lesson path；读不到就返回空。"""
    s = settings or {}
    return {
        "knowledge_path": getattr(s, "knowledge_path", "") or "",
        "skill_path": getattr(s, "skill_path", "") or "",
        "lesson_path": getattr(s, "lesson_path", "") or "",
    }


def _task_counts(tasks) -> dict:
    """从任务列表统计各状态数量。"""
    counts = {"pending": 0, "in_progress": 0, "ai_done": 0, "done": 0, "blocked": 0}
    for t in tasks or []:
        status = getattr(t, "status", None) or getattr(t, "state", None)
        if status in counts:
            counts[status] += 1
    return {k: v for k, v in counts.items() if v}


def _recent_results(project_dir: str, n: int = 5) -> list[str]:
    """返回最近 n 个 `<项目>/.worknode/results/` 文件名（按 mtime 倒序）。"""
    res_dir = os.path.join(project_dir, ".worknode", "results")
    try:
        files = [f for f in os.listdir(res_dir) if f.lower().endswith(".md")]
    except OSError:
        return []
    files.sort(key=lambda f: os.path.getmtime(os.path.join(res_dir, f)), reverse=True)
    return files[:n]


def build_inventory(
    project_dir: str,
    *,
    step=None,
    cfg=None,
    settings=None,
    editor_text: str = "",
    target: str = "",
    for_ai: bool = False,
    use_task: bool = True,
    use_task_list: bool = True,
) -> ContextManifest:
    """构建上下文清单。

    - ``step``：当前工作步骤（含 ``output_files`` / ``skills`` / ``lessons``）。
    - ``cfg``：``AIProjectConfig``（含 ``project_spec`` / ``skills``）。
    - ``settings``：应用设置（knowledge/skill/lesson path）。
    - ``editor_text``：步骤 markdown（用于任务列表 / 未解析 import 建议）。
    - ``target``：用户指定的目标文件（触发影响面时）。
    - ``for_ai``：投递用清单排除本地插件/经验及非待处理 AI 任务；遵守任务开关。
    """
    project_dir = os.path.abspath(project_dir or ".")
    if for_ai:
        from core.ai_module.task_prompt import tasks_for_ai
        from core.md_plugins.prompt_context import filter_plugin_content, task_prose
        from core.md_plugins.task_list import strip_task_sections
        ai_tasks = tasks_for_ai(editor_text) if use_task_list else []
        editor_text = (task_prose(strip_task_sections(filter_plugin_content(editor_text, keep_tasklists=True)))
                       if use_task else '')
        editor_text += '\n' + '\n'.join(task.body for task in ai_tasks)
    manifest = ContextManifest(
        project_dir=project_dir,
        generated_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        task_title=(step.title if getattr(step, "title", None) else ""),
    )

    # —— 项目文件规模 ——
    lang_counts: dict[str, int] = {}
    count = 0
    for file in _iter_source_files(project_dir):
        ext = os.path.splitext(file)[1].lower()
        lang_counts[ext] = lang_counts.get(ext, 0) + 1
        count += 1
    manifest.project_files_count = count
    manifest.lang_counts = {k: v for k, v in sorted(lang_counts.items())}

    # —— 本次范围内文件 ——
    in_scope: list[FileInScope] = []
    for rel in getattr(step, "output_files", None) or []:
        abs_p = rel if os.path.isabs(rel) else os.path.join(project_dir, rel)
        in_scope.append(FileInScope(rel, "步骤 @OUTPUT 产物", os.path.exists(abs_p)))
    if target:
        abs_t = target if os.path.isabs(target) else os.path.join(project_dir, target)
        in_scope.append(FileInScope(target, "用户指定 (影响面目标)", os.path.exists(abs_t)))

    # —— 注入给 AI 的项目知识 ——
    cfg = cfg if cfg is not None else _default_config()
    knowledge: dict = {
        "model": getattr(cfg, "model", "") or "",
        "has_project_spec": bool(getattr(cfg, "project_spec", "")),
        "project_spec_chars": len(getattr(cfg, "project_spec", "") or ""),
        "skills": list(getattr(cfg, "skills", None) or []) + list(getattr(step, "skills", None) or []),
        "lessons": [] if for_ai else list(getattr(step, "lessons", None) or []),
        "task_counts": _task_counts(ai_tasks if for_ai else _parse_tasks(editor_text)),
        "has_inherited_context": os.path.isfile(os.path.join(project_dir, ".worknode", "inherited_context.md")),
        "paths": _settings_paths(settings),
        "recent_results": _recent_results(project_dir),
    }
    if for_ai:
        knowledge['paths'].pop('lesson_path', None)

    # —— 可能缺失但相关 ——
    missing: list[MissingSuggestion] = []
    for rel in getattr(step, "output_files", None) or []:
        abs_p = rel if os.path.isabs(rel) else os.path.join(project_dir, rel)
        if not os.path.exists(abs_p):
            missing.append(MissingSuggestion(rel, "步骤 @OUTPUT 目标尚不存在", "high"))

    # 未注册技能
    for skill_name in knowledge["skills"]:
        if skill_name and not _skill_registered(skill_name):
            missing.append(MissingSuggestion(skill_name, "技能未在注册表中找到（可能漏注册/路径不对）", "medium"))

    # 步骤/目标内容里 import 了但项目内解析不出的模块 → 可能缺上下文
    probe_text = (editor_text or "") + ("" if for_ai else (getattr(step, "raw", "") or ""))
    for spec in _unresolved_imports(probe_text, project_dir):
        missing.append(MissingSuggestion(spec, "文中提到但项目内未找到的模块", "medium"))

    manifest.in_scope = in_scope
    manifest.injected_knowledge = knowledge
    manifest.missing_suggested = missing
    return manifest


def _default_config():
    """惰性取默认配置，避免顶部 import core.ai_module.ai_config 拉链过深。"""
    try:
        from core.ai_module.ai_config import default_config
        return default_config()
    except Exception:  # noqa: BLE001
        return None


def _parse_tasks(editor_text: str):
    try:
        from core.md_plugins.task_list import parse_task_sections
        return parse_task_sections(editor_text or "")
    except Exception:  # noqa: BLE001
        return []


def _skill_registered(name: str) -> bool:
    try:
        from core.ai_module.skills import get_skill_registry
        names = {s.get("name") for s in get_skill_registry().list_skills()}
        return name in names
    except Exception:  # noqa: BLE001
        return False


def _unresolved_imports(text: str, project_dir: str) -> list[str]:
    """从文本[1]里抽 import 说明符，凡解析不出项目内文件的都返回（去重）。

    注意：这里做的是「原始说明符 → 是否可解析」的粗略检查，能提供「可能缺上下文」的线索。
    """
    if not text:
        return []
    out: list[str] = []
    seen: set[str] = set()
    for spec in _specs_from_text(text, ".py"):  # 约定项目规格/步骤以 Python 风格 import 为主
        if spec.startswith(".") or spec.startswith("/"):
            importer_dir = project_dir
        else:
            importer_dir = project_dir
        if spec in seen:
            continue
        seen.add(spec)
        if _resolve_spec(spec, importer_dir, project_dir) is None:
            out.append(spec)
    # 去重并限制条数
    return out[:_MAX_MISSING]


_MAX_MISSING = 15
