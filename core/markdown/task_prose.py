"""Bind literal task-body prose to source, leaving plugin controls intact."""
import base64
import re
from html.parser import HTMLParser

from core.md_plugins.references import legacy_plugin_sources
from core.md_plugins.task_list import match_task_item

from core.md_plugins.fences import FenceState
from .prose import prose_spans


class _Bodies(HTMLParser):
    _VOID = frozenset(['area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'param', 'source', 'track', 'wbr'])

    def __init__(self, html):
        super().__init__()
        self.html, self.stack, self.bodies, self.protected = html, [], [], []
        self.lines = [0, *(m.end() for m in re.finditer('\n', html))]
        self.feed(html)

    def position(self):
        line, column = self.getpos()
        return self.lines[line - 1] + column

    def handle_starttag(self, tag, attrs):
        if tag not in self._VOID:
            self.stack.append((tag, dict(attrs), self.position() + len(self.get_starttag_text())))

    def handle_startendtag(self, tag, attrs):
        pass

    def handle_endtag(self, tag):
        for index in range(len(self.stack) - 1, -1, -1):
            current, attrs, start = self.stack[index]
            if current != tag:
                continue
            if 'data-wb-plugin-source' in attrs:
                opening = self.html.rfind('<', 0, start)
                self.protected.append((opening, self.html.find('>', self.position()) + 1))
            if 'task-item-body' in attrs.get('class', '').split():
                ancestors = self.stack[:index]
                owner = next((a['data-wb-edit'] for _, a, _ in reversed(ancestors) if 'data-wb-edit' in a), None)
                title = next((a.get('data-title') for _, a, _ in reversed(ancestors) if 'task-item' in a.get('class', '').split()), None)
                scope = next(((a['data-wb-plugin-source'], position) for _, a, position in reversed(ancestors) if 'data-wb-plugin-source' in a), ('', 0))
                if owner is not None and title is not None and not any('data-plugin-instance' in a for _, a, _ in ancestors):
                    self.bodies.append((start, self.position(), int(owner), title, *scope))
            del self.stack[index:]
            break


def _task_bodies(source):
    """Yield exact body ranges; ordinary fenced code never creates a task."""
    lines = source.splitlines(keepends=True)
    offset, limit = 0, len(source)
    if lines and re.match(r'^\s*`{3,}tasklist\b', lines[0]):
        offset, limit = len(lines[0]), len(source) - len(lines[-1])
        lines = lines[1:-1]
    state, current = FenceState(), None
    for line in lines:
        item = match_task_item(line) if not state.in_fence else None
        if item:
            if current:
                yield current[0], current[1], offset
            current = (item['title'].strip(), offset + len(line))
        state.update(line)
        offset += len(line)
    if current:
        yield current[0], current[1], limit


def mark_task_prose(html, source, entries, render, register):
    """Annotate only exact source/HTML matches, including repeated task bodies."""
    edits, cursors, seen, scope_cursors, ranges, rendered_fragments = [], {}, {}, {}, {}, {}
    parsed = _Bodies(html)
    for begin, end, owner, title, encoded, scope_position in sorted(parsed.bodies):
        parent = entries[owner]
        scope, base = parent['raw'], parent['offset']
        if encoded:
            literal = base64.b64decode(encoded).decode('utf-8')
            key = owner, encoded, scope_position
            if key not in seen:
                found = scope.find(literal, scope_cursors.get((owner, encoded), 0))
                if found < 0:
                    continue
                seen[key] = found
                scope_cursors[owner, encoded] = found + len(literal)
            base += seen[key]
            scope = literal
            if not re.match(r'^\s*`{3,}tasklist\b', scope):
                continue
        key = owner, encoded, scope_position, title
        if scope not in ranges:
            grouped = {}
            for span in _task_bodies(scope):
                grouped.setdefault(span[0], []).append(span)
            ranges[scope] = grouped
        candidates = ranges[scope].get(title, [])
        occurrence = cursors.get(key, 0)
        cursors[key] = occurrence + 1
        if occurrence >= len(candidates):
            continue
        _, left, right = candidates[occurrence]
        body = scope[left:right]
        whitespace = len(body) - len(body.lstrip())
        body = body.strip()
        base += left + whitespace
        protected = [(a, b) for a, b, _ in legacy_plugin_sources(body)]
        cursor = begin
        for start, finish in prose_spans(body, protected):
            raw = body[start:finish]
            if source[base + start:base + finish] != raw:
                continue
            if raw not in rendered_fragments:
                rendered_fragments[raw] = render(raw)
            rendered = rendered_fragments[raw]
            if not rendered:
                continue
            position = html.find(rendered.strip(), cursor, end)
            while position >= 0:
                protected_end = next((right for left, right in parsed.protected
                                      if begin <= left <= position < right <= end), None)
                if protected_end is None:
                    break
                position = html.find(rendered.strip(), protected_end, end)
            if position < 0:
                continue
            index = register(raw, base + start)
            encoded_raw = base64.b64encode(raw.encode('utf-8')).decode('ascii')
            opening = (f'<div data-wb-edit="{index}" data-wb-prose data-wb-prose-source="{encoded_raw}" '
                       'title="点击编辑文字">')
            finish = position + len(rendered.strip())
            edits.extend(((position, opening), (finish, '</div>')))
            cursor = finish
    parts, cursor = [], 0
    for position, value in sorted(edits):
        parts.extend((html[cursor:position], value))
        cursor = position
    parts.append(html[cursor:])
    return ''.join(parts)
