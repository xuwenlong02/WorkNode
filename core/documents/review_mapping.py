"""Source ranges and visible-text identities for the existing Markdown preview."""
from html.parser import HTMLParser
import re

from markdown_it import MarkdownIt
from markdown_it.rules_block import reference

_PARSER = MarkdownIt('commonmark', {'html': True}).enable('table')


def _reference(state, start, end, silent):
    # The preview uses Python-Markdown extra: [^label]: is a footnote,
    # even when its one-word body looks like a CommonMark link destination.
    offset = state.bMarks[start] + state.tShift[start]
    if state.src.startswith('[^', offset):
        return False
    return reference(state, start, end, silent)


_PARSER.block.ruler.at('reference', _reference)
_TAGS = {'p', 'li', 'tr', 'blockquote', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'pre'}
_VOID = set('area base br col embed hr img input link meta param source track wbr'.split())


def _identity(text):
    return re.sub(r'\s+', '', text)


class _Text(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.parts = []
        self.feed(html)

    def handle_data(self, data):
        self.parts.append(data)


class _HtmlRanges(HTMLParser):
    """Keep literal HTML positions; Markdown inside details uses the same parser."""
    def __init__(self, html, start):
        super().__init__()
        self.start, self.stack, self.plan = start, [], []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        if tag not in _VOID:
            self.stack.append(dict(tag=tag, start=self.start+self.getpos()[0]-1, parts=[]))

    def handle_startendtag(self, tag, attrs):
        pass

    def handle_data(self, data):
        tracked = [item for item in self.stack if item['tag'] in _TAGS]
        for item in tracked:
            item['parts'].append(data)
        if not tracked and data.strip() and not any(item['tag'] in ('summary', 'script', 'style', 'code') for item in self.stack):
            self.plan.extend(_block_plan(data, self.start+self.getpos()[0]-1))

    def handle_endtag(self, tag):
        index = next((i for i in range(len(self.stack)-1, -1, -1) if self.stack[i]['tag'] == tag), None)
        if index is None:
            return
        item = self.stack[index]
        if tag in _TAGS:
            self.plan.append(dict(tag=tag, start=item['start'], end=self.start+self.getpos()[0]-1,
                                  text=_identity(''.join(item['parts'])), code=tag == 'pre', fence=False))
        del self.stack[index:]


def _block_plan(raw, start):
    tokens = _PARSER.parse(raw)
    stack, closing = [], {}
    for index, token in enumerate(tokens):
        if token.nesting == 1:
            stack.append(index)
        elif token.nesting == -1 and stack:
            closing[stack.pop()] = index
    plan = []
    for index, token in enumerate(tokens):
        if token.map is None or token.hidden:
            continue
        if token.type == 'html_block':
            plan.extend(_HtmlRanges(token.content, start+token.map[0]).plan)
            continue
        code = token.type in ('fence', 'code_block')
        tag = 'pre' if code else token.tag
        if not code and not (token.nesting == 1 and tag in _TAGS):
            continue
        text = token.content if code else ''.join(_Text(_PARSER.renderer.render(
            tokens[index:closing.get(index, index)+1], _PARSER.options, {})).parts)
        plan.append(dict(tag=tag, start=start+token.map[0], end=start+token.map[1]-1,
                         text=_identity(text), code=code, fence=token.type == 'fence'))
    return sorted(plan, key=lambda item: (item['start'], -item['end']))


def review_source_map(source, entries):
    result = {}
    for index, entry in enumerate(entries):
        offset, raw = entry.get('offset'), entry.get('raw', '')
        if entry.get('kind') in ('retired', 'prose-gap', 'document') or offset is None or not raw:
            continue
        if source[offset:offset+len(raw)] != raw:
            continue
        start = source.count('\n', 0, offset) + 1
        result[str(index)] = dict(start=start, end=start+len(raw.splitlines())-1,
                                 kind=entry.get('kind'), plan=_block_plan(raw, start))
    return result
