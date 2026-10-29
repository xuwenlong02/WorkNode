"""Shared task prose for plugin execution; sibling plugins keep private bodies."""
import re

from .fences import fence_end
from .plugin import get


def filter_plugin_content(text: str, *, keep_tasklists=False) -> str:
    """Filter source before task parsing; opaque plugins own all nested content.

    Tasklist carriers may remain for subsequent AI-task selection. Ordinary code
    is literal, so plugin examples inside it never become executable tasks.
    Unclosed plugin fences consume the remainder rather than leaking content.
    """
    lines = text.splitlines(keepends=True)
    kept = []
    index = 0
    while index < len(lines):
        line = lines[index]
        opener = re.match(r'^\s*(`{3,}|~{3,})\s*([\w-]+)?', line)
        if opener:
            end = fence_end(lines, index)
            plugin = get(opener[2]) if opener[2] else None
            if plugin is None:
                kept.extend(lines[index:min(end + 1, len(lines))])
            elif keep_tasklists and plugin.name == 'tasklist':
                kept.append(line)
                # Nested tasklists belong to their parent task, not to a second
                # independent task scan. All their content stays private here.
                kept.append(filter_plugin_content(''.join(lines[index + 1:end])))
                kept.append('\n')
                if end < len(lines):
                    kept.append(lines[end])
            index = end + 1
            continue
        if not re.match(r'^\s*(?:@(?:LESSON|FLOW|OUTPUT|OUTPUT_SHOW)\b|<!--\s*@OUTPUT_SHOW\b)', line, re.I):
            kept.append(line)
        index += 1
    return ''.join(kept)


def task_prose(text: str) -> str:
    """Only prose and ordinary code; plugin bodies and legacy references stay local."""
    return filter_plugin_content(text).strip()


def enclosing_task_prose(text: str, contains) -> str:
    """Find a plugin's owning list task or smallest heading subtree by source.

    ``contains`` identifies the execution site; never use a global definition
    document here. List siblings and fenced plugins are excluded from context.
    """
    from .task_list import parse_task_sections, parse_tasklist_fences, strip_task_sections
    from core.project.schedule_edit import heading_spans

    for task in parse_task_sections(text) + parse_tasklist_fences(text):
        if contains(task.body):
            return '\n\n'.join(part for part in (task.title.strip(), task_prose(task.body)) if part)
    lines = text.splitlines(keepends=True)
    spans = sorted(heading_spans(text).values(), key=lambda span: span[1] - span[0])
    for start, end, _level in spans:
        scope = ''.join(lines[start:end])
        if contains(scope):
            return task_prose(strip_task_sections(scope))
    return ''
