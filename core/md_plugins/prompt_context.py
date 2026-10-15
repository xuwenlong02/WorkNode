"""Shared task prose for plugin execution; sibling plugins keep private bodies."""
import re

from core.markdown.fences import FenceState
from .plugin import get


def task_prose(text: str) -> str:
    """Remove registered plugin fences, preserving ordinary code and line endings.

    A removed container owns its entire body, including nested fences. An
    unclosed plugin consumes the remaining source rather than leaking its body.
    """
    fence = FenceState()
    discard = False
    kept = []
    for line in text.splitlines(keepends=True):
        if not fence.in_fence:
            opener = re.match(r'^\s*(`{3,}|~{3,})\s*([\w-]+)?', line)
            discard = bool(opener and opener[2] and get(opener[2]))
            if not opener and re.match(r'^\s*@FLOW\s+', line, re.I):
                continue
        inside = fence.in_fence
        boundary = fence.update(line)
        if not discard:
            kept.append(line)
        if inside and boundary:
            discard = False
    return ''.join(kept).strip()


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
