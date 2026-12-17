"""Named loop calls: resolve current templates without copying them into tasks."""
from dataclasses import replace
import json
from uuid import uuid4

from .loop import LoopSpec, loop_concurrency, loop_items, parse_loop
from .params import format_fence_info, parse_info_rest


def reference_args(args):
    unknown = set(args) - {'name', 'id', 'container', 'concurrency', 'items'}
    if unknown:
        raise ValueError('未知循环引用参数：' + ', '.join(sorted(unknown)))
    name = str(args.get('name') or '').strip()
    if not name:
        raise ValueError('loopref 必须填写 name，指向单次或循环工作流')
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
        loop_concurrency(args['concurrency'])
    return name, site


def new_reference(name, *, site=None):
    info = format_fence_info('loopref', {'name': name, 'id': site or uuid4().hex[:12]})
    return '```' + info + '\n```'


def _template(document, name, items):
    """Prefer a loop's own defaults. A single-run chart needs a list at the call site."""
    from .editing import plugin_source
    from .workflow_library import named_template
    block = plugin_source(named_template(document, 'loop', name, fallback='flowchart'))
    if block['info'] == 'loop':
        params, _ = parse_info_rest(block['args'])
        return parse_loop(block['body'], params)
    if not items:
        raise ValueError(f'「{name}」是单次工作流，请在插件设置中填写处理列表，每行一项')
    return LoopSpec(name=name, container='queue', concurrency=1, items=items,
                    prompt='处理 {{item}}（第 {{index}} / {{total}} 项）。',
                    executor='flowchart', target=name, execution='')


def resolve_reference(content, args, document):
    from .prompt_context import task_prose
    name, site = reference_args(args)
    items = loop_items(args.get('items', ()))
    spec = _template(document, name, items)
    extra = task_prose(content)
    # The stable call identity is independent of its template's changing graph.
    # Empty ids are supported for one handwritten call; generated calls use ids.
    return replace(spec, items=items or spec.items, container=args.get('container', spec.container),
                   concurrency=loop_concurrency(args.get('concurrency', spec.concurrency)),
                   prompt=spec.prompt + ('\n\n' + extra if extra else ''),
                   instance_id='loopref:' + json.dumps([name, site], ensure_ascii=False, separators=(',', ':')))


def render_reference(content, ctx):
    from .loop import find_loops, render_loop
    spec = resolve_reference(content, ctx.args, ctx.document)
    if sum(other.instance_id == spec.instance_id for other in find_loops(ctx.document)) != 1:
        raise ValueError('同一循环有重复引用，请为每个 loopref 设置不同的 id')
    return render_loop(content, ctx, spec=spec, reference=True)
