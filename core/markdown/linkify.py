"""Linkify bare URLs while preserving Markdown destinations and HTML attributes."""
import re

from core.md_plugins.fences import FenceState

_URL = re.compile(r'(?:https?|ftp|file)://[^\s<>"\']+', re.IGNORECASE)
_PROTECTED = re.compile(
    r'(?<!`)(?P<ticks>`+)(?!`)[\s\S]*?(?<!`)(?P=ticks)(?!`)'
    r'|<!--[\s\S]*?-->'
    r'|<(?P<html>a|code|pre|script|style)\b[^>]*>[\s\S]*?</(?P=html)\s*>'
    r'|<[^>\n]*>'
    r'|!?\[(?:\\.|[^\]\\])*\](?:\((?:\\.|[^()\\]|\([^()]*\))*\)|\[[^\]]*\])',
    re.IGNORECASE,
)
_DEFINITION = re.compile(r'^ {0,3}\[[^\]\r\n]+\]:')


def _link(match):
    value, suffix = match[0], ''
    while value:
        last = value[-1]
        if last in '.,;:!?，。；：！？' or (last == ')' and value.count(')') > value.count('(')) or (
                last == ']' and value.count(']') > value.count('[')):
            value, suffix = value[:-1], last + suffix
        else:
            break
    label = value.replace('[', '\\[').replace(']', '\\]')
    return f'[{label}](<{value}>)' + suffix


def auto_link_urls(text):
    ranges = [match.span() for match in _PROTECTED.finditer(text)]
    fence, offset = FenceState(), 0
    for line in text.splitlines(keepends=True):
        was_open = fence.in_fence
        boundary = fence.update(line)
        if was_open or boundary or re.match(r'^ {0,3}>', line) or _DEFINITION.match(line):
            ranges.append((offset, offset + len(line)))
        offset += len(line)
    parts, cursor = [], 0
    for start, end in sorted(ranges):
        if end <= cursor:
            continue
        if start > cursor:
            parts.append(_URL.sub(_link, text[cursor:start]))
        parts.append(text[max(start, cursor):end])
        cursor = end
    parts.append(_URL.sub(_link, text[cursor:]))
    return ''.join(parts)
