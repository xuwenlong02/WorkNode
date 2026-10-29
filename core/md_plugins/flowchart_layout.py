"""``flowchart_ai`` 流水线的**几何布局**（纯逻辑，零 Qt / 零 HTML）。

这里提供无浏览器时的确定性种子坐标。编辑器、预定义流程、工作页及循环引用的最终位置
统一由浏览器共享的 Dagre 引擎计算，包含跨层连线占位、交叉优化和居中平衡；libavoid 按实际节点与文字尺寸计算连线。
种子布局本身是**纯数据变换**（分层 / 同层不重叠 / 确定性），
与 ``ui/components/code_graph_view.layout_graph``、``ui/components/syntax_tree_view`` 同款分工。

坐标约定：``x`` / ``y`` 是**圆心**（px）。渲染时节点卡片以 ``x - NODE_W // 2`` 为左边界、
圆在卡片内水平居中；``width`` / ``height`` 是画布尺寸（已含 ``PAD`` 内边距）。

左→右分层 = 开发者读代码的顺序：无上游的节点在第 0 层，其余 ``layer = max(上游层) + 1``；
同层内按**上游重心**稳定排序（分叉的兄弟挨在一起、汇合点居中）。
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from collections import Counter
import json
from pathlib import Path
import re

from core.md_plugins.flowchart_ai import FlowChart

# Work-page rendering and the offline editor consume the same geometry profile.
GEOMETRY = json.loads(Path(__file__).with_name('flowchart_geometry.json').read_text(encoding='utf-8'))
GEOMETRY_STYLE = ';'.join('--flow-' + re.sub(r'[A-Z]', lambda m: '-' + m[0].lower(), key)
                          + f':{value}px' for key, value in GEOMETRY.items())
NODE_W = GEOMETRY['labelWidth']
NODE_R = GEOMETRY['nodeSize'] // 2
COL_GAP = GEOMETRY['columnGap']
ROW_H = GEOMETRY['rowSpacing']
PAD = GEOMETRY['padding']
LABEL_H = NODE_R + GEOMETRY['labelExtra']


@dataclass(frozen=True)
class LayoutNode:
    """一个节点的落点（圆心坐标 + 所在层/行）。"""

    id: str
    layer: int
    row: int
    x: int
    y: int


@dataclass(frozen=True)
class LayoutEdge:
    """依赖关系；实际路径由浏览器中的 libavoid 负责。"""

    src: str
    dst: str
    style: str  # 原样带出（`-->` / `-.->` / `==>`），渲染层映射成 CSS class
    path: str = ''  # 保留交换格式兼容性，不再由 Python 生成可能穿过节点的曲线。


@dataclass(frozen=True)
class FlowLayout:
    """一张流水线的完整布局。"""

    nodes: tuple[LayoutNode, ...]
    edges: tuple[LayoutEdge, ...]
    width: int
    height: int


def canvas_positions(layout: FlowLayout, direction: str) -> dict[str, dict[str, int]]:
    """Orient the shared layered layout; vertical edges leave room for the labels."""
    positions = {}
    degree = max([1, *Counter(edge.src for edge in layout.edges).values(),
                  *Counter(edge.dst for edge in layout.edges).values()])
    vertical_gap = GEOMETRY['verticalGap'] + min(NODE_R * 4, (degree - 1) * GEOMETRY['branchGap'])
    for node in layout.nodes:
        x, y = node.x, node.y
        if direction in ('TD', 'TB', 'BT'):
            x = PAD + NODE_W // 2 + round((node.y - PAD - NODE_R) * (NODE_W + COL_GAP) / ROW_H)
            y = PAD + NODE_R + node.layer * (GEOMETRY['nodeSize'] + GEOMETRY['labelExtra'] + vertical_gap)
        if direction == 'RL':
            x = -x
        elif direction == 'BT':
            y = -y
        positions[node.id] = dict(x=x - NODE_R, y=y - NODE_R)
    return positions


def oriented_layout(chart: FlowChart) -> FlowLayout:
    """Use the editor's orientation on work pages, with positive HTML bounds."""
    layout = layout_flowchart(chart)
    if not layout.nodes:
        return layout
    positions = canvas_positions(layout, chart.direction)
    left = min(p['x'] for p in positions.values()) - (NODE_W // 2 - NODE_R) - PAD
    top = min(p['y'] for p in positions.values()) - PAD
    nodes = tuple(replace(n, x=positions[n.id]['x'] - left + NODE_R,
                          y=positions[n.id]['y'] - top + NODE_R) for n in layout.nodes)
    return FlowLayout(nodes=nodes, edges=layout.edges,
                      width=max(n.x for n in nodes) + NODE_W // 2 + PAD,
                      height=max(n.y for n in nodes) + LABEL_H + PAD)


def _assign_layers(chart: FlowChart) -> dict[str, int]:
    """节点 → 层号：``layer = max(上游层) + 1``（无上游 = 0）。

    松弛迭代最多 ``len(nodes)`` 轮：DAG 上必然收敛；**有环时**停在按声明顺序展开的那一版
    结果（不会死循环）——图里本来就有环时，能画出来比"报错"更有用。
    """
    known = {n.id for n in chart.nodes}
    layers = {n.id: 0 for n in chart.nodes}
    for _ in range(len(chart.nodes)):
        changed = False
        for node in chart.nodes:
            base = 0
            for dep in node.deps:
                if dep in known:
                    base = max(base, layers[dep] + 1)
            if base != layers[node.id]:
                layers[node.id] = base
                changed = True
        if not changed:
            break
    return layers


def _assign_rows(chart: FlowChart, layers: dict[str, int]) -> dict[str, int]:
    """节点 → 行号：同层内按**上游重心**稳定排序（重心相同回退声明顺序）。"""
    order = {n.id: i for i, n in enumerate(chart.nodes)}
    by_layer: dict[int, list] = {}
    for node in chart.nodes:
        by_layer.setdefault(layers[node.id], []).append(node)

    rows: dict[str, int] = {}
    for layer in sorted(by_layer):
        bucket = by_layer[layer]
        if layer == 0:
            ordered = sorted(bucket, key=lambda n: order[n.id])
        else:
            ordered = sorted(bucket, key=lambda n: (_barycenter(n, rows), order[n.id]))
        for row, node in enumerate(ordered):
            rows[node.id] = row
    return rows


def _barycenter(node, rows: dict[str, int]) -> float:
    """上游已落位的行的平均值；无上游 → 排在末尾（inf）。"""
    placed = [rows[d] for d in node.deps if d in rows]
    if not placed:
        return float("inf")
    return sum(placed) / len(placed)


def layout_flowchart(chart: FlowChart) -> FlowLayout:
    """算出节点坐标并保留依赖关系；不负责连线路由。"""
    if not chart.nodes:
        return FlowLayout(nodes=(), edges=(), width=PAD * 2 + NODE_W, height=PAD * 2 + LABEL_H)

    layers = _assign_layers(chart)
    rows = _assign_rows(chart, layers)
    max_layer = max(layers.values())
    max_rows = max(rows.values()) + 1
    layer_rows: dict[int, int] = {}
    for node in chart.nodes:
        layer_rows[layers[node.id]] = layer_rows.get(layers[node.id], 0) + 1

    band_top = PAD + NODE_R
    band_span = (max_rows - 1) * ROW_H
    placed: dict[str, LayoutNode] = {}
    for node in chart.nodes:
        layer = layers[node.id]
        row = rows[node.id]
        # 每层整体垂直居中（行数少的层对齐全图中心）
        top = band_top + (band_span - (layer_rows[layer] - 1) * ROW_H) // 2 + row * ROW_H
        placed[node.id] = LayoutNode(
            id=node.id,
            layer=layer,
            row=row,
            x=PAD + NODE_W // 2 + layer * (NODE_W + COL_GAP),
            y=top,
        )

    edges: list[LayoutEdge] = []
    for src, dst, style in chart.edges:
        a = placed.get(src)
        b = placed.get(dst)
        if a is None or b is None:  # 解析器不会产出这种边，兜底跳过
            continue
        edges.append(
            LayoutEdge(
                src=src,
                dst=dst,
                style=style,
            )
        )

    return FlowLayout(
        nodes=tuple(placed[n.id] for n in chart.nodes),
        edges=tuple(edges),
        width=PAD * 2 + (max_layer + 1) * NODE_W + max_layer * COL_GAP,
        height=band_top + band_span + LABEL_H,
    )
