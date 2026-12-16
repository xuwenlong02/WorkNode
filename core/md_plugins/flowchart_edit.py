"""Lossless flowchart/visual-canvas adapter. Source is authoritative; UI coordinates are not.

Only changed node spans and edge lines are replaced. The existing plugin writer owns
parameters, newline conventions and widening of nested fences.
"""
from copy import deepcopy
import re

from .editing import plugin_source, replace_plugin_body, update_flowchart_direction
from .fences import FenceState, validate_nested_fences
from .flowchart_ai import (
    _EDGE_LINE_RE, _EDGE_SPLIT_RE, _match_node_def, _split_edges,
    parse_flowchart_content,
)
from .flowchart_graph import forward_chart, validated_node_order
from .flowchart_layout import canvas_positions, layout_flowchart
from .params import format_fence_info, parse_info_rest


def new_flowchart_source(name='新流程'):
    return ('```' + format_fence_info('flowchart', dict(name=name, direction='TD')) + '\n'
            '[] 分析问题: 检查问题原因，给出证据和建议。\n'
            '[] 执行任务: 根据分析结论完成任务。\n'
            '[] 验证结果: 验证任务要求并说明结果。\n'
            '分析问题 --> 执行任务\n执行任务 --> 验证结果\n```')


def _read(raw):
    match = plugin_source(raw)
    if match['info'] not in ('flowchart', 'flowchart_ai'):
        raise ValueError('当前插件不是 flowchart')
    params, _ = parse_info_rest(match['args'])
    chart = parse_flowchart_content(match['body'], str(params.get('name', '')), str(params.get('direction', '')))
    return match, params, chart


def read_chart(raw, *, feedback=False):
    """Validate a complete source draft and return its graph."""
    match, params, chart = _read(raw)
    if not str(params.get('name', '')).strip():
        raise ValueError('请填写流程名称')
    validate_nested_fences(match)
    validated_node_order(chart, feedback=feedback)
    return chart


def validate_source(raw, *, feedback=False):
    read_chart(raw, feedback=feedback)
    return raw


def canvas_document(raw, *, feedback=False):
    """Create an exchange document with seed positions; the shared Dagre adapter arranges it."""
    _, _, chart = _read(raw)
    keys = {n.id: 'node-' + str(i) for i, n in enumerate(chart.nodes)}
    layout = layout_flowchart(forward_chart(chart) if feedback else chart)
    positions = canvas_positions(layout, chart.direction)
    nodes = []
    for node in chart.nodes:
        nodes.append(dict(id=keys[node.id], type='task', meta=dict(position=positions[node.id]),
                          data=dict(name=node.id, body=node.body, source_id=node.id if node.defined else '',
                                    status=node.status, local=node.is_local)))
    return dict(name=chart.name, direction=chart.direction, autoLayout=not feedback, nodes=nodes,
                edges=[dict(sourceNodeID=keys[a], targetNodeID=keys[b], data=dict(style=style))
                       for a, b, style in chart.edges])


def _structure(body):
    lines, result, fence = body.splitlines(keepends=True), [], FenceState()
    for index, line in enumerate(lines):
        if fence.update(line) or fence.in_fence:
            continue
        node = _match_node_def(line.rstrip('\r\n'))
        if node:
            result.append((index, 'node', node))
        elif _EDGE_LINE_RE.fullmatch(line.strip()):
            result.append((index, 'edge', _split_edges(line)))
    return lines, result


def _checked_nodes(payload, chart):
    nodes = payload.get('nodes')
    if not isinstance(nodes, list) or len(nodes) > 1000:
        raise ValueError('流程节点数据无效或超过 1000 个节点')
    result, keys, sources, names = [], set(), set(), set()
    known = {n.id for n in chart.nodes}
    for item in nodes:
        if not isinstance(item, dict) or not isinstance(item.get('data'), dict):
            raise ValueError('流程节点数据无效')
        key, data = item.get('id'), item.get('data', {})
        name, body, source = data.get('name', ''), data.get('body', ''), data.get('source_id', '')
        if not isinstance(key, str) or not key or key in keys:
            raise ValueError('流程节点标识重复或无效')
        if not isinstance(name, str) or not name or re.search(r'[\s\[\]{}:：]', name):
            raise ValueError('节点名称不能为空，不能包含空白、括号或冒号')
        if name in names:
            raise ValueError('流程存在重复节点：' + name)
        if not isinstance(body, str):
            raise ValueError('节点任务内容必须是文本')
        if source and (source not in known or source in sources):
            raise ValueError('节点来源已变化，请重新打开编辑器')
        keys.add(key)
        names.add(name)
        if source:
            sources.add(source)
        result.append(dict(key=key, name=name, body=body.replace('\r\n', '\n'), source=source))
    return result


def _node_body(body, newline, indent='    '):
    lines = body.split('\n')
    if re.match(r'^\s*(?:`{3,}|~{3,})', lines[0]):
        # A fence opener must start its own line for the shared scanner. Keeping
        # it after the node's colon would turn its closing mark into an opener.
        lines.insert(0, '')
    return lines[0] + ''.join(newline + indent + line for line in lines[1:])


def update_canvas_source(raw, payload, *, feedback=False):
    """Apply a complete canvas draft, ignoring presentation and runtime fields."""
    match, params, chart = _read(raw)
    # Ambiguous definitions must be corrected in source, never silently rewritten.
    if chart.errors:
        raise ValueError('；'.join(chart.errors))
    nodes = _checked_nodes(payload, chart)
    by_key = {n['key']: n['name'] for n in nodes}
    edges = []
    edge_values = payload.get('edges', [])
    if not isinstance(edge_values, list) or len(edge_values) > 10000:
        raise ValueError('流程连线数据无效或超过 10000 条')
    for edge in edge_values:
        if not isinstance(edge, dict) or not isinstance(edge.get('data', {}), dict):
            raise ValueError('流程连线数据无效')
        try:
            pair = (by_key[edge['sourceNodeID']], by_key[edge['targetNodeID']])
        except (KeyError, TypeError):
            raise ValueError('流程连线引用了未定义节点') from None
        if pair[0] == pair[1]:
            raise ValueError('流程存在自循环依赖')
        style = edge.get('data', {}).get('style', '-->')
        if style not in ('-->', '->', '-.->', '==>', '=>'):
            style = '-->'
        if pair not in [(a, b) for a, b, _ in edges]:
            edges.append((*pair, style))
    updated = deepcopy(params)
    name = payload.get('name', chart.name)
    direction = payload.get('direction', chart.direction)
    if not isinstance(name, str) or not name.strip():
        raise ValueError('请填写流程名称')
    if direction not in ('TD', 'TB', 'LR', 'RL', 'BT'):
        raise ValueError('流程方向无效')
    if name != chart.name:
        updated['name'] = name
    if direction != chart.direction:
        updated['direction'] = direction
    retained = {n['source']: n for n in nodes if n['source']}
    renames = {old: n['name'] for old, n in retained.items()}
    lines, structure = _structure(match['body'])
    patches, emitted = [], set()
    newline = '\r\n' if '\r\n' in raw else '\n'
    for pos, (start, kind, value) in enumerate(structure):
        if kind == 'node':
            old_match, old = value
            end = structure[pos + 1][0] if pos + 1 < len(structure) else len(lines)
            # Trailing whitespace/comments are independent source, not part of the task.
            while end > start + 1 and (not lines[end-1].strip() or lines[end-1].lstrip().startswith('%%')):
                end -= 1
            node = retained.get(old['id'])
            if node is None:
                patches.append((start, end, ''))
                continue
            original = chart.node(old['id'])
            if node['body'] == original.body:
                if node['name'] != old['id']:
                    line = lines[start]
                    patches.append((start, start+1, line[:old_match.start('id')] + node['name'] + line[old_match.end('id'):]))
                continue
            prefix = lines[start][:old_match.start('head')]
            prefix = prefix[:old_match.start('id')] + node['name'] + prefix[old_match.end('id'):]
            indent = old_match.group('indent') + '    '
            replacement = prefix + _node_body(node['body'], newline, indent) + newline
            # Preserve syntax comments that the display parser excludes from task text.
            shield = FenceState()
            for line in lines[start+1:end]:
                if not (shield.update(line) or shield.in_fence) and line.lstrip().startswith('%%'):
                    replacement += line
            patches.append((start, end, replacement))
        else:
            kept = [(renames.get(a, a), renames.get(b, b), style) for a, b, style in value
                    if a in retained and b in retained and (renames[a], renames[b], style) in edges]
            emitted.update(kept)
            if len(kept) == len(value):
                # Rename just the identifiers, keeping chain syntax, spacing and line style.
                line = lines[start]
                parts, offset = [], 0
                for operator in _EDGE_SPLIT_RE.finditer(line):
                    part = line[offset:operator.start()]
                    token = part.strip()
                    parts.extend((part.replace(token, renames.get(token, token), 1), operator[0]))
                    offset = operator.end()
                part = line[offset:]
                token = part.strip()
                parts.append(part.replace(token, renames.get(token, token), 1))
                replacement = ''.join(parts)
            else:
                indent = re.match(r'\s*', lines[start])[0].replace('\n', '').replace('\r', '')
                replacement = ''.join(indent + a + ' ' + style + ' ' + b + newline for a, b, style in kept)
            if replacement != lines[start]:
                patches.append((start, start+1, replacement))
    for start, end, replacement in reversed(patches):
        lines[start:end] = [replacement]
    body = ''.join(lines)
    additions = []
    for node in nodes:
        if not node['source']:
            additions.append('[] ' + node['name'] + ': ' + _node_body(node['body'], newline))
    additions.extend(a + ' ' + style + ' ' + b for a, b, style in edges if (a, b, style) not in emitted)
    if additions:
        body = body + ('' if body.endswith('\n') else newline) + newline.join(additions) + newline
    if direction != chart.direction:
        body = update_flowchart_direction(body, direction)
    candidate = replace_plugin_body(raw, body, updated)
    _, _, result = _read(candidate)
    validated_node_order(result, feedback=feedback)
    return candidate
