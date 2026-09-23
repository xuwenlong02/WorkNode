"""「查看任务」对话框 — 只看**当前这一步骤**在 AI 眼里长什么样。

用户明确要的语义：右键某个任务节点 → 想确认的是「这一步发给 AI 的是什么」，
不是整份载荷（技能定义、系统提示词、会话历史那些他不需要在这个入口看）。

一个步骤真正进入 AI 提示词的内容只有三段（与 `ui/start_work.py: _build_ai_prompt`
逐字同源，宿主按同一套函数现算，不另写平行实现）：

1. **步骤正文** —— `_process_step_content(..., skip_task_sections=True)` 的输出
   （`@SKILLS`/`@OUTPUT` 已展开、任务章节与流水线围栏已剥离，避免重复注入）；
2. **任务列表（AI 版）** —— `render_tasks_for_ai(tasks_for_ai(...))`
   （本地执行任务 `- ()` 整条剔除，`@FLOW` 行与 flow 围栏剥净）；
3. **待确认答复** —— 非阻塞提问中用户已确认、尚未消费的答复段。

流水线（flowchart_ai / flow_status）**不进提示词**——由宿主本地逐节点执行，
定义与状态清单都不投递（用户明确要求）。

非模态、可复用：`set_step()` 刷新内容，宿主只 `show()/raise_()`。
纯 QtWidgets，零 WebEngine。
"""

from __future__ import annotations

from PyQt6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPlainTextEdit,
    QPushButton,
    QSplitter,
    QVBoxLayout,
)
from PyQt6.QtCore import Qt


def fmt_tokens(n: int) -> str:
    """token 数的紧凑写法（1.2K / 13K）。"""
    if n >= 1000:
        return f"{n / 1000:.1f}K".replace(".0K", "K")
    return str(n)


class StepAIViewDialog(QDialog):
    """左列 = 该步骤贡献给提示词的三段，右侧 = 该段**原文**。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("查看任务 — 该步骤发给 AI 的内容")
        self.resize(940, 620)
        self.setMinimumSize(700, 460)
        self._parts: list[dict] = []

        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)

        self.step_label = QLabel("")
        self.step_label.setWordWrap(True)
        root.addWidget(self.step_label)

        self.total_label = QLabel("")
        self.total_label.setWordWrap(True)
        root.addWidget(self.total_label)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        self.part_list = QListWidget()
        self.part_list.setMinimumWidth(280)
        # 行间留隙（用户拍板「行高、间距都要拉大」）：QSS ::item padding 只管
        # 行内高度，相邻行矩形仍紧贴（真机报「都重叠了」），setSpacing 才是真
        # 间隙——对齐插件帮助/添加插件两个左列清单的既定形态
        self.part_list.setSpacing(8)
        self.part_list.currentRowChanged.connect(self._on_part_changed)
        splitter.addWidget(self.part_list)
        self.text_edit = QPlainTextEdit()
        self.text_edit.setReadOnly(True)
        self.text_edit.setObjectName("stepAiViewText")
        splitter.addWidget(self.text_edit)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        root.addWidget(splitter, 1)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        close_btn = QPushButton("关闭")
        close_btn.clicked.connect(self.accept)
        btn_row.addWidget(close_btn)
        root.addLayout(btn_row)

    # ---- 公共接口 ----

    def set_step(self, title: str, level: int, parts: list[dict]) -> None:
        """刷新为某个步骤的内容。

        Args:
            title: 步骤标题。
            level: 步骤层级（1/2/3，用于显示成 ``#``/``##``/``###``）。
            parts: ``[{label, text, tokens, hint}]``——``hint`` 是 ``text`` 为空时
                显示的说明（如「该步骤没有任务列表章节」）。
        """
        self._parts = list(parts)
        hashes = "#" * max(1, int(level or 1))
        self.step_label.setText(f"步骤：{hashes} {title}")
        breakdown = " · ".join(
            f"{p['label']} {fmt_tokens(int(p.get('tokens') or 0))}" for p in self._parts
        )
        self.total_label.setText(
            f"合计约 {fmt_tokens(self.total_tokens())} tok（{breakdown}）"
        )
        self._render_parts()

    def part_count(self) -> int:
        """左列条数。"""
        return self.part_list.count()

    def part_labels(self) -> list[str]:
        """左列各项文本。"""
        return [self.part_list.item(i).text() for i in range(self.part_list.count())]

    def current_text(self) -> str:
        """右侧当前显示的原文。"""
        return self.text_edit.toPlainText()

    def total_tokens(self) -> int:
        """三段 token 合计。"""
        return sum(int(p.get("tokens") or 0) for p in self._parts)

    # ---- 内部 ----

    def _render_parts(self) -> None:
        self.part_list.blockSignals(True)
        self.part_list.clear()
        for i, part in enumerate(self._parts):
            label = f"{part['label']}  ({fmt_tokens(int(part.get('tokens') or 0))} tok)"
            item = QListWidgetItem(label)
            item.setData(Qt.ItemDataRole.UserRole, i)
            if not (part.get("text") or "").strip():
                item.setToolTip(part.get("hint", ""))
            self.part_list.addItem(item)
        self.part_list.blockSignals(False)
        if self._parts:
            self.part_list.setCurrentRow(0)
        else:
            self.text_edit.setPlainText("")

    def _on_part_changed(self, row: int) -> None:
        if row < 0 or row >= len(self._parts):
            self.text_edit.setPlainText("")
            return
        part = self._parts[row]
        text = (part.get("text") or "").strip()
        if not text:
            self.text_edit.setPlainText(part.get("hint", "（该步骤没有这一段）"))
            return
        self.text_edit.setPlainText(text)
