"""Named loop calls: resolve current templates without copying them into tasks."""
from dataclasses import replace
import json
from uuid import uuid4

from .params import format_fence_info


def reference_args(args):
    unknown = set(args) - {'name', 'id', 'container', 'concurrency', 'items'}
    if unknown:
        raise ValueError('未知循环引用参数：' + ', '.join(sorted(unknown)))
    name = str(args.get('name') or '').strip()
    if not name:
        raise ValueError('loopref 必须填写 name，指向预定义循环工作流')
    site = str(args.get('id') or '').strip()
    if len(site) > 128 or '\n' in site or '\r' in site:
        raise ValueError('循环引用 id 必须为不超过 128 字符的单行标识')
    if 'items' in args:
        items = args['items']
        if not isinstance(items, list) or not items or any(not isinstance(v, str) or not v.strip() or '\n' in v or '\r' in v for v in items):
            raise ValueError('items 必须为非空字符串列表，例如 ["repo-a", "repo-b"]')
    if 'container' in args and args['container'] not in ('queue', 'stack', 'list'):
        raise ValueError('container 必须是 queue、stack 或 list')
    if 'concurrency' in args:
        import re
        if not re.fullmatch(r'[1-9][0-9]*', str(args['concurrency'])):
            raise ValueError('concurrency 必须为正整数')
    return name, site


def new_reference(name, *, site=None):
    info = format_fence_info('loopref', {'name': name, 'id': site or uuid4().hex[:12]})
    return '```' + info + '\n```'


def resolve_reference(content, args, document):
    from . import loop_edit
    from .editing import plugin_source
    from .loop import parse_loop
    from .params import parse_info_rest
    from .prompt_context import task_prose
    from .workflow_library import named_template
    name, site = reference_args(args)
    raw = named_template(document, 'loop', name)
    config = loop_edit.configuration(raw)
    for field in ('container', 'concurrency'):
        if field in args:
            config[field] = str(args[field])
    if 'items' in args:
        config['items'] = '\n'.join(value.strip() for value in args['items'])
    extra = task_prose(content)
    if extra:
        config['prompt'] += '\n\n' + extra
    updated = loop_edit.update_configuration(raw, config)
    block = plugin_source(updated)
    params, _ = parse_info_rest(block['args'])
    spec = parse_loop(block['body'], params)
    # The stable call identity is independent of its template's changing graph.
    # Empty ids are supported for one handwritten call; generated calls use ids.
    return replace(spec, instance_id='loopref:' + json.dumps([name, site], ensure_ascii=False, separators=(',', ':')))


def render_reference(content, ctx):
    from .loop import find_loops, render_loop
    spec = resolve_reference(content, ctx.args, ctx.document)
    if sum(other.instance_id == spec.instance_id for other in find_loops(ctx.document)) != 1:
        raise ValueError('同一循环有重复引用，请为每个 loopref 设置不同的 id')
    return render_loop(content, ctx, spec=spec, reference=True)
