"""Project-wide reusable workflow definitions."""
import os
import re

from core.ai_module.ai_config import load_config
from core.md_plugins.flowchart_ai import _find_fences
from core.md_plugins.params import parse_info_rest


def definitions(text: str) -> dict[tuple[str, str], str]:
    from core.md_plugins.process import _PLUGIN_FENCE_RE
    for match in _PLUGIN_FENCE_RE.finditer(text):
        parse_info_rest(match.group('args'))
        if match.group('info') != 'flowchart':
            raise ValueError('预定义工作流仅支持 flowchart')
    lines = text.splitlines(keepends=True)
    found = {}
    spans = [(a, b, 'flowchart', name) for a, b, name, _ in _find_fences(text)]
    for start, end, kind, name in spans:
        mark = re.match(r'\s*(`{3,})', lines[start]).group(1)
        if end <= start or lines[end].strip() != mark:
            raise ValueError(f'预定义工作流围栏未闭合：{name}')
        if not name:
            raise ValueError('预定义工作流必须填写 name')
        key = (kind, name)
        if key in found:
            raise ValueError(f'预定义工作流重名：{name}')
        found[key] = ''.join(lines[start:end + 1]).rstrip('\r\n')
    return found


def project_definitions(project_dir: str) -> dict[tuple[str, str], str]:
    if not project_dir:
        return {}
    return definitions(load_config(project_dir).predefined_tasks)


def project_definition_document(text: str, project_dir: str) -> str:
    """A read-only lookup document. Never use this to save the schedule."""
    charts = [raw for (_kind, _), raw in project_definitions(project_dir).items()]
    return text + ('\n\n' + '\n\n'.join(charts) if charts else '')


def project_dir_for_schedule(path: str) -> str:
    directory = os.path.dirname(path) if path else ''
    return os.path.dirname(directory) if os.path.basename(directory) == '.worknode' else directory
