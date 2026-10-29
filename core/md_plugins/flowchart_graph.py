"""Shared graph validation for editing, direct runs, and nested execution (no Qt)."""
from .flowchart_ai import FlowChart


def validated_node_order(chart: FlowChart):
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
    empty = [n.id for n in chart.nodes if not n.body.strip()]
    if empty:
        raise ValueError('流程节点没有任务内容：' + '、'.join(empty) + '。请在冒号后或后续行填写任务。')
    if any(a == b for a, b, _ in chart.edges):
        raise ValueError('流程存在自循环依赖')
    ordered, done, remaining = [], set(), list(chart.nodes)
    while remaining:
        ready = [n for n in remaining if set(n.deps) <= done]
        if not ready:
            raise ValueError('流程存在循环依赖')
        ordered.extend(ready)
        done.update(n.id for n in ready)
        remaining = [n for n in remaining if n.id not in done]
    return ordered
