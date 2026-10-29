"""Locate editable legacy plugin references without touching stored Markdown."""
import re

from core.md_plugins.fences import FenceState
from .params import format_fence_info


_LESSON = re.compile(r'@LESSON[ \t]+([^\s(]+)(?:\(([^\r\n)]*)\))?[ \t]*')
_OUTPUT = re.compile(r'[ \t]*@OUTPUT[ \t]+(.+?)[ \t]*')
_SHOW = re.compile(r'[ \t]*<!--[ \t]*@OUTPUT_SHOW[ \t]+(.+?)[ \t]*-->[ \t]*')


def legacy_plugin_sources(text):
    """Yield (start, end, fence) for line references outside literal code fences."""
    fence = FenceState()
    offset = 0
    for line in text.splitlines(keepends=True):
        raw = line.rstrip('\r\n')
        if not fence.update(raw) and not fence.in_fence:
            match = _LESSON.fullmatch(raw)
            name, params = '', {}
            if match:
                name = 'lesson'
                params['name'] = match[1]
                for pair in (match[2] or '').split(','):
                    if '=' in pair:
                        key, value = pair.split('=', 1)
                        params[key.strip()] = value.strip()
                # The old picker uses project=; fences use param for this field.
                if 'project' in params:
                    params['param'] = params.pop('project')
            else:
                match = _OUTPUT.fullmatch(raw)
                if match:
                    name, params = 'output', {'path': match[1]}
                else:
                    match = _SHOW.fullmatch(raw)
                    if match:
                        name, params = 'output_show', {'path': match[1]}
            if name:
                canonical = '```' + format_fence_info(name, params) + '\n```'
                yield offset, offset + len(raw), canonical
        offset += len(line)
