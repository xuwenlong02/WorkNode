"""Create a base-directory workspace with an introduction task and a work task."""
from pathlib import Path
import re


def validate_directory(parent_dir, directory):
    if not str(directory).strip():
        raise ValueError('请选择子项目的基准目录')
    parent, target = Path(parent_dir).resolve(), Path(directory).resolve()
    if not target.is_dir():
        raise ValueError('基准目录不存在或不是目录')
    if parent.is_relative_to(target):
        raise ValueError('基准目录不能是当前项目或其上级目录')
    for metadata in ('.worknode', '.workbuddy'):
        if (target / metadata).is_symlink():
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


def build_subproject_schedule(task_text):
    """Nest copied headings under the introduction, leaving fence contents untouched."""
    from core.md_plugins.fences import FenceState
    newline = '\r\n' if '\r\n' in task_text else '\n'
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
    copied = ''.join(lines)
    if copied and not copied.endswith(('\n', '\r')):
        copied += newline
    if not copied.endswith(newline * 2):
        copied += newline
    return (f'# 1. 了解项目 [未开始]{newline}{newline}' + copied
            + f'# 2. 开始工作 [未开始]{newline}{newline}> 从相关文件入手，逐步推进。{newline}')


def create_subproject(parent_dir, directory, document, path=(), on_log=None):
    target = validate_directory(parent_dir, directory)
    text = build_subproject_schedule(task_snapshot(document, path, include_title=False))
    from .subproject_links import register_subproject, validate_links
    validate_links(parent_dir)
    from .config_inheritance import inherit_parent_config
    from .project_manager import ensure_project
    inherit_parent_config(str(target), parent_dir=str(parent_dir))
    schedule = target / '.worknode/schedule.md'
    # Exclusive creation also protects against a project created after validation.
    with schedule.open('x', encoding='utf-8', newline='') as stream:
        stream.write(text)
    project = ensure_project(str(target), on_log=on_log)
    if project is None:
        raise ValueError('子项目初始化失败，任务已保存在：' + str(schedule))
    register_subproject(parent_dir, target, document, path)
    return project
