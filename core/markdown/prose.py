"""Locate prose around protected Markdown blocks without changing its source."""
from bisect import bisect_right
import base64
from html.parser import HTMLParser
import re

_COMMENT = re.compile(r'^[ \t]*<!--[\s\S]*?-->[ \t]*(?:\r?\n|$)', re.MULTILINE)
_PLACEHOLDER = re.compile(r'CODE_BLOCK_\d+')
_FENCE = re.compile(r'^[ \t]*(?:`{3,}|~{3,})[^\r\n]*\r?\n')


def prose_spans(source, protected=()):
    """Yield complete prose regions, excluding fences and host-owned blocks."""
    # Plugin registration imports lesson descriptions, which use this module.
    # Resolve the plugin dialect only when scanning a fully initialized app.
    from core.md_plugins.fences import FenceState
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
        encoded = base64.b64encode(raw.encode('utf-8')).decode('ascii')
        replacements[begin] = (f'<div data-wb-edit="{index}" data-wb-prose '
                               f'data-wb-prose-source="{encoded}" title="点击编辑文字">')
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


class _EditableRegions(HTMLParser):
    """Find exact HTML boundaries without serializing or altering plugin markup."""
    _VOID = frozenset('area base br col embed hr img input link meta param source track wbr'.split())

    def __init__(self, html):
        super().__init__(convert_charrefs=False)
        self.html, self.stack, self.regions = html, [], {}
        self.lines = [0, *(match.end() for match in re.finditer('\n', html))]
        self.feed(html)

    def position(self):
        line, column = self.getpos()
        return self.lines[line - 1] + column

    def handle_starttag(self, tag, attrs):
        index = dict(attrs).get('data-wb-edit')
        start = self.position()
        if tag in self._VOID:
            if index is not None:
                self.regions[index] = (start, start + len(self.get_starttag_text()))
        else:
            self.stack.append((tag, index, start))

    def handle_startendtag(self, tag, attrs):
        index = dict(attrs).get('data-wb-edit')
        if index is not None:
            self.regions[index] = (self.position(), self.position() + len(self.get_starttag_text()))

    def handle_endtag(self, tag):
        for index in range(len(self.stack) - 1, -1, -1):
            if self.stack[index][0] == tag:
                end = self.html.find('>', self.position()) + 1
                for _, key, start in self.stack[index:]:
                    if key is not None:
                        self.regions[key] = (start, end)
                del self.stack[index:]
                break


def add_prose_gaps(html, source, entries, register):
    """Offer insertion islands between source-owned blocks, never inside plugins."""
    regions = _EditableRegions(html).regions
    blocks = []
    for index, entry in enumerate(entries):
        span = regions.get(str(index))
        offset = entry.get('offset')
        if span and offset is not None and entry['raw']:
            blocks.append((offset, offset + len(entry['raw']), index, span))
    outer = []
    for block in sorted(blocks, key=lambda block: (block[0], -block[1])):
        if not outer or block[0] >= outer[-1][1]:
            outer.append(block)
    gaps = []
    if not outer:
        if not source.strip():
            gaps.append((len(html), 0, len(source)))
    else:
        first = outer[0]
        if entries[first[2]]['kind'] != 'heading' and not source[:first[0]].strip():
            gaps.append((first[3][0], 0, first[0]))
        for previous, following in zip(outer, outer[1:]):
            if not source[previous[1]:following[0]].strip():
                gaps.append((previous[3][1], previous[1], following[0]))
        last = outer[-1]
        start = last[1] if not source[last[1]:].strip() else len(source)
        gaps.append((len(html), start, len(source)))
    edits = []
    for number, (position, start, end) in enumerate(gaps):
        index = register(start, end)
        edits.append((position, prose_gap_html(index, tail=number == len(gaps) - 1,
                                                crlf='\r\n' in source)))
    parts, cursor = [], 0
    for position, markup in sorted(edits):
        parts.extend((html[cursor:position], markup))
        cursor = position
    parts.append(html[cursor:])
    return ''.join(parts)


def prose_gap_html(index, *, tail=False, crlf=False):
    """Share insertion-island markup between full and local rendering."""
    classes = 'wb-prose-gap' + (' wb-prose-tail' if tail else '')
    eol = ' data-wb-prose-eol="crlf"' if crlf else ''
    return (f'<div class="{classes}" data-wb-edit="{index}" data-wb-prose-gap tabindex="0"'
            f'{eol} role="button" aria-label="点击输入正文" title="点击输入正文"></div>')


def prose_gap_value(entry, text):
    """Keep surrounding blocks separated while preserving the typed Markdown."""
    source, start, end = entry['document'], entry['offset'], entry['end']
    if not text.strip():
        return entry['raw']
    newline = '\r\n' if '\r\n' in source else '\n'
    text = text.replace('\r\n', '\n').replace('\r', '\n').replace('\n', newline)
    left = entry['raw']
    if source[:start]:
        prefix = (source[:start] + left).replace('\r\n', '\n')
        left += newline * max(0, 2 - (len(prefix) - len(prefix.rstrip('\n'))))
    right = ''
    tail = text.replace('\r\n', '\n')
    needed = 2 if source[end:] else 1
    right = newline * max(0, needed - (len(tail) - len(tail.rstrip('\n'))))
    return left + text + right


def find_nth(text, needle, nth):
    """Return the start of the (nth+1)-th occurrence of needle in text.

    Shared locate-by-content helper for inline-edit commits: repeated
    identical blocks are told apart by the occurrence index captured at
    registration time (nth). Returns -1 when needle is empty or occurs
    fewer than nth+1 times. Hosts: MarkdownPreview.find_nth (thin
    delegate) and ScheduleEditor._find_nth.
    """
    if not needle:
        return -1
    pos = -1
    for _ in range(max(0, nth) + 1):
        pos = text.find(needle, pos + 1)
        if pos < 0:
            return -1
    return pos
