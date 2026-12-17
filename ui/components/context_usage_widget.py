"""上下文各段 token 占用图（纯 QtWidgets，零 WebEngine）。

仿 Claude Code 的 Context Usage 面板：一条**堆叠横条**按各段 token/预算 的比例着色，
下方图例列出每段名称 + token + 占比，估算段标「⚠估算」。供「上下文镜」对话框
「📊 Token 占用」标签页使用。

数据来自 ``AIContextSnapshot.context_breakdown()``（见 core/context_mirror/snapshot.py），
段色为固定功能色（不随主题）。本控件可离屏（offscreen）实例化——不触 WebEngine。
"""

from __future__ import annotations

from ui.i18n import tr
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QIcon, QPainter, QPixmap
from ui.widgets.list_style import configure_list_table
from ui.widgets.qt import (
    QHeaderView, QLabel, QSizePolicy, QTableWidget, QTableWidgetItem,
    QVBoxLayout, QWidget,
)

# 图例色块（小圆点）
def _swatch_icon(color_hex: str, size: int = 12) -> QIcon:
    pm = QPixmap(size, size)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setBrush(QColor(color_hex))
    p.setPen(Qt.PenStyle.NoPen)
    p.drawEllipse(1, 1, size - 2, size - 2)
    p.end()
    return QIcon(pm)


def fmt_tokens(n: int) -> str:
    """token 数的人类可读形式：1234 → 1.2K；省略小尾数。"""
    n = max(0, int(n))
    if n >= 1000:
        return f"{n / 1000:.1f}K"
    return str(n)


class ContextUsageBar(QWidget):
    """堆叠横条：每段宽度 = tokens/budget，超出预算的部分在右缘裁剪 + 提示。"""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self._rows: list[dict] = []
        self._budget = 1
        self.setMinimumHeight(20)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def set_data(self, rows: list[dict], budget: int) -> None:
        self._rows = list(rows or [])
        self._budget = int(budget) or 1
        self.update()

    def paintEvent(self, _event) -> None:  # noqa: N802 - Qt 命名
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        # 底轨
        p.setPen(Qt.PenStyle.NoPen)
        p.fillRect(0, 0, w, h, QColor("#e6e6ed"))
        total = sum(int(r.get("tokens", 0)) for r in self._rows)
        if total <= 0:
            return
        x = 0.0
        for r in self._rows:
            seg_w = (int(r.get("tokens", 0)) / self._budget) * w
            seg_w = min(seg_w, w - x)
            if seg_w <= 0:
                continue
            p.setBrush(QColor(str(r.get("color", "#888888"))))
            p.drawRect(int(x), 0, int(seg_w), h)
            x += seg_w
        # 超预算提示
        if total > self._budget and w > 60:
            p.setPen(QColor("#d9534f"))
            p.drawText(4, h - 4, "⚠ 超出预算")


class ContextUsageView(QWidget):
    """总览：堆叠横条 + 总行 + 图例表。``set_breakdown(rows, budget)`` 即渲染。"""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        v = QVBoxLayout(self)
        v.setContentsMargins(8, 8, 8, 8)
        v.setSpacing(6)

        self._bar = ContextUsageBar()
        v.addWidget(self._bar)

        self._total_label = QLabel("")
        self._total_label.setWordWrap(True)
        self._total_label.setStyleSheet("color: #555; font-size: 12px;")
        v.addWidget(self._total_label)

        self._table = QTableWidget(0, 3)
        self._table.setHorizontalHeaderLabels([tr("部分"), "Token", tr("来源")])
        configure_list_table(self._table)
        self._table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._table.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
        self._table.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._table.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.ResizeMode.Stretch)
        self._table.horizontalHeader().setSectionResizeMode(
            1, QHeaderView.ResizeMode.ResizeToContents)
        self._table.horizontalHeader().setSectionResizeMode(
            2, QHeaderView.ResizeMode.Stretch)
        v.addWidget(self._table, 1)

    def set_breakdown(self, rows: list[dict], budget: int, *, source: str = 'current') -> None:
        counted = [r for r in rows if r.get("included", True)]
        self._bar.set_data(counted, budget)
        budget = int(budget) or 1
        total = sum(int(r.get("tokens", 0)) for r in counted)
        pct = (total / budget) * 100
        low = sum(r.get('range_min', int(r.get('tokens', 0))) for r in counted)
        incomplete = any(r.get('unknown') or r.get('range_max', 0) is None for r in counted)
        high = sum(r.get('range_max', int(r.get('tokens', 0))) or 0 for r in counted)
        span = f"{fmt_tokens(low)}–{fmt_tokens(high)}"
        if any(r.get('range_max', 0) is None for r in counted):
            span = f"已读部分约 {fmt_tokens(total)}，范围上限未知"
        scope = '已发送快照的已知部分（非下次请求预测）' if source == 'sent' else '按当前内容预计下次请求已知部分'
        self._total_label.setText(
            f"{scope}：{span} tokens；中心估算 {fmt_tokens(total)} / {fmt_tokens(budget)} ({pct:.1f}%)。\n"
            + ("存在未知工具或不完整历史，完整请求上限未知。" if incomplete else "")
            + "范围为规划余量，非实测上下界；再次压缩或新增内容会改变结果，不含后续工具轮次和输出。")

        self._table.setRowCount(len(rows))
        for i, r in enumerate(rows):
            tokens = int(r.get("tokens", 0))
            label = str(r.get("label", ""))
            if r.get("estimated"):
                label += "  ⚠估算"
            name_item = QTableWidgetItem(label)
            name_item.setIcon(_swatch_icon(str(r.get("color", "#888888"))))
            self._table.setItem(i, 0, name_item)
            if r.get('unknown'):
                token_text = '未知（未计入）'
            elif not r.get('included', True):
                token_text = f'{fmt_tokens(tokens)}（上次实测，不叠加）'
            elif r.get('range_max', 0) is None:
                token_text = f"已读部分约 {fmt_tokens(tokens)}；上限未知"
            else:
                token_text = f"{fmt_tokens(r.get('range_min', tokens))}–{fmt_tokens(r.get('range_max', tokens))}"
            tok_item = QTableWidgetItem(token_text)
            self._table.setItem(i, 1, tok_item)
            note_item = QTableWidgetItem(str(r.get("note", "")) or "—")
            self._table.setItem(i, 2, note_item)
