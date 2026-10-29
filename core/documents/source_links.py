"""Parse a clicked file reference without executing commands or reading files."""
import os
import re
from dataclasses import dataclass
from urllib.parse import parse_qs, unquote, urlsplit
from urllib.request import url2pathname

_DRIVE = re.compile(r'^[A-Za-z]:[/\\]')
_POSITION = re.compile(r'(?::(?P<line>\d+)(?::(?P<column>\d+))?|\((?P<row>\d+)(?:,(?P<col>\d+))?\))$')
_FRAGMENT = re.compile(r'L?(\d+)(?:(?:C|:)(\d+))?(?:-L?\d+(?:C\d+)?)?', re.IGNORECASE)
_TRACE = re.compile(r'''File\s+(["'])(.+)\1,\s*line\s+(\d+)''')
_BARE_FILE = re.compile(r'^[^:/\\]+\.[^:/\\]+$|^(?:Makefile|Dockerfile|README|LICENSE|BUILD)$', re.IGNORECASE)


@dataclass(frozen=True)
class SourceLocation:
    path: str
    line: int = 1
    column: int = 1


def _number(value):
    digits = str(value or 1).lstrip('0') or '1'
    if len(digits) > 10:
        return 2**31 - 1
    try:
        return min(2**31 - 1, max(1, int(digits)))
    except ValueError:
        return 1


def _unquote_path(path):
    return path[1:-1] if len(path) >= 2 and path[0] in '\'"`' and path[-1] == path[0] else path


def parse_source_link(reference):
    """Accept file URIs, path:line:column, path(line,column) and #L locations."""
    value = str(reference).strip()
    if not value or len(value) > 16384 or any(char in value for char in '\x00\r\n'):
        return None
    trace = _TRACE.fullmatch(value)
    if trace:
        return SourceLocation(trace[2], _number(trace[3]))
    value = _unquote_path(value)
    line = column = 1
    position = _POSITION.search(value.partition('#')[0])
    bare_position = position and _BARE_FILE.fullmatch(_unquote_path(value[:position.start()]))
    if not bare_position and not _DRIVE.match(value) and re.match(r'^[A-Za-z][\w+.-]*:', value):
        parts = urlsplit(value)
        if parts.scheme.lower() != 'file':
            return None
        path = url2pathname(parts.path)
        if parts.netloc and parts.netloc.lower() != 'localhost':
            path = '//' + parts.netloc + path.replace('\\', '/')
        fragment = unquote(parts.fragment)
        query = parse_qs(parts.query)
        if query.get('line', [''])[0].isdigit():
            line = _number(query['line'][0])
            if query.get('column', [''])[0].isdigit():
                column = _number(query['column'][0])
    else:
        path, separator, fragment = value.rpartition('#')
        if not separator or not _FRAGMENT.fullmatch(fragment):
            path, fragment = value, ''
    match = _POSITION.search(path)
    if match:
        line = _number(match['line'] or match['row'])
        column = _number(match['column'] or match['col'])
        path = path[:match.start()]
    anchor = _FRAGMENT.fullmatch(fragment)
    if anchor:
        line, column = _number(anchor[1]), _number(anchor[2])
    path = _unquote_path(path)
    return SourceLocation(path, line, column) if path else None


def resolve_source_link(reference, directory):
    location = parse_source_link(reference)
    if location is None:
        return None
    path = os.path.expanduser(location.path)
    if not os.path.isabs(path):
        path = os.path.join(directory or os.curdir, path)
    return SourceLocation(os.path.abspath(path), location.line, location.column)
