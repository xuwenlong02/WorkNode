"""Project-wide definitions and independent task-list instances."""
import os
import re

from core.ai_module.ai_config import load_config
from core.md_plugins.flowchart_ai import _find_fences
from core.md_plugins.params import parse_info_rest, format_fence_info
from core.md_plugins.task_list import extract_tasklist_fences, tasklist_head_title


def definitions(text: str) -> dict[tuple[str, str], str]:
    from core.md_plugins.process import _PLUGIN_FENCE_RE
    for match in _PLUGIN_FENCE_RE.finditer(text):
        parse_info_rest(match.group('args'))
    lines = text.splitlines(keepends=True)
    found = {}
    spans = [(a, b, 'flowchart', name) for a, b, name, _ in _find_fences(text)]
    spans += [(a, b, 'tasklist', tasklist_head_title(lines[a]))
              for a, b in extract_tasklist_fences(text)]
    for start, end, kind, name in spans:
        mark = re.match(r'\s*(`{3,})', lines[start]).group(1)
        if end <= start or lines[end].strip() != mark:
            raise ValueError(f'预定义任务围栏未闭合：{kind} / {name}')
        if not name:
            raise ValueError('预定义任务必须填写 name：flowchart / tasklist 均按名称引用')
        key = (kind, name)
        if key in found:
            raise ValueError(f'预定义任务重名：{kind} / {name}')
        found[key] = ''.join(lines[start:end + 1]).rstrip('\r\n')
    return found


def project_definitions(project_dir: str) -> dict[tuple[str, str], str]:
    if not project_dir:
        return {}
    return definitions(load_config(project_dir).predefined_tasks)


def project_definition_document(text: str, project_dir: str) -> str:
    """A read-only lookup document. Never use this to save the schedule."""
    charts = [raw for (kind, _), raw in project_definitions(project_dir).items()
              if kind == 'flowchart']
    return text + ('\n\n' + '\n\n'.join(charts) if charts else '')


def project_dir_for_schedule(path: str) -> str:
    directory = os.path.dirname(path) if path else ''
    return os.path.dirname(directory) if os.path.basename(directory) == '.worknode' else directory


def tasklist_instance(raw: str, name: str) -> str:
    """Copy template source; each call site owns its own state and conclusions."""
    lines = raw.splitlines(keepends=True)
    mark = re.match(r'\s*(`{3,})', lines[0]).group(1)
    newline = '\r\n' if '\r\n' in raw else '\n'
    params, _ = parse_info_rest(re.match(r'\s*`{3,}\s*tasklist\b(.*)', lines[0]).group(1))
    params.pop('ref', None)
    params.update(name=name, template=name)
    lines[0] = mark + format_fence_info('tasklist', params) + newline
    return ''.join(lines)


def expand_tasklist_refs(text: str, project_dir: str) -> str:
    lines = text.splitlines(keepends=True)
    catalog = None
    for start, end in reversed(extract_tasklist_fences(text)):
        match = re.match(r'\s*`{3,}\s*tasklist\b(.*)', lines[start])
        params, _ = parse_info_rest(match.group(1)) if match else ({}, '')
        name = params.get('ref')
        if not name:
            continue
        if ''.join(lines[start + 1:end]).strip():
            raise ValueError('tasklist 引用块内请留空；实例内容通过任务编辑修改')
        if catalog is None:
            catalog = project_definitions(project_dir)
        raw = catalog.get(('tasklist', str(name)))
        if raw is None:
            raise ValueError(f'找不到预定义 tasklist：{name}')
        instance = tasklist_instance(raw, str(name))
        newline = '\r\n' if '\r\n' in text else '\n'
        instance = instance.replace('\r\n', '\n').replace('\n', newline)
        lines[start:end + 1] = [instance + newline]
    return ''.join(lines)
