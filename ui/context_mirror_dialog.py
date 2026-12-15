"""Context Mirror 展示对话框 —— 一次 AI 调用的**完整上下文载荷**，多标签分类展示。

八个标签展示提示词、配置、附加目录与技能、技能定义、会话续接、代码知识图谱、
Token 占用和上下文编辑。代码关系与变更影响统一由 CodeGraphBrowser 查询项目索引，
上下文窗口不再额外扫描整仓。编辑继续复用 CuratedEditorWidget。

顶栏显示 token 估算与来源（刚发送 / 当前状态）。纯 QtWidgets，零 WebEngine。
"""

from __future__ import annotations

from ui.i18n import tr
from ui.widgets.qt import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QLabel, QPlainTextEdit,
    QPushButton, QTabWidget, QWidget, QScrollArea,
)
from PyQt6.QtCore import Qt, pyqtSignal

from core.context_mirror.snapshot import AIContextSnapshot
from core.context_mirror.curated import CuratedContext
from ui.widgets.scroll_wrap import wrap_scroll
from ui.components.context_usage_widget import ContextUsageView
from ui.components.codegraph_browser import CodeGraphBrowser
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
        self.setWindowTitle(tr("🧭 Context Mirror — 本次将发送给 AI 的完整上下文"))
        # 太窄时「代码图谱」树列 / 配置表单行被挤换行、源码悬停截断 → 放宽并给最小尺寸兜底
        self.resize(1180, 840)
        self.setMinimumSize(980, 640)

        self._snapshot = snapshot
        self._defaults = defaults

        root = QVBoxLayout(self)

        # —— 顶栏：来源 + token 估算 ——
        top = QVBoxLayout()
        self._src_label = QLabel("")
        self._src_label.setStyleSheet("color: #555; font-size: 12px;")
        top.addWidget(self._src_label)

        top_row = QHBoxLayout()
        top_row.addStretch()
        self._recompute_btn = QPushButton(tr("🔄 用当前状态重新计算"))
        self._recompute_btn.setToolTip(tr("重新扫描当前项目/编辑器状态，生成新的「将发送」快照"))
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
        self._tabs.addTab(self._scroll_tab(sys_w), tr("🧠 系统提示词"))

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

        cfg_form.addRow(tr("模型"), QLabel(str(c.get("model") or "—")))
        cfg_form.addRow(tr("回退模型"), QLabel(str(c.get("fallback_model") or "—")))
        cfg_form.addRow(
            tr("上下文窗口"),
            QLabel(f"{int(c.get('context_window') or s.context_window or DEFAULT_CONTEXT_WINDOW):,} tok"))
        cfg_form.addRow(tr("工具白名单"), QLabel(tools_txt))
        cfg_form.addRow(tr("禁用工具"), QLabel(", ".join(c.get("disallowed_tools") or []) or "—"))
        cfg_form.addRow(tr("最大轮数"), QLabel(str(c.get("max_turns") or "—")))
        cfg_form.addRow(tr("权限模式"), QLabel(str(c.get("permission_mode") or "—")))
        cfg_form.addRow(tr("思考"), QLabel(str(c.get("thinking") or "—")))
        cfg_form.addRow("effort", QLabel(str(c.get("effort") or "—")))
        cfg_form.addRow(tr("思考 token"), QLabel(str(c.get("max_thinking_tokens") or "—")))
        cfg_form.addRow(tr("预算 USD"), QLabel(str(c.get("max_budget_usd") or "—")))
        cfg_form.addRow(tr("输出格式"), QLabel(str(c.get("output_format") or "stream-json")))
        cfg_form.addRow("init", QLabel(str(c.get("init") or False)))
        cfg_form.addRow("compact", QLabel(str(c.get("compact") or False)))
        cfg_form.addRow("strict", QLabel(str(c.get("strict") or False)))
        cfg_form.addRow(tr("续对话"), QLabel(str(c.get("continue_conversation") or False)))
        cfg_form.addRow("cwd", QLabel(str(c.get("cwd") or "—")))
        cfg_form.addRow("env", QLabel(str(c.get("env_vars") or "—")))
        cfg_form.addRow("MCP", QLabel("、".join(
            str(x.get("name", x)) for x in (c.get("mcp_servers") or [])) or "—"))
        cfg_form.addRow(tr("会话存储刷新"), QLabel(str(c.get("session_store_flush") or "—")))
        cfg_form.setFieldGrowthPolicy(cfg_form.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        cw.addLayout(cfg_form)
        cw.addStretch()
        self._tabs.addTab(self._scroll_tab(cfg_w), tr("⚙️ 配置"))

        # 3. 附加目录 & 技能
        dirs_w = QWidget()
        dw = QVBoxLayout(dirs_w)
        dw.setContentsMargins(8, 8, 8, 8)
        dw.addWidget(QLabel(tr("附加目录（add_dirs）：")))
        dw.addWidget(_readonly_text("\n".join(s.add_dirs) or "—", 80))
        dw.addWidget(QLabel(tr("技能：")))
        try:
            from core.ai_module.skills import get_skill_registry
            names = {x.get("name") for x in get_skill_registry().list_skills()}
        except Exception:  # noqa: BLE001
            names = set()
        skill_lines = [f"{sk} {'✅已注册' if sk in names else '⚠️未注册'}" for sk in s.skills] or ["—"]
        dw.addWidget(_readonly_text("\n".join(skill_lines), 80))
        dw.addStretch()
        self._tabs.addTab(self._scroll_tab(dirs_w), tr("📎 附加目录 & 技能"))

        # 4. 技能定义正文
        skill_w = QWidget()
        sw = QVBoxLayout(skill_w)
        sw.setContentsMargins(8, 8, 8, 8)
        sw.addWidget(QLabel(tr("【技能定义】段（由 SkillRegistry.build_prompt 生成）")))
        sw.addWidget(_readonly_text(s.skill_definition or "（未注入技能）", 420))
        self._tabs.addTab(self._scroll_tab(skill_w), tr("🧩 技能定义"))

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
            tr("resume 沿用 CLI 的有效会话历史；可能已压缩，并非转录文件全文。\n"
            "「继承结论（inherited_context）」只携带结论摘要，与 resume 续接历史是两种不同机制。"))
        sess_hint.setWordWrap(True)
        sess_hint.setStyleSheet("color: #888; font-size: 12px;")
        sw.addWidget(sess_hint)
        sw.addWidget(QLabel(tr("继承结论（inherited_context）：")))
        self._inherited_text = _readonly_text(s.inherited_context or "（无）", 160)
        sw.addWidget(self._inherited_text)
        # —— 按需加载有效历史供查看；不改变 token 估算 ——
        load_row = QHBoxLayout()
        self._load_session_btn = QPushButton(tr("⏳ 加载有效历史"))
        self._load_session_btn.setToolTip(
            tr("读取项目 .worknode/sessions 镜像 / 本地目录里的旧会话消息并展示；\n"
            "仅供查阅有效历史；展示长度不会覆盖 token 估算。"))
        self._load_session_btn.clicked.connect(self._load_session_full)
        load_row.addWidget(self._load_session_btn)
        load_row.addStretch()
        sw.addLayout(load_row)
        self._session_text = _readonly_text("", 220)
        self._session_text.setPlaceholderText(tr("点击「加载有效历史」查看该会话的历史消息"))
        sw.addWidget(self._session_text, 1)
        self._tabs.addTab(self._scroll_tab(sess_w), tr("📚 会话续接"))

        # 7. Project graph workspace: one navigation shell, no nested legacy graph tabs.
        graph2_w = QWidget()
        g2 = QVBoxLayout(graph2_w)
        g2.setContentsMargins(8, 8, 8, 8)
        self._codegraph_browser = CodeGraphBrowser(s.project_dir, graph2_w)
        g2.addWidget(self._codegraph_browser, 1)
        self._tabs.addTab(graph2_w, tr("🔗 知识图谱 / 代码逻辑图"))

        # 8. 上下文各段 token 占用（堆叠横条 + 图例；纯 QtWidgets 无 WebEngine）
        usage_w = QWidget()
        uw = QVBoxLayout(usage_w)
        uw.setContentsMargins(8, 8, 8, 8)
        hint = QLabel(tr("提示词与有效历史按文本估算，内建 MCP 按本地描述和 Schema 估算。\n"
                      "CLI/外部工具定义未知时不计入合计；上次请求输入仅作独立参考，不重复相加。\n"
                      "这些数字不是精确 tokenizer 结果或费用预测；历史可能已被 CLI 压缩，图片成本未计入。"))
        hint.setWordWrap(True)
        hint.setStyleSheet("color: #888; font-size: 12px;")
        uw.addWidget(hint)
        self._usage_view = ContextUsageView()
        self._handoff_btn = QPushButton(tr("📦 压缩交接并新建会话"))
        self._handoff_btn.clicked.connect(self._prepare_handoff)
        uw.addWidget(self._handoff_btn)
        self._handoff_status = QLabel('')
        self._handoff_status.setWordWrap(True)
        uw.addWidget(self._handoff_status)
        uw.addWidget(self._usage_view, 1)
        self._tabs.addTab(self._scroll_tab(usage_w), tr("📊 Token 占用"))

        # 8. 编辑上下文
        edit_w = QWidget()
        ew = QVBoxLayout(edit_w)
        ew.setContentsMargins(8, 8, 8, 8)
        # 说明：人工编辑并非多余 —— 改过的字段会写入 context.json 并优先于自动推导
        edit_hint = QLabel(
            tr("这里可人工增删改本次 AI 将拥有的上下文（并非纯固定——改动会**优先于自动推导**）：\n"
            "· 【本次生效(临时)】 只影响本次会话，重启丢弃\n"
            "· 【永久保存】 写入 <项目>/.worknode/context.json，AI 每次都会优先读它\n"
            "留空某字段=从源码重新推导；删空该字段=注入时不带该项。"))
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
        reset_btn = QPushButton(tr("🔄 从源重新提取"))
        reset_btn.clicked.connect(self._form.reset_from_source)
        btn_row.addWidget(reset_btn)
        temp_btn = QPushButton(tr("▶ 本次生效(临时)"))
        temp_btn.clicked.connect(lambda: self._finish_edit(False))
        btn_row.addWidget(temp_btn)
        save_btn = QPushButton(tr("💾 永久保存"))
        save_btn.setStyleSheet("background-color: #3498db; color: white; padding: 4px 12px;")
        save_btn.clicked.connect(lambda: self._finish_edit(True))
        btn_row.addWidget(save_btn)
        ew.addLayout(btn_row)
        self._tabs.addTab(edit_w, tr("✏️ 编辑上下文"))

        # 预填编辑上下文
        self._form.set_context(self._snapshot.curated, self._defaults)



    def _finish_edit(self, permanent: bool) -> None:
        ctx = self._form.collect()
        self._snapshot.curated = ctx
        self.applied.emit(ctx, permanent)

    def focus_graph(self, target=''):
        """Route a requested file into the shared graph workspace."""
        browser = self._codegraph_browser
        self._tabs.setCurrentWidget(browser.parentWidget())
        if target:
            browser._query.setText(target)
            browser._navigation.setCurrentRow(1)
            if browser._stats is not None and not browser._busy:
                browser._search()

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

    def set_snapshot(self, snapshot: AIContextSnapshot, defaults: dict) -> None:
        """宿主重建快照后刷新展示（保持「当前位置」语义，编辑标签用户正在编辑态不覆盖）。"""
        old_project = self._snapshot.project_dir if self._snapshot else ''
        self._snapshot = snapshot
        if snapshot.project_dir != old_project:
            self._codegraph_browser.set_project(snapshot.project_dir)
        self._defaults = defaults
        self._system_edit.setPlainText(snapshot.system_prompt)
        self._handoff_status.clear()
        self._session_id_label.setText(snapshot.session_id or "—")
        self._resume_label.setText(str(snapshot.resume))
        self._fork_label.setText(str(snapshot.fork_session))
        self._inherited_text.setPlainText(snapshot.inherited_context or "（无）")
        self._session_text.clear()
        self._refresh_source_label()
        self._form.set_context(snapshot.curated, defaults)
