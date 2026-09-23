"""Context Mirror 展示对话框 —— 一次 AI 调用的**完整上下文载荷**，多标签分类展示。

分标签（只读为主，加一个可编辑标签）：
🧠 系统提示词 / ⚙️ 配置 / 📎 附加目录 & 技能 / 🧩 技能定义正文 / 📚 会话续接 /
🗺️ 代码图谱 & 影响面 / 🔗 代码逻辑图 / 📊 Token 占用 / ✏️ 编辑上下文。

「🔗 代码逻辑图」页用 QGraphicsView 力导向**真图**画代码逻辑关系（函数→函数调用、
类→子类继承、文件→文件导入），可点选节点高亮邻居、拖拽/缩放/搜索/筛选边类型——
与「🗺️ 代码图谱 & 影响面」页（项目结构树）互补。

「🗺️ 代码图谱 & 影响面」页用**项目结构树**按开发者理解代码的思路呈现：
**项目 → 模块/文件夹 → 子模块 → 文件 → AST（类/函数/语句）**，逐层可展开；文件节点**懒加载**
tree-sitter AST（``open_ast_file``，见 core/context_mirror/graph.py），每层都带行号与源码片段，
下方给出导入图统计 + 影响面摘要（目标/受影响/需回归测试/风险分）。「✏️ 编辑上下文」
沿用 ``CuratedEditorWidget`` + 临时/永久按钮，发出 ``applied(ctx, permanent)``。

顶栏显示 token 估算与来源（刚发送 / 当前状态）。纯 QtWidgets，零 WebEngine。
"""

from __future__ import annotations

import os

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QLabel, QPlainTextEdit,
    QPushButton, QTabWidget, QWidget, QScrollArea, QCheckBox, QSplitter,
    QComboBox, QTreeWidget, QTreeWidgetItem,
)
from PyQt6.QtCore import Qt, pyqtSignal

from core.context_mirror.snapshot import AIContextSnapshot
from core.context_mirror.curated import CuratedContext
from core.context_mirror.graph import (
    open_ast_file, list_source_files, _canon, build_import_graph, preparse_ast_cache,
)
from core.context_mirror.symbol_graph import SymbolGraph, build_symbol_graph
from ui.components.scroll_wrap import wrap_scroll
from ui.components.context_usage_widget import ContextUsageView
from ui.components.code_graph_view import build_graph_view
from ui.components.syntax_tree_view import SyntaxTreeView
from utils.async_worker import run_cpu
from core.ai_module.constants import DEFAULT_ALLOWED_TOOLS, DEFAULT_CONTEXT_WINDOW
from ui.context_editor_dialog import CuratedEditorWidget


def _readonly_text(text: str, min_h: int = 180) -> QPlainTextEdit:
    """只读、等宽、可选的文本编辑框。"""
    w = QPlainTextEdit()
    w.setReadOnly(True)
    w.setPlainText(text or "")
    w.setMinimumHeight(min_h)
    w.setStyleSheet(
        "font-family: Consolas, monospace; font-size: 12px;"
        "border: 1px solid #ccc; padding: 4px;"
    )
    return w


class ContextMirrorDialog(QDialog):
    """完整上下文载荷的多标签查看/编辑对话框。"""

    applied = pyqtSignal(object, bool)   # (CuratedContext, permanent) —— 编辑标签确认
    recompute_requested = pyqtSignal()   # 「用当前状态重新计算」→ 由宿主重建快照
    handoff_requested = pyqtSignal(str, str, str)  # project, source session, reviewed content

    def __init__(self, snapshot: AIContextSnapshot, curated: CuratedContext | None,
                 defaults: dict, parent=None):
        super().__init__(parent)
        self.setWindowTitle("🧭 Context Mirror — 本次将发送给 AI 的完整上下文")
        # 太窄时「代码图谱」树列 / 配置表单行被挤换行、源码悬停截断 → 放宽并给最小尺寸兜底
        self.resize(1180, 840)
        self.setMinimumSize(980, 640)

        self._snapshot = snapshot
        self._defaults = defaults
        # 解析过的文件缓存（rel path → AstNode 根），保住 tree-sitter Tree 内存并避免重复解析
        self._file_ast_cache: dict[str, "AstNode"] = {}
        # 符号级调用/继承图（build_symbol_graph）。纯逻辑、可序列化；不挂在 snapshot 上，
        # 按对话框属性持有，重算快照时清空重建（符号图非「发送内容」，只在「加载/重算」后补充）。
        self._symbol_graph: SymbolGraph | None = None
        # 文件级导入图（build_import_graph），供「🔗 代码逻辑图」页的「依赖(文件)」模式
        self._import_graph: dict[str, set[str]] | None = None
        # 本项目源码相对路径列表（list_source_files 产物；左文件树 + 影响面统计用）
        self._files: list[str] = []
        # 后台分析是否已在跑（防并发/重复点击；open 时不自动扫，点「加载」置 True）
        self._analysis_building = False

        root = QVBoxLayout(self)

        # —— 顶栏：来源 + token 估算 ——
        top = QVBoxLayout()
        self._src_label = QLabel("")
        self._src_label.setStyleSheet("color: #555; font-size: 12px;")
        top.addWidget(self._src_label)

        top_row = QHBoxLayout()
        top_row.addStretch()
        self._recompute_btn = QPushButton("🔄 用当前状态重新计算")
        self._recompute_btn.setToolTip("重新扫描当前项目/编辑器状态，生成新的「将发送」快照")
        self._recompute_btn.clicked.connect(self.recompute_requested.emit)
        top_row.addWidget(self._recompute_btn)
        top.addLayout(top_row)
        root.addLayout(top)

        self._tabs = QTabWidget()
        self._tabs.setDocumentMode(True)
        root.addWidget(self._tabs, 1)

        self._build_tabs()
        self._refresh_source_label()

    def _refresh_source_label(self) -> None:
        """刷新顶栏来源行（刚发送 / 当前状态 + token 估算）。"""
        s = self._snapshot
        src_txt = "刚发送" if s.source == "sent" else "当前状态（将发送）"
        self._src_label.setText(
            f"来源：{src_txt}"
            + (f" · 目标：{s.target}" if s.target else "")
            + f" · {s.short_summary()}"
        )
        self._refresh_usage()

    def _refresh_usage(self) -> None:
        """重算「📊 Token 占用」页（recompute 重建快照后各段会变）。

        横条比例分母 = 模型上下文窗口（``context_window``，默认 DEFAULT_CONTEXT_WINDOW），
        不是 MAX_INPUT_TOKENS——后者是「新 prompt」发送门槛，语义不同。resume 大会话可能接近
        甚至超窗，超窗即标「⚠ 超出预算」，直观展示「这次载荷在模型窗口里占多少」。
        """
        try:
            rows = self._snapshot.context_breakdown() if self._snapshot else []
            budget = self._snapshot.context_window if self._snapshot else DEFAULT_CONTEXT_WINDOW
            self._usage_view.set_breakdown(rows, budget, source=self._snapshot.source if self._snapshot else 'current')
            self._handoff_btn.setEnabled(bool(self._snapshot and self._snapshot.session_id))
        except Exception:  # noqa: BLE001
            self._usage_view.set_breakdown([], DEFAULT_CONTEXT_WINDOW)

    # ———— 标签构建 ————
    @staticmethod
    def _scroll_tab(w: QWidget) -> QScrollArea:
        """把 tab 页面包进垂直滚动区：窗口过小出垂直滚动条，内容高度不被压扁。"""
        return wrap_scroll(w)

    def _build_tabs(self) -> None:
        s = self._snapshot

        # 1. 系统提示词
        sys_w = QWidget()
        sy = QVBoxLayout(sys_w)
        sy.setContentsMargins(8, 8, 8, 8)
        self._system_edit = _readonly_text(s.system_prompt, 420)
        sy.addWidget(self._system_edit)
        self._tabs.addTab(self._scroll_tab(sys_w), "🧠 系统提示词")

        # 2. 配置
        cfg_w = QWidget()
        cw = QVBoxLayout(cfg_w)
        cw.setContentsMargins(8, 8, 8, 8)
        cfg_form = QFormLayout()
        cfg_form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        c = s.config or {}
        tools = c.get("allowed_tools")
        tools_txt = ", ".join(tools) if tools else ", ".join(DEFAULT_ALLOWED_TOOLS)

        def _row(label, val):
            cfg_form.addRow(label, QLabel(str(val) if val not in (None, "") else "—"))

        cfg_form.addRow("模型", QLabel(str(c.get("model") or "—")))
        cfg_form.addRow("回退模型", QLabel(str(c.get("fallback_model") or "—")))
        cfg_form.addRow(
            "上下文窗口",
            QLabel(f"{int(c.get('context_window') or s.context_window or DEFAULT_CONTEXT_WINDOW):,} tok"))
        cfg_form.addRow("工具白名单", QLabel(tools_txt))
        cfg_form.addRow("禁用工具", QLabel(", ".join(c.get("disallowed_tools") or []) or "—"))
        cfg_form.addRow("最大轮数", QLabel(str(c.get("max_turns") or "—")))
        cfg_form.addRow("权限模式", QLabel(str(c.get("permission_mode") or "—")))
        cfg_form.addRow("思考", QLabel(str(c.get("thinking") or "—")))
        cfg_form.addRow("effort", QLabel(str(c.get("effort") or "—")))
        cfg_form.addRow("思考 token", QLabel(str(c.get("max_thinking_tokens") or "—")))
        cfg_form.addRow("预算 USD", QLabel(str(c.get("max_budget_usd") or "—")))
        cfg_form.addRow("输出格式", QLabel(str(c.get("output_format") or "stream-json")))
        cfg_form.addRow("init", QLabel(str(c.get("init") or False)))
        cfg_form.addRow("compact", QLabel(str(c.get("compact") or False)))
        cfg_form.addRow("strict", QLabel(str(c.get("strict") or False)))
        cfg_form.addRow("续对话", QLabel(str(c.get("continue_conversation") or False)))
        cfg_form.addRow("cwd", QLabel(str(c.get("cwd") or "—")))
        cfg_form.addRow("env", QLabel(str(c.get("env_vars") or "—")))
        cfg_form.addRow("MCP", QLabel("、".join(
            str(x.get("name", x)) for x in (c.get("mcp_servers") or [])) or "—"))
        cfg_form.addRow("会话存储刷新", QLabel(str(c.get("session_store_flush") or "—")))
        cfg_form.setFieldGrowthPolicy(cfg_form.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        cw.addLayout(cfg_form)
        cw.addStretch()
        self._tabs.addTab(self._scroll_tab(cfg_w), "⚙️ 配置")

        # 3. 附加目录 & 技能
        dirs_w = QWidget()
        dw = QVBoxLayout(dirs_w)
        dw.setContentsMargins(8, 8, 8, 8)
        dw.addWidget(QLabel("附加目录（add_dirs）："))
        dw.addWidget(_readonly_text("\n".join(s.add_dirs) or "—", 80))
        dw.addWidget(QLabel("技能："))
        try:
            from core.ai_module.skills import get_skill_registry
            names = {x.get("name") for x in get_skill_registry().list_skills()}
        except Exception:  # noqa: BLE001
            names = set()
        skill_lines = [f"{sk} {'✅已注册' if sk in names else '⚠️未注册'}" for sk in s.skills] or ["—"]
        dw.addWidget(_readonly_text("\n".join(skill_lines), 80))
        dw.addStretch()
        self._tabs.addTab(self._scroll_tab(dirs_w), "📎 附加目录 & 技能")

        # 4. 技能定义正文
        skill_w = QWidget()
        sw = QVBoxLayout(skill_w)
        sw.setContentsMargins(8, 8, 8, 8)
        sw.addWidget(QLabel("【技能定义】段（由 SkillRegistry.build_prompt 生成）"))
        sw.addWidget(_readonly_text(s.skill_definition or "（未注入技能）", 420))
        self._tabs.addTab(self._scroll_tab(skill_w), "🧩 技能定义")

        # 5. 会话续接
        sess_w = QWidget()
        sw = QVBoxLayout(sess_w)
        sw.setContentsMargins(8, 8, 8, 8)
        sess_form = QFormLayout()
        self._session_id_label = QLabel(s.session_id or "—")
        self._resume_label = QLabel(str(s.resume))
        self._fork_label = QLabel(str(s.fork_session))
        sess_form.addRow("session_id", self._session_id_label)
        sess_form.addRow("resume", self._resume_label)
        sess_form.addRow("fork_session", self._fork_label)
        sw.addLayout(sess_form)
        sess_hint = QLabel(
            "resume 沿用 CLI 的有效会话历史；可能已压缩，并非转录文件全文。\n"
            "「继承结论（inherited_context）」只携带结论摘要，与 resume 续接历史是两种不同机制。")
        sess_hint.setWordWrap(True)
        sess_hint.setStyleSheet("color: #888; font-size: 12px;")
        sw.addWidget(sess_hint)
        sw.addWidget(QLabel("继承结论（inherited_context）："))
        self._inherited_text = _readonly_text(s.inherited_context or "（无）", 160)
        sw.addWidget(self._inherited_text)
        # —— 按需加载有效历史供查看；不改变 token 估算 ——
        load_row = QHBoxLayout()
        self._load_session_btn = QPushButton("⏳ 加载有效历史")
        self._load_session_btn.setToolTip(
            "读取项目 .worknode/sessions 镜像 / 本地目录里的旧会话消息并展示；\n"
            "仅供查阅有效历史；展示长度不会覆盖 token 估算。")
        self._load_session_btn.clicked.connect(self._load_session_full)
        load_row.addWidget(self._load_session_btn)
        load_row.addStretch()
        sw.addLayout(load_row)
        self._session_text = _readonly_text("", 220)
        self._session_text.setPlaceholderText("点击「加载有效历史」查看该会话的历史消息")
        sw.addWidget(self._session_text, 1)
        self._tabs.addTab(self._scroll_tab(sess_w), "📚 会话续接")

        # 6. 代码图谱 & 影响面（左：项目文件树 → 右：选中文件的 CST/AST 真图查看器 + 影响面摘要）
        # 打开对话框**不自动**跑 tree-sitter/目录扫描（大项目卡顿）；
        # 由用户点「⏳ 加载源码/图谱/影响面」触发（→ 后台线程 build，不再卡 UI）。
        # AST/CST 不是树列——选中一个文件后，右下用 `SyntaxTreeView` 展示该文件的 CST/AST，
        # 且**只解析这一个文件**（`open_ast_file` 懒解析），不做全量。
        graph_w = QWidget()
        gw = QVBoxLayout(graph_w)
        gw.setContentsMargins(8, 8, 8, 8)
        load_row = QHBoxLayout()
        self._load_analysis_btn = QPushButton("⏳ 加载源码/图谱/影响面")
        self._load_analysis_btn.setToolTip(
            "对本项目源码做分析：模块/文件树 + 导入图 + 影响面。\n"
            "选择左侧某个文件后，右侧显示该文件的 CST/AST（逐文件懒解析）。\n"
            "后台线程构建，大项目需数秒。")
        self._load_analysis_btn.clicked.connect(self._start_analysis)
        load_row.addWidget(self._load_analysis_btn)
        self._symbol_check = QCheckBox("🔬 符号调用边")
        self._symbol_check.setToolTip(
            "勾选后「加载」时额外构建**符号级调用/继承图**（函数→函数调用、类→子类/接口）。\n"
            "「🔗 代码逻辑图」页可看 → 谁调用它 / 它调用谁 / 它的子类/实现（后台构建）。\n"
            "符号扫描比导入图贵（逐文件解析），大项目会稍慢，故默认不勾选。")
        load_row.addWidget(self._symbol_check)
        self._analysis_status_label = QLabel("")
        self._analysis_status_label.setStyleSheet("color: #888; font-size: 12px;")
        load_row.addWidget(self._analysis_status_label)
        load_row.addStretch()
        gw.addLayout(load_row)

        self._load_hint_label = QLabel("尚未加载 —— 点击上方「加载」后显示文件树（选中文件看 CST/AST）/ 影响面。")
        self._load_hint_label.setStyleSheet("color: #888; font-size: 12px;")
        gw.addWidget(self._load_hint_label)

        # 左：项目文件树（模块/文件夹 → 文件；文件=叶子，选中即右侧解析显示 CST/AST）
        # 右：选中文件的 CST/AST 真图查看器（QGraphicsView，非树列，可缩放/拖拽/点选高亮）
        graph_content = QWidget()
        gc = QVBoxLayout(graph_content)
        gc.setContentsMargins(0, 0, 0, 0)
        split = QSplitter(Qt.Orientation.Horizontal)
        self._project_tree = QTreeWidget()
        self._project_tree.setColumnCount(1)
        self._project_tree.setHeaderLabel("项目文件")
        self._project_tree.setToolTip(
            "项目源码文件树：模块/文件夹 → 文件。选中一个文件，右侧显示它的 CST/AST（只解析这一个文件）。")
        self._project_tree.currentItemChanged.connect(self._on_project_tree_current_changed)
        split.addWidget(self._project_tree)

        ast_host = QWidget()
        ah = QVBoxLayout(ast_host)
        ah.setContentsMargins(0, 0, 0, 0)
        mode_row = QHBoxLayout()
        mode_row.addWidget(QLabel("显示:"))
        self._ast_mode = QComboBox()
        self._ast_mode.addItem("AST（抽象语法树，命名节点）", "ast")
        self._ast_mode.addItem("CST（具体语法树，含匿名）", "cst")
        self._ast_mode.currentIndexChanged.connect(
            lambda i: self._ast_view.set_mode(self._ast_mode.itemData(i) or "ast"))
        mode_row.addWidget(self._ast_mode)
        self._ast_file_label = QLabel("（选择左侧文件）")
        self._ast_file_label.setStyleSheet("color: #666; font-size: 12px;")
        mode_row.addWidget(self._ast_file_label)
        mode_row.addStretch()
        ah.addLayout(mode_row)
        self._ast_view = SyntaxTreeView(ast_host)
        ah.addWidget(self._ast_view, 1)
        split.addWidget(ast_host)
        split.setStretchFactor(0, 1)
        split.setStretchFactor(1, 3)
        gc.addWidget(split, 3)

        # 图谱统计 + 影响面
        self._graph_stats_label = QLabel("")
        self._graph_stats_label.setStyleSheet("color: #555; font-size: 12px;")
        gc.addWidget(self._graph_stats_label)

        self._blast_view = QPlainTextEdit()
        self._blast_view.setReadOnly(True)
        self._blast_view.setStyleSheet(
            "font-family: Consolas, monospace; font-size: 12px;"
            "border: 1px solid #ccc; padding: 4px;"
        )
        self._blast_view.setMinimumHeight(110)
        gc.addWidget(self._blast_view)
        gw.addWidget(graph_content, 1)

        self._populate_project_tree()
        self._tabs.addTab(graph_w, "🗺️ 代码图谱 & 影响面")

        # 7. 代码逻辑图（真图：函数→函数调用 / 类→子类继承 / 文件→文件导入，力导向布局）
        # 与「代码图谱 & 影响面」页并列——那是项目结构树，这是**代码逻辑关系**图。
        graph2_w = QWidget()
        g2 = QVBoxLayout(graph2_w)
        g2.setContentsMargins(8, 8, 8, 8)
        self._code_graph_host = build_graph_view(graph2_w)
        g2.addWidget(self._code_graph_host, 1)
        self._tabs.addTab(graph2_w, "🔗 代码逻辑图")

        # 8. 上下文各段 token 占用（堆叠横条 + 图例；纯 QtWidgets 无 WebEngine）
        usage_w = QWidget()
        uw = QVBoxLayout(usage_w)
        uw.setContentsMargins(8, 8, 8, 8)
        hint = QLabel("提示词与有效历史按文本估算，内建 MCP 按本地描述和 Schema 估算。\n"
                      "CLI/外部工具定义未知时不计入合计；上次请求输入仅作独立参考，不重复相加。\n"
                      "这些数字不是精确 tokenizer 结果或费用预测；历史可能已被 CLI 压缩，图片成本未计入。")
        hint.setWordWrap(True)
        hint.setStyleSheet("color: #888; font-size: 12px;")
        uw.addWidget(hint)
        self._usage_view = ContextUsageView()
        self._handoff_btn = QPushButton("📦 压缩交接并新建会话")
        self._handoff_btn.clicked.connect(self._prepare_handoff)
        uw.addWidget(self._handoff_btn)
        self._handoff_status = QLabel('')
        self._handoff_status.setWordWrap(True)
        uw.addWidget(self._handoff_status)
        uw.addWidget(self._usage_view, 1)
        self._tabs.addTab(self._scroll_tab(usage_w), "📊 Token 占用")

        # 8. 编辑上下文
        edit_w = QWidget()
        ew = QVBoxLayout(edit_w)
        ew.setContentsMargins(8, 8, 8, 8)
        # 说明：人工编辑并非多余 —— 改过的字段会写入 context.json 并优先于自动推导
        edit_hint = QLabel(
            "这里可人工增删改本次 AI 将拥有的上下文（并非纯固定——改动会**优先于自动推导**）：\n"
            "· 【本次生效(临时)】 只影响本次会话，重启丢弃\n"
            "· 【永久保存】 写入 <项目>/.worknode/context.json，AI 每次都会优先读它\n"
            "留空某字段=从源码重新推导；删空该字段=注入时不带该项。")
        edit_hint.setWordWrap(True)
        edit_hint.setStyleSheet("color: #666; font-size: 12px;")
        ew.addWidget(edit_hint)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        self._form = CuratedEditorWidget()
        scroll.setWidget(self._form)
        ew.addWidget(scroll, 1)
        btn_row = QHBoxLayout()
        btn_row.addStretch()
        reset_btn = QPushButton("🔄 从源重新提取")
        reset_btn.clicked.connect(self._form.reset_from_source)
        btn_row.addWidget(reset_btn)
        temp_btn = QPushButton("▶ 本次生效(临时)")
        temp_btn.clicked.connect(lambda: self._finish_edit(False))
        btn_row.addWidget(temp_btn)
        save_btn = QPushButton("💾 永久保存")
        save_btn.setStyleSheet("background-color: #3498db; color: white; padding: 4px 12px;")
        save_btn.clicked.connect(lambda: self._finish_edit(True))
        btn_row.addWidget(save_btn)
        ew.addLayout(btn_row)
        self._tabs.addTab(edit_w, "✏️ 编辑上下文")

        # 预填编辑上下文
        self._form.set_context(self._snapshot.curated, self._defaults)

        # 图页是在「代码图谱 & 影响面」页之后才建的，此时符号/导入图尚未建 → 显示占位提示
        self._refresh_code_graph()

    # ———— 代码图谱（左：项目文件树 → 右：选中文件 CST/AST 真图查看器；分析后台构建） ————
    # 文件树每项仅存文件相对路径（str）。选中文件 → `open_ast_file` **只解析这一个文件**
    # → `SyntaxTreeView.set_root` 在右侧展示该文件的 CST/AST（QGraphicsView 真图，非树列）。
    _ROLE_PATH = int(Qt.ItemDataRole.UserRole)          # 文件相对路径（文件项）

    def _start_analysis(self) -> None:
        """点「⏳ 加载源码/图谱/影响面」→ 后台线程构建分析（不再卡 UI）。"""
        self._build_analysis()

    def _build_analysis(self) -> None:
        """异步构建 list_source_files + 导入图（+ 勾选时符号图）。防并发/重复。"""
        if self._analysis_building:
            return
        proj = self._snapshot.project_dir if self._snapshot else ""
        proj_ok = bool(proj and os.path.isdir(proj))
        want_symbol = self._symbol_check.isChecked() and proj_ok
        snapshot = self._snapshot
        # 宿主 heavy 重建已算过导入图（graph_edges）→ 直接复用，别再建一遍（省数秒）
        has_edges = bool(getattr(snapshot, "graph_edges", None)) and bool(
            getattr(snapshot, "analysis_loaded", False))
        self._analysis_building = True
        self._analysis_status_label.setText("正在构建代码图谱…（后台）")
        self._load_analysis_btn.setEnabled(False)
        self._load_hint_label.setText("正在后台分析本项目源码…")

        def _work() -> tuple:
            files = list_source_files(proj) if proj_ok else []
            ig = None
            if has_edges:
                ig = snapshot.graph_edges
            elif proj_ok:
                ig = build_import_graph(proj)
            sg = None
            if want_symbol:
                # 多线程加速解析（CPU 绑定 tree-sitter 并行），跨文件结果复用 → 分析不再慢成单线程
                cache = preparse_ast_cache(proj)
                sg = build_symbol_graph(proj, file_ast_cache=cache)
            return files, sg, ig

        # 持有返回值（_CpuSignals）防 GC 提前回收丢失信号（见 run_cpu 文档）
        self._analysis_signals = run_cpu(
            _work, lambda res: self._on_analysis_ready(*res),
            lambda e: self._on_analysis_error(str(e)))

    def _on_analysis_error(self, e: str) -> None:
        self._analysis_building = False
        self._analysis_status_label.setText("⚠️ 分析失败")
        self._load_analysis_btn.setEnabled(True)
        self._load_hint_label.setText(f"⚠️ 分析失败：{e}")

    def _on_analysis_ready(self, files, sg, ig) -> None:
        """分析完成后：填充左文件树 + 刷新代码逻辑图 + 统计/影响面。"""
        self._analysis_building = False
        self._load_analysis_btn.setEnabled(True)
        self._load_analysis_btn.setText("🔄 重新加载图谱/影响面")
        self._load_hint_label.setVisible(False)
        self._symbol_graph = sg
        self._import_graph = ig
        self._files = files or []
        self._file_ast_cache.clear()

        self._project_tree.blockSignals(True)  # 清空/填充避免触发 currentItemChanged
        self._project_tree.clear()
        proj_name = os.path.basename(self._snapshot.project_dir) \
            if self._snapshot and self._snapshot.project_dir else "项目"
        root_item = QTreeWidgetItem([f"📁 {proj_name}"])
        self._project_tree.addTopLevelItem(root_item)
        self._append_module_children(root_item, self._files)
        root_item.setExpanded(True)
        self._project_tree.blockSignals(False)

        self._refresh_code_graph()
        self._render_stats()
        self._render_blast()
        self._analysis_status_label.setText(f"✅ 已加载 · {len(self._files)} 个源码文件")

    def _populate_project_tree(self) -> None:
        """加载快照只显示占位和已有统计；源码分析由用户点击加载触发。"""
        self._project_tree.clear()
        self._ast_view.set_root(None)
        self._ast_file_label.setText("（选择左侧文件）")
        self._symbol_graph = None
        self._import_graph = None
        self._files = []
        self._file_ast_cache.clear()
        self._load_hint_label.setVisible(True)
        self._load_analysis_btn.setText("⏳ 加载源码/图谱/影响面")
        self._project_tree.addTopLevelItem(
            QTreeWidgetItem(["（未加载）—— 点击「⏳ 加载」后显示项目文件树"]))
        if getattr(self._snapshot, "analysis_loaded", False):
            self._render_stats()
            self._render_blast()
        else:
            self._graph_stats_label.setText("导入图统计：加载后显示（节点 / 边 / 语言）")
            self._blast_view.setPlainText("影响面：加载后显示（目标文件 / 受影响 / 需回归测试 / 风险分）")
        self._refresh_code_graph()

    def _append_module_children(self, parent: QTreeWidgetItem, rels: list[str]) -> None:
        """按「模块/文件夹 → 文件」建嵌套树；文件=叶子（可点选，右侧显示该文件的 CST/AST）。"""
        root: dict = {}
        for rel in rels:
            name = rel.split("/")[-1]
            dirs = rel.split("/")[:-1]
            node = root
            for d in dirs:
                child = node.get(d)
                if child is None:
                    child = {"kind": "dir", "children": {}}
                    node[d] = child
                node = child["children"]
            node[name] = {"kind": "file", "path": rel}

        def _append(p: QTreeWidgetItem, nd: dict) -> None:
            for seg in sorted(nd):
                n = nd[seg]
                if n["kind"] == "dir":
                    item = QTreeWidgetItem([f"📁 {seg}"])
                    item.setToolTip(0, f"模块/文件夹：{seg}")
                    p.addChild(item)
                    _append(item, n["children"])
                else:
                    item = QTreeWidgetItem([f"▫️ {seg}"])
                    item.setData(0, self._ROLE_PATH, n["path"])
                    item.setToolTip(0, f"{n['path']}\n（选中后右侧显示该文件的 CST/AST，只解析这一个文件）")
                    p.addChild(item)

        _append(parent, root)

    def _on_project_tree_current_changed(self, current, _prev) -> None:
        """选中左树文件 → 右侧 `SyntaxTreeView` 展示该文件的 CST/AST（逐文件懒解析）。"""
        if current is None:
            return
        rel = current.data(0, self._ROLE_PATH)
        if not rel:
            self._ast_view.set_root(None)
            self._ast_file_label.setText("（选择左侧文件）")
            return
        self._show_file_ast(rel)

    def _show_file_ast(self, rel: str) -> None:
        """对选中文件做一次 tree-sitter 解析，并把 CST/AST 根喂给 `SyntaxTreeView`。"""
        ast = self._file_ast_cache.get(rel)
        if ast is None:
            abs_path = os.path.join(self._snapshot.project_dir, rel) \
                if self._snapshot and self._snapshot.project_dir else rel
            try:
                ast = open_ast_file(abs_path)
            except Exception:  # noqa: BLE001
                ast = None
            if ast is not None:
                self._file_ast_cache[rel] = ast
        self._ast_file_label.setText(rel)
        self._ast_view.set_root(ast)

    def _render_stats(self) -> None:
        # 优先用自建导入图（最新）；回退快照 graph_stats
        ig = self._import_graph
        if ig:
            node_count = len(ig)
            edge_count = sum(len(v) for v in ig.values())
            lang: dict = {}
            for f in ig:
                ext = f.rsplit(".", 1)[-1].lower() if "." in f else ""
                if ext:
                    lang[ext] = lang.get(ext, 0) + 1
            langs = "".join(f"·{k}×{v} " for k, v in sorted(lang.items())[:12])
            self._graph_stats_label.setText(
                f"导入图统计：节点 {node_count} · 边 {edge_count}" + (f" {langs}" if langs else "")
                + "（左树选文件看 CST/AST；下方为影响面）")
            return
        st = self._snapshot.graph_stats or {}
        langs = "".join(f"{k}×{n} " for k, n in st.get("lang_counts", {}).items())
        self._graph_stats_label.setText(
            f"导入图统计：节点 {st.get('node_count', 0)} · 边 {st.get('edge_count', 0)}"
            + (f" · {langs}" if langs else "")
            + "（左树选文件看 CST/AST；下方为影响面）")

    def _render_blast(self) -> None:
        b = self._snapshot.blast
        if not b:
            self._blast_view.setPlainText(
                "影响面：未指定目标文件（用 `/context-mirror <文件>` 或重新计算时指定）")
            return
        lines = [f"目标：{', '.join(b.get('targets') or [])}",
                 f"受影响：{len(b.get('affected') or [])} 个文件"]
        lines += [f"  - {a['path']} — {a.get('why')}" for a in b.get("affected") or []]
        lines.append(f"需回归测试：{len(b.get('tests_to_run') or [])} 个")
        lines += [f"  - {t}" for t in b.get("tests_to_run") or []]
        lines.append(f"风险评分：{b.get('risk_score')}/10"
                     + ("（⚠️ 高风险门禁）" if b.get("gate_exceeded") else ""))

        # 符号级影响（勾选「🔬 符号调用边」后补充）：目标文件里的符号各自影响几处调用点
        if self._symbol_graph:
            sym_lines = self._symbol_blast_summary(b.get("targets") or [])
            if sym_lines:
                lines.append("")
                lines.append("—— 符号级影响（每函数被调用次数，高于 0 即改动会波及）——")
                lines += sym_lines

        self._blast_view.setPlainText("\n".join(lines))

    def _refresh_code_graph(self) -> None:
        """把已建符号/导入图喂给「🔗 代码逻辑图」页；未建时显示占位提示。"""
        if not hasattr(self, "_code_graph_host") or not self._code_graph_host:
            return
        if self._symbol_graph is None and self._import_graph is None:
            try:
                self._code_graph_host._set_data(None, None)
            except Exception:  # noqa: BLE001
                pass
            self._code_graph_host._view.scene().clear()
            self._code_graph_host._view.scene().addText(
                "（未加载 —— 勾选「🔬 符号调用边」并点「🔄 重新加载」后显示代码逻辑图）")
            return
        try:
            self._code_graph_host._set_data(self._symbol_graph, self._import_graph)
        except Exception:  # noqa: BLE001
            pass

    def _symbol_blast_summary(self, targets: list[str]) -> list[str]:
        """目标文件内各函数/方法的调用点计数（resolved 按符号，未解析按名字）。"""
        out = []
        canon_targets = {_canon(t) for t in targets}
        for s in sorted(self._symbol_graph.symbols.values(),
                        key=lambda x: (x.file, x.line, x.name)):
            if s.file not in canon_targets or s.kind not in (
                    "function", "method", "constructor", "field", "lambda", "type"):
                continue
            callers = self._symbol_graph.callers_of(s.key)
            note = f"· {len(callers)} 处已解析调用"
            out.append(f"  {s.qualified}（{s.kind}）: {note}")
        return out[:30]

    def _finish_edit(self, permanent: bool) -> None:
        ctx = self._form.collect()
        self._snapshot.curated = ctx
        self.applied.emit(ctx, permanent)

    def _prepare_handoff(self) -> None:
        from .components.session_handoff_dialog import SessionHandoffDialog
        if not self._snapshot.session_id:
            return
        project, sid = self._snapshot.project_dir, self._snapshot.session_id
        dialog = SessionHandoffDialog(project, sid, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.handoff_requested.emit(project, sid, dialog.content())

    def _load_session_full(self) -> None:
        """按需显示有效历史，超长内容截断展示，不影响独立估算。"""
        sid = self._snapshot.session_id if self._snapshot else ""
        proj = self._snapshot.project_dir if self._snapshot else ""
        if not sid:
            self._session_text.setPlainText("（无历史会话，首次运行）")
            return
        from core.ai_module.session_handoff import read_active_session, content_text
        def load():
            rows, path, partial = read_active_session(proj, sid)
            text = "\n\n".join(f"## {r.get('type')} / {r.get('uuid', '')}\n" +
                                 content_text((r.get('message') or {}).get('content')) for r in rows)
            return sid, text[:200000], len(rows), partial or len(text) > 200000
        self._session_load_worker = run_cpu(load, self._on_session_loaded,
                                           lambda error: self._session_text.setPlainText(error))

    def _on_session_loaded(self, result):
        sid, text, count, partial = result
        if sid != self._snapshot.session_id:
            return
        self._session_text.setPlainText(("[部分历史展示]\n" if partial else "") + text)
        self._snapshot.session_full_text = text
        self._snapshot.session_message_count = count
        self._refresh_usage()  # 展示长度不参与估算，避免把展示截断误当压缩。

    def set_analysis_loading(self, on: bool) -> None:
        """「🔄 用当前状态重新计算」期间：图谱页置 loading，按钮禁用，重分析完回填。"""
        if on:
            self._analysis_status_label.setText("正在后台重算…")
            self._load_analysis_btn.setEnabled(False)
        else:
            self._load_analysis_btn.setEnabled(True)
            self._analysis_status_label.setText("")

    def set_snapshot(self, snapshot: AIContextSnapshot, defaults: dict) -> None:
        """宿主重建快照后刷新展示（保持「当前位置」语义，编辑标签用户正在编辑态不覆盖）。"""
        self._snapshot = snapshot
        self._defaults = defaults
        self._system_edit.setPlainText(snapshot.system_prompt)
        self._handoff_status.clear()
        self._session_id_label.setText(snapshot.session_id or "—")
        self._resume_label.setText(str(snapshot.resume))
        self._fork_label.setText(str(snapshot.fork_session))
        self._inherited_text.setPlainText(snapshot.inherited_context or "（无）")
        self._session_text.clear()
        self._refresh_source_label()
        # 重新填充项目结构树并渲染图谱/影响面。轻量快照（analysis_loaded=False）
        # 不跑 list_source_files / 大纲，先显示占位，用户点「加载」/「重新计算」再算。
        loaded = bool(getattr(snapshot, "analysis_loaded", False))
        self._load_hint_label.setVisible(not loaded)
        self._load_analysis_btn.setText(
            "🔄 重新加载图谱/影响面" if loaded else "⏳ 加载源码/图谱/影响面")
        self._populate_project_tree()
        # 编辑标签保持用户正在编辑的状态，不覆盖；仅在无 curated 时重预填
        self._form.set_context(snapshot.curated, defaults)
