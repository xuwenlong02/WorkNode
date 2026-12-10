"""Plugin fence syntax shared by rendering, discovery, execution and editing."""
import re

from core.markdown.fences import FENCE_LINE_RE, FenceState as _FenceState
from core.markdown.fences import fence_end as _fence_end, iter_fences as _iter_fences
from .plugin import get


def _allows_nesting(line):
    match = FENCE_LINE_RE.match(line)
    if not match or not match['mark'].startswith('`'):
        return False
    head = re.match(r'[ \t]*([A-Za-z0-9_-]+)', match['rest'])
    plugin = get(head[1]) if head else None
    # Command bodies stay literal; content plugins may contain Markdown examples.
    return bool(plugin and (plugin.container or plugin.nested_fences))


def allows_nesting(fence_text):
    """A whole fence (opening line first) may hold nested fences: backtick fences of container / nested_fences plugins."""
    return _allows_nesting(fence_text)


class FenceState(_FenceState):
    def __init__(self):
        super().__init__(_allows_nesting)


def fence_end(lines, opener):
    return _fence_end(lines, opener, _allows_nesting)


def iter_fences(text):
    return _iter_fences(text, _allows_nesting)


def iter_plugin_fences(text):
    for match in iter_fences(text):
        if match.closed and match['mark'].startswith('`') and match['info']:
            yield match


def match_plugin_fence(text):
    match = next(iter_plugin_fences(text), None)
    return match if match and match.span() == (0, len(text)) else None


def validate_nested_fences(block):
    plugin = get(block['info'])
    if plugin and (plugin.container or plugin.nested_fences):
        for child in iter_fences(block['body']):
            if (child.closed or child['info']) and len(child['mark']) > len(block['mark']):
                raise ValueError('内层围栏的标记数量不能多于外层围栏')
