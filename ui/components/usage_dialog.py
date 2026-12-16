"""「token消费」对话框 — 项目累计用量 + 每次运行明细。

数据来自 `core/ai_usage`（`<项目>/.worknode/usage.jsonl`，每次 AI run 追加一行）。
累计口径与「开始工作」里那次「用量统计」一致：输入=本轮新增、缓存命中/写入单列、
费用按项目配置单价自算（未配置时用网关上报值，口径列会标出来）。

纯 QtWidgets，零 WebEngine（可在离屏/沙箱构造）。
"""

from __future__ import annotations

from ui.i18n import tr
import os

from ui.widgets.qt import (
    QDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)
from PyQt6.QtCore import Qt

from core.ai_module import ai_usage

# 明细表列（顺序即列序；验证脚本按它断言表头）
USAGE_COLUMNS = ["时间", "步骤", "模型", "输入", "输出", "输出速度 (token/s)", "缓存读", "缓存写", "费用", "单价来源"]


class UsageDialog(QDialog):
    """先看累计，再看逐次明细；打开时现读文件（每次打开都是最新）。"""

    def __init__(self, project_dir: str, parent=None):
        super().__init__(parent)
        self._project_dir = project_dir
        self.setWindowTitle(f"token消费 — {os.path.basename(project_dir) or project_dir}")
        self.resize(880, 520)

        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)

        name_label = QLabel(f"项目：{os.path.basename(project_dir) or project_dir}")
        root.addWidget(name_label)

        self.total_label = QLabel("")
        self.total_label.setWordWrap(True)
        root.addWidget(self.total_label)

        self.range_label = QLabel("")
        self.range_label.setWordWrap(True)
        root.addWidget(self.range_label)

        self.table = QTableWidget(0, len(USAGE_COLUMNS))
        self.table.setHorizontalHeaderLabels(USAGE_COLUMNS)
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.ResizeToContents
        )
        self.table.horizontalHeader().setStretchLastSection(True)
        root.addWidget(self.table, 1)

        self.empty_label = QLabel("")
        self.empty_label.setWordWrap(True)
        root.addWidget(self.empty_label)

        btn_row = QHBoxLayout()
        refresh_btn = QPushButton(tr("🔄 刷新"))
        refresh_btn.clicked.connect(self.refresh)
        close_btn = QPushButton(tr("关闭"))
        close_btn.clicked.connect(self.accept)
        btn_row.addWidget(refresh_btn)
        btn_row.addStretch()
        btn_row.addWidget(close_btn)
        root.addLayout(btn_row)

        self.refresh()

    # ---- 公共接口 ----

    def refresh(self) -> None:
        """重读 usage.jsonl 并重画累计行 + 明细表。"""
        records = ai_usage.read_usage(self._project_dir)
        agg = ai_usage.aggregate(records)
        self._render_totals(agg, len(records))
        self._render_table(records)

    def total_text(self) -> str:
        """累计行纯文本（供验证断言）。"""
        return self.total_label.text()

    def row_count(self) -> int:
        """明细表行数。"""
        return self.table.rowCount()

    # ---- 内部 ----

    def _render_totals(self, agg: dict, raw_count: int) -> None:
        hit = agg["cache_hit_rate"]
        hit_text = "—" if hit is None else f"{hit * 100:.1f}%"
        self.total_label.setText(
            f"累计：运行 {agg['runs']} 次 · 输入 {_fmt_int(agg['total_input_tokens'])} tok"
            f"（新增 {_fmt_int(agg['input_tokens'])} + 缓存读 {_fmt_int(agg['cache_read_tokens'])}"
            f" + 缓存写 {_fmt_int(agg['cache_creation_tokens'])}）"
            f" · 输出 {_fmt_int(agg['output_tokens'])} tok"
            f" · 缓存命中率 {hit_text}"
            f" · 输出速度 {_speed_text(agg.get('output_tps'))}"
            f" · 费用 ${agg['cost_usd']:.4f}"
        )
        bits = [f"记录 {raw_count} 条"]
        if agg["runs_without_cost"]:
            bits.append(f"{agg['runs_without_cost']} 次未算出费用（未配置单价且网关未上报）")
        if agg["by_model"]:
            # 每个模型自己的输出速度：换过模型时一眼看出哪个快（输出 token ÷ 等模型的时间）
            per_model = " · ".join(
                f"{m}: {b['runs']} 次 {_fmt_int(b['input_tokens'] + b['output_tokens'])} tok"
                + (f" {_speed_text(b.get('output_tps'))}" if b.get('output_tps') is not None else "")
                for m, b in sorted(agg["by_model"].items())
            )
            bits.append(f"按模型 {per_model}")
        if agg["first_ts"]:
            bits.append(f"时间跨度 {agg['first_ts']} ~ {agg['last_ts']}")
        self.range_label.setText("｜".join(bits))

        self.empty_label.setText(
            "" if raw_count else f"还没有用量记录（{ai_usage.usage_path(self._project_dir)}）。"
            "跑一次 AI 后这里就会有明细。"
        )

    def _render_table(self, records: list[dict]) -> None:
        self.table.setRowCount(0)
        for record in records:
            row = self.table.rowCount()
            self.table.insertRow(row)
            cells = [
                str(record.get("ts") or ""),
                str(record.get("step") or ""),
                str(record.get("model") or ""),
                _fmt_int(record.get("input_tokens")),
                _fmt_int(record.get("output_tokens")),
                _fmt_tps(record.get("output_tps")),
                _fmt_int(record.get("cache_read_tokens")),
                _fmt_int(record.get("cache_creation_tokens")),
                _fmt_cost(record.get("cost_usd")),
                str(record.get("cost_basis") or "—"),
            ]
            for col, text in enumerate(cells):
                item = QTableWidgetItem(text)
                if col >= 3:
                    item.setTextAlignment(
                        Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
                    )
                self.table.setItem(row, col, item)


def _fmt_int(value) -> str:
    try:
        return f"{int(value):,}"
    except (TypeError, ValueError):
        return "0"


def _fmt_tps(value) -> str:
    """输出速度的数值（token/s）：没有计时数据的记录（旧记录 / 别的 provider）显示 —。"""
    if value is None:
        return "—"
    try:
        return f"{float(value):.1f}"
    except (TypeError, ValueError):
        return "—"


def _speed_text(value) -> str:
    """带单位的输出速度（累计行 / 按模型行用）。"""
    number = _fmt_tps(value)
    return number if number == "—" else f"{number} token/s"


def _fmt_cost(value) -> str:
    if value is None:
        return "—"
    try:
        return f"${float(value):.4f}"
    except (TypeError, ValueError):
        return "—"
