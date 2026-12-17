"""每项目 AI 配置管理对话框。

从「开始工作」的「⚙️ AI 配置」按钮打开，编辑 `<项目>/.worknode/settings.yaml`。
顶部 = 连接状态 + 预设管理 + 应用/重启会话/导出；主体 = 左侧导航 + 右侧详情
（概览/工具/权限/技能/项目配置/预定义工作流/附加目录/提示词/扩展工具/MCP/模型/环境/会话/高级 14 页）。

「附加目录」页列出【默认目录】（技能库/知识库，来自设置）+ 用户手动添加目录，
每项带勾选框——勾选 = 加入上下文（注入 SDK add_dirs），取消勾选 = 不加入（与当前工作目录 cwd 区分）。

页面按需创建；预定义工作流的 WebEngine 画布仅在可见时加载，验证可注入替身。
"""

from __future__ import annotations

from ui.i18n import tr
import json
import os
from copy import deepcopy

from PyQt6.QtCore import QEvent, Qt, QTimer, pyqtSignal, QSize
from PyQt6.QtGui import QKeySequence, QShortcut
from ui.widgets.combo_box import ChoiceBox
from ui.widgets.qt import (
    QApplication,
    QCheckBox,
    QDialog,
    QDoubleSpinBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QInputDialog,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSpinBox,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QToolButton,
    QVBoxLayout,
    QWidget,
    QGridLayout,
    QFormLayout,
    QGroupBox,
    QMenu,
    QStyle,
)

import core.ai_module.ai_config as ai_config
from core.ai_module.ai_config import AIProjectConfig
from core.ai_module.constants import ALL_BUILTIN_TOOLS, DEFAULT_AUTO_HANDOFF_TOKENS
from ui.widgets.list_style import configure_navigation_list
from ui.widgets.menu_icons import menu_icon
from ui.widgets.scroll_wrap import wrap_scroll

# 工具页候选 = Claude 自带工具全集（docs/claude-agent-sdk使用.md 工具参考章节）。
# 含默认白名单的 Bash(git:/npm:/pip:/python:) 作用域变体，勾选后同样写入
# allowed_tools，保证 run_ai 的 Bash 前缀不丢。
_NAME_TOOLS = tuple(ALL_BUILTIN_TOOLS)
_PERMISSION_MODES = [
    ("acceptEdits", "acceptEdits：自动接受编辑"),
    ("bypassPermissions", "bypassPermissions：全部自动放行"),
    ("acceptAll", "acceptAll：接受全部"),
    ("rejectAll", "rejectAll：全部拒绝"),
    ("default", "default：按需确认"),
    ("dontAsk", "dontAsk：不询问（受沙箱限制）"),
    ("plan", "plan：只读分析"),
]
_PRESET_NAMES = ("claude_code", "claude_think", "claude_write", "claude_vision")


def _tool_catalog(cfg: AIProjectConfig) -> list[str]:
    # 全集 + 当前配置里的所有工具（保证旧配置候选项可见）
    seen: list[str] = []
    for t in [_NAME_TOOLS, cfg.allowed_tools, cfg.disallowed_tools]:
        for s in t:
            if s and s not in seen:
                seen.append(s)
    return seen


class McpPromptBox(QWidget):
    """单个内建 MCP 的可折叠提示词编辑框（AI 配置 → MCP 页）。

    - 头部按钮折叠/展开（默认收起，页面保持紧凑）；「恢复默认」把文本重置为软件默认。
    - 编辑框初始内容 = 生效文本（每项目覆写优先，否则 ``config/mcp_prompt_defaults.yaml``
      默认）；**只存与默认不同的项**（``_collect_all`` 过滤），yaml 里不堆默认值。
    """

    def __init__(self, name: str, label: str, applies: str, default_text: str, parent=None):
        super().__init__(parent)
        self.name = name
        self._label = label
        self.default_text = (default_text or "").strip()

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(4)

        top = QHBoxLayout()
        self.toggle = QPushButton(f"▸ {label}")
        self.toggle.setCheckable(True)
        self.toggle.setToolTip(tr("点击展开/收起提示词编辑框"))
        self.toggle.clicked.connect(self._on_toggle)
        top.addWidget(self.toggle)
        self.reset_btn = QPushButton(tr("恢复默认"))
        self.reset_btn.setToolTip(tr("清除本项目的覆写，回到软件默认提示词（config/mcp_prompt_defaults.yaml）"))
        self.reset_btn.clicked.connect(self._on_reset)
        top.addWidget(self.reset_btn)
        top.addStretch(1)
        lay.addLayout(top)

        self.hint = QLabel(applies)
        self.hint.setWordWrap(True)
        self.hint.setStyleSheet("color: gray;")
        lay.addWidget(self.hint)

        self.edit = QPlainTextEdit()
        self.edit.setPlainText(self.default_text)
        self.edit.setMinimumHeight(160)
        self.edit.setVisible(False)  # 默认收起
        lay.addWidget(self.edit)

    def _on_toggle(self, checked: bool) -> None:
        self.toggle.setText(f"{'▾' if checked else '▸'} {self._label}")
        self.edit.setVisible(checked)

    def _on_reset(self) -> None:
        self.edit.setPlainText(self.default_text)

    def text(self) -> str:
        """编辑框文本（去首尾空白）。"""
        return self.edit.toPlainText().strip()

    def set_text(self, t: str) -> None:
        self.edit.setPlainText(t or "")

    def is_customized(self) -> bool:
        """是否与软件默认不同（不同才需要存为项目覆写）。"""
        return bool(self.text()) and self.text() != self.default_text


class AIConfigDialog(QDialog):
    """编辑当前项目的 AI 配置（settings.yaml）。"""

    # 用户在对话框里点「重启会话」时发出，start_work 借此停掉当前 AI 会话并清 session_id。
    restart_session_requested = pyqtSignal()
    project_schedule_changed = pyqtSignal()

    def __init__(self, project_dir: str, parent=None, initial_page: str = "",
                 workflow_preview_factory=None, mcp_test_factory=None, workflow_canvas_factory=None):
        """
        Args:
            initial_page: 打开时直接跳到的导航页名（如 ``"技能"`` / ``"附加目录"``）；
                空串 = 默认停在「概览」。未知页名静默忽略（停在概览）。
        """
        super().__init__(parent)
        self._project_dir = project_dir
        self._config: AIProjectConfig = ai_config.load_config(project_dir)
        self._baseline: dict = ai_config.to_dict(self._config)
        self._schedule_workflow = self._config.project_context.get('workflow', '')
        # 技能库路径（settings.json 的 skill_path），技能页据它列全部技能
        from config.settings import load_settings
        self._skill_path = getattr(load_settings(), "skill_path", "")
        self._dirty = False
        self._show_secret = False
        self._loading = False
        self._endpoint = ""
        self._last_status = ("gray", "未检测", "")
        self._workflow_canvas_factory = workflow_canvas_factory
        self._mcp_test_factory = mcp_test_factory
        self._sync_buttons = {}
        self._sync_labels = {}
        from ui.components.ai_config_changes import AIConfigChanges
        self._changes = AIConfigChanges(self)
        from ui.components.ai_config_services import AIConfigServices
        self._services = AIConfigServices(self)

        self.setWindowTitle(f"{tr('AI 配置')} — {os.path.basename(project_dir)}")
        self.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint)
        self.resize((parent or self).screen().availableSize() * 0.9)

        self._build_ui()
        self._load_pages()
        self._changes.checkpoint()
        self.nav.setCurrentRow(0)
        # 跳页放在 _load_pages 之后：_load_pages 有 _loading 保护，不会把跳页当成用户改动置脏
        if initial_page:
            row = self._nav_row(initial_page)
            if row >= 0:
                self.nav.setCurrentRow(row)
        self._update_dirty_label()
        self._start_ping_timer()

    # ============================================================
    # UI 骨架
    # ============================================================

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        top = self._services.build_selector(root)
        self.fullscreen_button = QToolButton()
        self.fullscreen_button.clicked.connect(self._toggle_fullscreen)
        top.addWidget(self.fullscreen_button)
        QShortcut(QKeySequence('F11'), self, self._toggle_fullscreen)
        self._sync_fullscreen_button()

        # ——— 顶部 header ———
        header = QHBoxLayout()
        self.status_dot = QLabel("●")
        self.status_dot.setToolTip(tr("连接状态"))
        header.addWidget(self.status_dot)
        self.status_label = QLabel(tr("连接状态: 检测中…"))
        header.addWidget(self.status_label)
        header.addSpacing(16)

        header.addWidget(QLabel(tr("预设:")))
        self.preset_combo = ChoiceBox()
        self.preset_combo.addItems(_PRESET_NAMES)
        header.addWidget(self.preset_combo)

        preset_btn = QToolButton()
        self.preset_btn = preset_btn
        preset_btn.setText(tr("预设 ▾"))
        menu = QMenu(preset_btn)
        menu.addAction(tr("载入选中"), self._on_preset_load)
        menu.addAction(tr("存为…"), self._on_preset_save)
        menu.addAction(tr("导入…"), self._on_preset_import)
        menu.addAction(tr("导出…"), self._on_preset_export)
        preset_btn.setMenu(menu)
        header.addWidget(preset_btn)

        header.addStretch()

        self.dirty_label = QLabel("●")
        self.dirty_label.setToolTip(tr("有未保存更改"))
        policy = self.dirty_label.sizePolicy()
        policy.setRetainSizeWhenHidden(True)
        self.dirty_label.setSizePolicy(policy)
        self.dirty_label.setVisible(False)
        header.addWidget(self.dirty_label)

        apply_btn = QPushButton(tr("应用更改"))
        apply_btn.clicked.connect(self._on_apply)
        header.addWidget(apply_btn)
        restart_btn = QPushButton(tr("重启项目会话"))
        restart_btn.setToolTip(tr('停止本项目的 AI 调用，重置各 AI 服务的主会话；历史记录保留。'))
        restart_btn.clicked.connect(self._on_restart_session)
        header.addWidget(restart_btn)
        export_btn = QPushButton(tr("导出配置"))
        export_btn.clicked.connect(self._on_export)
        header.addWidget(export_btn)
        root.addLayout(header)

        # ——— 主体：左导航 + 右详情 ———
        body = QHBoxLayout()
        self.nav = QListWidget()
        self.nav.setObjectName("aiConfigNav")
        body.addWidget(self.nav)

        self.stack = QStackedWidget()
        self._pages: dict[str, QWidget] = {}
        self._build_overview_page()
        self._build_tools_page()
        self._build_permission_page()
        self._build_skill_page()
        self._build_spec_page()
        self._build_predefined_page()
        self._build_add_dirs_page()
        self._build_prompt_page()
        self._build_extensions_page()
        self._build_mcp_page()
        self._build_model_page()
        self._build_env_page()
        self._build_session_page()
        self._build_advanced_page()
        # 每个详情页包进垂直滚动区（过小出滚动条，控件高度不变形）；
        # 页面加入 stack 的顺序必须与 nav 行序一致（stack.setCurrentIndex 用行号）
        for k, v in list(self._pages.items()):
            self.nav.addItem(tr(k))
            v = self._with_parent_sync(k, v)
            self._pages[k] = self._finalize_page(v)
            self.stack.addWidget(self._pages[k])
        configure_navigation_list(self.nav)
        width = max(self.nav.fontMetrics().horizontalAdvance(tr(key)) for key in self._pages)
        self.nav.setFixedWidth(max(142, width + 40))
        self.nav.currentRowChanged.connect(self._on_nav_changed)
        body.addWidget(self.stack, 1)
        root.addLayout(body, 1)

    def _toggle_fullscreen(self):
        # Preserve the maximized flag when returning from full screen.
        self.setWindowState(self.windowState() ^ Qt.WindowState.WindowFullScreen)

    def _sync_fullscreen_button(self):
        full = self.isFullScreen()
        title = tr('退出全屏') if full else tr('全屏')
        self.fullscreen_button.setIcon(menu_icon('restore' if full else 'expand'))
        self.fullscreen_button.setToolTip(f'{title} (F11)')
        self.fullscreen_button.setAccessibleName(title)

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.Type.WindowStateChange:
            self._sync_fullscreen_button()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape and self.isFullScreen():
            self._toggle_fullscreen()
            return
        super().keyPressEvent(event)

    def _on_nav_changed(self, row: int) -> None:
        previous = self.stack.currentIndex()
        if row < 0:
            return
        if row != previous and not self._loading and not self._confirm_config_changes('切换配置页面'):
            blocked = self.nav.blockSignals(True)
            self.nav.setCurrentRow(previous)
            self.nav.blockSignals(blocked)
            return
        self.stack.setCurrentIndex(row)
        if not self._loading and row == self._nav_row('模型'):
            self._services.refresh_models()

    def _finalize_page(self, content: QWidget) -> QWidget:
        """把详情页包进垂直滚动区：窗口过小出垂直滚动条，控件高度不被压扁变形。"""
        return wrap_scroll(content)

    def _with_parent_sync(self, page, content):
        from core.project.ai_config_sync import PAGE_FIELDS
        from core.project.config_inheritance import find_parent_project
        if page not in PAGE_FIELDS:
            return content
        try:
            parent = find_parent_project(self._project_dir)
            parent_error = ''
        except ValueError as error:
            parent, parent_error = None, str(error)
        available = parent is not None and (parent / '.worknode').is_dir()
        wrapper = QWidget()
        layout = QVBoxLayout(wrapper)
        layout.setContentsMargins(0, 0, 0, 0)
        row = QHBoxLayout()
        label = QLabel('父项目：' + str(parent) + '\n仅替换本页，检查后点击“应用更改”保存。' if parent else tr('未找到父项目（上级目录中没有 .worknode）'))
        if parent is not None and not available:
            label.setText('父项目不可用：' + str(parent) + '\n保留当前子项目配置，暂不能同步。')
        elif parent_error:
            label.setText(parent_error)
        label.setWordWrap(True)
        label.setTextFormat(Qt.TextFormat.PlainText)
        button = QPushButton(tr('从父项目同步'))
        button.setObjectName('syncParentConfig_' + page)
        button.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_BrowserReload))
        button.setAutoDefault(False)
        button.setEnabled(available)
        button.setProperty('parentAvailable', available)
        button.setToolTip(f'用父项目的“{page}”配置替换本页；其他页面不受影响。\n检查后点击“应用更改”保存。')
        button.clicked.connect(lambda checked=False, name=page: self._sync_parent_page(name))
        row.addWidget(label, 1)
        row.addWidget(button)
        layout.addLayout(row)
        layout.addWidget(content, 1)
        self._sync_buttons[page] = button
        self._sync_labels[page] = label
        return wrapper

    def _sync_parent_page(self, page):
        if page == '项目规格':
            page = '项目配置'
        from core.project.ai_config_sync import read_parent_section
        try:
            parent, values = read_parent_section(self._project_dir, page, self._services.provider)
        except Exception as error:
            self._sync_labels[page].setText('同步失败：' + str(error))
            return
        previous = deepcopy(self._config)
        was_loading = self._loading
        self._loading = True
        try:
            draft = self._services.current_config(self._config)
            for field, value in values.items():
                setattr(draft, field, value)
            from core.ai_module.service_profiles import store_service_config
            self._config = store_service_config(self._config, draft, self._services.provider)
            self._load_pages_inner(page)
        except Exception as error:
            self._config = previous
            self._sync_labels[page].setText('同步失败：' + str(error))
            return
        finally:
            self._loading = was_loading
        defaults_hint = '父项目未保存 AI 配置，使用默认值。' if not (parent / '.worknode/settings.yaml').is_file() else ''
        self._sync_labels[page].setText(f'父项目：{parent}\n已同步“{page}”，仅替换本页，待应用保存。' + defaults_hint)
        self._mark_dirty()

    # ——— 概览 ———
    def _build_overview_page(self) -> None:
        w = QWidget()
        lay = QVBoxLayout(w)
        form = QFormLayout()
        self.ov_session = QLabel()
        self.ov_cwd = QLabel(self._project_dir or "(未绑定项目)")
        self.ov_cli = QLabel(tr("由 claude-agent-sdk 自动探查"))
        self.ov_resume = QLabel()
        self.ov_preset = QLabel()
        form.addRow("session_id:", self.ov_session)
        form.addRow("cwd:", self.ov_cwd)
        form.addRow("cli_path:", self.ov_cli)
        form.addRow("resume:", self.ov_resume)
        form.addRow(tr("当前预设:"), self.ov_preset)
        self._services.build_codex_options(form)
        lay.addLayout(form)
        lay.addStretch()
        self._pages["概览"] = w

    # ——— 工具 ———
    def _build_tools_page(self) -> None:
        w = QWidget()
        lay = QVBoxLayout(w)

        lay.addWidget(QLabel(tr("项目允许的工具（来自 Claude 工具全集）")))
        hint = QLabel(tr("勾选 = 自动放行；未勾选 = AI 仍可调用该工具，但需你确认（拒绝请到「权限」页加规则）。"))
        hint.setWordWrap(True)
        hint.setStyleSheet("color: gray;")
        lay.addWidget(hint)

        self.tool_search = QLineEdit()
        self.tool_search.setPlaceholderText(tr("搜索工具名…"))
        self.tool_search.setClearButtonEnabled(True)
        self.tool_search.textChanged.connect(self._on_tool_search)
        lay.addWidget(self.tool_search)

        self.tool_allowed = QListWidget()
        self.tool_allowed.setAlternatingRowColors(True)
        lay.addWidget(self.tool_allowed, 1)
        # 权威勾选集：搜索过滤会临时隐藏列表项，itemChanged 仍会更新这个集合，
        # 保证「当前勾选了哪些工具」不因过滤而丢失（过滤只影响显示）。
        self._tool_checked: set[str] = set()
        self.tool_allowed.itemChanged.connect(self._on_tool_item_changed)

        custom_bar = QHBoxLayout()
        custom_bar.addWidget(QLabel(tr("自定义工具（python 插件 / MCP 服务）：")))
        custom_btn = QPushButton(tr("管理自定义工具…"))
        custom_btn.setToolTip(tr("python 插件即 type=sdk 的 MCP 服务器，交由右侧「MCP」页管理"))
        custom_btn.clicked.connect(lambda: self.nav.setCurrentRow(self._nav_row("MCP")))
        custom_bar.addWidget(custom_btn)
        custom_bar.addStretch()
        lay.addLayout(custom_bar)

        self._hook_dirty(self.tool_allowed)
        self._pages["工具"] = w

    def _nav_row(self, label: str) -> int:
        """按标签找导航行号（nav 行序 = 页面加入 stack 的顺序）。"""
        # Compatibility for old right-click entry points and deep links.
        if label == '预定义任务':
            label = '预定义工作流'
        if label == '项目规格':
            label = '项目配置'
        return list(self._pages).index(label) if label in self._pages else 0

    def _on_tool_item_changed(self, item) -> None:
        """用户切换工具页勾选：即时更新权威勾选集（加载/过滤期间由 _loading 守卫跳过）。"""
        if self._loading:
            return
        if item is None or not item.text():
            return
        if item.checkState() == Qt.CheckState.Checked:
            self._tool_checked.add(item.text())
        else:
            self._tool_checked.discard(item.text())

    def _on_tool_search(self, text: str) -> None:
        """按关键字过滤工具页列表；只过滤显示，权威勾选集不变。"""
        was_loading = self._loading  # 保留外层加载状态的标记（否则会把外层守卫也清掉）
        self._loading = True
        try:
            t = text.strip().lower()
            visible = [x for x in _tool_catalog(self._config)
                       if not t or t in x.lower()]
            self._fill_checklist(self.tool_allowed, visible, list(self._tool_checked))
        finally:
            self._loading = was_loading

    # ——— 权限 ———
    def _build_permission_page(self) -> None:
        w = QWidget()
        lay = QVBoxLayout(w)
        form = QFormLayout()
        self.permission_mode = ChoiceBox()
        for val, label in _PERMISSION_MODES:
            self.permission_mode.addItem(label, val)
        form.addRow(tr("权限模式:"), self.permission_mode)
        self.permission_prompt_tool = QLineEdit()
        form.addRow(tr("权限提示工具名:"), self.permission_prompt_tool)
        lay.addLayout(form)

        lay.addWidget(QLabel(tr("拒绝规则（disallowed_tools，每行一条）:")))
        tip = QLabel(tr("作用域规则如 Bash(rm *) 会在所有权限模式下拒绝该匹配调用；"
                     "裸名称如 WebSearch 会把该工具从模型上下文中整个移除（AI 无法使用）。"))
        tip.setWordWrap(True)
        tip.setStyleSheet("color: gray;")
        lay.addWidget(tip)
        self.perm_deny = QPlainTextEdit()
        self.perm_deny.setPlaceholderText("Bash(rm *)\nWebSearch")
        lay.addWidget(self.perm_deny, 1)

        for ctrl in [self.permission_mode, self.permission_prompt_tool, self.perm_deny]:
            self._hook_dirty(ctrl)
        self._pages["权限"] = w

    # ——— 技能 ———
    def _build_skill_page(self) -> None:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.addWidget(QLabel(tr("本项目使用的技能（勾选 = AI 调用时注入技能模板）")))
        tip = QLabel(tr("第一行 = 技能名（勾选控制注入）；第二行 = 技能注释，默认取 SKILL.md 简述，"
                     "可直接修改，保存后 AI 注入时用你改后的注释。\n"
                     "来源：设置里的技能库路径（settings.skill_path）。"))
        tip.setWordWrap(True)
        tip.setStyleSheet("color: gray;")
        lay.addWidget(tip)
        # archify 状态行（run_cpu 后台回填三态：✅就绪 / ⚠️Node 缺或过旧 / ℹ️未装附
        # 安装命令）——只检测提示，绝不自动安装（用户拍板：archify 全局安装自理）。
        self._archify_label = QLabel(tr("archify 交互图技能：检测中…"))
        self._archify_label.setObjectName("mutedText")
        self._archify_label.setWordWrap(True)
        lay.addWidget(self._archify_label)
        self._archify_worker = None  # 持 run_cpu 引用防 GC（对齐 _ping 样板）
        self.skill_list = QListWidget()
        self.skill_context_mode = ChoiceBox()
        self.skill_context_mode.addItem(tr("按需加载（仅注入技能说明与文件路径）"), "on_demand")
        self.skill_context_mode.addItem(tr("完整注入（每次发送全部所选技能）"), "full")
        lay.addWidget(self.skill_context_mode)
        self._hook_dirty(self.skill_context_mode)
        self.skill_list.setObjectName("aiConfigSkills")
        # 行内控件自行管理留白，避免全局 item padding 再挤占输入框空间。
        self.skill_list.setStyleSheet("QListWidget#aiConfigSkills::item { padding: 0px; }")
        self.skill_list.setSpacing(4)
        self.skill_list.setAlternatingRowColors(True)
        self.skill_list.setToolTip(tr("勾选 = AI 调用时注入该技能模板；第二行注释可编辑"))
        lay.addWidget(self.skill_list, 1)
        # 技能名 → 行内注释编辑框 / 勾选框（setItemWidget 后项自身勾选被覆盖，故用行内控件）
        self._skill_desc_edits: dict[str, QLineEdit] = {}
        self._skill_checks: dict[str, QCheckBox] = {}
        self._hook_dirty(self.skill_list)
        self._pages["技能"] = w

    # ——— 项目规格 ———
    def _build_spec_page(self) -> None:
        from ui.components.project_context_panel import ProjectContextPanel
        self.project_panel = ProjectContextPanel(self._project_dir, workflow_canvas_factory=self._workflow_canvas_factory)
        self.spec_text = self.project_panel.documents['ai_spec']['text']
        self.spec_count = self.project_panel.documents['ai_spec']['count']
        self.project_panel.changed.connect(self._mark_dirty)
        self.project_panel.generate_requested.connect(self._generate_project_defaults)
        self._pages['项目配置'] = self.project_panel

    def _generate_project_defaults(self):
        from ui.components.project_defaults_dialog import ProjectDefaultsDialog
        from core.specifications.project_defaults import merge_defaults, scan_revision
        try:
            draft = self._collect_all()
            expected = scan_revision(self._project_dir)
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, tr('无法生成项目配置'), str(error))
            return
        dialog = ProjectDefaultsDialog(self._project_dir, draft, self, provider=self._services.provider)
        try:
            if not dialog.exec():
                return
            if scan_revision(self._project_dir) != expected:
                raise ValueError('扫描期间项目配置已变化，未应用生成结果；请重新打开配置后扫描')
            config, updated, preserved = merge_defaults(draft, dialog.generated)
            self._config.project_context_defaults = config.project_context_defaults
            self.project_panel.load(config)
            self.project_panel.status.show()
            self.project_panel.status.setText(f'已生成 {len(updated)} 项默认配置，保留 {len(preserved)} 项用户配置。可修改后保存。')
            self._mark_dirty()
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, tr('生成结果未应用'), str(error))
        finally:
            dialog.deleteLater()

    def _build_predefined_page(self) -> None:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(8, 8, 8, 8)
        self.predefined_text = QPlainTextEdit()
        self.predefined_text.setPlaceholderText(
            tr('统一管理单次（flowchart）与循环（loop）工作流。\n'
            '通过“新建工作流”选择执行方式，或在这里粘贴完整围栏。'))
        from ui.components.predefined_workflows import PredefinedWorkflowsList
        self.workflow_list = PredefinedWorkflowsList(
            self.predefined_text.toPlainText, self.predefined_text.setPlainText, self,
            source_editor=self.predefined_text, canvas_factory=self._workflow_canvas_factory,
            project_name=self.project_panel.workflow.workflow_name)
        self.finished.connect(self.workflow_list.shutdown)
        self.workflow_list.changed.connect(self._mark_dirty)
        layout.addWidget(self.workflow_list, 1)
        self.predefined_text.textChanged.connect(self._on_workflows_changed)
        self._pages['预定义工作流'] = page

    def _on_workflows_changed(self) -> None:
        self._mark_dirty()
        self.workflow_list.refresh()

    # ——— 附加目录 ———
    def _build_add_dirs_page(self) -> None:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.addWidget(QLabel(tr("附加目录（AI 除当前工作目录外可额外访问的文件夹，经 SDK add_dirs 注入）：")))
        tip = QLabel(tr("除当前工作目录（cwd）外，这里勾选的目录 AI 也能读取与执行。"
                     "默认列出 技能库 / 知识库（来自设置），勾选 = 加入上下文；经验库仅供本地插件使用。"
                     "取消勾选 = 不加入。也可在下方手动添加其它目录——越少越省上下文。"))
        tip.setWordWrap(True)
        tip.setStyleSheet("color: gray;")
        lay.addWidget(tip)

        self.add_dirs_list = QListWidget()
        self.add_dirs_list.setAlternatingRowColors(True)
        self.add_dirs_list.setToolTip(tr("勾选 = 加入上下文；未勾选 = 不加入。含设置里的默认目录 + 手动添加目录"))
        lay.addWidget(self.add_dirs_list, 1)
        # 每个项元数据：UserRole = (kind, path)，kind 为 "default-knowledge_path" 等 或 "user"。
        # 勾选状态驱动 collect：默认目录未勾选 → default_dirs_disabled；用户目录仅勾选时入 cfg.add_dirs。
        self._hook_dirty(self.add_dirs_list)

        bar = QHBoxLayout()
        add_btn = QPushButton(tr("添加目录…"))
        add_btn.setToolTip(tr("选择额外的目录让 AI 可以访问"))
        add_btn.clicked.connect(self._add_dir_browse)
        bar.addWidget(add_btn)
        del_btn = QPushButton(tr("删除选中"))
        del_btn.clicked.connect(self._add_dir_remove)
        bar.addWidget(del_btn)
        bar.addStretch()
        lay.addLayout(bar)

        lay.addWidget(QLabel(tr("注释：")))
        self.add_dirs_note_edit = QLineEdit()
        self.add_dirs_note_edit.setPlaceholderText(tr("这组附加目录的用途说明（随配置保存）"))
        lay.addWidget(self.add_dirs_note_edit)

        self._hook_dirty(self.add_dirs_note_edit)
        self._pages["附加目录"] = w

    def _add_dir_path(self, path: str) -> None:
        """加一个用户自定义附加目录（默认勾选=加入上下文），供「浏览选择」与测试直接调用。"""
        path = (path or "").strip()
        if not path:
            return
        # 去重：按 UserRole 存储的路径（而非显示文本）
        for i in range(self.add_dirs_list.count()):
            meta = self.add_dirs_list.item(i).data(Qt.ItemDataRole.UserRole)
            if meta and meta[1] == path:
                return
        item = QListWidgetItem(path)
        item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
        item.setCheckState(Qt.CheckState.Checked)
        item.setData(Qt.ItemDataRole.UserRole, ("user", path))
        self.add_dirs_list.addItem(item)
        self._mark_dirty()

    def _add_dir_browse(self) -> None:
        path = QFileDialog.getExistingDirectory(self, tr("选择附加目录"))
        if path:
            self._add_dir_path(path)

    def _add_dir_remove(self) -> None:
        row = self.add_dirs_list.currentRow()
        if row >= 0:
            self.add_dirs_list.takeItem(row)
            self._mark_dirty()

    # ——— 提示词 ———
    def _build_prompt_page(self) -> None:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.addWidget(QLabel(tr("提示词预设:")))
        self.prompt_preset = ChoiceBox()
        self.prompt_preset.addItems(_PRESET_NAMES)
        lay.addWidget(self.prompt_preset)
        self.prompt_preset.currentTextChanged.connect(self._on_prompt_preset_changed)

        self.preset_preview = QPlainTextEdit()
        self.preset_preview.setReadOnly(True)
        self.preset_preview.setMaximumHeight(120)
        lay.addWidget(QLabel(tr("预设效果预览:")))
        lay.addWidget(self.preset_preview)

        lay.addWidget(QLabel(tr("追加内容（Markdown，会拼到 AI 系统提示词末尾）:")))
        self.prompt_append = QPlainTextEdit()
        lay.addWidget(self.prompt_append, 1)
        self.prompt_count = QLabel(tr("0 字符"))
        lay.addWidget(self.prompt_count)
        reset_btn = QPushButton(tr("恢复默认（清空追加）"))
        reset_btn.clicked.connect(lambda: self.prompt_append.clear())
        lay.addWidget(reset_btn)
        self.prompt_append.textChanged.connect(self._on_prompt_append_changed)
        self._hook_dirty(self.prompt_preset)
        self._hook_dirty(self.prompt_append)
        self._pages["提示词"] = w

    def _on_prompt_preset_changed(self) -> None:
        self._render_preset_preview()

    def _on_prompt_append_changed(self) -> None:
        self.prompt_count.setText(tr('{n} 字符').format(n=len(self.prompt_append.toPlainText())))
        self._mark_dirty()

    def _render_preset_preview(self) -> None:
        name = self.prompt_preset.currentText()
        preset = ai_config.load_presets().get(name, {})
        self.preset_preview.setPlainText(json.dumps(preset, ensure_ascii=False, indent=2) if preset else "(内置预设无额外字段)")

    # ——— Optional extension packages ———
    def _build_extensions_page(self) -> None:
        w = QWidget()
        layout = QVBoxLayout(w)
        from .components.ai_extensions import AIExtensions
        self._extensions = AIExtensions(self, layout)
        if not self._extensions.panels:
            from core.ai_module.extensions import package_directory
            note = QLabel('尚未发现扩展工具。可在「插件设计」开发或安装 AI 工具插件；现有 MCP 包目录：' + str(package_directory()))
            note.setWordWrap(True)
            layout.addWidget(note)
        layout.addStretch()
        self._pages['扩展工具'] = w

    # ——— MCP ———
    def _build_mcp_page(self) -> None:
        w = QWidget()
        lay = QVBoxLayout(w)
        from .components.mcp_servers import McpServersPanel
        from .components.collapsible_section import CollapsibleSection
        self.mcp_servers_panel = McpServersPanel(self)
        self.mcp_servers_panel.changed.connect(self._mark_dirty)
        self.mcp_servers_panel.test_requested.connect(lambda row:self._open_mcp_tester('',external_row=row))
        lay.addWidget(self.mcp_servers_panel)
        hypium_box = QGroupBox()
        hb = QVBoxLayout(hypium_box)
        hb.setSpacing(8)
        self._builtin_mcp_checks = {}
        self._builtin_mcp_test_buttons = {}
        entries = [
            ('agentmemory', 'agent_memory_enable', 'enable_agent_memory', '项目记忆（agentmemory）', '记住本项目以往会话的工具操作、决定和结论，新会话自动带入近期记录，运行过程自动记录；按项目隔离、只存本机。需要 Node.js 20+，首次启用时自动安装组件'),
            ('codegraph-mcp', 'code_analysis_enable', 'enable_code_analysis', '代码知识图谱（开发阶段，默认关闭）', '按项目手动启用；符号、调用链、继承和变更影响；在上下文图谱页查看覆盖和验证'),
            ('hypium', 'hypium_enable', 'enable_hypium', '鸿蒙设备测试', '需要本机 hypium / hdc；按用例操作和截图验收'),
            ('harmony_docs', 'harmony_docs_enable', 'enable_harmony_docs', '鸿蒙接口与资料', '查询已安装 SDK 声明和版本；按需检索/读取官方资料，不接入 CodeGenie 私有账号'),
            ('user', 'user_tool_enable', 'enable_user_tool', '非阻塞确认', '登记待确认卡片，用户稍后处理'),
            ('worknode', 'ask_user_enable', 'enable_ask_user', '交互提问', '向用户提问并等待答复'),
            ('ai_actions', 'actions_enable', 'enable_actions', '宿主动作', '有已注册动作时挂载'),
            ('context_history', 'history_enable', 'enable_history', '历史检索', '存在本地交接归档时挂载，按需补查证据'),
        ]
        for name, attr, field, title, description in entries:
            row = QHBoxLayout()
            check = QCheckBox(tr('启用'))
            check.setMinimumSize(92, 32)
            check.setStyleSheet('QCheckBox { padding: 4px; spacing: 8px; } QCheckBox::indicator { width: 18px; height: 18px; border: 1px solid #818898; border-radius: 3px; } QCheckBox::indicator:checked { background-color: #6258dd; border-color: #6258dd; }')
            check.toggled.connect(lambda enabled, widget=check: widget.setText(tr('已启用') if enabled else tr('已关闭')))
            setattr(self, attr, check)
            self._builtin_mcp_checks[field] = check
            row.addWidget(check)
            text = QLabel(f'{title}  ·  {name}\n{description}')
            text.setWordWrap(True)
            row.addWidget(text, 1)
            test = QPushButton(tr('MCP测试'))
            test.setAutoDefault(False)
            test.clicked.connect(lambda _=False, name=name, field=field: self._open_mcp_tester(name, builtin_field=field))
            self._builtin_mcp_test_buttons[name] = test
            row.addWidget(test)
            hb.addLayout(row)
            self._hook_dirty(check)
        info = QLabel(tr('所有内建服务均按需公开工具定义，无需重复添加。'))
        info.setWordWrap(True)
        hb.addWidget(info)
        # 项目记忆服务的状态：没就绪时这里写明原因（缺 Node.js / 组件安装失败 / 还在启动）
        self.memory_status = QLabel()
        self.memory_status.setWordWrap(True)
        self.memory_status.setObjectName('agentMemoryStatus')
        memory_check = QPushButton(tr('检查记忆服务'))
        memory_check.setAutoDefault(False)
        memory_check.clicked.connect(self._refresh_memory_status)
        memory_row = QHBoxLayout()
        memory_row.addWidget(self.memory_status, 1)
        memory_row.addWidget(memory_check)
        hb.addLayout(memory_row)
        self._refresh_memory_status()
        lay.addWidget(CollapsibleSection(f'内建 MCP · {len(entries)} 项',hypium_box))
        lay.addSpacing(8)

        # 内建 MCP 工具提示词：每个 MCP 一个可折叠编辑框（默认值来自软件配置文件，
        # 编辑即按项目覆写 settings.yaml 的 mcp_prompts——默认提示词不写死在代码里）
        prompt_box = QGroupBox()
        pb = QVBoxLayout(prompt_box)
        pinfo = QLabel(
            tr("内建 MCP 按需加载：完整工具描述和使用注意事项在查询具体工具时返回，"
            "不会全量注入初始系统提示词。\n"
            "默认值在 config/mcp_prompt_defaults.yaml；此处编辑即按项目覆写"
            "（只保存与默认不同的项），「恢复默认」清除覆写。")
        )
        pinfo.setWordWrap(True)
        pinfo.setStyleSheet("color: gray;")
        pb.addWidget(pinfo)
        self.mcp_prompt_boxes: dict[str, McpPromptBox] = {}
        for name, entry in ai_config.load_mcp_prompt_defaults().items():
            box = McpPromptBox(name, entry["label"], entry["applies"], entry["prompt"])
            self.mcp_prompt_boxes[name] = box
            pb.addWidget(box)
            self._hook_dirty(box.edit)
        lay.addWidget(CollapsibleSection(tr('内建 MCP 使用说明与提示词'),prompt_box))
        lay.addSpacing(8)

        lay.addStretch()
        self._hook_dirty(self.hypium_enable)
        self._hook_dirty(self.user_tool_enable)
        self._hook_dirty(self.code_analysis_enable)
        self._pages["MCP"] = w

    def _refresh_memory_status(self) -> None:
        """项目记忆服务（agentmemory）此刻的状态；只读进程内的状态，不发起网络请求。"""
        try:
            from core.ai_module.mcp.agent_memory.service import memory_service
            status = memory_service().status()
        except Exception as exc:  # noqa: BLE001 - 状态只是提示
            self.memory_status.setText(f'项目记忆服务：状态未知（{exc}）')
            return
        state, detail = status['state'], status.get('detail') or ''
        if state == 'ready':
            text = f'项目记忆服务：已就绪（{status["url"]}，agentmemory {status["tools"]}，数据在 {status["root"]}）'
        elif state == 'starting':
            text = '项目记忆服务：正在安装组件并启动…（首次要下载引擎，一两分钟；完成后新发起的 AI 运行自动带上记忆）'
        elif state == 'unavailable':
            text = f'项目记忆服务：不可用 — {detail or "本机缺少 Node.js 20+ 或 npm"}。装好 Node.js 后重启 WorkNode 即可。'
        elif state == 'error':
            text = f'项目记忆服务：启动失败 — {detail}'
        elif state == 'stopping':
            text = '项目记忆服务：正在停止…'
        else:
            text = '项目记忆服务：尚未启动（WorkNode 启动时在后台启动）'
        self.memory_status.setText(text)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        if getattr(self, 'memory_status', None) is not None:
            self._refresh_memory_status()

    def _open_mcp_tester(self, name, *, builtin_field='', external_row=None):
        from copy import deepcopy
        try:
            config = self._services.snapshot()
            ai_config = deepcopy(config)
            if builtin_field:
                config.mcp_servers = []
            else:
                config.mcp_servers = self._mcp_collect(rows=[external_row])
                if not config.mcp_servers:
                    raise ValueError('请先填写此 MCP 的名称和连接配置')
                from core.ai_module.external_mcp import normalize_servers
                normalize_servers(config.mcp_servers)
                name = config.mcp_servers[0]['name']
            config.env_vars = self._env_collect()
            config.disallowed_tools = [line.strip() for line in self.perm_deny.toPlainText().splitlines() if line.strip()]
            for field in self._builtin_mcp_checks:
                # Testing a disabled built-in is independent of enabling it for AI.
                setattr(config,field,field == builtin_field)
            config.mcp_prompts = {name:box.text() for name,box in self.mcp_prompt_boxes.items() if box.is_customized()}
            if self._mcp_test_factory is None:
                from ui.mcp_test_dialog import McpTestDialog
                factory = McpTestDialog
            else:
                factory = self._mcp_test_factory
            dialog = factory(self._project_dir,config,self,selected=name,ai_config=ai_config,
                             ai_provider=self._services.provider)
        except (ValueError,TypeError) as exc:
            QMessageBox.warning(self,tr('MCP 测试配置错误'),str(exc))
            return
        try:
            dialog.exec()
        finally:
            dialog.deleteLater()

    def _mcp_add(self) -> None:
        self.mcp_servers_panel.add()

    def _mcp_remove(self) -> None:
        self.mcp_servers_panel.remove()

    def _mcp_import(self):
        self.mcp_servers_panel.add(QApplication.clipboard().text())

    def _mcp_collect(self, rows=None) -> list[dict]:
        return self.mcp_servers_panel.servers(rows,enabled_only=rows is None)

    # ——— 模型 ———
    def _build_model_page(self) -> None:
        w = QWidget()
        lay = QVBoxLayout(w)
        form = QFormLayout()
        from ui.components.ai_config_services import ConfigModelChoice
        self.model_edit = ConfigModelChoice()
        self.fallback_edit = QLineEdit()
        form.addRow("model:", self.model_edit)
        form.addRow("fallback_model:", self.fallback_edit)
        lay.addLayout(form)
        self.model_refresh_btn = QPushButton(tr('刷新模型列表'))
        self.model_refresh_btn.clicked.connect(lambda: self._services.refresh_models(force=True))
        lay.addWidget(self.model_refresh_btn)
        self.model_status = QLabel()
        self.model_status.setWordWrap(True)
        lay.addWidget(self.model_status)
        lay.addWidget(QLabel(tr("各梯度模型（可独立覆盖，留空用默认）:")))
        grid = QGridLayout()
        self.tier_edits: dict[str, QLineEdit] = {}
        for i, tier in enumerate(["opus", "haiku", "sonnet", "fable"]):
            grid.addWidget(QLabel(tier + ":"), i, 0)
            ed = QLineEdit()
            self.tier_edits[tier] = ed
            grid.addWidget(ed, i, 1)
        lay.addLayout(grid)
        sync_btn = QPushButton(tr("从环境变量同步"))
        self.model_sync_btn = sync_btn
        sync_btn.clicked.connect(self._on_sync_model_env)
        lay.addWidget(sync_btn)

        # 费用单价（USD/百万 token，留 0 表示未配置→回退网关注）
        lay.addSpacing(10)
        lay.addWidget(QLabel(tr("模型单价（USD / 百万 token，0 = 未配置）:")))
        price_form = QFormLayout()
        self.price_input = QDoubleSpinBox()
        self.price_input.setRange(0, 9999); self.price_input.setDecimals(4)
        self.price_output = QDoubleSpinBox()
        self.price_output.setRange(0, 9999); self.price_output.setDecimals(4)
        self.price_cache_read = QDoubleSpinBox()
        self.price_cache_read.setRange(0, 9999); self.price_cache_read.setDecimals(4)
        self.price_cache_write = QDoubleSpinBox()
        self.price_cache_write.setRange(0, 9999); self.price_cache_write.setDecimals(4)
        price_form.addRow(tr("输入:"), self.price_input)
        price_form.addRow(tr("输出:"), self.price_output)
        price_form.addRow(tr("缓存命中:"), self.price_cache_read)
        price_form.addRow(tr("缓存写入:"), self.price_cache_write)
        lay.addLayout(price_form)

        lay.addStretch()
        for ed in [self.model_edit, self.fallback_edit, *self.tier_edits.values(),
                   self.price_input, self.price_output, self.price_cache_read, self.price_cache_write]:
            self._hook_dirty(ed)
        self._pages["模型"] = w

    def _on_sync_model_env(self) -> None:
        """把环境变量里的模型名填入各梯度（默认只填充未填写项）。

        环境变量来源：进程 os.environ 优先，其次 ~/.claude/settings.json 的
        env 块（认证网关常把模型名放在 settings.json 而非进程环境，SDK 子进程
        读得到，但本对话框在宿主进程里，需主动合并两者）。
        """
        if self._services.provider != 'claude':
            return
        import os as _os
        from core.ai_module.options_builder import _user_settings_env
        src: dict[str, str] = dict(_os.environ)
        src.update(_user_settings_env())  # 后者覆盖同名（settings.json 显式配置优先）

        tier_keys: dict[str, tuple[str, ...]] = {
            "opus": ("ANTHROPIC_DEFAULT_OPUS_MODEL", "ANTHROPIC_OPUS_MODEL"),
            "haiku": ("ANTHROPIC_DEFAULT_HAIKU_MODEL", "ANTHROPIC_HAIKU_MODEL"),
            "sonnet": ("ANTHROPIC_DEFAULT_SONNET_MODEL", "ANTHROPIC_SONNET_MODEL"),
            "fable": ("ANTHROPIC_DEFAULT_FABLE_MODEL", "ANTHROPIC_FABLE_MODEL"),
        }
        for tier, keys in tier_keys.items():
            for ev in keys:
                v = src.get(ev)
                if v and not self.tier_edits[tier].text():
                    self.tier_edits[tier].setText(v)
                    break
        # 模型主字段：优先 ANTHROPIC_MODEL，再退到通用默认键
        for ev in ("ANTHROPIC_MODEL", "ANTHROPIC_DEFAULT_MODEL", "CLAUDE_MODEL"):
            v = src.get(ev)
            if v and not self.model_edit.text():
                self.model_edit.setText(v)
                break
        self._mark_dirty()

    # ——— 环境 ———
    def _build_env_page(self) -> None:
        w = QWidget()
        lay = QVBoxLayout(w)
        self.env_table = QTableWidget(0, 2)
        self.env_table.setHorizontalHeaderLabels(["key", "value"])
        self.env_table.horizontalHeader().setStretchLastSection(True)
        lay.addWidget(self.env_table, 1)
        self.secret_toggle = QCheckBox(tr("显示敏感值"))
        self.secret_toggle.toggled.connect(self._on_secret_toggled)
        lay.addWidget(self.secret_toggle)
        bar = QHBoxLayout()
        for label, slot in [("添加", self._env_add), ("删除选中", self._env_remove),
                           ("一键复制全部", self._env_copy)]:
            b = QPushButton(label)
            b.clicked.connect(slot)
            bar.addWidget(b)
        bar.addStretch()
        lay.addLayout(bar)
        self._pages["环境"] = w

    def _env_add(self) -> None:
        r = self.env_table.rowCount()
        self.env_table.insertRow(r)
        key = QLineEdit(); val = QLineEdit()
        self.env_table.setCellWidget(r, 0, key)
        self.env_table.setCellWidget(r, 1, val)
        key.textChanged.connect(self._mark_dirty)
        key.textChanged.connect(lambda: self._apply_env_echo(val))
        val.textChanged.connect(self._mark_dirty)
        val.textChanged.connect(lambda: self._apply_env_echo(val))
        self._mark_dirty()

    def _env_remove(self) -> None:
        row = self.env_table.currentRow()
        if row >= 0:
            self.env_table.removeRow(row)
            self._mark_dirty()

    def _env_collect(self) -> list[dict]:
        out = []
        for r in range(self.env_table.rowCount()):
            k = self.env_table.cellWidget(r, 0)
            v = self.env_table.cellWidget(r, 1)
            key = k.text().strip() if k else ""
            if not key:
                continue
            out.append({"key": key, "value": v.text() if v else ""})
        return out

    def _env_copy(self) -> None:
        lines = [f"{e['key']}={e['value']}" for e in self._env_collect()]
        QApplication.clipboard().setText("\n".join(lines))
        QMessageBox.information(self, tr("已复制"), f"已复制 {len(lines)} 条环境变量")

    def _apply_env_echo(self, widget: QLineEdit) -> None:
        # 按对象身份定位所在行，从行首 key 判断是否敏感；敏感且未显示 → 密码框
        for r in range(self.env_table.rowCount()):
            if self.env_table.cellWidget(r, 1) is widget:
                key_w = self.env_table.cellWidget(r, 0)
                key = key_w.text() if key_w else ""
                sensitive = ai_config.is_sensitive_env_key(key)
                widget.setEchoMode(
                    QLineEdit.EchoMode.Password if (sensitive and not self._show_secret)
                    else QLineEdit.EchoMode.Normal
                )
                return

    def _on_secret_toggled(self, checked: bool) -> None:
        self._show_secret = checked
        for r in range(self.env_table.rowCount()):
            v = self.env_table.cellWidget(r, 1)
            if v:
                self._apply_env_echo(v)

    # ——— 会话 ———
    def _build_session_page(self) -> None:
        w = QWidget()
        form = QFormLayout(w)
        handoff = QGroupBox(tr('自动压缩与交接'))
        self.handoff_group = handoff
        handoff_form = QFormLayout(handoff)
        self.auto_handoff_tokens = QSpinBox()
        self.auto_handoff_tokens.setObjectName('autoHandoffTokens')
        self.auto_handoff_tokens.setRange(0, 1000000)
        self.auto_handoff_tokens.setSingleStep(10000)
        self.auto_handoff_tokens.setGroupSeparatorShown(True)
        self.auto_handoff_tokens.setSuffix(' token')
        self.auto_handoff_tokens.setSpecialValueText('关闭自动交接')
        self.auto_handoff_tokens.setMinimumHeight(36)
        self.auto_handoff_tokens.setToolTip(tr('达到阈值才自动生成交接摘要并开启新会话；0 表示关闭。'))
        handoff_form.addRow(tr('上下文阈值：'), self.auto_handoff_tokens)
        reset_handoff = QPushButton(tr('恢复默认阈值'))
        reset_handoff.setObjectName('resetHandoffThreshold')
        reset_handoff.setMinimumHeight(32)
        reset_handoff.clicked.connect(lambda: self.auto_handoff_tokens.setValue(DEFAULT_AUTO_HANDOFF_TOKENS))
        handoff_form.addRow('', reset_handoff)
        self.agent_memory_handoff = QCheckBox(tr('上下文过大时用项目记忆交接（旧会话的记录完整时不生成摘要）'))
        self.agent_memory_handoff.setObjectName('agentMemoryHandoff')
        self.agent_memory_handoff.setMinimumHeight(32)
        self.agent_memory_handoff.setToolTip(
            tr('开启：旧会话的过程已经记在项目记忆里时，到阈值直接带记忆开新会话，不调模型生成摘要；\n'
            '记录不完整（功能启用之前的旧会话等）时仍然生成摘要。关闭：一律生成摘要。'))
        handoff_form.addRow(self.agent_memory_handoff)
        hint = QLabel(f'默认 {DEFAULT_AUTO_HANDOFF_TOKENS:,} token；设为 0 关闭。\n'
                      '点击上方“应用”保存到当前项目，下一次请求生效，无需重启。\n'
                      '已在执行的请求不受影响。交接会开启新会话，原历史保留；此设置不改变模型的上下文容量。\n'
                      '「MCP」页的项目记忆开启且旧会话记录完整时，交接直接带记忆、不生成摘要。')
        hint.setWordWrap(True)
        handoff_form.addRow(hint)
        self._hook_dirty(self.auto_handoff_tokens)
        self._hook_dirty(self.agent_memory_handoff)
        form.addRow(handoff)
        self.max_turns = QSpinBox(); self.max_turns.setRange(0, 999); self.max_turns.setToolTip(tr("0 = 无限"))
        form.addRow(tr("max_turns (0=无限):"), self.max_turns)
        self.max_budget = QDoubleSpinBox(); self.max_budget.setRange(0, 10000); self.max_budget.setDecimals(2)
        self.max_budget.setSuffix(" USD"); self.max_budget.setToolTip(tr("0 = 不限制"))
        form.addRow("max_budget_usd:", self.max_budget)
        self.continue_cv = QCheckBox("continue_conversation")
        form.addRow("", self.continue_cv)
        self.max_thinking = QSpinBox(); self.max_thinking.setRange(0, 500000); self.max_thinking.setToolTip(tr("0 = 未设置"))
        form.addRow("max_thinking_tokens:", self.max_thinking)
        self.thinking = QCheckBox("thinking")
        form.addRow("", self.thinking)
        self.effort = ChoiceBox(); self.effort.addItems(["low", "medium", "high"])
        form.addRow("effort:", self.effort)
        self.output_format = ChoiceBox(); self.output_format.addItems(["stream-json", "text", "json"])
        self.output_format.setToolTip(tr("stream-json 为流式输出默认，改动可能影响流式渲染"))
        form.addRow("output_format:", self.output_format)
        for c in [self.max_turns, self.max_budget, self.continue_cv, self.max_thinking, self.thinking,
                  self.effort, self.output_format]:
            self._hook_dirty(c)
        self._pages["会话"] = w

    # ——— 高级 ———
    def _build_advanced_page(self) -> None:
        w = QWidget()
        lay = QVBoxLayout(w)
        form = QFormLayout()
        self.enable_store = QCheckBox(tr("enable_session_store（会话镜像持久化）"))
        form.addRow("", self.enable_store)
        self.store_flush = ChoiceBox(); self.store_flush.addItems(["batched", "immediate"])
        form.addRow("session_store_flush:", self.store_flush)
        self.include_project_tree = QCheckBox(tr("每次附带项目目录树（默认关闭，按需检索）"))
        form.addRow("", self.include_project_tree)
        self.tool_output_limit = QSpinBox()
        self.tool_output_limit.setRange(0, 1000000)
        self.tool_output_limit.setSpecialValueText("关闭")
        form.addRow(tr("工具输出字符上限："), self.tool_output_limit)
        self._hook_dirty(self.include_project_tree)
        self._hook_dirty(self.tool_output_limit)
        handoff_link = QPushButton(tr('设置自动压缩与交接…（会话页）'))
        handoff_link.setObjectName('handoffSettingsLink')
        handoff_link.clicked.connect(lambda: self.nav.setCurrentRow(self._nav_row('会话')))
        form.addRow('', handoff_link)
        lay.addLayout(form)
        lay.addWidget(QLabel(tr("— 以下高级字段本期只读展示（不做编辑） —")))
        for label in ["sandbox: 由 SDK 自动管理", "plugins: 见 SKILL 管理", "hooks.PostToolUse: 任务队列已内置",
                      "enable_file_checkpointing: 由 SDK 自动管理", "load_timeout_ms: 由 SDK 自动管理"]:
            lay.addWidget(QLabel("• " + label))
        lay.addStretch()
        for c in [self.enable_store, self.store_flush]:
            self._hook_dirty(c)
        self._pages["高级"] = w

    # ============================================================
    # 数据装载 / 收集
    # ============================================================

    def _load_pages(self) -> None:
        self._loading = True
        try:
            self._load_pages_inner()
            self._services.loaded()
        finally:
            self._loading = False

    def _load_pages_inner(self, page=None) -> None:
        if page in (None, '扩展工具'):
            self._extensions.load(self._config)
        cfg = self._services.current_config(self._config)
        if page in (None, '概览'):
            session = ai_config.read_project_session_id(self._project_dir)
            self.ov_session.setText(session or tr('(无)'))
            self.ov_resume.setText(tr('是') if session else tr('否'))
            self.ov_preset.setText(cfg.system_prompt_preset or tr('(服务默认)'))
        if page in (None, '工具'):
            self.tool_search.clear()
            self._fill_checklist(self.tool_allowed, _tool_catalog(cfg), cfg.allowed_tools)
            self._tool_checked = set(cfg.allowed_tools or [])
        if page in (None, '权限'):
            for i in range(self.permission_mode.count()):
                if self.permission_mode.itemData(i) == cfg.permission_mode:
                    self.permission_mode.setCurrentIndex(i)
            self.permission_prompt_tool.setText(cfg.permission_prompt_tool_name)
            self.perm_deny.setPlainText('\n'.join(cfg.disallowed_tools or []))
        if page in (None, '技能'):
            self._fill_skills(cfg.skills or [], cfg.skill_descriptions or {})
            self.skill_context_mode.setCurrentIndex(max(0, self.skill_context_mode.findData(cfg.skill_context_mode)))
            self._refresh_archify_status()
        if page in (None, '项目配置', '项目规格'):
            self.project_panel.load(cfg)
        if page in (None, '预定义工作流'):
            self.workflow_list.clear_source_drafts()
            self.predefined_text.setPlainText(cfg.predefined_tasks)
            self.workflow_list.refresh()
        if page in (None, '附加目录'):
            self.add_dirs_list.clear()
            from config.settings import load_settings
            settings = load_settings()
            disabled = set(cfg.default_dirs_disabled or [])
            for attr, label in (('knowledge_path', '知识库'), ('skill_path', '技能库')):
                path = getattr(settings, attr, '')
                if path and os.path.isdir(path):
                    item = QListWidgetItem(f'{label} · {path}')
                    item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                    item.setCheckState(Qt.CheckState.Unchecked if attr in disabled else Qt.CheckState.Checked)
                    item.setData(Qt.ItemDataRole.UserRole, (f'default-{attr}', path))
                    self.add_dirs_list.addItem(item)
            for directory in cfg.add_dirs or []:
                item = QListWidgetItem(directory)
                item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                item.setCheckState(Qt.CheckState.Checked)
                item.setData(Qt.ItemDataRole.UserRole, ('user', directory))
                self.add_dirs_list.addItem(item)
            self.add_dirs_note_edit.setText(cfg.add_dirs_note or '')
        if page in (None, '提示词'):
            self.prompt_preset.setCurrentText(cfg.system_prompt_preset or '')
            self.prompt_append.setPlainText(cfg.system_prompt_append)
            self._render_preset_preview()
            self.prompt_count.setText(tr('{n} 字符').format(n=len(cfg.system_prompt_append)))
        if page in (None, 'MCP'):
            self._fill_mcp(cfg.mcp_servers)
            for field, check in self._builtin_mcp_checks.items():
                check.setChecked(getattr(cfg, field, field != 'enable_code_analysis'))
                check.setText(tr('已启用') if check.isChecked() else tr('已关闭'))
            for name, box in self.mcp_prompt_boxes.items():
                override = str((cfg.mcp_prompts or {}).get(name, '') or '').strip()
                box.set_text(override if override else box.default_text)
        if page in (None, '模型'):
            self.model_edit.setText(cfg.model)
            self.fallback_edit.setText(cfg.fallback_model)
            for tier, edit in self.tier_edits.items():
                edit.setText((cfg.tier_models or {}).get(tier, ''))
            self.price_input.setValue(cfg.price_input_per_m or 0)
            self.price_output.setValue(cfg.price_output_per_m or 0)
            self.price_cache_read.setValue(cfg.price_cache_read_per_m or 0)
            self.price_cache_write.setValue(cfg.price_cache_write_per_m or 0)
        if page in (None, '环境'):
            self._fill_env(cfg.env_vars)
        if page in (None, '会话'):
            self.auto_handoff_tokens.setValue(cfg.auto_handoff_tokens)
            self.agent_memory_handoff.setChecked(getattr(cfg, 'agent_memory_handoff', True))
            self.max_turns.setValue(cfg.max_turns if cfg.max_turns else 0)
            self.max_budget.setValue(cfg.max_budget_usd or 0)
            self.continue_cv.setChecked(cfg.continue_conversation)
            self.max_thinking.setValue(cfg.max_thinking_tokens or 0)
            self.thinking.setChecked(cfg.thinking)
            self.effort.setCurrentText(cfg.effort or 'medium')
            self.output_format.setCurrentText(cfg.output_format or 'stream-json')
        if page in (None, '高级'):
            self.include_project_tree.setChecked(cfg.include_project_tree)
            self.tool_output_limit.setValue(cfg.tool_output_limit)
            self.enable_store.setChecked(cfg.enable_session_store)
            self.store_flush.setCurrentText(cfg.session_store_flush or 'batched')

    def _fill_checklist(self, lw: QListWidget, catalog: list[str], checked: list[str]) -> None:
        lw.clear()
        cset = set(checked)
        for t in catalog:
            item = QListWidgetItem(t)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked if t in cset else Qt.CheckState.Unchecked)
            lw.addItem(item)
        self._hook_dirty(lw)

    def _refresh_archify_status(self) -> None:
        """后台检测 archify 就绪态，回填「技能」页状态行（只提示，绝不自动安装）。

        首查含 node 子进程，勿在 UI 线程直调；``archify_status`` 自带模块级
        缓存，重复打开对话框时后台秒回。worker 引用挂 self 防 GC（_ping 样板）。
        """
        from core.integrations.archify import archify_status
        from utils.async_worker import run_cpu
        self._archify_worker = run_cpu(
            archify_status, self._on_archify_status, self._on_archify_status_error
        )

    def _on_archify_status(self, status) -> None:
        """三态回填：✅就绪（Node 版本）/ ⚠️已装但 Node 缺或过旧 / ℹ️未装（附安装命令）。"""
        if not isinstance(status, dict):
            self._archify_label.setText(tr("archify 状态未知（检测异常，不影响其它功能）"))
            return
        prefix = "✅" if status.get("ok") else ("⚠️" if status.get("installed") else "ℹ️")
        text = str(status.get("message") or "").strip()
        self._archify_label.setText(f"{prefix} {text}" if text else tr("archify 状态未知"))

    def _on_archify_status_error(self, _err) -> None:
        self._archify_label.setText(tr("archify 状态检测失败（可选技能，不影响其它功能）"))

    def _fill_skills(self, checked: list[str], descriptions: dict[str, str] | None = None) -> None:
        self.skill_list.clear()
        self._skill_desc_edits.clear()
        self._skill_checks.clear()
        cset = set(checked)
        catalog = ai_config.get_skill_catalog(self._skill_path)
        catalog = list(catalog or [])
        known = {skill['name'] for skill in catalog}
        for name in dict.fromkeys([*checked, *(descriptions or {})]):
            if name not in known:
                catalog.append(dict(name=name, description='', missing=True))
                known.add(name)
        if not catalog:
            item = QListWidgetItem(tr("（未发现技能，请在设置中配置技能库路径）"))
            item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsSelectable)
            item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsUserCheckable)
            self.skill_list.addItem(item)
            return
        for s in catalog:
            name = s["name"]
            # 行 = 勾选框（控制注入）+ 注释编辑框。**不**再开 item 级勾选：行已被
            # setItemWidget 覆盖、collect 也读行内 _skill_checks，再开 ItemIsUserCheckable
            # 会多出一个勾选框（用户反馈「每个技能有两个 checkbox」→ 只留行内这一个）。
            item = QListWidgetItem()
            item.setData(Qt.ItemDataRole.UserRole, name)
            # QListWidgetItem **默认**就带 ItemIsUserCheckable → 会额外画一个原生勾选；
            # 行已由 setItemWidget 覆盖且 collect 读行内 _skill_checks，故显式清掉这一位，
            # 只剩行内那一个勾选框（用户反馈「每个技能有两个 checkbox」）。
            item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsUserCheckable)
            self.skill_list.addItem(item)

            row_w = QWidget()
            rv = QVBoxLayout(row_w)
            rv.setContentsMargins(8, 8, 8, 8)
            rv.setSpacing(6)
            chk = QCheckBox(name)
            if s.get('missing'):
                chk.setToolTip(tr('当前技能库中未找到此技能，保留选择与注释；请核对技能库位置或安装该技能。'))
            chk.setStyleSheet("font-weight: bold;")
            chk.setChecked(name in cset)
            chk.toggled.connect(self._mark_dirty)
            from ui.components.skill_copy import attach_skill_copy, copy_skill_name
            attach_skill_copy(chk, name)
            title_row = QHBoxLayout()
            title_row.addWidget(chk, 1)
            copy_btn = QPushButton(tr("复制名称"))
            copy_btn.setAutoDefault(False)
            copy_btn.clicked.connect(lambda _checked=False, n=name: copy_skill_name(n))
            title_row.addWidget(copy_btn)
            rv.addLayout(title_row)
            desc = QLineEdit((descriptions or {}).get(name, s.get("description", "")))
            desc.setPlaceholderText(tr("技能注释…"))
            desc.setMinimumHeight(34)  # 注释行高：字体大/高 DPI 下仍不裁切（用户反馈「文字显示不全」）
            desc.textChanged.connect(self._mark_dirty)
            rv.addWidget(desc)
            self.skill_list.setItemWidget(item, row_w)
            # 应用字体和主题后再计算高度，包含输入框最小高度与布局留白。
            row_w.ensurePolished()
            chk.ensurePolished()
            desc.ensurePolished()
            rv.invalidate()
            height = max(88, rv.sizeHint().height(), rv.minimumSize().height())
            item.setSizeHint(QSize(0, height))
            self._skill_desc_edits[name] = desc
            self._skill_checks[name] = chk
        self._hook_dirty(self.skill_list)

    def _fill_mcp(self, servers: list[dict]) -> None:
        from core.ai_module.mcp_catalog import load_catalog, merged_catalog
        servers = [entry for entry in servers if entry.get('name') not in ('codegraph-mcp', 'code_analysis')]
        self._mcp_catalog_base = load_catalog()
        self.mcp_servers_panel.set_servers(merged_catalog(servers),enabled={entry['name'] for entry in servers})

    def _fill_env(self, env_vars: list[dict]) -> None:
        self.env_table.setRowCount(0)
        for e in env_vars or []:
            self._env_add()
            r = self.env_table.rowCount() - 1
            k = self.env_table.cellWidget(r, 0)
            v = self.env_table.cellWidget(r, 1)
            k.setText(str(e.get("key", "")))
            v.setText(str(e.get("value", "")))
            self._apply_env_echo(v)

    def _collect_all(self) -> AIProjectConfig:
        cfg = deepcopy(self._config)
        # 工具 —— 从权威勾选集收集（搜索过滤只是显示，不改变该集合）
        cfg.allowed_tools = [t for t in _tool_catalog(self._config) if t in self._tool_checked]
        # 权限
        cfg.disallowed_tools = [line.strip() for line in self.perm_deny.toPlainText().splitlines() if line.strip()]
        cfg.permission_mode = self.permission_mode.currentData()
        cfg.permission_prompt_tool_name = self.permission_prompt_tool.text().strip()
        # 技能（行内勾选框 + 可编辑注释）
        cfg.skills = [name for name, chk in self._skill_checks.items() if chk.isChecked()]
        cfg.skill_context_mode = self.skill_context_mode.currentData()
        cfg.include_project_tree = self.include_project_tree.isChecked()
        cfg.tool_output_limit = self.tool_output_limit.value()
        cfg.auto_handoff_tokens = self.auto_handoff_tokens.value()
        cfg.agent_memory_handoff = self.agent_memory_handoff.isChecked()
        cfg.skill_descriptions = {
            name: self._skill_desc_edits[name].text().strip()
            for name in self._skill_checks
            if self._skill_desc_edits[name].text().strip()
        }
        # 项目规格
        self.project_panel.collect(cfg)
        cfg.predefined_tasks = self.workflow_list.document_source()
        # 附加目录：默认目录未勾选 → default_dirs_disabled；用户目录仅勾选时入 add_dirs
        user_dirs: list[str] = []
        visible_defaults = {
            meta[0][len('default-'):]
            for i in range(self.add_dirs_list.count())
            if (meta := self.add_dirs_list.item(i).data(Qt.ItemDataRole.UserRole)) and meta[0].startswith('default-')
        }
        disabled_kinds = [kind for kind in cfg.default_dirs_disabled if kind not in visible_defaults]
        for i in range(self.add_dirs_list.count()):
            it = self.add_dirs_list.item(i)
            meta = it.data(Qt.ItemDataRole.UserRole)
            if not meta:
                continue
            kind, path = meta
            checked = it.checkState() == Qt.CheckState.Checked
            if kind == "user":
                if checked and path.strip():
                    user_dirs.append(path.strip())
            elif kind.startswith("default-"):
                if not checked:
                    disabled_kinds.append(kind[len("default-"):])
        cfg.add_dirs = user_dirs
        cfg.default_dirs_disabled = disabled_kinds
        cfg.add_dirs_note = self.add_dirs_note_edit.text().strip()
        # 提示词
        cfg.system_prompt_preset = self.prompt_preset.currentText()
        cfg.system_prompt_append = self.prompt_append.toPlainText()
        # MCP
        cfg.mcp_servers = self._mcp_collect()
        cfg.enable_hypium = self.hypium_enable.isChecked()
        cfg.enable_user_tool = self.user_tool_enable.isChecked()
        for field, check in self._builtin_mcp_checks.items():
            setattr(cfg, field, check.isChecked())
        # 只存与软件默认不同的项（未展开/未改的 MCP 不进 yaml）
        cfg.mcp_prompts = {
            name: box.text() for name, box in self.mcp_prompt_boxes.items() if box.is_customized()
        }
        # 模型
        cfg.model = self.model_edit.text().strip()
        cfg.fallback_model = self.fallback_edit.text().strip()
        cfg.tier_models = {t: e.text().strip() for t, e in self.tier_edits.items()}
        # 费用单价（0 视为未配置，写 None 以便回退网关注）
        cfg.price_input_per_m = self.price_input.value() or None
        cfg.price_output_per_m = self.price_output.value() or None
        cfg.price_cache_read_per_m = self.price_cache_read.value() or None
        cfg.price_cache_write_per_m = self.price_cache_write.value() or None
        # 环境
        cfg.env_vars = self._env_collect()
        # 会话
        cfg.max_turns = None if self.max_turns.value() <= 0 else self.max_turns.value()
        cfg.max_budget_usd = None if self.max_budget.value() <= 0 else self.max_budget.value()
        cfg.continue_conversation = self.continue_cv.isChecked()
        cfg.max_thinking_tokens = None if self.max_thinking.value() <= 0 else self.max_thinking.value()
        cfg.thinking = self.thinking.isChecked()
        cfg.effort = self.effort.currentText()
        cfg.output_format = self.output_format.currentText()
        # 高级
        cfg.enable_session_store = self.enable_store.isChecked()
        cfg.session_store_flush = self.store_flush.currentText()
        self._extensions.collect(cfg)
        return self._services.collect(cfg)

    # ============================================================
    # 动作
    # ============================================================

    def _validate(self, cfg: AIProjectConfig) -> str | None:
        from core.ai_module.project_context import validate_paths
        from core.ai_module.project_workflow import workflow_source
        from core.project.workflow_policy import policy_chart
        try:
            validate_paths(self._project_dir, cfg.project_context)
            from core.project.product_settings import validate_output_dir
            output = self.project_panel.output_dir.text().strip()
            if output:
                validate_output_dir(self._project_dir, output)
            source = workflow_source(cfg.project_context)
            project_flow = policy_chart(source) if source else None
        except ValueError as error:
            return str(error)
        from core.project.predefined_tasks import definitions
        from core.project.workflow_source import validate_source
        try:
            catalog = definitions(cfg.predefined_tasks)
            if project_flow and any(name == project_flow.name for _, name in catalog):
                return tr('项目流程与预定义工作流重名，请修改流程名称。')
            for raw in catalog.values():
                validate_source(raw)
        except ValueError as exc:
            return str(exc)
        try:
            self._services.validate(cfg)
        except (ValueError, NotImplementedError) as error:
            return str(error)
        if cfg.max_budget_usd is not None and cfg.max_budget_usd < 0:
            return "max_budget_usd 不能为负数"
        try:
            from core.ai_module.external_mcp import normalize_servers
            normalize_servers(cfg.mcp_servers)
        except ValueError as exc:
            return str(exc)
        for e in cfg.env_vars:
            if not str(e.get("key", "")).strip():
                return "环境变量存在空 key"
        return None

    def _save_changes(self, *, notify=False) -> bool:
        try:
            cfg = self._collect_all()
        except ValueError as exc:
            QMessageBox.warning(self, tr('配置格式错误'), str(exc))
            return False
        err = self._validate(cfg)
        if err:
            QMessageBox.warning(self, tr("校验失败"), err)
            return False
        try:
            from core.ai_module.mcp_catalog import edit_catalog
            with edit_catalog(self.mcp_servers_panel.servers(), self._mcp_catalog_base) as catalog:
                enabled = {entry['name'] for entry in cfg.mcp_servers}
                cfg.mcp_servers = [entry for entry in catalog if entry['name'] in enabled]
                path = ai_config.save_config(self._project_dir, cfg)
                self.project_panel.save_output()
                self.project_panel.workflow.save_layout()
        except Exception as e:  # noqa: BLE001
            QMessageBox.critical(self, tr("保存失败"), str(e))
            return False
        cfg.selected_mcp_servers = [entry['name'] for entry in cfg.mcp_servers]
        self._config = cfg
        self._mcp_catalog_base = catalog
        self.mcp_servers_panel.set_servers(catalog,enabled={entry['name'] for entry in cfg.mcp_servers})
        self._baseline = ai_config.to_dict(cfg)
        self.workflow_list.accept_source(cfg.predefined_tasks)
        self._changes.checkpoint()
        from core.project.workflow_policy import project_schedule_path, sync_project_schedule
        schedule = project_schedule_path(self._project_dir)
        if schedule.is_file():
            try:
                workflow = self.project_panel.workflow
                changed = sync_project_schedule(schedule, cfg.project_context,
                                                previous=self._schedule_workflow, renames=workflow.renames())
                self._schedule_workflow = cfg.project_context.get('workflow', '')
                workflow.mark_synced()
                if changed:
                    self.project_schedule_changed.emit()
            except (OSError, ValueError) as error:
                QMessageBox.warning(self, tr('配置已保存，任务树未同步'), f'{error}\n原计划未覆盖，可修正后再次点「应用」。')
                return True
        if notify:
            QMessageBox.information(self, tr("已保存"), f"配置已写入:\n{path}")
        return True

    def _on_apply(self) -> None:
        self._save_changes(notify=True)

    def _on_restart_session(self) -> None:
        if not self._confirm_config_changes('重启项目会话'):
            return
        self.restart_session_requested.emit()
        self.accept()

    def _on_export(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, tr("导出配置"), "ai_config.json",
                                              "JSON (*.json);;YAML (*.yaml)")
        if not path:
            return
        try:
            if path.lower().endswith(".json"):
                with open(path, "w", encoding="utf-8") as f:
                    json.dump(ai_config.to_dict(self._collect_all()), f, ensure_ascii=False, indent=2)
            else:
                import yaml
                with open(path, "w", encoding="utf-8") as f:
                    yaml.safe_dump(ai_config.to_dict(self._collect_all()), f, allow_unicode=True, sort_keys=False)
            QMessageBox.information(self, tr("已导出"), f"已导出到:\n{path}")
        except Exception as e:  # noqa: BLE001
            QMessageBox.critical(self, tr("导出失败"), str(e))

    def _on_preset_load(self) -> None:
        if self._services.provider != 'claude':
            return
        name = self.preset_combo.currentText()
        self._reload_config(ai_config.apply_preset(name, self._config))

    def _on_preset_save(self) -> None:
        from ui.widgets.qt import QInputDialog
        name, ok = QInputDialog.getText(self, tr("存为预设"), tr("预设名称:"))
        if not ok or not name.strip():
            return
        ai_config.save_as_preset(name.strip(), self._collect_all())
        self.preset_combo.clear()
        self.preset_combo.addItems(ai_config.list_presets())
        self.preset_combo.setCurrentText(name.strip())

    def _on_preset_import(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, tr("导入预设"), "", "JSON (*.json);;YAML (*.yaml)")
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f) if path.lower().endswith(".json") else __import__("yaml").safe_load(f)
            if isinstance(data, dict):
                ai_config.save_as_preset(os.path.basename(path).rsplit(".", 1)[0], ai_config.from_dict(data))
                self._refresh_preset_combo()
        except Exception as e:  # noqa: BLE001
            QMessageBox.warning(self, tr("导入失败"), str(e))

    def _on_preset_export(self) -> None:
        name = self.preset_combo.currentText()
        path, _ = QFileDialog.getSaveFileName(self, tr("导出预设"), f"{name}.json", "JSON (*.json);;YAML (*.yaml)")
        if not path:
            return
        data = ai_config.load_presets().get(name, {})
        try:
            with open(path, "w", encoding="utf-8") as f:
                if path.lower().endswith(".json"):
                    json.dump(data, f, ensure_ascii=False, indent=2)
                else:
                    __import__("yaml").safe_dump(data, f, allow_unicode=True, sort_keys=False)
        except Exception as e:  # noqa: BLE001
            QMessageBox.warning(self, tr("导出失败"), str(e))

    def _refresh_preset_combo(self) -> None:
        self.preset_combo.clear()
        self.preset_combo.addItems(ai_config.list_presets())

    def _reload_config(self, cfg: AIProjectConfig) -> None:
        self._config = cfg
        self._load_pages()
        self._mark_dirty()

    # ============================================================
    # 连接状态
    # ============================================================

    def _start_ping_timer(self) -> None:
        self._ping_busy = False
        self._ping_closed = False
        self._timer = QTimer(self)
        self._timer.setInterval(30_000)
        self._timer.timeout.connect(self._ping)
        self._timer.start()
        QTimer.singleShot(0, self._ping)

    def _ping(self) -> None:
        if self._ping_closed or self._ping_busy:
            return
        from utils.async_worker import run_cpu
        try:
            config = self._services.current_config(self._services.snapshot())
        except ValueError:
            self._set_status('gray', '配置尚未填写完整', '完成配置后可重新检测')
            return
        provider = self._services.provider
        self._ping_busy = True

        def probe():
            from core.ai_module.service_status import probe_connection
            return config, provider, probe_connection(config, provider, self._project_dir)

        self._ping_worker = run_cpu(probe, self._on_ping_result, self._on_ping_error)

    def _on_ping_result(self, result) -> None:
        self._ping_busy = False
        if self._ping_closed:
            return
        config, provider, status = result
        try:
            current = self._services.current_config(self._services.snapshot())
        except ValueError:
            return
        if provider != self._services.provider or config != current:
            QTimer.singleShot(0, self._ping)
            return
        self._set_status(*status)

    def _on_ping_error(self, error: str) -> None:
        self._ping_busy = False
        if not self._ping_closed:
            self._set_status("red", "检测失败", error)

    def done(self, result: int) -> None:
        if not self._confirm_config_changes('关闭配置窗口'):
            return
        if not self._extensions.shutdown():
            return
        self._ping_closed = True
        self._timer.stop()
        self._changes.timer.stop()
        canvas = self.project_panel.workflow.canvas
        if canvas is not None and hasattr(canvas, 'shutdown'):
            canvas.shutdown()
        super().done(result)

    def _set_status(self, color: str, text: str, tooltip: str) -> None:
        self._last_status = (color, text, tooltip)
        self.status_dot.setStyleSheet(f"color: {color};")
        self.status_label.setText(f"{tr('连接状态')}: {tr(text)}")
        self.status_label.setToolTip(tr(tooltip))

    # ============================================================
    # 脏标记
    # ============================================================

    def _hook_dirty(self, ctrl) -> None:
        """把任意控件的可编辑信号接到脏标记。"""
        if getattr(ctrl, '_ai_config_dirty_hooked', False):
            return
        ctrl._ai_config_dirty_hooked = True
        for name in ('editingFinished', 'textChanged', 'currentTextChanged', 'toggled',
                     'itemChanged', 'cellChanged', 'valueChanged'):
            signal = getattr(ctrl, name, None)
            if signal is not None:
                signal.connect(self._mark_dirty)

    def _mark_dirty(self, *a) -> None:
        self._changes.changed()

    def _confirm_config_changes(self, action) -> bool:
        return self._changes.confirm(action)

    def _update_dirty_label(self) -> None:
        self.dirty_label.setVisible(self._dirty)


def close_ai_config_dialogs(parent):
    """A cancelled configuration close must stop application shutdown as well."""
    return all(dialog.close() for dialog in parent.findChildren(AIConfigDialog) if dialog.isVisible())
