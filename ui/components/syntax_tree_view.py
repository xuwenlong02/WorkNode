"""CST / AST 语法树查看器 —— 单文件 tree-sitter 语法结构可视化（QGraphicsView，零 WebEngine）。

用户要的不是挤在 QTreeWidget 列里的代码片段（太难看），而是**对一个文件**的语法树真图：
左侧文件树列表 → 选中一个文件 → 右侧此查看器显示该文件的 CST / AST，逐个文件按需解析
（``open_ast_file``），**绝不全量预解析整棵树**——只解析选中的那一个文件。

- ``collect_syntax_nodes(root, mode, cap)`` 纯函数：把 ``AstNode`` 根转成 ``(nodes, edges)``。
  - ``mode="ast"``：只收命名节点（``AstNode.children()``，抽象语法树——结构清晰、节点少）。
  - ``mode="cst"``：收全部语法节点（含匿名关键字/标点，具体语法树——更细、节点多）。
- ``layout_tree(nodes, edges)`` 纯函数：**分层（树状）布局**（根在顶、子代向下），O(n)，
  确定性、比力导向更适合显示语法树（力导向 O(n²) 且画不出「一棵树」的形状）。
- ``SyntaxTreeView``：`set_root(AstNode)` 建场景；`set_mode("ast"|"cst")` 切模式；
  点节点高亮并显示其源码片段；滚轮缩放；拖拽平移。

安全约束（勿违反）：不得实例化 WebEngine；offscreen 可实例化且**不调 processEvents**，
验证断言全走同步属性。无 Qt/offscreen 平台不可用时整体跳过，不误报。
"""
from __future__ import annotations

from ui.i18n import tr
import math

from PyQt6.QtCore import Qt, QPointF, QRectF
from PyQt6.QtGui import QColor, QPen, QBrush, QPainter, QFont, QPainterPath
from ui.widgets.qt import (
    QGraphicsView, QGraphicsScene, QGraphicsItem, QGraphicsPathItem,
    QGraphicsTextItem,
)


# ———————— 纯函数：收集语法节点（可离屏单测） ————————
def _raw_node(node, _tree):  # noqa: ANN001 - tree-sitter node 无类型
    """裸 tree-sitter 节点 → 扁平 dict（类型/文本/位置/is_named/子节点）。"""
    sp = getattr(node, "start_point", None) or (0, 0)
    ep = getattr(node, "end_point", None) or (0, 0)
    try:
        text = (node.text or b"").decode("utf-8", "replace").strip().replace("\n", " ")
    except Exception:  # noqa: BLE001
        text = ""
    try:
        kids = [c for c in getattr(node, "children", None) or [] if c is not None]
    except Exception:  # noqa: BLE001
        kids = []
    return {
        "type": getattr(node, "type", None) or "?",
        "named": bool(getattr(node, "is_named", True)),
        "line": int(sp[0]) + 1, "col": int(sp[1]) + 1,
        "text": text[:200],
        "children": kids,
        "node_ref": node,
    }


def _label_of(d: dict) -> str:
    """节点展示名：type + 名称子节点（identifier/name 等），无名称就纯 type。"""
    base = d["type"].replace("_", " ")
    for cn in ("name", "identifier", "variable_name", "property_identifier",
               "field_identifier", "type_identifier"):
        for ch in d.get("children", []):
            try:
                t = getattr(ch, "type", None)
            except Exception:  # noqa: BLE001
                t = None
            if t == cn:
                try:
                    txt = (ch.text or b"").decode("utf-8", "replace").strip()
                except Exception:  # noqa: BLE001
                    txt = ""
                if txt:
                    return f"{base}: {txt}"
    return base


def collect_syntax_nodes(root, mode: str = "ast", cap: int = 300) -> tuple[dict, list]:
    """把 ``AstNode`` 根转成 ``(nodes, edges)``。

    ``nodes``：``{key: {key,type,label,text,line,col,depth}}``；
    ``edges``：``[{src, dst}]`` —— parent → child。``mode`` = "ast"|"cst"。
    只收集到 ``cap`` 个节点为止（大文件 CST 可能上万节点，防 UI 失控；超限记 ``truncated``）。
    """
    if root is None:
        return {}, []
    nodes: dict = {}
    edges: list = []
    counter = {"n": 0, "truncated": False}
    seq = {"i": 0}

    # AST 走 AstNode.children()（命名节点），CST 走裸 tree-sitter 节点的 children（含匿名）
    def _walk_ast(an, depth: int, parent_key) -> None:
        if counter["n"] >= cap:
            counter["truncated"] = True
            return
        key = f"n{seq['i']}"
        seq["i"] += 1
        counter["n"] += 1
        nodes[key] = {"key": key, "type": an.type, "label": an.label,
                      "text": an.text or "", "line": an.line, "col": an.col,
                      "depth": depth}
        if parent_key is not None:
            edges.append({"src": parent_key, "dst": key})
        try:
            kids = an.children()
        except Exception:  # noqa: BLE001
            kids = []
        for k in kids:
            _walk_ast(k, depth + 1, key)

    def _walk_cst(raw, depth: int, parent_key) -> None:
        if counter["n"] >= cap:
            counter["truncated"] = True
            return
        d = _raw_node(raw, None)
        key = f"n{seq['i']}"
        seq["i"] += 1
        counter["n"] += 1
        nodes[key] = {"key": key, "type": d["type"], "label": _label_of(d),
                      "text": d["text"], "line": d["line"], "col": d["col"],
                      "depth": depth}
        if parent_key is not None:
            edges.append({"src": parent_key, "dst": key})
        for k in d["children"]:
            _walk_cst(k, depth + 1, key)

    if mode == "cst":
        # CST 用裸 tree-sitter 根节点（root 是 AstNode，peek 出其底层 node）
        try:
            raw_root = getattr(root, "_node", None)
        except Exception:  # noqa: BLE001
            raw_root = None
        if raw_root is None:
            return {}, []
        _walk_cst(raw_root, 0, None)
    else:
        _walk_ast(root, 0, None)
    return nodes, edges


# ———————— 纯函数：分层（树状）布局 ————————
_COL_W = 130.0
_ROW_H = 72.0


def layout_tree(nodes: dict, edges: list) -> dict:
    """分层树状布局：``{key: (x, y)}``（根在顶、子代向下、兄弟等距）。O(n)，确定性。"""
    if not nodes:
        return {}
    children: dict = {}
    parent: dict = {}
    for e in edges:
        children.setdefault(e["src"], []).append(e["dst"])
        parent[e["dst"]] = e["src"]
    roots = [k for k in nodes if k not in parent] or list(nodes)[:1]

    pos: dict = {}
    x = 0.0
    # 叶子依次占一列；内部节点 = 子节点中点（经典 tidy 树）
    def rec(k: str, depth: int) -> None:
        nonlocal x
        y = depth * _ROW_H + 40.0
        kids = children.get(k, [])
        if not kids:
            pos[k] = (x, y)
            x += _COL_W
            return
        for ch in kids:
            rec(ch, depth + 1)
        xs = [pos[ch][0] for ch in kids]
        pos[k] = (sum(xs) / len(xs), y)

    for r in roots:
        rec(r, 0)
    if not pos and nodes:
        # 防环/异常：兜底按 index 铺开
        for i, k in enumerate(nodes):
            pos[k] = (i * _COL_W, 40.0)
    return pos


# ———————— 图形项 ————————
def _kind_color(nodetype: str) -> QColor:
    t = _cat(nodetype)
    m = {
        "root": "#4E79A7", "class": "#44A24F", "func": "#F28E2B",
        "interface": "#AF7AA1", "stmt": "#7F7F8A", "leaf": "#9B9B9B",
    }
    return QColor(m.get(t, "#8A8A9A"))


def _cat(nodetype: str) -> str:
    t = (nodetype or "").lower()
    if t in ("module", "program", "source_file", "translation_unit"):
        return "root"
    if any(s in t for s in ("class_definition", "class_declaration", "class_specifier",
                            "struct_specifier", "class")):
        return "class"
    if any(s in t for s in ("interface",)):
        return "interface"
    if any(s in t for s in ("function_definition", "function_declaration",
                            "method_definition", "method_declaration", "method_spec",
                            "function", "method", "func", "def", "constructor", "lambda")):
        return "func"
    if any(s in t for s in ("identifier", "name", "string", "number", "comment",
                            "keyword", "punctuation", "atom", "literal")):
        return "leaf"
    return "stmt"


class SyntaxNodeItem(QGraphicsPathItem):
    """圆角矩形语法节点，含标签；记录原节点元数据供悬停/源码显示。"""

    def __init__(self, key: str, label: str, nodetype: str, meta: dict):
        super().__init__()
        self.key = key
        self.label = label
        self._meta = meta
        color = _kind_color(nodetype)
        self._w = max(60, min(200, len(label) * 6.5 + 22))
        self._h = 26
        rect = QRectF(-self._w / 2, -self._h / 2, self._w, self._h)
        path = QPainterPath()
        path.addRoundedRect(rect, 6, 6)
        self.setPath(path)
        self.setBrush(QBrush(color))
        self.setPen(QPen(QColor("#222222"), 1.0))
        self.setFlags(QGraphicsItem.GraphicsItemFlag.ItemIsMovable
                      | QGraphicsItem.GraphicsItemFlag.ItemIsSelectable)
        self.setAcceptHoverEvents(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        txt = QGraphicsTextItem(label, self)
        txt.setDefaultTextColor(QColor("#FFFFFF"))
        txt.setFont(QFont("Segoe UI", 7))
        try:
            br = txt.boundingRect()
            txt.setPos(rect.x() + (rect.width() - br.width()) / 2,
                       rect.y() + (rect.height() - br.height()) / 2)
        except Exception:  # noqa: BLE001
            pass

    def dimmed(self, on: bool) -> None:
        self.setOpacity(0.3 if on else 1.0)

    def meta(self) -> dict:
        return self._meta


class SyntaxEdgeItem(QGraphicsPathItem):
    """parent → child 连接线。"""

    def __init__(self, p1: QPointF, p2: QPointF):
        super().__init__()
        path = QPainterPath()
        path.moveTo(p1)
        path.lineTo(p2)
        self.setPath(path)
        penalty = QPen(QColor("#9A9AA6"), 1.0)
        self.setPen(penalty)
        self.setZValue(-1)
        self.setAcceptedMouseButtons(Qt.MouseButton.NoButton)


class SyntaxTreeView(QGraphicsView):
    """单文件 CST/AST 语法树查看器。``set_root(AstNode)`` 之后即可浏览。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._scene = QGraphicsScene(self)
        self.setScene(self._scene)
        self.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self._mode = "ast"
        self._root = None
        self._node_items: dict[str, SyntaxNodeItem] = {}
        self._selected_key: str | None = None
        self._info = QGraphicsTextItem("")  # 被替换，主线程外不用
        self._status = ""

    # —— 数据 ——
    def set_root(self, root) -> None:
        self._root = root
        self._rebuild()

    def set_mode(self, mode: str) -> None:
        if mode not in ("ast", "cst"):
            return
        self._mode = mode
        self._rebuild()

    def mode(self) -> str:
        return self._mode

    def node_count(self) -> int:
        return len(self._node_items)

    def edge_count(self) -> int:
        return sum(1 for it in self._scene.items() if isinstance(it, SyntaxEdgeItem))

    # —— 重建 ——
    def _rebuild(self) -> None:
        self._scene.clear()
        self._node_items = {}
        if self._root is None:
            self._scene.addText("（选择左侧文件后这里显示其 CST/AST 语法树；先在上方选 AST / CST）")
            return
        nodes, edges = collect_syntax_nodes(self._root, self._mode, cap=340)
        if not nodes:
            self._scene.addText("（无法解析该文件 —— 非源码 / 缺该语言的 tree-sitter grammar）")
            return
        pos = layout_tree(nodes, edges)
        if not pos:
            self._scene.addText("（无节点）")
            return
        for e in edges:
            if e["src"] not in pos or e["dst"] not in pos:
                continue
            p1 = QPointF(*pos[e["src"]])
            p2 = QPointF(*pos[e["dst"]])
            self._scene.addItem(SyntaxEdgeItem(p1, p2))
        for k, nd in nodes.items():
            item = SyntaxNodeItem(k, nd["label"], nd["type"], nd)
            item.setPos(QPointF(*pos[k]))
            self._scene.addItem(item)
            self._node_items[k] = item
        self._selected_key = None
        self._apply_highlight()
        self.fit_tip()

    # —— 交互 ——
    def mousePressEvent(self, ev) -> None:
        item = self.itemAt(ev.position().toPoint())
        node_item = self._find_node(item)
        if node_item is not None:
            self._selected_key = node_item.key
            self._apply_highlight()
            self._info = f"L{node_item.meta().get('line')}:{node_item.meta().get('col')} · {node_item.meta().get('text', '')[:200]}"
        else:
            self._selected_key = None
            self._apply_highlight()
        super().mousePressEvent(ev)

    def _find_node(self, item):
        while item is not None:
            if isinstance(item, SyntaxNodeItem):
                return item
            item = item.parentItem()
        return None

    def wheelEvent(self, ev) -> None:
        factor = 1.25 if ev.angleDelta().y() > 0 else 0.8
        self.scale(factor, factor)

    def _apply_highlight(self) -> None:
        sel = self._selected_key
        for k, item in self._node_items.items():
            item.dimmed(False if sel is None or k == sel else True)

    def selected_info(self) -> str:
        return self._info

    def fit_tip(self) -> None:
        try:
            self.fitInView(self._scene.itemsBoundingRect(), Qt.AspectRatioMode.KeepAspectRatio)
        except Exception:  # noqa: BLE001
            pass

    def highlight_search(self, term: str) -> None:
        term = (term or "").lower()
        for k, item in self._node_items.items():
            item.dimmed(bool(term) and term not in item.label.lower())


def build_syntax_view(parent=None) -> tuple["SyntaxTreeView", object]:
    """组装一个带「AST / CST」模式下拉 + 文件标签的查看器工作区。

    返回 ``(view, host.signals_stub)`` —— 当前 host 即一个简单容器（模式下拉 + 视图）。
    """
    from ui.widgets.combo_box import ChoiceBox
    from ui.widgets.qt import QWidget, QVBoxLayout, QHBoxLayout, QLabel

    host = QWidget(parent)
    v = QVBoxLayout(host)
    v.setContentsMargins(4, 4, 4, 4)
    bar = QHBoxLayout()
    bar.addWidget(QLabel(tr("显示：")))
    mode = ChoiceBox()
    mode.addItem(tr("AST（抽象语法树，命名节点）"), "ast")
    mode.addItem(tr("CST（具体语法树，含匿名）"), "cst")
    bar.addWidget(mode)
    bar.addStretch()
    v.addLayout(bar)
    view = SyntaxTreeView(host)
    v.addWidget(view, 1)

    def on_mode(idx: int) -> None:
        view.set_mode(mode.itemData(idx) or "ast")

    mode.currentIndexChanged.connect(on_mode)
    host._mode = mode
    host._view = view
    host._set_mode = on_mode
    return view, host
