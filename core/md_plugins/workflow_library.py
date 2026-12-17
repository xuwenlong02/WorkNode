"""Read-only lookup carriers; library templates never become execution sites."""
import re

from .fences import iter_fences
from .params import parse_info_rest
from .plugin import get


_LIBRARY = 'worknode-workflow-library'


def append_library(document, templates):
    if not templates:
        return document
    body = '\n\n'.join(templates)
    mark = '~' * max(3, max((len(run) + 1 for run in re.findall(r'~{3,}', body)), default=3))
    return document + '\n\n' + mark + _LIBRARY + '\n' + body + '\n' + mark


def _templates(document):
    """Index public definitions once, shielding code and private per-item graphs."""
    hits, catalogue = {}, {}
    def visit(source, depth=0, library=False):
        if depth > 12:
            raise ValueError('工作流定义嵌套超过 12 层')
        for block in iter_fences(source):
            if block['info'] == _LIBRARY:
                visit(block['body'], depth + 1, True)
                continue
            if not block.closed or not block['mark'].startswith('`'):
                continue
            plugin = get(block['info'])
            if not plugin:
                continue
            if plugin.name in ('loop', 'flowchart'):
                try:
                    args, _ = parse_info_rest(block['args'])
                except ValueError:
                    continue  # A malformed fence is reported by its own renderer.
                name = str(args.get('name') or '').strip()
                if name:
                    target = catalogue if library else hits
                    target.setdefault((plugin.name, name), []).append(block[0])
            elif plugin.container:
                visit(block['body'], depth + 1, library)
    visit(document)
    return {**hits, **catalogue}


def reference_choices(document, reference):
    """Offer only names that resolve unambiguously for this reference type."""
    templates = _templates(document)
    result = {}
    for (kind, name), hits in templates.items():
        if kind == 'loop' and reference != 'loopref':
            continue
        if reference == 'loopref' and kind == 'flowchart' and ('loop', name) in templates:
            continue
        if len(hits) == 1:
            result[name] = kind
    return result


def named_template(document, kind, name, *, fallback=None):
    templates = _templates(document)
    if fallback and (kind, name) not in templates:
        kind = fallback
    hits = templates.get((kind, name), ())
    if fallback and not hits:
        raise ValueError(f'未找到工作流「{name}」，请核对本项目「AI 配置 → 预定义工作流」中的名称')
    if len(hits) != 1:
        label = '循环' if kind == 'loop' else '流程'
        raise ValueError(f'{label}定义需唯一匹配：{name}（找到 {len(hits)} 个）')
    return hits[0]
