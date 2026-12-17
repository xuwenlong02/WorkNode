"""Create an independent workspace using the parent project's workflow."""
from dataclasses import dataclass
from pathlib import Path
import json
import re
import shutil
import tempfile


def validate_directory(parent_dir, directory):
    if not str(directory).strip():
        raise ValueError('请选择子项目的基准目录')
    parent, target = Path(parent_dir).resolve(), Path(directory).resolve()
    if not target.is_dir():
        raise ValueError('基准目录不存在或不是目录')
    if parent.is_relative_to(target):
        raise ValueError('基准目录不能是当前项目或其上级目录')
    for metadata in ('.worknode', '.workbuddy'):
        if (target / metadata).is_symlink() or not (target / metadata).resolve().is_relative_to(target):
            raise ValueError('此目录的项目配置链接到其他位置，请选择独立的基准目录')
        if (target / metadata / 'schedule.md').exists():
            raise ValueError('此目录已有任务计划，请选择其他基准目录，原有任务不会被覆盖')
    return target


def task_snapshot(document, path, *, include_title=True):
    """Copy a structural subtree, optionally excluding only the selected heading."""
    from .schedule_edit import heading_spans
    if path is None:
        raise ValueError('任务位置已变化，请刷新后重试')
    span = heading_spans(document).get(tuple(path))
    if span is None:
        raise ValueError('任务已变化，请重新选择任务')
    start, end, level = span
    text = ''.join(document.splitlines(keepends=True)[start:end])
    if not text.strip():
        raise ValueError('当前任务没有可复制的内容')
    if not include_title and level > 0:
        text = ''.join(text.splitlines(keepends=True)[1:])
    return text


def _nested_lines(task_text):
    """Nest copied headings below a stage, leaving fenced content untouched."""
    from core.md_plugins.fences import FenceState
    lines = task_text.splitlines(keepends=True)
    fence = FenceState()
    headings = []
    for index, line in enumerate(lines):
        if fence.update(line) or fence.in_fence:
            continue
        match = re.match(r'^(#{1,6})(?=[ \t])', line)
        if match:
            headings.append((index, len(match[1])))
    if fence.in_fence:
        raise ValueError('当前任务存在未闭合的代码围栏，请补全后再创建子项目')
    offset = 2 - min((level for _, level in headings), default=2)
    for index, level in headings:
        lines[index] = '#' * min(6, level + offset) + lines[index][level:]
    return lines


@dataclass
class SubprojectPlan:
    snapshot: str
    text: str
    # One destination line per source line, including stage headings that moved.
    line_map: list[int]


def subproject_plan(task_text, stages, *, whole_project=False):
    from .schedule_edit import heading_spans
    from .schedule_parser import match_heading, normalize_title
    from .workflow_policy import stage_heading

    nested = _nested_lines(task_text)
    if not stages:
        return SubprojectPlan(task_text, task_text, list(range(len(nested))))

    lines = task_text.splitlines(keepends=True)
    first = next(iter(stages))
    # A whole notebook can already contain the parent's stages. Keep their bodies
    # under the corresponding headings instead of nesting the entire flow twice.
    matched = {}
    spans = heading_spans(task_text) if whole_project else {}
    sections = [(start, end) for start, end, level in spans.values() if level == 1]
    preamble = range(sections[0][0] if sections else len(lines))
    extras = []
    for start, end in sections:
        title = normalize_title(match_heading(lines[start])['title'])
        if title in stages and title not in matched:
            matched[title] = (start, end)
        else:
            extras.extend(range(start, end))

    newline = '\r\n' if '\r\n' in task_text else '\n'
    output, positions = [], [0] * len(lines)

    def append_lines(source, indices):
        if not indices:
            return
        if output[-1] != newline and source[indices[0]] != newline:
            output.append(newline)
        for index in indices:
            positions[index] = len(output)
            output.append(source[index])
        if not output[-1].endswith(('\r', '\n')):
            output[-1] += newline

    for title, name in stages.items():
        if output and output[-1] != newline:
            output.append(newline)
        heading_line = len(output)
        output.append(stage_heading(name) + newline)
        if title == first:
            append_lines(nested, preamble)
        if title in matched:
            start, end = matched[title]
            positions[start] = heading_line
            append_lines(lines, range(start + 1, end))
        if title == first:
            append_lines(nested, extras)
    return SubprojectPlan(task_text, ''.join(output), positions)


def build_subproject_schedule(task_text, workflow=None, *, whole_project=False):
    from .workflow_policy import INITIAL_WORKFLOW, workflow_stages
    stages = workflow_stages(INITIAL_WORKFLOW if workflow is None else workflow)
    return subproject_plan(task_text, stages, whole_project=whole_project).text


def create_subproject(parent_dir, directory, document, path=(), on_log=None):
    target = validate_directory(parent_dir, directory)
    from .config_inheritance import inherited_config, write_inherited_config
    from .workflow_policy import current_workflow, workflow_stages
    snapshot = task_snapshot(document, path, include_title=False)
    parent = Path(parent_dir).resolve()
    settings = inherited_config(target, parent, explicit=True)
    stages = workflow_stages(current_workflow(settings['project_context']))
    plan = subproject_plan(snapshot, stages, whole_project=not path)
    from .subproject_links import register_subproject, validate_links
    validate_links(parent_dir)
    from .project_manager import ensure_project
    write_inherited_config(target, settings)
    from .task_copy import copy_task_runtime
    from core.ai_module.claude.resume_temp import extended_path
    # 仅文件操作使用 Windows 扩展路径，项目关联和会话 cwd 始终保留原始绝对路径。
    target_meta = Path(extended_path(target / '.worknode'))
    with tempfile.TemporaryDirectory(prefix='.subproject-', dir=target_meta) as temporary:
        staged = Path(temporary)
        definitions = copy_task_runtime(parent, staged, document, path, plan, target, on_log)
        if definitions:
            from core.ai_module.ai_config import load_config, save_config
            from .predefined_tasks import definitions as parse_definitions, replace_definition
            config = load_config(str(target))
            for key, raw in definitions.items():
                old = parse_definitions(config.predefined_tasks).get(key, '')
                if old != raw:
                    config.predefined_tasks = replace_definition(config.predefined_tasks, old, raw)
            save_config(str(target), config)
        copied_meta = staged / '.worknode'
        provider_index = copied_meta / 'sessions/.providers.json'
        providers = json.loads(provider_index.read_text(encoding='utf-8')) if provider_index.is_file() else {}
        analysis_index = copied_meta / 'source-analysis/index.json'
        existing_index = target_meta / 'source-analysis/index.json'
        if analysis_index.is_file() and existing_index.is_file():
            old = json.loads(existing_index.read_text(encoding='utf-8'))
            copied = json.loads(analysis_index.read_text(encoding='utf-8'))
            if any(key in old and old[key] != value for key, value in copied.items()):
                raise ValueError('目标目录已有同名任务的 AI 分析记录，未覆盖')
            analysis_index.write_text(json.dumps(dict(old, **copied), ensure_ascii=False), encoding='utf-8')
        files = [(p, target_meta / p.relative_to(copied_meta)) for p in copied_meta.rglob('*') if p.is_file()
                 and p != provider_index and p.suffix != '.lock'] if copied_meta.is_dir() else []
        for original, copied in files:
            if copied.exists() and original != analysis_index:
                raise ValueError('目标目录已有工作记录，未覆盖：' + str(copied))
        for original, copied in files:
            copied.parent.mkdir(parents=True, exist_ok=True)
            if original == analysis_index:
                from core.ai_module.file_snapshots import _atomic_write
                _atomic_write(copied, original.read_bytes())
            else:
                with original.open('rb') as src, copied.open('xb') as dst:
                    shutil.copyfileobj(src, dst)
                shutil.copystat(original, copied)
        from core.ai_module.session_providers import record_session_provider
        for sid, provider in providers.items():
            record_session_provider(str(target), sid, provider)
    schedule = target / '.worknode/schedule.md'
    # Exclusive creation also protects against a project created after validation.
    with schedule.open('x', encoding='utf-8', newline='') as stream:
        stream.write(plan.text)
    project = ensure_project(str(target), on_log=on_log, initialize_ai=False)
    if project is None:
        raise ValueError('子项目初始化失败，任务已保存在：' + str(schedule))
    register_subproject(parent_dir, target, document, path)
    return project
