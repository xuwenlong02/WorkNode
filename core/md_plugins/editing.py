"""Edit a plugin's parameters or body without rebuilding its stored contents."""
import re

from .params import format_fence_info, parse_info_rest
from .plugin import get
from .fences import match_plugin_fence


def plugin_source(raw):
    match = match_plugin_fence(raw.strip())
    if not match or not get(match['info']):
        raise ValueError('无法识别当前插件，请重新打开右键菜单')
    return match


def plugin_body(raw):
    """Return the editable body, excluding the newline before the closing fence."""
    body = plugin_source(raw)['body']
    return re.sub(r'\r?\n$', '', body).replace('\r\n', '\n')


def flowchart_directions(body):
    """Locate direction declarations, excluding literal examples in code fences."""
    from core.md_plugins.fences import FenceState
    from .flowchart_ai import _DIRECTIVE_RE
    fence = FenceState()
    for index, line in enumerate(body.splitlines(keepends=True)):
        if fence.update(line) or fence.in_fence:
            continue
        match = _DIRECTIVE_RE.fullmatch(line.strip())
        if match:
            start = len(line) - len(line.lstrip()) + match.start('dir')
            yield index, start, match.group('dir')


def update_flowchart_direction(body, direction):
    lines = body.splitlines(keepends=True)
    for index, start, value in flowchart_directions(body):
        lines[index] = (lines[index][:start] + direction + lines[index][start + len(value):]) if direction else ''
    return ''.join(lines)


def update_plugin(raw, params, body=None):
    """Keep untouched source bytes; widen fences only when the body needs it."""
    match = plugin_source(raw)
    original, _ = parse_info_rest(match['args'])
    changed_body = body is not None and body != plugin_body(raw)
    if params == original and not changed_body:
        return raw
    at = raw.index(match[0])
    body_start, body_end = at + match.start('body'), at + match.end('body')
    opening, closing = raw[:body_start], raw[body_end:]
    if params != original:
        start, end = at + match.start('info'), at + match.end('args')
        opening = opening[:start] + format_fence_info(match['info'], params) + opening[end:]
    content = match['body']
    if changed_body:
        newline = '\r\n' if '\r\n' in raw else '\n'
        content = body.replace('\r\n', '\n').replace('\n', newline)
        if content and not content.endswith(newline):
            content += newline
        mark = '`' * max(len(match['mark']), max(
            (len(run) + 1 for run in re.findall(r'`{3,}', content)), default=3))
        start = at + match.start('mark')
        opening = opening[:start] + mark + opening[start + len(match['mark']):]
        closing = closing.replace(match['mark'], mark, 1)
    return opening + content + closing


def replace_plugin_body(raw, body, params=None):
    """Splice an exact body, sharing parameter handling and safe fence widening."""
    match = plugin_source(raw)
    if params is None:
        params, _ = parse_info_rest(match['args'])
    candidate = update_plugin(raw, params, re.sub(r'\r?\n$', '', body) if body != match['body'] else None)
    if body != match['body']:
        updated = plugin_source(candidate)
        at = candidate.index(updated[0])
        candidate = candidate[:at + updated.start('body')] + body + candidate[at + updated.end('body'):]
    return candidate
