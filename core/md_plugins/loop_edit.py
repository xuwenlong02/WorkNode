"""Loop/canvas adapter. Only the per-item execution graph is visualized.

Existing prose and composed plugins stay together in one node until edited. A
changed graph is stored as an inline flowchart in the loop's execution section;
no shared definition or execution record is modified by the editor.
"""
import re

from .editing import plugin_source, replace_plugin_body, update_plugin
from .fences import validate_nested_fences
from .flowchart_edit import update_canvas_source as update_graph_source
from .flowchart_ai import parse_flowchart_content
from .flowchart_graph import validated_node_order
from .loop import loop_section_spans, parse_loop
from .params import format_fence_info, parse_info_rest

EDITOR_CONTEXT = 'loop'


DEFAULT_SOURCE = ('`````loop { name: "新循环", container: queue, concurrency: 1 }\n'
                  '## 容器\n- 待处理对象\n\n'
                  '## 提示词\n处理 {{item}}（第 {{index}} / {{total}} 项），只修改必要内容并验证结果。\n\n'
                  '## 执行\n'
                  '````flowchart { name: "每项流程", direction: TD }\n'
                  '[] 分析问题: 分析 {{item}} 的问题与约束。\n'
                  '[] 执行任务: 根据分析结果完成 {{item}} 的任务。\n'
                  '[] 验证结果: 验证 {{item}} 的结果并说明结论。\n'
                  '分析问题 --> 执行任务\n执行任务 --> 验证结果\n'
                  '````\n`````')


def _read(raw):
    match = plugin_source(raw)
    if match['info'] != 'loop':
        raise ValueError('当前插件不是 loop')
    params, _ = parse_info_rest(match['args'])
    return match, params, parse_loop(match['body'], params)


def _fence(kind, params, body):
    mark = '`' * max(3, max((len(run) + 1 for run in re.findall(r'`{3,}', body)), default=3))
    return mark + format_fence_info(kind, params) + '\n' + body + ('\n' if body else '') + mark


def new_loop_source(name='新循环', *, execution=''):
    """Create a template using the same per-item editor and loop fence format."""
    match, params, _ = _read(DEFAULT_SOURCE)
    body = match['body']
    if execution:
        child = plugin_source(execution)
        if child['info'] == 'flowchart':
            child_params, _ = parse_info_rest(child['args'])
            execution = update_plugin(execution, {**child_params, 'name': name + ' · 每项流程'})
        start, end = loop_section_spans(body)['执行']
        body = body[:start] + '\n' + execution.rstrip('\r\n') + '\n' + body[end:]
    return _fence('loop', {**params, 'name': name}, body.rstrip('\r\n'))


def _execution(match):
    a, b = loop_section_spans(match['body'])['执行']
    return match['body'][a:b].strip()


def canvas_source(raw):
    """Expose an existing inline chart, or a lossless carrier for a composed body."""
    match, _, spec = _read(raw)
    execution = _execution(match)
    try:
        child = plugin_source(execution)
    except ValueError:
        child = None
    if child and child['info'] in ('flowchart', 'flowchart_ai'):
        return execution
    body = spec.execution
    if spec.executor == 'flowchart' and not body.startswith('```'):
        body = _fence('flowref', {'name': spec.target}, body)
    if not body:
        body = '按技能「' + spec.target + '」执行'
    # Four-space indentation keeps all nested syntax inside the single node.
    carrier = '[] 执行任务:\n' + '\n'.join('    ' + line for line in body.splitlines())
    return _fence('flowchart', {'name': spec.name + '·每项流程', 'direction': 'TD'}, carrier)


def _replace_sections(raw, values, params=None):
    match = plugin_source(raw)
    body = match['body']
    spans = loop_section_spans(body)
    newline = '\r\n' if '\r\n' in body else '\n'
    for name, value in sorted(values.items(), key=lambda item: spans[item[0]][0], reverse=True):
        a, b = spans[name]
        before = body[a:b]
        value = value.replace('\r\n', '\n').replace('\n', newline)
        if before.strip() == value.strip():
            continue
        prefix = before[:len(before) - len(before.lstrip())]
        suffix = before[len(before.rstrip()):] or newline
        body = body[:a] + prefix + value + suffix + body[b:]
    return replace_plugin_body(raw, body, params)


def update_source(raw, payload):
    graph = canvas_source(raw)
    updated = update_graph_source(graph, payload)
    if graph == updated:
        return raw
    _, params, spec = _read(raw)
    # Legacy flow routing has now become an explicit nested graph/ref. Skill
    # routing still applies to every node and must remain on the outer loop.
    if spec.executor == 'flowchart' or (spec.executor == 'task' and params.get('executor') == 'flowchart'):
        params.pop('executor', None)
        params.pop('target', None)
    return _replace_sections(raw, {'执行': updated}, params)


def configuration(raw):
    _, params, spec = _read(raw)
    return dict(name=spec.name, container=spec.container,
                concurrency=str(params.get('concurrency', '1')),
                items='\n'.join(spec.items), prompt=spec.prompt)


def update_configuration(raw, values):
    _, params, spec = _read(raw)
    previous = configuration(raw)
    for name in ('name', 'container', 'concurrency'):
        value = values[name].strip()
        if value != previous[name]:
            params[name] = value
    sections = {}
    items = tuple(line.strip().removeprefix('- ').strip() for line in values['items'].splitlines() if line.strip())
    if items != spec.items:
        sections['容器'] = '\n'.join('- ' + item for item in items)
    if values['prompt'].strip() != spec.prompt:
        sections['提示词'] = values['prompt'].strip()
    updated = _replace_sections(raw, sections, params)
    _read(updated)  # Invalid configuration must never reach the host callback.
    return updated


def validate_source(raw):
    match, _, _ = _read(raw)
    validate_nested_fences(match)
    graph = canvas_source(raw)
    child = plugin_source(graph)
    params, _ = parse_info_rest(child['args'])
    validate_nested_fences(child)
    validated_node_order(parse_flowchart_content(child['body'], str(params.get('name', '')), str(params.get('direction', ''))))
    return raw
