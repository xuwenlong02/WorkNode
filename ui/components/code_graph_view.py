"""代码逻辑图 —— QGraphicsView 力导向关系图（函数→函数调用 / 类→子类继承 / 文件→文件导入）。

纯 PyQt6 QtWidgets，零 WebEngine / WebEngineView。复用 ``core/context_mirror`` 的
符号级调用/继承图（``build_symbol_graph``）与导入图（``build_import_graph``），
把「代码逻辑关系」画成**节点 + 连边**的真图，而非目录树。

- 模块级纯函数 ``layout_graph``：力导向布局（节点互斥 + 边弹簧 + 中心引力），固定迭代/种子，
  确定性；不经 Qt 槽，可离屏单测。
- ``CodeGraphView``：`set_data(symbol_graph, import_graph)` 建场景；两种模式（「调用·继承(符号)」
  默认 vs「依赖(文件)」）；边类型筛选；点击高亮邻居；双击聚焦；滚轮缩放；拖拽平移/移动；搜索；
  适配视图；「仅显示有连接」清噪。

安全约束（勿违反）：不得实例化 WebEngine；offscreen 可实例化且**不调 processEvents**，
验证断言全走同步属性（``node_count`` / ``edge_count`` / ``scene``）。
"""
from __future__ import annotations

from ui.i18n import tr
import math
import random

from PyQt6.QtCore import Qt, QPointF, QRectF, QLineF, pyqtSignal
from PyQt6.QtGui import QColor, QPen, QBrush, QPainter, QFont, QPolygonF
from ui.widgets.combo_box import ChoiceBox
from ui.widgets.qt import (
    QGraphicsView, QGraphicsScene, QGraphicsItem, QGraphicsPathItem,
    QGraphicsTextItem, QWidget, QVBoxLayout, QHBoxLayout, QCheckBox,
    QLineEdit, QPushButton, QLabel,
)
from PyQt6.QtGui import QPainterPath


# ———————— 纯逻辑：力导向布局（不经 Qt，可单测） ————————
def layout_graph(nodes: dict, edges: list, *, iterations: int = 200,
                 seed: int = 42) -> dict:
    """力导向布局：``{key: (x, y)}``。

    ``nodes`` = ``{key: dict}``（只需 key）；``edges`` = ``[{src, dst, kind}]``。
    迭代间以 ``seed`` 固定随机初值 → 结果确定性（缓存/重算稳定）。坐标未归一化。
    """
    keys = list(nodes.keys())
    if not keys:
        return {}
    n = len(keys)
    rng = random.Random(seed)
    # 初值：按 index 沿椭圆排布（比纯随机更少缠绕）
    pos = {}
    for i, k in enumerate(keys):
        ang = 2 * math.pi * i / max(1, n)
        r = 60 + 30 * math.sqrt(i / max(1, n))
        pos[k] = [math.cos(ang) * r, math.sin(ang) * r]

    center = (n / 2.0, n / 2.0)
    repul = 900.0
    spring = 0.02
    rest = 220.0  # Nodes can be 160px wide; leave space for labels and arrows.
    for _ in range(iterations):
        # 斥力（所有节点对）
        force = {k: [0.0, 0.0] for k in keys}
        for i in range(n):
            ki = keys[i]
            xi, yi = pos[ki]
            for j in range(i + 1, n):
                kj = keys[j]
                dx = xi - pos[kj][0]
                dy = yi - pos[kj][1]
                d2 = dx * dx + dy * dy
                if d2 < 1e-6:
                    dx, dy = rng.uniform(-0.1, 0.1), rng.uniform(-0.1, 0.1)
                    d2 = 1e-4
                d = math.sqrt(d2)
                f = repul / d2 if d2 > 1e-4 else 0.0
                fx, fy = f * dx / d, f * dy / d
                force[ki][0] += fx
                force[ki][1] += fy
                force[kj][0] -= fx
                force[kj][1] -= fy
        # 边弹簧
        for e in edges:
            a, b = e.get("src"), e.get("dst")
            if a not in force or b not in force:
                continue
            dx = pos[a][0] - pos[b][0]
            dy = pos[a][1] - pos[b][1]
            d = math.sqrt(dx * dx + dy * dy) or 1e-4
            # 弹簧：拉到 rest 距离
            f = spring * (d - rest)
            fx, fy = f * dx / d, f * dy / d
            force[a][0] -= fx
            force[a][1] -= fy
            force[b][0] += fx
            force[b][1] += fy
        # 中心引力
        for k in keys:
            force[k][0] += 0.01 * (center[0] - pos[k][0])
            force[k][1] += 0.01 * (center[1] - pos[k][1])
        # 更新（cap 步长防爆）
        for k in keys:
            pos[k][0] += max(-20.0, min(20.0, force[k][0]))
            pos[k][1] += max(-20.0, min(20.0, force[k][1]))

    return {k: (float(p[0]), float(p[1])) for k, p in pos.items()}


# ———————— 节点 / 边图形项 ————————
_KIND_COLOR = {
    "class": "#44A24F", "interface": "#AF7AA1", "enum": "#E15759",
    "struct": "#C46F30", "record": "#E15759", "type": "#B8860B",
    "function": "#4E79A7", "method": "#F28E2B", "constructor": "#8C7BE1",
    "lambda": "#6A9FD0", "field": "#9B9B9B", "file": "#8A8A9A",
}
_EDGE_COLOR = {"call": "#44A24F", "inherit": "#AF7AA1", "import": "#8A8A9A",
               "CALLS": "#44A24F", "EXTENDS": "#AF7AA1", "IMPLEMENTS": "#AF7AA1",
               "IMPORTS": "#8A8A9A", "DEFINES": "#4E79A7", "HAS_METHOD": "#F28E2B"}


class CodeGraphNodeItem(QGraphicsPathItem):
    """圆角矩形节点，含标签文本；记录原符号元数据，供高亮/tooltip。"""

    def __init__(self, key: str, label: str, kind: str, meta=None):
        super().__init__()
        self.key = key
        self.label = label
        self.kind = kind
        self.meta = meta
        self._w = max(70, min(160, len(label) * 7 + 24))
        self._h = 30
        rect = QRectF(-self._w / 2, -self._h / 2, self._w, self._h)
        path = QPainterPath()
        path.addRoundedRect(rect, 8, 8)
        self.setPath(path)
        self.setBrush(QBrush(QColor(_KIND_COLOR.get(kind, "#999999"))))
        self.setPen(QPen(QColor("#222222"), 1.2))
        self.setFlags(QGraphicsItem.GraphicsItemFlag.ItemIsMovable
                      | QGraphicsItem.GraphicsItemFlag.ItemIsSelectable
                      | QGraphicsItem.GraphicsItemFlag.ItemSendsGeometryChanges)
        self.position_changed = None
        self.setAcceptHoverEvents(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        txt = QGraphicsTextItem(label, self)
        txt.setDefaultTextColor(QColor("#FFFFFF") if kind != "file" else QColor("#111111"))
        txt.setFont(QFont("Segoe UI", 8))
        txt.setPos(rect.x(), rect.y() - 2)
        # 居中文字
        try:
            br = txt.boundingRect()
            txt.setPos(rect.x() + (rect.width() - br.width()) / 2,
                       rect.y() + (rect.height() - br.height()) / 2)
        except Exception:  # noqa: BLE001
            pass

    def __str__(self) -> str:
        return f"<CodeGraphNodeItem {self.label} ({self.kind})>"

    def dimmed(self, on: bool) -> None:
        self.setOpacity(0.25 if on else 1.0)

    def itemChange(self, change, value):
        if change == QGraphicsItem.GraphicsItemChange.ItemPositionHasChanged and self.position_changed:
            self.position_changed()
        return super().itemChange(change, value)


class CodeGraphEdgeItem(QGraphicsPathItem):
    """带箭头的连边（call 实线绿 / inherit 虚线紫 / import 点线灰）。"""

    def __init__(self, p1: QPointF, p2: QPointF, kind: str):
        super().__init__()
        self.kind = kind
        color = QColor(_EDGE_COLOR.get(kind, "#888888"))
        pen = QPen(color, 1.4)
        if kind == "inherit":
            pen.setStyle(Qt.PenStyle.DashLine)
        elif kind == "import":
            pen.setStyle(Qt.PenStyle.DotLine)
        self.setPen(pen)
        self.setZValue(-1)
        self.set_endpoints(p1, p2)
        # 不参与拾取（点节点而非边）
        self.setAcceptedMouseButtons(Qt.MouseButton.NoButton)

    def set_endpoints(self, p1, p2):
        path = QPainterPath()
        path.moveTo(p1)
        path.lineTo(p2)
        # 短箭头在线末端
        dx, dy = p2.x() - p1.x(), p2.y() - p1.y()
        d = math.sqrt(dx * dx + dy * dy) or 1.0
        ux, uy = dx / d, dy / d
        ah = 8.0
        path.lineTo(p2.x() - ux * ah - uy * ah * 0.5, p2.y() - uy * ah + ux * ah * 0.5)
        path.moveTo(p2)
        path.lineTo(p2.x() - ux * ah + uy * ah * 0.5, p2.y() - uy * ah - ux * ah * 0.5)
        self.setPath(path)


# ———————— 视图 ————————
def _symbol_nodes_edges(symbol_graph) -> tuple[dict, list]:
    """符号图 → ``(nodes, edges)``：节点=函数/类/方法；边=已解析调用 + 已解析继承。"""
    nodes = {}
    for s in symbol_graph.symbols.values():
        nodes[s.key] = {"key": s.key, "label": s.qualified, "kind": s.kind, "meta": s}
    edges = []
    for e in symbol_graph.calls:
        if e.resolved and e.callee_key in nodes and e.caller_key in nodes:
            edges.append({"src": e.caller_key, "dst": e.callee_key, "kind": "call"})
    # 继承边：child 符号 → parent（按 parent_name 找同名符号；取第一个目标）
    name_to_key = {}
    for s in symbol_graph.symbols.values():
        name_to_key.setdefault(s.name, s.key)
    for e in symbol_graph.inherits:
        if e.resolved and e.child_key in nodes:
            pk = name_to_key.get(e.parent_name)
            if pk and pk in nodes and pk != e.child_key:
                edges.append({"src": e.child_key, "dst": pk, "kind": "inherit"})
    return nodes, edges


def _file_nodes_edges(import_graph: dict) -> tuple[dict, list]:
    """导入图 → ``(nodes, edges)``：节点=文件；边=import（只保留两端都在图中的）。"""
    nodes = {}
    for f in import_graph:
        rel = f.replace("\\", "/")
        nodes[f] = {"key": f, "label": rel.rsplit("/", 1)[-1] or rel, "kind": "file",
                    "meta": {"rel": rel}}
    edges = [{"src": f, "dst": t, "kind": "import"}
             for f, ts in import_graph.items() for t in ts if t in nodes]
    return nodes, edges


# 渲染上限：力导向布局 O(n²)，大项目符号图可能上千节点 → 只保留「连接度最高」的前 N 个。
# 小项目不受影响（< 上限仍全量渲染），验证脚本的小 fixture 断言精确数量不受影响。
_MAX_RENDER_NODES = 150


def _cap_nodes(nodes: dict, edges: list, limit: int = _MAX_RENDER_NODES) -> tuple[dict, list]:
    """把节点数截到 ``limit``（按连接度降序），并丢弃两端不全在图里的边。"""
    if len(nodes) <= limit:
        return nodes, edges
    deg: dict = {}
    for k in nodes:
        deg[k] = 0
    for e in edges:
        if e["src"] in deg:
            deg[e["src"]] += 1
        if e["dst"] in deg:
            deg[e["dst"]] += 1
    ranked = sorted(nodes.items(), key=lambda kv: (-deg[kv[0]], kv[0]))
    keep = {k for k, _ in ranked[:limit]}
    nodes = {k: v for k, v in nodes.items() if k in keep}
    edges = [e for e in edges if e["src"] in keep and e["dst"] in keep]
    return nodes, edges


class CodeGraphView(QGraphicsView):
    """力导向关系图视图。

    ``set_data(symbol_graph, import_graph)`` 建场景；``set_scene_mode('symbol'|'file')`` 切模式。
    """

    node_selected = pyqtSignal(str)

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self._scene = QGraphicsScene(self)
        self.setScene(self._scene)
        self.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self._symbol_graph = None
        self._import_graph = None
        self._graph_data = None
        self._mode = "symbol"
        self._show_call = True
        self._show_inherit = True
        self._show_import = True
        self._only_connected = False
        self._selected_key: str | None = None
        self._node_items: dict[str, CodeGraphNodeItem] = {}
        self._edges: list[CodeGraphEdgeItem] = []
        self._edge_kinds: list[str] = []
        self._edge_endpoints: dict[str, set[str]] = {}  # node_key → 邻居 key 集合
        self._edge_items_by_node = {}

    # —— 数据 ——
    def set_data(self, symbol_graph=None, import_graph=None) -> None:
        self._graph_data = None
        self._symbol_graph = symbol_graph
        self._import_graph = import_graph
        self._rebuild()

    def set_graph_data(self, nodes, edges) -> None:
        """Render graph IDs and edge types as stored; do not resolve by bare names."""
        self._graph_data = (nodes, edges)
        self._rebuild()

    def select_node(self, key: str) -> None:
        if key in self._node_items:
            self._selected_key = key
            self._apply_highlight()
            self.centerOn(self._node_items[key])
            self.node_selected.emit(key)

    def set_scene_mode(self, mode: str) -> None:
        self._mode = mode
        self._rebuild()

    def set_edge_filter(self, call: bool | None = None, inherit: bool | None = None,
                        import_: bool | None = None) -> None:
        if call is not None:
            self._show_call = call
        if inherit is not None:
            self._show_inherit = inherit
        if import_ is not None:
            self._show_import = import_
        self._rebuild()

    def set_only_connected(self, on: bool) -> None:
        self._only_connected = on
        self._rebuild()

    def node_count(self) -> int:
        return len(self._node_items)

    def edge_count(self) -> int:
        return len(self._edges)

    # —— 场景重建 ——
    def _rebuild(self) -> None:
        self._scene.clear()
        self._node_items = {}
        self._edges = []
        self._edge_kinds = []
        self._edge_endpoints = {}
        self._edge_items_by_node = {}
        nodes, edges = {}, []
        if self._graph_data is not None:
            nodes, edges = self._graph_data
        elif self._mode == "file" and self._import_graph:
            nodes, edges = _file_nodes_edges(self._import_graph)
        elif self._symbol_graph:
            nodes, edges = _symbol_nodes_edges(self._symbol_graph)
        # 边类型筛选
        def keep(e: dict) -> bool:
            if self._graph_data is not None:
                return True
            k = e["kind"]
            return (
                (k == "call" and self._show_call) or
                (k == "inherit" and self._show_inherit) or
                (k == "import" and self._show_import)
            )
        edges = [e for e in edges if keep(e)]
        # 「仅显示有连接」：丢弃没有任何边的孤节点
        if self._only_connected:
            connected = {e["src"] for e in edges} | {e["dst"] for e in edges}
            nodes = {k: v for k, v in nodes.items() if k in connected}
        # 渲染上限（防大项目力导向 O(n²) 卡死）：按连接度保留 top N，配边一起裁剪
        nodes, edges = _cap_nodes(nodes, edges)
        if not nodes:
            self._scene.addText("（无可显示节点 —— 请先加载符号/导入图）")
            return
        pos = layout_graph(nodes, edges)
        # 先画边（在后层），再画节点（上层）；同时缓存边端点（邻居查询/高亮用）
        for e in edges:
            if e["src"] not in pos or e["dst"] not in pos:
                continue
            p1 = QPointF(*pos[e["src"]])
            p2 = QPointF(*pos[e["dst"]])
            it = CodeGraphEdgeItem(p1, p2, e["kind"])
            it.setToolTip(str(e["kind"]) + '\n' + str(e.get('extractor') or '未提供提取器来源'))
            self._scene.addItem(it)
            self._edges.append(it)
            self._edge_kinds.append(e["kind"])
            self._edge_endpoints.setdefault(e["src"], set()).add(e["dst"])
            self._edge_endpoints.setdefault(e["dst"], set()).add(e["src"])
            for key in (e['src'], e['dst']):
                self._edge_items_by_node.setdefault(key, []).append((it, e['src'], e['dst']))
        for k, nd in nodes.items():
            item = CodeGraphNodeItem(k, nd["label"], nd["kind"], nd.get("meta"))
            meta = nd.get('meta') or {}
            if isinstance(meta, dict):
                item.setToolTip(str(meta.get('qualified_name') or nd['label']) + '\n'
                                + str(meta.get('file') or '') + ':' + str(meta.get('line') or '')
                                + '\n' + str(meta.get('extractor') or '未提供提取器来源'))
            item.setPos(QPointF(*pos[k]))
            self._scene.addItem(item)
            self._node_items[k] = item
            item.position_changed = lambda key=k: self._update_node_edges(key)
        self._selected_key = None
        for key in self._node_items:
            self._update_node_edges(key)
        self._apply_highlight()
        self.fit_tip()

    def _update_node_edges(self, key):
        def border_point(item, toward):
            center = item.pos()
            dx, dy = toward.x() - center.x(), toward.y() - center.y()
            distance = math.hypot(dx, dy)
            if not distance:
                return center
            ratio = min(item._w / (2 * abs(dx)) if dx else float('inf'),
                        item._h / (2 * abs(dy)) if dy else float('inf')) + 3 / distance
            return QPointF(center.x() + dx * ratio, center.y() + dy * ratio)
        for edge, source, target in self._edge_items_by_node.get(key, []):
            if source in self._node_items and target in self._node_items:
                start, end = self._node_items[source], self._node_items[target]
                edge.set_endpoints(border_point(start, end.pos()), border_point(end, start.pos()))

    # —— 交互 ——
    def mousePressEvent(self, ev) -> None:
        item = self.itemAt(ev.position().toPoint())
        node_item = self._find_node_ancestor(item)
        if node_item is not None:
            self._selected_key = node_item.key
            self._apply_highlight()
            self.node_selected.emit(node_item.key)
        else:
            self._selected_key = None
            self._apply_highlight()
        super().mousePressEvent(ev)

    def _find_node_ancestor(self, item):
        while item is not None:
            if isinstance(item, CodeGraphNodeItem):
                return item
            item = item.parentItem()
        return None

    def wheelEvent(self, ev) -> None:
        factor = 1.25 if ev.angleDelta().y() > 0 else 0.8
        self.scale(factor, factor)

    def _apply_highlight(self) -> None:
        sel = self._selected_key
        neighbors = self._neighbors_of(sel) if sel else set()
        for k, item in self._node_items.items():
            dim = (sel is not None and k != sel and k not in neighbors)
            item.dimmed(dim)

    def _neighbors_of(self, key: str) -> set:
        return set(self._edge_endpoints.get(key, set()))

    def fit_tip(self) -> None:
        try:
            self.fitInView(self._scene.itemsBoundingRect(), Qt.AspectRatioMode.KeepAspectRatio)
        except Exception:  # noqa: BLE001
            pass

    # —— 供外部查询/搜索 ——
    def highlight_search(self, term: str) -> None:
        term = (term or "").lower()
        for k, item in self._node_items.items():
            item.dimmed(bool(term) and term not in item.label.lower())


def build_graph_view(parent: QWidget | None = None) -> QWidget:
    """组装一个带工具栏（模式/边筛选/搜索/适配视图/清噪）的图形工作区。"""
    host = QWidget(parent)
    v = QVBoxLayout(host)
    v.setContentsMargins(4, 4, 4, 4)
    bar = QHBoxLayout()
    mode = ChoiceBox()
    mode.addItem(tr("调用·继承（符号）"), "symbol")
    mode.addItem(tr("依赖（文件）"), "file")
    bar.addWidget(QLabel(tr("模式:")))
    bar.addWidget(mode)
    ck_call = QCheckBox(tr("调用"))
    ck_call.setChecked(True)
    ck_inherit = QCheckBox(tr("继承"))
    ck_inherit.setChecked(True)
    ck_import = QCheckBox(tr("导入"))
    ck_import.setChecked(True)
    for c in (ck_call, ck_inherit, ck_import):
        bar.addWidget(c)
    search = QLineEdit()
    search.setPlaceholderText(tr("搜索符号..."))
    search.setClearButtonEnabled(True)
    bar.addWidget(search)
    only_conn = QCheckBox(tr("仅显示有连接"))
    bar.addWidget(only_conn)
    fit = QPushButton(tr("适配视图"))
    bar.addWidget(fit)
    bar.addStretch()
    v.addLayout(bar)

    view = CodeGraphView(host)
    v.addWidget(view, 1)

    def on_mode(idx: int) -> None:
        view.set_scene_mode(mode.itemData(idx) or "symbol")

    def on_filter() -> None:
        view.set_edge_filter(ck_call.isChecked(), ck_inherit.isChecked(), ck_import.isChecked())

    mode.currentIndexChanged.connect(on_mode)
    for c in (ck_call, ck_inherit, ck_import):
        c.toggled.connect(on_filter)
    only_conn.toggled.connect(lambda on: view.set_only_connected(on))
    fit.clicked.connect(view.fit_tip)
    search.textChanged.connect(view.highlight_search)

    def set_view_data(symbol_graph=None, import_graph=None) -> None:
        # 继承/导入勾选默认按数据有无
        ck_import.setChecked(bool(import_graph))
        view.set_data(symbol_graph, import_graph)

    host._view = view
    host._set_data = set_view_data
    return host
