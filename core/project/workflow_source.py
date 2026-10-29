"""Shared source operations for single-run and per-item workflow definitions.

The catalogue owns reusable templates, never runtime state. Both kinds produce
named calls; loop call identities keep inputs and resumable progress isolated.
"""
from core.md_plugins import flowchart_edit, loop_edit
from core.md_plugins.editing import plugin_source
from core.md_plugins.params import format_fence_info, parse_info_rest


def identity(raw):
    match = plugin_source(raw)
    kind = match['info']
    if kind not in ('flowchart', 'loop'):
        raise ValueError('预定义工作流仅支持 flowchart 或 loop')
    params, _ = parse_info_rest(match['args'])
    name = str(params.get('name') or '').strip()
    if not name:
        raise ValueError('预定义工作流必须填写 name')
    return kind, name


def canvas_source(raw):
    kind, _ = identity(raw)
    return loop_edit.canvas_source(raw) if kind == 'loop' else raw


def validate_source(raw):
    kind, _ = identity(raw)
    return (loop_edit if kind == 'loop' else flowchart_edit).validate_source(raw)


def new_source(kind, name, *, execution=''):
    if kind == 'flowchart':
        return flowchart_edit.new_flowchart_source(name)
    if kind == 'loop':
        return loop_edit.new_loop_source(name, execution=execution)
    raise ValueError('未知工作流类型：' + kind)


def invocation(raw, document=None):
    kind, name = identity(raw)
    if kind == 'flowchart':
        return '```' + format_fence_info('flowref', {'name': name}) + '\n```'
    from core.md_plugins.loop_reference import new_reference
    return new_reference(name)
