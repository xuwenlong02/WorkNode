"""目录节点行内操作图标 delegate（💾 保存 / 🔄 刷新）

「代码开发」页的编辑器工具栏已去掉保存/刷新按钮（见 EditorPanel）：两个动作
迁到**根目录节点**行右缘的**常驻双图标**（本 delegate）+ 目录右键菜单
（FileTreeWidget）。本类只负责图标的绘制与命中判定，动作语义由
FileTreeWidget / EditorPanel 接线。

- **仅根目录节点**绘制图标并预留宽度（用户拍板：子目录/文件行不加图标，
  保持行窄）；``root_path`` 由 FileTreeWidget.set_root_path 同步；
- 图标 12px（用户嫌 16px 太粗大）；
- **图标为自绘简约线性**（勿回退 Qt 标准图标——立体软盘 / 彩色浏览器刷新
  被嫌粗大难看、与整体风格不一致，验证脚本有源码守卫）：
  保存 = 向下箭头 + 敞口托盘；刷新 = 开口圆弧 + 实心箭头；颜色跟随主题
  文字色（``QPalette.Text``），深浅主题都协调；
- ``editorEvent`` 命中图标矩形时发对应信号并吞掉事件（返回 True），未命中
  交回默认处理（单击目录本体仍只是选中，不影响展开/折叠）。
"""

import math
import os

from PyQt6.QtCore import QEvent, QRect, QRectF, QPointF, QSize, Qt, pyqtSignal
from PyQt6.QtGui import QBrush, QPainter, QPalette, QPen, QPolygonF
from PyQt6.QtWidgets import QStyledItemDelegate


class DirectoryActionDelegate(QStyledItemDelegate):
    """根目录节点的行内操作图标：右缘常驻 💾 保存 + 🔄 刷新 两个小图标"""

    save_clicked = pyqtSignal(str)      # (path) 点了 💾 保存图标
    refresh_clicked = pyqtSignal(str)   # (path) 点了 🔄 刷新图标

    ICON_SIZE = 12      # 单个图标边长（px，用户嫌 16 太粗大）
    ICON_GAP = 4        # 两图标间距（px）
    AREA_MARGIN = 8     # 图标区距行右缘的留白（px）
    # sizeHint 为根目录行额外预留的宽度（右缘图标区）
    ICON_AREA_W = AREA_MARGIN + ICON_SIZE * 2 + ICON_GAP

    _PEN_W = 1.4        # 线性图标统一线宽（px）

    def __init__(self, parent=None):
        super().__init__(parent)
        self.root_path = ""  # 当前根目录（set_root_path 同步），命中此路径的行才画图标

    # ── 几何（paint 与 editorEvent 共用同一份矩形计算，勿各算各的） ──

    def _has_actions(self, index) -> bool:
        """该行是否显示双图标：仅根目录节点（UserRole 存路径）。"""
        path = index.data(Qt.ItemDataRole.UserRole)
        return bool(path) and bool(self.root_path) \
            and os.path.normcase(path) == os.path.normcase(self.root_path)

    def icon_rects(self, rect: QRect) -> tuple[QRect, QRect]:
        """目录行右缘两个图标的矩形，返回 (保存, 刷新)。"""
        y = rect.top() + max(0, (rect.height() - self.ICON_SIZE) // 2)
        refresh = QRect(
            rect.right() + 1 - self.AREA_MARGIN - self.ICON_SIZE,
            y, self.ICON_SIZE, self.ICON_SIZE,
        )
        save = QRect(
            refresh.left() - self.ICON_GAP - self.ICON_SIZE,
            y, self.ICON_SIZE, self.ICON_SIZE,
        )
        return save, refresh

    # ── 自绘简约线性图标（QPainter 线稿，颜色由调用方传入） ──

    @staticmethod
    def _apply_icon_pen(painter: QPainter, color) -> None:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        pen = QPen(color, DirectoryActionDelegate._PEN_W)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)

    @staticmethod
    def _paint_save_icon(painter: QPainter, rect: QRect, color) -> None:
        """简约「保存」：向下箭头 + 敞口托盘（纯线性，勿回退成立体软盘图标）。"""
        painter.save()
        DirectoryActionDelegate._apply_icon_pen(painter, color)
        x, y = rect.x(), rect.y()
        w, h = rect.width(), rect.height()
        cx = x + w / 2.0
        tip_y = y + h * 0.58
        painter.drawLine(QPointF(cx, y + 1.5), QPointF(cx, tip_y))        # 箭杆
        painter.drawLine(QPointF(cx - 2.2, tip_y - 2.2), QPointF(cx, tip_y))
        painter.drawLine(QPointF(cx + 2.2, tip_y - 2.2), QPointF(cx, tip_y))
        tray_top = y + h * 0.66
        tray_bottom = y + h - 1.5
        left, right = x + 1.5, x + w - 1.5
        painter.drawPolyline([                                            # 敞口托盘
            QPointF(left, tray_top), QPointF(left, tray_bottom),
            QPointF(right, tray_bottom), QPointF(right, tray_top),
        ])
        painter.restore()

    @staticmethod
    def _paint_refresh_icon(painter: QPainter, rect: QRect, color) -> None:
        """简约「刷新」：开口圆弧 + 实心箭头（纯线性，勿回退成彩色刷新图标）。"""
        painter.save()
        DirectoryActionDelegate._apply_icon_pen(painter, color)
        cx = rect.x() + rect.width() / 2.0
        cy = rect.y() + rect.height() / 2.0
        r = min(rect.width(), rect.height()) / 2.0 - 1.2
        # 起点 40°（右上）逆时针 290°，缺口朝右；箭头在起点指向缺口（顺时针）
        painter.drawArc(QRectF(cx - r, cy - r, r * 2.0, r * 2.0),
                        int(40 * 16), int(290 * 16))
        a = math.radians(40.0)
        px = cx + r * math.cos(a)          # Qt y 轴向下 → 视觉 y = cy - r·sin
        py = cy - r * math.sin(a)
        tang = QPointF(math.sin(a), math.cos(a))    # 顺时针切向（屏幕系）
        norm = QPointF(math.cos(a), -math.sin(a))   # 圆外法向
        tip = QPointF(px + tang.x() * 2.4, py + tang.y() * 2.4)
        b1 = QPointF(px + norm.x() * 1.6, py + norm.y() * 1.6)
        b2 = QPointF(px - norm.x() * 1.6, py - norm.y() * 1.6)
        painter.setBrush(QBrush(color))
        painter.drawPolygon(QPolygonF([tip, b1, b2]))
        painter.restore()

    # ── QStyledItemDelegate 覆写 ──

    def sizeHint(self, option, index):
        size = super().sizeHint(option, index)
        if self._has_actions(index):
            size = QSize(size.width() + self.ICON_AREA_W, size.height())
        return size

    def paint(self, painter, option, index):
        super().paint(painter, option, index)
        if not self._has_actions(index):
            return
        save_r, refresh_r = self.icon_rects(option.rect)
        color = option.palette.color(QPalette.ColorRole.Text)
        self._paint_save_icon(painter, save_r, color)
        self._paint_refresh_icon(painter, refresh_r, color)

    def editorEvent(self, event, model, option, index):
        """命中图标矩形 → 发信号并吞掉事件；否则交回默认。"""
        if event.type() == QEvent.Type.MouseButtonRelease and self._has_actions(index):
            path = index.data(Qt.ItemDataRole.UserRole)
            pos = event.position().toPoint()
            save_r, refresh_r = self.icon_rects(option.rect)
            if refresh_r.contains(pos):
                self.refresh_clicked.emit(path)
                return True
            if save_r.contains(pos):
                self.save_clicked.emit(path)
                return True
        return super().editorEvent(event, model, option, index)
