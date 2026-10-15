"""Locate prose around protected Markdown blocks without changing its source."""
from bisect import bisect_right
import re

from .fences import FenceState


_COMMENT = re.compile(r'^[ \t]*<!--[\s\S]*?-->[ \t]*(?:\r?\n|$)', re.MULTILINE)
_PLACEHOLDER = re.compile(r'CODE_BLOCK_\d+')
_FENCE = re.compile(r'^[ \t]*(?:`{3,}|~{3,})[^\r\n]*\r?\n')


def prose_spans(source, protected=()):
    """Yield complete prose regions, excluding fences and host-owned blocks."""
    ranges = list(protected)
    ranges.extend(match.span() for match in _COMMENT.finditer(source))
    state, start, offset = FenceState(), None, 0
    for line in source.splitlines(keepends=True):
        was_open = state.in_fence
        boundary = state.update(line)
        if boundary and not was_open:
            start = offset
        elif boundary:
            ranges.append((start, offset + len(line)))
            start = None
        offset += len(line)
    if start is not None:
        ranges.append((start, len(source)))
    cursor = 0
    for start, end in sorted(ranges) + [(len(source), len(source))]:
        if start > cursor:
            # Keep indentation and spaces belonging to actual source lines.
            raw = source[cursor:start]
            nonblank = list(re.finditer(r'^[^\r\n]*\S[^\r\n]*', raw, re.MULTILINE))
            if nonblank:
                yield cursor + nonblank[0].start(), cursor + nonblank[-1].end()
        cursor = max(cursor, end)


def mark_prose(text, source, placeholders, protected, register):
    """Insert boundary comments and return their final HTML replacements.

    Inline code is expanded only for source matching. Fenced blocks stay hidden
    behind placeholders, so repeated text inside code cannot claim a prose edit.
    """
    parts, positions, deltas, cursor, size = [], [], [], 0, 0
    for match in _PLACEHOLDER.finditer(text):
        prefix = text[cursor:match.start()]
        value = placeholders.get(match[0], match[0])
        if _FENCE.match(value):
            value = match[0]
        parts.extend((prefix, value))
        size += len(prefix) + len(value)
        positions.append(size)
        deltas.append(match.end() - size)
        cursor = match.end()
    parts.append(text[cursor:])
    expanded = ''.join(parts)

    def original_position(position):
        index = bisect_right(positions, position) - 1
        return position + (deltas[index] if index >= 0 else 0)

    prefix = 'WBPROSE'
    while prefix in source:
        prefix += 'X'
    replacements, edits, cursor = {}, [], 0
    for start, end in prose_spans(source, protected):
        raw = source[start:end]
        found = expanded.find(raw, cursor)
        while found >= 0:
            after = found + len(raw)
            if (found == 0 or expanded[found - 1] == '\n') and (after == len(expanded) or expanded[after] in '\r\n'):
                break
            found = expanded.find(raw, found + 1)
        if found < 0:
            continue
        index = register(raw, start)
        begin, finish = f'<!-- {prefix}_OPEN_{index} -->', f'<!-- {prefix}_CLOSE_{index} -->'
        replacements[begin] = f'<div data-wb-edit="{index}" data-wb-prose title="双击编辑文字">'
        replacements[finish] = '</div>'
        edits.extend(((original_position(found), begin + '\n\n'),
                      (original_position(after), '\n\n' + finish)))
        cursor = after
    out, cursor = [], 0
    for position, value in edits:
        out.extend((text[cursor:position], value))
        cursor = position
    out.append(text[cursor:])
    return ''.join(out), replacements


def restore_prose(html, replacements):
    if not replacements:
        return html
    pattern = '|'.join(re.escape(token) for token in replacements)
    return re.sub(r'(?:<p>\s*)?(' + pattern + r')(?:\s*</p>)?',
                  lambda match: replacements[match[1]], html)
