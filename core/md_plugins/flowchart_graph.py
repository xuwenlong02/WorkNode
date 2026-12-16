"""Shared graph validation for editing, direct runs, and nested execution (no Qt)."""
from dataclasses import replace

from .flowchart_ai import FlowChart


def forward_chart(chart: FlowChart) -> FlowChart:
    """Project policies use dashed lines as feedback, not prerequisites."""
    edges = [(src, dst, kind) for src, dst, kind in chart.edges if kind != '-.->']
    deps = {node.id: [] for node in chart.nodes}
    for src, dst, _ in edges:
        deps[dst].append(src)
    return replace(chart, edges=edges, nodes=[replace(node, deps=deps[node.id]) for node in chart.nodes])


def validated_node_order(chart: FlowChart, *, feedback=False):
    """Return a strict topological order without the renderer's cycle fallback."""
    if chart.errors:
        raise ValueError('；'.join(dict.fromkeys(chart.errors)))
    hint = '节点格式为「[] 节点名: 任务内容」，不要在 [] 前添加列表符号 -，节点名后必须有冒号。'
    if not chart.nodes:
        raise ValueError('流程没有识别到节点定义。' + hint)
    ids = [n.id for n in chart.nodes]
    if len(set(ids)) != len(ids):
        raise ValueError('流程存在重复节点')
    undefined = [n.id for n in chart.nodes if not n.defined]
    if undefined:
        raise ValueError('流程连线引用了未定义节点：' + '、'.join(undefined) + '。' + hint)
    from .node_execution import node_execution
    from .node_parameters import validate_bindings
    executions = {}
    for node in chart.nodes:
        try:
            executions[node.id] = node_execution(node.body)
        except ValueError as exc:
            raise ValueError(f'节点「{node.id}」{exc}') from exc
    empty = [name for name, task in executions.items() if not task.body.strip()]
    if empty:
        raise ValueError('流程节点没有任务内容：' + '、'.join(empty) + '。请在冒号后或后续行填写任务。')
    if any(a == b for a, b, _ in chart.edges):
        raise ValueError('流程存在自循环依赖')
    if feedback:
        chart = forward_chart(chart)
    ordered, done, remaining = [], set(), list(chart.nodes)
    while remaining:
        ready = [n for n in remaining if set(n.deps) <= done]
        if not ready:
            raise ValueError('流程存在循环依赖')
        ordered.extend(ready)
        done.update(n.id for n in ready)
        remaining = [n for n in remaining if n.id not in done]
    validate_bindings(ordered, executions)
    return ordered
