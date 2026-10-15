"""Source-preserving insertion into plugin containers."""
import re
from .process import _PLUGIN_FENCE_RE
from .plugin import get


def compatible_children(raw, *, inside_loop=False):
    from .templates import TEMPLATES
    match = _PLUGIN_FENCE_RE.fullmatch(raw.strip())
    parent = get(match['info']) if match else None
    if not parent or not parent.container:
        return []
    return [t.name for t in TEMPLATES if get(t.name) and
            (not (inside_loop or parent.name == 'loop') or
             (get(t.name).compile is not None and t.name != 'loop'))]


def insert_child(raw, child, row=-1):
    match = _PLUGIN_FENCE_RE.fullmatch(raw.strip())
    nested = _PLUGIN_FENCE_RE.fullmatch(child.strip())
    if not match or not nested or nested['info'] not in compatible_children(raw):
        raise ValueError('该插件不支持此嵌套内容')
    body = match['body'].rstrip()
    name = get(match['info']).name
    if name == 'tasklist':
        from .task_list import match_task_item
        from core.markdown.fences import FenceState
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
        from core.markdown.fences import FenceState
        lines, state, at = body.splitlines(), FenceState(), None
        for i, line in enumerate(lines):
            if state.update(line) or state.in_fence:
                continue
            if line.strip() == '## 执行':
                at = len(lines)
            elif at is not None and line.strip() in ('## 容器', '## 提示词'):
                at = i
                break
        if at is None:
            raise ValueError('循环缺少执行区域')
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
        match = _PLUGIN_FENCE_RE.fullmatch(source.strip())
        if not match or not get(match['info']) or not get(match['info']).container:
            return source, False
        body = match['body']
        for child in _PLUGIN_FENCE_RE.finditer(body):
            replacement, found = visit(child[0])
            if found:
                body = body[:child.start()] + replacement + body[child.end():]
                # Splice only this child; settings must not rewrite sibling tasks,
                # whitespace, CRLF, or the container's original parameter text.
                at = source.index(match[0])
                opening = source[:at + match.start('body')]
                closing = source[at + match.end('body'):]
                mark = match['mark'] if updated == '' else '`' * max(
                    len(match['mark']), max((len(m)+1 for m in re.findall(r'`{3,}', body)), default=3))
                start = at + match.start('mark')
                opening = opening[:start] + mark + opening[start + len(match['mark']):]
                closing = closing.replace(match['mark'], mark, 1)
                return opening + body + closing, True
        return source, False
    result, found = visit(raw)
    if not found:
        raise ValueError('无法定位嵌套插件，请重新打开菜单')
    return result


def inside_loop(raw, target):
    """Check actual source ancestors, including loops inside other containers."""
    match = _PLUGIN_FENCE_RE.fullmatch(raw.strip())
    if not match:
        return False
    if get(match['info']) and get(match['info']).name == 'loop':
        return True
    if raw.strip() == target.strip():
        return False
    return any(inside_loop(child[0], target) for child in _PLUGIN_FENCE_RE.finditer(match['body'])
               if target.strip() in child[0])
