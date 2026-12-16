"""Project-wide reusable workflow definitions."""
import os

from core.ai_module.ai_config import load_config
from core.md_plugins.fences import iter_fences
from core.md_plugins.params import parse_info_rest


def definitions(text: str) -> dict[tuple[str, str], str]:
    found = {}
    names = set()
    # Only catalogue entries at the outer level are definitions. A loop's
    # per-item graph and the plugins inside its nodes belong to that template.
    for match in iter_fences(text):
        kind = match['info']
        if kind not in ('flowchart', 'loop') or not match['mark'].startswith('`'):
            raise ValueError('预定义工作流仅支持 flowchart 或 loop')
        params, _ = parse_info_rest(match['args'])
        name = str(params.get('name') or '').strip()
        if not match.closed:
            raise ValueError(f'预定义工作流围栏未闭合：{name}')
        if not name:
            raise ValueError('预定义工作流必须填写 name')
        key = (kind, name)
        if name in names:
            raise ValueError(f'预定义工作流重名：{name}')
        names.add(name)
        found[key] = match[0]
    return found


def project_definitions(project_dir: str) -> dict[tuple[str, str], str]:
    if not project_dir:
        return {}
    config = load_config(project_dir)
    catalogue = definitions(config.predefined_tasks)
    from .workflow_policy import current_workflow, executable_workflow
    source = current_workflow(config.project_context)
    if source:
        name, raw = executable_workflow(source)
        catalogue.setdefault(('flowchart', name), raw)
    return catalogue


def project_definition_document(text: str, project_dir: str) -> str:
    """A read-only lookup document. Never use this to save the schedule."""
    from core.md_plugins.workflow_library import append_library
    catalogue = project_definitions(project_dir)
    charts = [raw for (kind, _), raw in catalogue.items() if kind == 'flowchart']
    loops = [raw for (kind, _), raw in catalogue.items() if kind == 'loop']
    lookup = text + ('\n\n' + '\n\n'.join(charts) if charts else '')
    return append_library(lookup, loops)


def project_dir_for_schedule(path: str) -> str:
    directory = os.path.dirname(path) if path else ''
    return os.path.dirname(directory) if os.path.basename(directory) == '.worknode' else directory


def replace_definition(text: str, original: str, replacement: str) -> str:
    """Edit one saved definition, preserving surrounding prose and every other fence."""
    found = definitions(text)
    if original:
        if original not in found.values():
            raise ValueError('流程定义已变化，请重新选择后编辑')
        start = text.find(original)
        updated = text[:start] + replacement + text[start + len(original):]
    else:
        updated = text + ('\n\n' if text and not text.endswith('\n\n') else '') + replacement
    definitions(updated)
    return updated
