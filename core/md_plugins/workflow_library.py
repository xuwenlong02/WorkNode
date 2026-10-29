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


def named_template(document, kind, name):
    """Look inside source containers and the opaque catalogue, shielding code."""
    hits, catalogue = [], []
    def visit(source, depth=0, library=False):
        if depth > 12:
            raise ValueError('工作流定义嵌套超过 12 层')
        for block in iter_fences(source):
            if block['info'] == _LIBRARY:
                visit(block['body'], depth + 1, True)
                continue
            if not block.closed or not block['mark'].startswith('`'):
                continue
            if block['info'] == kind:
                args, _ = parse_info_rest(block['args'])
                if str(args.get('name') or '').strip() == name:
                    (catalogue if library else hits).append(block[0])
            else:
                plugin = get(block['info'])
                if plugin and plugin.container and plugin.name != 'loop':
                    visit(block['body'], depth + 1, library)
    visit(document)
    hits = catalogue or hits
    if len(hits) != 1:
        raise ValueError(f'循环定义需唯一匹配：{name}（找到 {len(hits)} 个）')
    return hits[0]
