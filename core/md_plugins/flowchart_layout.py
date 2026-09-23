"""``flowchart_ai`` 流水线的**几何布局**（纯逻辑，零 Qt / 零 HTML）。

渲染层（``core/md_plugins/builtins.py: build_flowchart_html``）只把这里算出的圆心坐标与
SVG 边 path 贴到 HTML 上——布局本身是**纯数据变换**，可单测（分层 / 同层不重叠 / 确定性），
与 ``ui/components/code_graph_view.layout_graph``、``ui/components/syntax_tree_view`` 同款分工。

坐标约定：``x`` / ``y`` 是**圆心**（px）。渲染时节点卡片以 ``x - NODE_W // 2`` 为左边界、
圆在卡片内水平居中；``width`` / ``height`` 是画布尺寸（已含 ``PAD`` 内边距）。

左→右分层 = 开发者读代码的顺序：无上游的节点在第 0 层，其余 ``layer = max(上游层) + 1``；
同层内按**上游重心**稳定排序（分叉的兄弟挨在一起、汇合点居中）。
"""

from __future__ import annotations

from dataclasses import dataclass

from core.md_plugins.flowchart_ai import FlowChart

# ———— 几何常量（px）————
NODE_W = 136  # 节点卡片宽（标题过长的换行边界）
NODE_R = 17  # 状态圆半径（直径 34）
COL_GAP = 40  # 层间距（上一层卡片右缘 → 下一层卡片左缘）
ROW_H = 104  # 同层相邻节点的行距（圆 + 标题 + 状态行 + 间隙）
PAD = 14  # 画布内边距（圆的外缘到画布边缘）
LABEL_H = 70  # 圆以下的标题 + 状态行高度（画布高度补偿）
MIN_CURVE = 24  # 相邻层很近时贝塞尔控制点的最小水平偏移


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
    """一条边（含渲染用的三次贝塞尔 ``path``）。"""

    src: str
    dst: str
    style: str  # 原样带出（`-->` / `-.->` / `==>`），渲染层映射成 CSS class
    path: str  # SVG path 的 d 属性（圆心右缘 → 圆心左缘）


@dataclass(frozen=True)
class FlowLayout:
    """一张流水线的完整布局。"""

    nodes: tuple[LayoutNode, ...]
    edges: tuple[LayoutEdge, ...]
    width: int
    height: int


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


def _bezier(x1: int, y1: int, x2: int, y2: int) -> str:
    """源圆右缘 → 目标圆左缘的三次贝塞尔（分叉/汇合呈平滑曲线）。"""
    dx = max(MIN_CURVE, (x2 - x1) // 2)
    return f"M {x1} {y1} C {x1 + dx} {y1}, {x2 - dx} {y2}, {x2} {y2}"


def layout_flowchart(chart: FlowChart) -> FlowLayout:
    """算出一张流水线的节点坐标与边 path（确定性：同输入必得同输出）。"""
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
                path=_bezier(a.x + NODE_R, a.y, b.x - NODE_R, b.y),
            )
        )

    return FlowLayout(
        nodes=tuple(placed[n.id] for n in chart.nodes),
        edges=tuple(edges),
        width=PAD * 2 + (max_layer + 1) * NODE_W + max_layer * COL_GAP,
        height=band_top + band_span + LABEL_H,
    )
