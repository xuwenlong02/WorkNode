"""Native Qt flow diagram; separate states for the selected repository, no WebEngine."""
import json
from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtGui import QColor, QPen, QBrush, QPolygonF, QPainter
from PyQt6.QtWidgets import QGraphicsView, QGraphicsScene
from core.md_plugins.loop_state import node_states

COLORS = {'done': ('#dcfce7', '#15803d', '完成（AI）'),
          'confirmed': ('#dcfce7', '#15803d', '人工确认完成'),
          'manual_running': ('#fef3c7', '#b45309', '进行中（人工）'),
          'blocked': ('#fee2e2', '#b91c1c', '阻塞'),
          'running': ('#fef3c7', '#b45309', '执行中'),
          'failed': ('#fee2e2', '#b91c1c', '失败'),
          'pending': ('#f1f5f9', '#64748b', '未开始'),
          'interrupted': ('#ede9fe', '#6d28d9', '已中断 · 待重试')}


class LoopGraphView(QGraphicsView):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setScene(QGraphicsScene(self))
        self.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.setMinimumHeight(200)
        self._key = None
        self.states = []

    def set_run(self, plan, row):
        steps, edges = plan.get('steps', []), plan.get('edges', [])
        states = node_states(row, steps)
        key = json.dumps([plan, row.get('index'), states], ensure_ascii=False)
        if key == self._key:
            return
        self._key, self.states = key, states
        scene = self.scene()
        scene.clear()
        positions, layers, slots = {}, {}, {}
        for node, body in steps:
            layer = max((layers.get(a, -1) + 1 for a, b in edges if b == node), default=0)
            slot = slots.get(layer, 0)
            slots[layer] = slot + 1
            layers[node] = layer
            positions[node] = (20 + layer * 240, 20 + slot * 120)
        pen = QPen(QColor('#94a3b8'), 2)
        for start, end in edges:
            if start not in positions or end not in positions:
                continue
            x, y = positions[start]; tx, ty = positions[end]
            scene.addLine(x + 180, y + 38, tx, ty + 38, pen)
            direction = QPointF(tx - x - 180, ty - y)
            length = max(1, (direction.x() ** 2 + direction.y() ** 2) ** .5)
            dx, dy = direction.x() / length, direction.y() / length
            tip = QPointF(tx, ty + 38)
            scene.addPolygon(QPolygonF([tip, tip - QPointF(dx * 10 - dy * 5, dy * 10 + dx * 5),
                                        tip - QPointF(dx * 10 + dy * 5, dy * 10 - dx * 5)]), pen, QBrush(QColor('#94a3b8')))
        for (node, body), state in zip(steps, states):
            x, y = positions[node]
            fill, stroke, label = COLORS[state]
            box = scene.addRect(x, y, 180, 76, QPen(QColor(stroke), 2), QBrush(QColor(fill)))
            box.setToolTip(f'{node}\n{label}\n{body}')
            text = scene.addText(node if len(node) <= 32 else node[:31] + '…')
            text.setDefaultTextColor(QColor('#0f172a'))
            text.setTextWidth(164)
            text.setPos(x + 6, y + 3)
            status = scene.addText(label)
            status.setDefaultTextColor(QColor(stroke))
            status.setPos(x + 6, y + 46)
        scene.setSceneRect(scene.itemsBoundingRect().adjusted(-12, -12, 12, 12))
        self.resetTransform()
        rect = scene.sceneRect()
        factor = max(.7, min(1., self.viewport().width() / max(1, rect.width()), self.viewport().height() / max(1, rect.height())))
        self.scale(factor, factor)
        self.centerOn(rect.left() + self.viewport().width() / (2 * factor), rect.center().y())
