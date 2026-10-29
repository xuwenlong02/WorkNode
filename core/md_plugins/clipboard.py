"""Validate plugin clipboard text and insert it through stored source boundaries."""
from .nesting import compatible_children, insert_child, plugin_ancestors, replace_nested
from .plugin import get
from .fences import iter_plugin_fences, match_plugin_fence
from .templates import template_for
from core.markdown.insertion import insert_markdown_block,join_blocks as _join


def clipboard_plugins(text):
    """Accept complete registered fences only, including aliases and containers."""
    fences, cursor = [], 0
    for match in iter_plugin_fences(text):
        if text[cursor:match.start()].strip() or not get(match['info']):
            raise ValueError('剪贴板内容必须是完整的围栏插件源码')
        fences.append(match[0])
        cursor = match.end()
    if not fences or text[cursor:].strip():
        raise ValueError('剪贴板内容必须是完整的围栏插件源码')
    return fences


def _payload(text, source):
    newline = '\r\n' if '\r\n' in source else '\n'
    fences = [raw.replace('\r\n', '\n').replace('\n', newline) for raw in clipboard_plugins(text)]
    return newline, fences


def append_plugins(source, text):
    return insert_plugins(source, text, len(source))


def insert_plugins(source, text, offset):
    """Insert complete fences at a captured source caret, retaining both sides."""
    newline, fences = _payload(text, source)
    return insert_markdown_block(source,(newline * 2).join(fences),offset)


def _plugin_name(raw):
    info = match_plugin_fence(raw.strip())['info']
    return (template_for(info) or get(info)).name


def _placements(source, target, fences, occurrence):
    parents = plugin_ancestors(source, target, occurrence)
    names = {_plugin_name(raw) for raw in fences}
    in_loop = any(_plugin_name(parent) == 'loop' for parent in parents)
    siblings = compatible_children(parents[-1], inside_loop=in_loop) if parents else None
    places = {'before', 'after'} if siblings is None or names.issubset(siblings) else set()
    inside = compatible_children(target, inside_loop=in_loop or _plugin_name(target) == 'loop')
    if names.issubset(inside):
        places.add('inside')
    return places


def paste_placements(source, target, text, occurrence=0):
    """Check menu availability without building several full-document copies."""
    return _placements(source, target, clipboard_plugins(text), occurrence)


def paste_plugins(source, target, text, placement='after', *, occurrence=0, row=-1, original=None):
    """Never replace the clicked plugin; nested inserts retain sibling occurrence."""
    newline, fences = _payload(text, source)
    if placement not in _placements(source, target, fences, occurrence):
        raise ValueError('目标插件不支持剪贴板中的嵌套内容')
    if placement == 'inside':
        updated = insert_child(target, (newline * 2).join(fences), row)
        updated = updated.replace('\r\n', '\n').replace('\n', newline)
    else:
        legacy = original is not None and original != source and source.strip() == target.strip()
        current = original if legacy else target
        payload = (newline * 2).join(fences)
        updated = _join(payload, current, newline) if placement == 'before' else _join(current, payload, newline)
        if legacy:
            return updated  # Keep a stored legacy reference rather than canonicalizing it.
    return replace_nested(source, target, updated, occurrence)
