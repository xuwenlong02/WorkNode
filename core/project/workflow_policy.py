"""Project flowcharts are policy; their stages seed ordinary schedule headings."""
from pathlib import Path

from core.ai_module.project_workflow import workflow_source
from core.documents.working_copy import atomic_write, read_revision
from core.md_plugins.fences import iter_fences
from core.md_plugins.flowchart_edit import read_chart
from core.md_plugins.flowchart_graph import validated_node_order
from core.project.schedule_parser import normalize_title, parse_schedule_lines


def policy_chart(raw):
    chart = read_chart(raw, feedback=True)
    if len(chart.nodes) > 40:
        raise ValueError('项目流程最多包含 40 个阶段')
    names = [normalize_title(n.id) for n in chart.nodes]
    if len(set(names)) != len(names) or any(not n for n in names):
        raise ValueError('阶段名称不能在任务树中归一化成同一个标题')
    return chart


def project_schedule(text, raw):
    """Append missing level-one stages; do not rewrite the existing plan or its statuses."""
    if not raw or not raw.strip():
        return text
    chart = policy_chart(raw)
    catalog = validated_node_order(chart, feedback=True)
    existing = {s.title for s in parse_schedule_lines(text.splitlines()).children if s.level == 1}
    missing = [n.id for n in catalog if normalize_title(n.id) not in existing]
    if not missing:
        return text
    if any(not fence.closed for fence in iter_fences(text)):
        raise ValueError('工作计划中有未闭合的围栏，补齐围栏后才能同步阶段')
    newline = '\r\n' if '\r\n' in text else '\n'
    prefix = text
    if text and not text.endswith(newline * 2):
        prefix += newline if text.endswith(newline) else newline * 2
    return prefix + (newline * 2).join(f'# {name} [未开始]' for name in missing) + newline


def sync_project_schedule(path, context):
    """Update a project plan atomically, keeping BOM/line endings and existing task contents."""
    original, revision = read_revision(str(path))
    encoding = 'utf-8-sig' if original.startswith(b'\xef\xbb\xbf') else 'utf-8'
    text = original.decode(encoding)
    updated = project_schedule(text, workflow_source(context))
    if updated == text:
        return False
    atomic_write(str(path), updated.encode(encoding), revision)
    return True


def project_schedule_path(project):
    return Path(project) / '.worknode' / 'schedule.md'
