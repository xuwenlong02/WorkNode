"""Source-preserving insertion into plugin containers."""
import re
from .fences import iter_plugin_fences, match_plugin_fence
from .plugin import get


def compatible_children(raw, *, inside_loop=False):
    from .templates import TEMPLATES
    match = match_plugin_fence(raw.strip())
    parent = get(match['info']) if match else None
    if not parent or not parent.container:
        return []
    return [t.name for t in TEMPLATES if get(t.name) and
            (not (inside_loop or parent.name == 'loop') or
             (get(t.name).compile is not None and t.name not in ('loop', 'loopref')))]


def insert_child(raw, child, row=-1):
    from .clipboard import clipboard_plugins
    match = match_plugin_fence(raw.strip())
    allowed = compatible_children(raw)
    from .templates import template_for
    children = [match_plugin_fence(source) for source in clipboard_plugins(child)]
    if not match or any((template_for(item['info']) or get(item['info'])).name not in allowed for item in children):
        raise ValueError('该插件不支持此嵌套内容')
    body = match['body'].rstrip()
    name = get(match['info']).name
    if name == 'tasklist':
        from .task_list import match_task_item
        from core.md_plugins.fences import FenceState
        lines, starts, state = body.splitlines(), [], FenceState()
        for i, line in enumerate(lines):
            if not state.update(line) and not state.in_fence and match_task_item(line):
                starts.append(i)
        if row >= 0:
            if row >= len(starts):
                raise ValueError('任务已变化，请重新打开菜单')
            at = starts[row + 1] if row + 1 < len(starts) else len(lines)
            lines[at:at] = ['', child, '']
            body = '\n'.join(lines)
        else:
            body += '\n- [] 新任务\n' + child
    elif name == 'flowchart':
        number = 1
        while re.search(r'\bplugin_' + str(number) + r'\b', body):
            number += 1
        body += f'\n[] plugin_{number}: 嵌套任务\n' + child
    elif name == 'loop':
        from .loop import loop_section_spans
        end = loop_section_spans(body)['执行'][1]
        lines, at = body.splitlines(), len(body[:end].splitlines())
        lines[at:at] = ['', child, '']
        body = '\n'.join(lines)
    else:
        body += '\n\n' + child
    mark = '`' * max(len(match['mark']), max((len(m)+1 for m in re.findall(r'`{3,}', body)), default=3))
    return f"{mark}{match['info']}{match['args']}\n{body.rstrip()}\n{mark}"


def replace_nested(raw, target, updated, occurrence=0):
    remaining = occurrence
    def visit(source):
        nonlocal remaining
        if source.strip() == target.strip():
            if remaining == 0:
                return updated, True
            remaining -= 1
            return source, False
        match = match_plugin_fence(source.strip())
        if not match or not get(match['info']) or not get(match['info']).container:
            return source, False
        body = match['body']
        for child in iter_plugin_fences(body):
            replacement, found = visit(child[0])
            if found:
                body = body[:child.start()] + replacement + body[child.end():]
                from .editing import replace_plugin_body
                return replace_plugin_body(source, body), True
        return source, False
    result, found = visit(raw)
    if not found:
        raise ValueError('无法定位嵌套插件，请重新打开菜单')
    return result


def plugin_ancestors(raw, target, occurrence=0):
    """Locate the selected stored occurrence, excluding generated reference contents."""
    remaining = occurrence
    def visit(source, parents):
        nonlocal remaining
        if source.strip() == target.strip():
            if remaining == 0:
                return parents
            remaining -= 1
        match = match_plugin_fence(source.strip())
        plugin = get(match['info']) if match else None
        if plugin and plugin.container:
            for child in iter_plugin_fences(match['body']):
                result = visit(child[0], parents + (source,))
                if result is not None:
                    return result
        return None
    parents = visit(raw, ())
    if parents is None:
        raise ValueError('无法定位嵌套插件，请重新打开菜单')
    return parents


def inside_loop(raw, target, occurrence=0):
    """Check this occurrence's source ancestors and the target container itself."""
    try:
        path = plugin_ancestors(raw, target, occurrence) + (target,)
    except ValueError:
        return False
    return any(get(match['info']).name == 'loop' for source in path
               if (match := match_plugin_fence(source.strip())) and get(match['info']))
