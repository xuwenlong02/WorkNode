"""Line-based fence boundaries, with optional nesting supplied by the caller."""
from dataclasses import dataclass
import re
from typing import Callable


FENCE_LINE_RE = re.compile(r"^[ \t]*(?P<mark>`{3,}|~{3,})(?P<rest>[^\r\n]*)")
_INFO_RE = re.compile(r"[ \t]*(?P<info>[A-Za-z0-9_-]+)?(?P<args>.*)")


class FenceState:
    """Track a whole block; update returns true only at its outer boundaries.

    A nesting predicate receives the opening line. Nested marks may be no longer
    than their parent. A bare equal mark closes the innermost block; consequently
    an equal-length nested opening needs an info string (e.g. ```python).
    Ordinary code remains opaque when the predicate is unset.
    """

    def __init__(self, nesting: Callable[[str], bool] | None = None) -> None:
        self._stack: list[tuple[str, bool]] = []
        self._nesting = nesting

    @property
    def in_fence(self) -> bool:
        return bool(self._stack)

    def update(self, line: str) -> bool:
        match = FENCE_LINE_RE.match(line)
        if match is None:
            return False
        mark, rest = match['mark'], match['rest'].strip()
        if self._stack:
            parent, nested = self._stack[-1]
            if not rest and mark == parent:
                self._stack.pop()
                return not self._stack
            if not nested or len(mark) > len(parent):
                return False
        self._stack.append((mark, bool(self._nesting and self._nesting(line))))
        return len(self._stack) == 1


def fence_end(lines: list[str], opener: int, nesting=None) -> int:
    """Return the matching closing line, or len(lines) for an unclosed block."""
    state = FenceState(nesting)
    state.update(lines[opener])
    for index in range(opener + 1, len(lines)):
        if state.update(lines[index]) and not state.in_fence:
            return index
    return len(lines)


@dataclass(frozen=True)
class FenceSpan:
    """Source match retaining named character offsets for editing and rendering."""
    source: str
    ranges: dict
    open_line: int
    close_line: int
    closed: bool

    def group(self, name=0):
        start, end = self.ranges[name]
        return self.source[start:end]

    __getitem__ = group

    def start(self, name=0):
        return self.ranges[name][0]

    def end(self, name=0):
        return self.ranges[name][1]

    def span(self, name=0):
        return self.ranges[name]


def iter_fences(text: str, nesting=None):
    """Scan top-level fences once, shielding their bodies from further matches."""
    lines = text.splitlines(keepends=True)
    offsets, offset = [], 0
    for line in lines:
        offsets.append(offset)
        offset += len(line)
    index = 0
    while index < len(lines):
        opening = FENCE_LINE_RE.match(lines[index])
        if opening is None:
            index += 1
            continue
        close = fence_end(lines, index, nesting)
        closed = close < len(lines)
        start = offsets[index]
        body_start = start + len(lines[index])
        body_end = offsets[close] if closed else len(text)
        end = offsets[close] + len(lines[close].rstrip('\r\n')) if closed else len(text)
        head = _INFO_RE.fullmatch(opening['rest'])
        ranges = {0: (start, end), 'body': (body_start, body_end)}
        ranges['mark'] = tuple(start + pos for pos in opening.span('mark'))
        for name in ('info', 'args'):
            a, b = head.span(name)
            if a < 0:
                a = b = 0
            ranges[name] = (start + opening.start('rest') + a,
                            start + opening.start('rest') + b)
        yield FenceSpan(text, ranges, index, close, closed)
        index = close + 1

