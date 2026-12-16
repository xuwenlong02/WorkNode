"""围栏插件使用帮助对话框 — 每个插件的写法、参数、兼容旧形式与使用场景。

「这些围栏插件都怎么用」的统一入口，两处共用同一份：

- 任务树右键「🧩 添加插件 ▸ ❓ 插件使用帮助…」（挑插件的现场，见
  ``work_tree_menu.build_plugin_submenu``）；
- 主窗菜单栏「帮助 → 📖 围栏插件使用帮助」（``MainWindow.show_plugin_help``）。

内容两个层次（单一事实源都是 ``core.md_plugins`` 纯数据，零 Qt）：

- ``templates.py``：``usage``（参数/兼容旧形式/渲染，右侧上部）+ ``fence``
  （可直接抄写的围栏原文，「📄 模板原文」页）；
- ``scenarios.py``：每个插件的使用场景示例文档（「📖 使用场景」页，默认）——
  场景 md 自包含（定义+引用在同一份文档里），可整篇渲染查看。

场景页 = **源码/渲染双模式**（对齐 ``PluginInsertDialog`` 底部预览的既定
模式）：源码页是只读 QPlainTextEdit（默认，构造零 WebEngine），渲染页是真正
的 ``MarkdownPreview``，经 ``preview_factory`` 注入点**惰性创建**——首次切到
渲染页才建（离屏测试给 Fake 工厂即可）；``from ui.widgets.markdown_preview`` 只许
出现在 ``_default_preview`` 工厂体内。「👁 渲染 / 📝 源码」按钮显示**目标
视图**；渲染页只在可见时才喂 ``set_markdown``。

非模态、可复用：宿主懒持有一份实例，只 ``show()/raise_()``（对齐
``_usage_dialog`` / ``_step_view_dialog`` 的既有模式）。
"""

from __future__ import annotations

from ui.i18n import tr
from ui.widgets.combo_box import ChoiceBox
from ui.widgets.qt import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPlainTextEdit,
    QPushButton,
    QSplitter,
    QStackedWidget,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)
from PyQt6.QtCore import Qt

from core.md_plugins.scenarios import scenarios_for
from core.md_plugins.templates import TEMPLATES, PluginTemplate

# 顶部通用语法一句话（写法示例在各插件的场景页/fence 里，这里只讲框架规则）
GENERAL_SYNTAX = (
    "通用写法：插件名写在围栏代码块开头（```插件名），参数写在其后的 "
    "{ key: \"值\" } 里（类 YAML，逗号分隔；值可加引号，支持 true/false 与 "
    "[\"a\", \"b\"] 列表）。嵌套围栏时外层用更多反引号（如 4 个）。"
    "任务树右键「🧩 添加插件 ▸」可引导式填写并插入。"
    "手动执行流程及 loop 任务旁的「查看AI分析」可打开独立分析窗口，"
    "实时查看输出、工具调用和执行记录；关闭窗口不会停止任务。需要回答或授权时，"
    "会打开对应窗口。待确认卡片上也使用同一入口；这些会话不再新建公共 AI 输出标签。"
    "普通 tasklist 任务统一随主线执行，分析过程在公共 AI 输出面板查看，不逐项显示分析按钮。"
)

_LIST_MIN_WIDTH = 260
_FENCE_MIN_HEIGHT = 150
_BTN_MIN_HEIGHT = 32


def _default_preview():
    """真渲染页的默认工厂（惰性 import：模块加载零 WebEngine 依赖）。"""
    from ui.widgets.markdown_preview import MarkdownPreview
    return MarkdownPreview()


class PluginHelpDialog(QDialog):
    """左列 = 全部围栏插件，右侧 = 用法说明 + 使用场景（源码/渲染）+ 模板原文。"""

    def __init__(self, parent=None, preview_factory=None):
        super().__init__(parent)
        self.setWindowTitle(tr("围栏插件使用帮助"))
        self.resize(880, 560)
        self.setMinimumSize(640, 420)
        # 渲染页工厂（测试注入点：传 Fake 桩防 WebEngine；渲染页惰性创建）
        self._preview_factory = preview_factory or _default_preview
        self._render_page = None          # 惰性：首次切渲染页才经工厂创建
        self._scenarios = ()              # 当前插件的场景（scenarios_for）

        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)

        tip = QLabel(GENERAL_SYNTAX)
        tip.setWordWrap(True)
        tip.setObjectName("pluginHelpTip")
        root.addWidget(tip)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        self.plugin_list = QListWidget()
        self.plugin_list.setAlternatingRowColors(True)
        self.plugin_list.setMinimumWidth(_LIST_MIN_WIDTH)
        # 行间留隙（用户拍板「行高、间距都要拉大」）：QSS ::item padding 只管
        # 行内高度，相邻行矩形仍紧贴，setSpacing 才是真间隙
        for tpl in TEMPLATES:
            # 列表只列名称（说明在 tooltip + 右侧详情页，对齐右键子菜单
            # 「菜单标签只有名称」的既定形态）——「名称 — 说明」长文本把
            # 每行挤成一坨，正是用户嫌挤的来源之一
            item = QListWidgetItem(tpl.name)
            item.setData(Qt.ItemDataRole.UserRole, tpl.name)
            item.setToolTip(tpl.summary)
            self.plugin_list.addItem(item)
        self.plugin_list.currentRowChanged.connect(self._on_selection_changed)
        splitter.addWidget(self.plugin_list)

        right = QWidget()
        right_lay = QVBoxLayout(right)
        right_lay.setContentsMargins(0, 0, 0, 0)
        right_lay.setSpacing(6)
        self.summary_label = QLabel("")
        self.summary_label.setWordWrap(True)
        right_lay.addWidget(self.summary_label)
        self.usage_label = QLabel("")
        self.usage_label.setWordWrap(True)
        self.usage_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )
        right_lay.addWidget(self.usage_label)

        # 右侧详情两页：使用场景（默认，用户点名「各种场景下如何使用…给出
        # 文本和渲染切换查看」）/ 模板原文（可直接抄写）
        self.detail_tabs = QTabWidget()
        right_lay.addWidget(self.detail_tabs, 1)

        scene_page = QWidget()
        scene_lay = QVBoxLayout(scene_page)
        scene_lay.setContentsMargins(0, 0, 0, 0)
        scene_lay.setSpacing(6)
        head = QHBoxLayout()
        head.addWidget(QLabel(tr("场景：")))
        self.scenario_combo = ChoiceBox()
        self.scenario_combo.setMinimumHeight(_BTN_MIN_HEIGHT)
        self.scenario_combo.currentIndexChanged.connect(self._on_scenario_changed)
        head.addWidget(self.scenario_combo, 1)
        # 按钮显示**目标视图**（对齐 PluginInsertDialog / start_work 惯例）
        self.scenario_toggle_btn = QPushButton(tr("👁 渲染"))
        self.scenario_toggle_btn.setMinimumHeight(_BTN_MIN_HEIGHT)
        self.scenario_toggle_btn.setToolTip(tr("在场景示例源码与渲染效果之间切换"))
        self.scenario_toggle_btn.clicked.connect(self._toggle_scenario_view)
        head.addWidget(self.scenario_toggle_btn)
        scene_lay.addLayout(head)
        # 场景双页：0 = 源码（只读，构造零 WebEngine）/ 1 = 渲染（惰性创建）
        self.scenario_stack = QStackedWidget()
        self.scenario_edit = QPlainTextEdit()
        self.scenario_edit.setReadOnly(True)
        self.scenario_edit.setStyleSheet("font-family: Consolas, monospace;")
        self.scenario_stack.addWidget(self.scenario_edit)
        self._render_placeholder = QWidget()
        self.scenario_stack.addWidget(self._render_placeholder)
        scene_lay.addWidget(self.scenario_stack, 1)
        self.detail_tabs.addTab(scene_page, tr("📖 使用场景"))

        fence_page = QWidget()
        fence_lay = QVBoxLayout(fence_page)
        fence_lay.setContentsMargins(0, 0, 0, 0)
        fence_lay.setSpacing(6)
        fence_lay.addWidget(QLabel(tr("模板原文（可直接抄写）：")))
        self.fence_edit = QPlainTextEdit()
        self.fence_edit.setReadOnly(True)
        self.fence_edit.setMinimumHeight(_FENCE_MIN_HEIGHT)
        self.fence_edit.setObjectName("pluginHelpFence")
        fence_lay.addWidget(self.fence_edit, 1)
        self.detail_tabs.addTab(fence_page, tr("📄 模板原文"))

        splitter.addWidget(right)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        root.addWidget(splitter, 1)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        close_btn = QPushButton(tr("关闭"))
        close_btn.setMinimumHeight(_BTN_MIN_HEIGHT)
        close_btn.clicked.connect(self.accept)
        btn_row.addWidget(close_btn)
        root.addLayout(btn_row)

        if self.plugin_list.count():
            self.plugin_list.setCurrentRow(0)

    # ---- 公共接口 ----

    def plugin_names(self) -> list[str]:
        """左列全部插件名（顺序与 TEMPLATES 一致）。"""
        return [
            self.plugin_list.item(i).data(Qt.ItemDataRole.UserRole)
            for i in range(self.plugin_list.count())
        ]

    def current_template(self) -> PluginTemplate | None:
        """当前选中的模板；未选中返回 None。"""
        row = self.plugin_list.currentRow()
        if row < 0:
            return None
        name = self.plugin_list.item(row).data(Qt.ItemDataRole.UserRole)
        for tpl in TEMPLATES:
            if tpl.name == name:
                return tpl
        return None

    def select_plugin(self, name: str) -> None:
        """按插件名选中左列（未知名忽略）。"""
        for i in range(self.plugin_list.count()):
            if self.plugin_list.item(i).data(Qt.ItemDataRole.UserRole) == name:
                self.plugin_list.setCurrentRow(i)
                return

    def usage_text(self) -> str:
        """右侧当前显示的用法说明。"""
        return self.usage_label.text()

    def fence_text(self) -> str:
        """右侧当前显示的围栏原文。"""
        return self.fence_edit.toPlainText()

    def scenario_titles(self) -> list[str]:
        """当前插件的场景标题（顺序与 scenarios_for 一致）。"""
        return [self.scenario_combo.itemText(i)
                for i in range(self.scenario_combo.count())]

    def select_scenario(self, title: str) -> None:
        """按场景标题选中下拉（未知标题忽略）。"""
        idx = self.scenario_combo.findText(title)
        if idx >= 0:
            self.scenario_combo.setCurrentIndex(idx)

    def scenario_text(self) -> str:
        """场景页当前显示的示例文档（源码页全文 = 当前场景 md）。"""
        return self.scenario_edit.toPlainText()

    # ---- 内部 ----

    def _on_selection_changed(self, _row: int) -> None:
        tpl = self.current_template()
        if tpl is None:
            self.summary_label.setText("")
            self.usage_label.setText("")
            self.fence_edit.setPlainText("")
            self._reload_scenarios()
            return
        self.summary_label.setText(f"{tpl.name} — {tpl.summary}")
        self.usage_label.setText(tpl.usage or tpl.summary)
        self.fence_edit.setPlainText(tpl.fence)
        self._reload_scenarios()

    def _reload_scenarios(self) -> None:
        """换插件时重载场景下拉（保持当前源码/渲染模式，可见才喂渲染页）。"""
        tpl = self.current_template()
        self._scenarios = scenarios_for(tpl.name) if tpl else ()
        self.scenario_combo.blockSignals(True)
        self.scenario_combo.clear()
        for sc in self._scenarios:
            self.scenario_combo.addItem(sc.title)
        self.scenario_combo.blockSignals(False)
        if self._scenarios:
            self.scenario_combo.setEnabled(True)
            self.scenario_combo.setCurrentIndex(0)
            self._on_scenario_changed(0)
        else:
            self.scenario_combo.setEnabled(False)
            self.scenario_edit.setPlainText("（该插件暂无场景示例）")
            self._push_scenario_preview()

    def _on_scenario_changed(self, _idx: int) -> None:
        """换场景：源码页换全文；渲染页可见时实时喂。"""
        self.scenario_edit.setPlainText(self._current_scenario_md())
        self._push_scenario_preview()

    def _current_scenario_md(self) -> str:
        idx = self.scenario_combo.currentIndex()
        if 0 <= idx < len(self._scenarios):
            return self._scenarios[idx].md
        return ""

    def _toggle_scenario_view(self) -> None:
        """源码 ↔ 渲染切换（渲染页**惰性**创建：首次切过去才经工厂建真件）。"""
        if self.scenario_stack.currentIndex() == 0:
            self._ensure_render_page()
            # 先切页再喂内容——_push_scenario_preview 以「渲染页可见」为前提
            self.scenario_stack.setCurrentIndex(1)
            self._push_scenario_preview()
            self.scenario_toggle_btn.setText(tr("📝 源码"))
        else:
            self.scenario_stack.setCurrentIndex(0)
            self.scenario_toggle_btn.setText(tr("👁 渲染"))

    def _ensure_render_page(self) -> None:
        """把占位页换成真渲染页（MarkdownPreview）；已建过则复用不重建。"""
        if self._render_page is not None:
            return
        page = self._preview_factory()
        from ui.document_links import bind_preview_links
        bind_preview_links(page)
        idx = self.scenario_stack.indexOf(self._render_placeholder)
        self.scenario_stack.removeWidget(self._render_placeholder)
        self._render_placeholder.deleteLater()
        self._render_placeholder = None
        self.scenario_stack.insertWidget(idx, page)
        self._render_page = page

    def _push_scenario_preview(self) -> None:
        """把当前场景文档喂给渲染页（仅渲染页可见时才喂，避免重渲空页）。"""
        if self._render_page is None or self.scenario_stack.currentIndex() != 1:
            return
        self._render_page.set_markdown(self.scenario_edit.toPlainText())
