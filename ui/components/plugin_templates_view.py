"""插件模板查看器 —— 左列插件清单 + 右侧模板**原文**（只读）。

右键「添加插件」菜单显示名称与一行功能说明，点名称进入引导式填写对话框；
想看每个插件到底插什么、语法怎么写，就来这里（嵌在「设置」页）。

模板来自 `core.md_plugins.templates.TEMPLATES`（纯数据）。**刻意不用
MarkdownPreview / QWebEngine**：渲染重，且 Bash 沙箱 / 离屏环境里 `setHtml` 会崩
（见 CLAUDE.md 验证约定）；模板本来就是纯文本，`QPlainTextEdit` 显示原文最忠实。

预览框给了较大的最小高度——原文常有多行（如 flowchart_ai 的嵌套围栏），
矮框会让文字被截断看不全。
"""

from __future__ import annotations

from ui.i18n import bind, language, tr
from ui.widgets.described_item_delegate import configure_described_list
from ui.widgets.qt import (
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPlainTextEdit,
    QSplitter,
    QVBoxLayout,
    QWidget,
)
from PyQt6.QtCore import Qt

from core.md_plugins.templates import TEMPLATES, PluginTemplate

# 预览框最小高度：模板原文最长者（flowchart_ai）约 7 行，240px 能一次看全
_PREVIEW_MIN_HEIGHT = 240


class PluginTemplatesView(QWidget):
    """只读展示全部围栏插件模板（选中左列某项 → 右侧显示其 ``fence`` 原文）。"""

    def __init__(self, parent=None):
        super().__init__(parent)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)

        tip = bind(QLabel(), "右键任务树「🧩 添加插件」插入的就是这些原文（插入后可直接改）。")
        tip.setWordWrap(True)
        lay.addWidget(tip)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        self.template_list = QListWidget()
        configure_described_list(self.template_list, description_role=Qt.ItemDataRole.AccessibleDescriptionRole)
        self.template_list.setMinimumWidth(240)
        for tpl in TEMPLATES:
            item = QListWidgetItem(tpl.name)
            item.setData(Qt.ItemDataRole.UserRole, tpl.name)
            self.template_list.addItem(item)
        self.template_list.currentRowChanged.connect(self._on_selection_changed)
        splitter.addWidget(self.template_list)

        right = QWidget()
        right_lay = QVBoxLayout(right)
        right_lay.setContentsMargins(0, 0, 0, 0)
        right_lay.setSpacing(6)
        self.summary_label = QLabel("")
        self.summary_label.setWordWrap(True)
        right_lay.addWidget(self.summary_label)
        self.preview_edit = QPlainTextEdit()
        self.preview_edit.setReadOnly(True)
        self.preview_edit.setMinimumHeight(_PREVIEW_MIN_HEIGHT)
        self.preview_edit.setObjectName("pluginTemplatePreview")
        right_lay.addWidget(self.preview_edit, 1)
        splitter.addWidget(right)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        lay.addWidget(splitter, 1)

        language.changed.connect(self._retranslate)
        self._retranslate()
        if self.template_list.count():
            self.template_list.setCurrentRow(0)

    def _retranslate(self):
        for row, tpl in enumerate(TEMPLATES):
            item = self.template_list.item(row)
            summary = tr(tpl.summary)
            item.setData(Qt.ItemDataRole.AccessibleDescriptionRole, summary)
            item.setToolTip(summary)
        self._show_summary()

    def _show_summary(self):
        item = self.template_list.currentItem()
        if item is not None:
            self.summary_label.setText(f"{item.text()} — {item.data(Qt.ItemDataRole.AccessibleDescriptionRole)}")

    # ---- 公共接口 ----

    def selected_template(self) -> PluginTemplate | None:
        """当前选中的模板；未选中返回 None。"""
        row = self.template_list.currentRow()
        if row < 0:
            return None
        name = self.template_list.item(row).data(Qt.ItemDataRole.UserRole)
        for tpl in TEMPLATES:
            if tpl.name == name:
                return tpl
        return None

    def preview_text(self) -> str:
        """预览区当前显示的模板原文。"""
        return self.preview_edit.toPlainText()

    # ---- 内部 ----

    def _on_selection_changed(self, _row: int) -> None:
        tpl = self.selected_template()
        if tpl is None:
            self.summary_label.setText("")
            self.preview_edit.setPlainText("")
            return
        self._show_summary()
        self.preview_edit.setPlainText(tpl.fence)
