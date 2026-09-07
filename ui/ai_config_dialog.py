"""每项目 AI 配置管理对话框。

从「开始工作」的「⚙️ AI 配置」按钮打开，编辑 `<项目>/.workbuddy/settings.yaml`。
顶部 = 连接状态 + 预设管理 + 应用/重启会话/导出；主体 = 左侧导航 + 右侧详情
（概览/工具/提示词/MCP/模型/环境/会话/高级 8 页）。

纯 QWidget，不实例化 WebEngine；验证脚本用 QT_QPA_PLATFORM=offscreen。
"""

from __future__ import annotations

import json
import os

from PyQt6.QtCore import Qt, QTimer, pyqtSignal, QSize
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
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
)

import core.ai_config as ai_config
from core.ai_config import AIProjectConfig
from core.ai_module.constants import ALL_BUILTIN_TOOLS

# 工具页候选 = Claude 自带工具全集（docs/claude-agent-sdk使用.md 工具参考章节）。
# 含默认白名单的 Bash(git:/npm:/pip:/python:) 作用域变体，勾选后同样写入
# allowed_tools，保证 run_ai 的 Bash 前缀不丢。
_NAME_TOOLS = tuple(ALL_BUILTIN_TOOLS)
_PERMISSION_MODES = [
    ("acceptEdits", "acceptEdits：自动接受编辑"),
    ("bypassPermissions", "bypassPermissions：全部自动放行"),
    ("acceptAll", "acceptAll：接受全部"),
    ("rejectAll", "rejectAll：全部拒绝"),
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


class AIConfigDialog(QDialog):
    """编辑当前项目的 AI 配置（settings.yaml）。"""

    # 用户在对话框里点「重启会话」时发出，start_work 借此停掉当前 AI 会话并清 session_id。
    restart_session_requested = pyqtSignal()

    def __init__(self, project_dir: str, parent=None):
        super().__init__(parent)
        self._project_dir = project_dir
        self._config: AIProjectConfig = ai_config.load_config(project_dir)
        self._baseline: dict = ai_config.to_dict(self._config)
        # 技能库路径（settings.json 的 skill_path），技能页据它列全部技能
        from config.settings import load_settings
        self._skill_path = getattr(load_settings(), "skill_path", "")
        self._dirty = False
        self._show_secret = False
        self._loading = False
        self._endpoint = ""
        self._last_status = ("gray", "未检测", "")

        self.setWindowTitle(f"AI 配置 — {os.path.basename(project_dir)}")
        self.resize(920, 660)

        self._build_ui()
        self._load_pages()
        self._update_dirty_label()
        self._start_ping_timer()

    # ============================================================
    # UI 骨架
    # ============================================================

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)

        # ——— 顶部 header ———
        header = QHBoxLayout()
        self.status_dot = QLabel("●")
        self.status_dot.setToolTip("连接状态")
        header.addWidget(self.status_dot)
        self.status_label = QLabel("连接状态: 检测中…")
        header.addWidget(self.status_label)
        header.addSpacing(16)

        header.addWidget(QLabel("预设:"))
        self.preset_combo = QComboBox()
        self.preset_combo.addItems(_PRESET_NAMES)
        header.addWidget(self.preset_combo)

        preset_btn = QToolButton()
        preset_btn.setText("预设 ▾")
        menu = QMenu(preset_btn)
        menu.addAction("载入选中", self._on_preset_load)
        menu.addAction("存为…", self._on_preset_save)
        menu.addAction("导入…", self._on_preset_import)
        menu.addAction("导出…", self._on_preset_export)
        preset_btn.setMenu(menu)
        header.addWidget(preset_btn)

        header.addStretch()

        self.dirty_label = QLabel("●")
        self.dirty_label.setToolTip("有未保存更改")
        self.dirty_label.setVisible(False)
        header.addWidget(self.dirty_label)

        apply_btn = QPushButton("应用更改")
        apply_btn.clicked.connect(self._on_apply)
        header.addWidget(apply_btn)
        restart_btn = QPushButton("重启会话")
        restart_btn.clicked.connect(self._on_restart_session)
        header.addWidget(restart_btn)
        export_btn = QPushButton("导出配置")
        export_btn.clicked.connect(self._on_export)
        header.addWidget(export_btn)
        root.addLayout(header)

        # ——— 主体：左导航 + 右详情 ———
        body = QHBoxLayout()
        self.nav = QListWidget()
        self.nav.setObjectName("aiConfigNav")
        self.nav.setFixedWidth(130)
        self.nav.setSpacing(6)  # item 上下间距（行与行之间），避免 hover 背景压到下一行
        self.nav.addItems(["概览", "工具", "权限", "技能", "项目规格", "提示词", "MCP", "模型", "环境", "会话", "高级"])
        # 固定行高：QSS padding 计算容易不一致导致 hover 串行，改用确定性 sizeHint 撑高，
        # 高度完全由这里决定，响应式缩放也稳定
        for i in range(self.nav.count()):
            self.nav.item(i).setSizeHint(QSize(0, 38))
        self.nav.currentRowChanged.connect(self._on_nav_changed)
        body.addWidget(self.nav)

        self.stack = QStackedWidget()
        self._pages: dict[str, QWidget] = {}
        self._build_overview_page()
        self._build_tools_page()
        self._build_permission_page()
        self._build_skill_page()
        self._build_spec_page()
        self._build_prompt_page()
        self._build_mcp_page()
        self._build_model_page()
        self._build_env_page()
        self._build_session_page()
        self._build_advanced_page()
        # 页面加入 stack 的顺序必须与 nav 行序一致（stack.setCurrentIndex 用行号）
        for p in self._pages.values():
            self.stack.addWidget(p)
        body.addWidget(self.stack, 1)
        root.addLayout(body, 1)

    def _on_nav_changed(self, row: int) -> None:
        self.stack.setCurrentIndex(row)

    # ——— 概览 ———
    def _build_overview_page(self) -> None:
        w = QWidget()
        lay = QVBoxLayout(w)
        form = QFormLayout()
        self.ov_session = QLabel()
        self.ov_cwd = QLabel(self._project_dir or "(未绑定项目)")
        self.ov_cli = QLabel("由 claude-agent-sdk 自动探查")
        self.ov_resume = QLabel()
        self.ov_preset = QLabel()
        form.addRow("session_id:", self.ov_session)
        form.addRow("cwd:", self.ov_cwd)
        form.addRow("cli_path:", self.ov_cli)
        form.addRow("resume:", self.ov_resume)
        form.addRow("当前预设:", self.ov_preset)
        lay.addLayout(form)
        lay.addStretch()
        self._pages["概览"] = w

    # ——— 工具 ———
    def _build_tools_page(self) -> None:
        w = QWidget()
        lay = QVBoxLayout(w)

        lay.addWidget(QLabel("项目允许的工具（来自 Claude 工具全集）"))
        hint = QLabel("勾选 = 自动放行；未勾选 = AI 仍可调用该工具，但需你确认（拒绝请到「权限」页加规则）。")
        hint.setWordWrap(True)
        hint.setStyleSheet("color: gray;")
        lay.addWidget(hint)

        self.tool_search = QLineEdit()
        self.tool_search.setPlaceholderText("搜索工具名…")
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
        custom_bar.addWidget(QLabel("自定义工具（python 插件 / MCP 服务）："))
        custom_btn = QPushButton("管理自定义工具…")
        custom_btn.setToolTip("python 插件即 type=sdk 的 MCP 服务器，交由右侧「MCP」页管理")
        custom_btn.clicked.connect(lambda: self.nav.setCurrentRow(self._nav_row("MCP")))
        custom_bar.addWidget(custom_btn)
        custom_bar.addStretch()
        lay.addLayout(custom_bar)

        self._hook_dirty(self.tool_allowed)
        self._pages["工具"] = w

    def _nav_row(self, label: str) -> int:
        """按标签找导航行号（nav 行序 = 页面加入 stack 的顺序）。"""
        for i in range(self.nav.count()):
            if self.nav.item(i).text() == label:
                return i
        return 0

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
        self.permission_mode = QComboBox()
        for val, label in _PERMISSION_MODES:
            self.permission_mode.addItem(label, val)
        form.addRow("权限模式:", self.permission_mode)
        self.permission_prompt_tool = QLineEdit()
        form.addRow("权限提示工具名:", self.permission_prompt_tool)
        lay.addLayout(form)

        lay.addWidget(QLabel("拒绝规则（disallowed_tools，每行一条）:"))
        tip = QLabel("作用域规则如 Bash(rm *) 会在所有权限模式下拒绝该匹配调用；"
                     "裸名称如 WebSearch 会把该工具从模型上下文中整个移除（AI 无法使用）。")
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
        lay.addWidget(QLabel("本项目使用的技能（勾选 = AI 调用时注入技能模板）"))
        tip = QLabel("勾选后，AI 运行时会把这些技能的模板与 # 简述拼到提示词前部，"
                     "告诉 AI 该技能的用途。来源：设置里的技能库路径（settings.skill_path）。")
        tip.setWordWrap(True)
        tip.setStyleSheet("color: gray;")
        lay.addWidget(tip)
        self.skill_list = QListWidget()
        self.skill_list.setAlternatingRowColors(True)
        self.skill_list.setToolTip("勾选 = AI 调用时注入该技能模板")
        lay.addWidget(self.skill_list, 1)
        self._hook_dirty(self.skill_list)
        self._pages["技能"] = w

    # ——— 项目规格 ———
    def _build_spec_page(self) -> None:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.addWidget(QLabel("项目规格（规格要求与约束）"))
        tip = QLabel("写本项目必须遵循的规格/约束（编码规范、架构要求、禁止事项、验收标准等）。\n"
                     "执行 AI 时，这段文字会作为「项目规格」章节注入系统提示词，用于规范本项目。")
        tip.setWordWrap(True)
        tip.setStyleSheet("color: gray;")
        lay.addWidget(tip)

        self.spec_text = QPlainTextEdit()
        self.spec_text.setPlaceholderText(
            "例：\n"
            "# 编码规范\n"
            "- 遵循项目现有代码风格，模块高内聚低耦合\n"
            "# 约束\n"
            "- 禁止直接修改 .workbuddy/ 下的生成产物\n"
            "- 提交前必须通过测试\n"
        )
        lay.addWidget(self.spec_text, 1)

        self.spec_count = QLabel("0 字符")
        lay.addWidget(self.spec_count)
        self.spec_text.textChanged.connect(self._on_spec_changed)
        self._hook_dirty(self.spec_text)
        self._pages["项目规格"] = w

    def _on_spec_changed(self) -> None:
        self.spec_count.setText(f"{len(self.spec_text.toPlainText())} 字符")
        self._mark_dirty()

    # ——— 提示词 ———
    def _build_prompt_page(self) -> None:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.addWidget(QLabel("提示词预设:"))
        self.prompt_preset = QComboBox()
        self.prompt_preset.addItems(_PRESET_NAMES)
        lay.addWidget(self.prompt_preset)
        self.prompt_preset.currentTextChanged.connect(self._on_prompt_preset_changed)

        self.preset_preview = QPlainTextEdit()
        self.preset_preview.setReadOnly(True)
        self.preset_preview.setMaximumHeight(120)
        lay.addWidget(QLabel("预设效果预览:"))
        lay.addWidget(self.preset_preview)

        lay.addWidget(QLabel("追加内容（Markdown，会拼到 AI 系统提示词末尾）:"))
        self.prompt_append = QPlainTextEdit()
        lay.addWidget(self.prompt_append, 1)
        self.prompt_count = QLabel("0 字符")
        lay.addWidget(self.prompt_count)
        reset_btn = QPushButton("恢复默认（清空追加）")
        reset_btn.clicked.connect(lambda: self.prompt_append.clear())
        lay.addWidget(reset_btn)
        self.prompt_append.textChanged.connect(self._on_prompt_append_changed)
        self._hook_dirty(self.prompt_preset)
        self._hook_dirty(self.prompt_append)
        self._pages["提示词"] = w

    def _on_prompt_preset_changed(self) -> None:
        self._render_preset_preview()

    def _on_prompt_append_changed(self) -> None:
        self.prompt_count.setText(f"{len(self.prompt_append.toPlainText())} 字符")
        self._mark_dirty()

    def _render_preset_preview(self) -> None:
        name = self.prompt_preset.currentText()
        preset = ai_config.load_presets().get(name, {})
        self.preset_preview.setPlainText(json.dumps(preset, ensure_ascii=False, indent=2) if preset else "(内置预设无额外字段)")

    # ——— MCP ———
    def _build_mcp_page(self) -> None:
        w = QWidget()
        lay = QVBoxLayout(w)
        self.mcp_table = QTableWidget(0, 4)
        self.mcp_table.setHorizontalHeaderLabels(["名称", "类型(sdk/stdio)", "command/url", "env(K=V;…)"])
        self.mcp_table.horizontalHeader().setStretchLastSection(True)
        lay.addWidget(self.mcp_table, 1)
        bar = QHBoxLayout()
        for label, slot in [("添加", self._mcp_add), ("删除选中", self._mcp_remove), ("测试连接", self._mcp_test)]:
            b = QPushButton(label)
            b.clicked.connect(slot)
            bar.addWidget(b)
        bar.addStretch()
        lay.addLayout(bar)
        self._pages["MCP"] = w

    def _mcp_add(self) -> None:
        r = self.mcp_table.rowCount()
        self.mcp_table.insertRow(r)
        for c in range(4):
            item = QTableWidgetItem("")
            if c == 1:
                item.setText("stdio")
            self.mcp_table.setItem(r, c, item)
        self.mcp_table.setCurrentCell(r, 0)
        self._mark_dirty()

    def _mcp_remove(self) -> None:
        row = self.mcp_table.currentRow()
        if row >= 0:
            self.mcp_table.removeRow(row)
            self._mark_dirty()

    def _mcp_test(self) -> None:
        row = self.mcp_table.currentRow()
        if row < 0 or not self.mcp_table.item(row, 2):
            QMessageBox.information(self, "测试连接", "请先选中要测试的行")
            return
        target = self.mcp_table.item(row, 2).text().strip()
        ok, ms, detail = ai_config.ping_endpoint(target)
        QMessageBox.information(self, "测试连接",
                                f"{'✅ 可达' if ok else '❌ 不可达'} ({(int(ms))} ms)\n{detail}")

    def _mcp_collect(self) -> list[dict]:
        out = []
        for r in range(self.mcp_table.rowCount()):
            def _cell(i: int) -> str:
                it = self.mcp_table.item(r, i)
                return it.text().strip() if it else ""
            name, mtype, target, env = _cell(0), _cell(1), _cell(2), _cell(3)
            if not name:
                continue
            entry: dict = {"name": name, "type": mtype or "stdio"}
            if mtype == "sdk":
                entry["url"] = target
            else:
                entry["command"] = target
            if env:
                entry["env"] = dict(kv.split("=", 1) for kv in env.split(";") if "=" in kv)
            out.append(entry)
        return out

    # ——— 模型 ———
    def _build_model_page(self) -> None:
        w = QWidget()
        lay = QVBoxLayout(w)
        form = QFormLayout()
        self.model_edit = QLineEdit()
        self.fallback_edit = QLineEdit()
        form.addRow("model:", self.model_edit)
        form.addRow("fallback_model:", self.fallback_edit)
        lay.addLayout(form)
        lay.addWidget(QLabel("各梯度模型（可独立覆盖，留空用默认）:"))
        grid = QGridLayout()
        self.tier_edits: dict[str, QLineEdit] = {}
        for i, tier in enumerate(["opus", "haiku", "sonnet", "fable"]):
            grid.addWidget(QLabel(tier + ":"), i, 0)
            ed = QLineEdit()
            self.tier_edits[tier] = ed
            grid.addWidget(ed, i, 1)
        lay.addLayout(grid)
        sync_btn = QPushButton("从环境变量同步")
        sync_btn.clicked.connect(self._on_sync_model_env)
        lay.addWidget(sync_btn)

        # 费用单价（USD/百万 token，留 0 表示未配置→回退网关注）
        lay.addSpacing(10)
        lay.addWidget(QLabel("模型单价（USD / 百万 token，0 = 未配置）:"))
        price_form = QFormLayout()
        self.price_input = QDoubleSpinBox()
        self.price_input.setRange(0, 9999); self.price_input.setDecimals(4)
        self.price_output = QDoubleSpinBox()
        self.price_output.setRange(0, 9999); self.price_output.setDecimals(4)
        self.price_cache_read = QDoubleSpinBox()
        self.price_cache_read.setRange(0, 9999); self.price_cache_read.setDecimals(4)
        self.price_cache_write = QDoubleSpinBox()
        self.price_cache_write.setRange(0, 9999); self.price_cache_write.setDecimals(4)
        price_form.addRow("输入:", self.price_input)
        price_form.addRow("输出:", self.price_output)
        price_form.addRow("缓存命中:", self.price_cache_read)
        price_form.addRow("缓存写入:", self.price_cache_write)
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
        self.secret_toggle = QCheckBox("显示敏感值")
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
        QMessageBox.information(self, "已复制", f"已复制 {len(lines)} 条环境变量")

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
        self.max_turns = QSpinBox(); self.max_turns.setRange(0, 999); self.max_turns.setToolTip("0 = 无限")
        form.addRow("max_turns (0=无限):", self.max_turns)
        self.max_budget = QDoubleSpinBox(); self.max_budget.setRange(0, 10000); self.max_budget.setDecimals(2)
        self.max_budget.setSuffix(" USD"); self.max_budget.setToolTip("0 = 不限制")
        form.addRow("max_budget_usd:", self.max_budget)
        self.continue_cv = QCheckBox("continue_conversation")
        form.addRow("", self.continue_cv)
        self.max_thinking = QSpinBox(); self.max_thinking.setRange(0, 500000); self.max_thinking.setToolTip("0 = 未设置")
        form.addRow("max_thinking_tokens:", self.max_thinking)
        self.thinking = QCheckBox("thinking")
        form.addRow("", self.thinking)
        self.effort = QComboBox(); self.effort.addItems(["low", "medium", "high"])
        form.addRow("effort:", self.effort)
        self.output_format = QComboBox(); self.output_format.addItems(["stream-json", "text", "json"])
        self.output_format.setToolTip("stream-json 为流式输出默认，改动可能影响流式渲染")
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
        self.enable_store = QCheckBox("enable_session_store（会话镜像持久化）")
        form.addRow("", self.enable_store)
        self.store_flush = QComboBox(); self.store_flush.addItems(["batched", "immediate"])
        form.addRow("session_store_flush:", self.store_flush)
        lay.addLayout(form)
        lay.addWidget(QLabel("— 以下高级字段本期只读展示（不做编辑） —"))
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
        finally:
            self._loading = False

    def _load_pages_inner(self) -> None:
        cfg = self._config
        # 概览
        self.ov_session.setText(ai_config.read_project_session_id(self._project_dir) or "(无)")
        self.ov_resume.setText("是" if self.ov_session.text() != "(无)" else "否")
        self.ov_preset.setText(cfg.system_prompt_preset)
        # 工具
        self.tool_search.clear()
        self._fill_checklist(self.tool_allowed, _tool_catalog(cfg), cfg.allowed_tools)
        self._tool_checked = set(cfg.allowed_tools or [])
        # 权限
        for i in range(self.permission_mode.count()):
            if self.permission_mode.itemData(i) == cfg.permission_mode:
                self.permission_mode.setCurrentIndex(i)
        self.permission_prompt_tool.setText(cfg.permission_prompt_tool_name)
        self.perm_deny.setPlainText("\n".join(cfg.disallowed_tools or []))
        # 技能
        self._fill_skills(cfg.skills or [])
        # 项目规格
        self.spec_text.setPlainText(cfg.project_spec)
        self.spec_count.setText(f"{len(cfg.project_spec)} 字符")
        # 提示词
        self.prompt_preset.setCurrentText(cfg.system_prompt_preset)
        self.prompt_append.setPlainText(cfg.system_prompt_append)
        self._render_preset_preview()
        self.prompt_count.setText(f"{len(cfg.system_prompt_append)} 字符")
        # MCP
        self._fill_mcp(cfg.mcp_servers)
        # 模型
        self.model_edit.setText(cfg.model)
        self.fallback_edit.setText(cfg.fallback_model)
        for tier, ed in self.tier_edits.items():
            ed.setText((cfg.tier_models or {}).get(tier, ""))
        self.price_input.setValue(cfg.price_input_per_m or 0)
        self.price_output.setValue(cfg.price_output_per_m or 0)
        self.price_cache_read.setValue(cfg.price_cache_read_per_m or 0)
        self.price_cache_write.setValue(cfg.price_cache_write_per_m or 0)
        # 环境
        self._fill_env(cfg.env_vars)
        # 会话
        self.max_turns.setValue(cfg.max_turns if cfg.max_turns else 0)
        self.max_budget.setValue(cfg.max_budget_usd or 0)
        self.continue_cv.setChecked(cfg.continue_conversation)
        self.max_thinking.setValue(cfg.max_thinking_tokens or 0)
        self.thinking.setChecked(cfg.thinking)
        self.effort.setCurrentText(cfg.effort or "medium")
        self.output_format.setCurrentText(cfg.output_format or "stream-json")
        # 高级
        self.enable_store.setChecked(cfg.enable_session_store)
        self.store_flush.setCurrentText(cfg.session_store_flush or "batched")

    def _fill_checklist(self, lw: QListWidget, catalog: list[str], checked: list[str]) -> None:
        lw.clear()
        cset = set(checked)
        for t in catalog:
            item = QListWidgetItem(t)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked if t in cset else Qt.CheckState.Unchecked)
            lw.addItem(item)
        self._hook_dirty(lw)

    def _fill_skills(self, checked: list[str]) -> None:
        self.skill_list.clear()
        cset = set(checked)
        catalog = ai_config.get_skill_catalog(self._skill_path)
        if not catalog:
            item = QListWidgetItem("（未发现技能，请在设置中配置技能库路径）")
            item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsSelectable)
            item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsUserCheckable)
            self.skill_list.addItem(item)
            return
        for s in catalog:
            text = (f"{s['name']}  —  {s['description']}" if s.get("description")
                    else str(s["name"]))
            item = QListWidgetItem(text)
            item.setData(Qt.ItemDataRole.UserRole, s["name"])
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked if s["name"] in cset else Qt.CheckState.Unchecked)
            self.skill_list.addItem(item)
        self._hook_dirty(self.skill_list)

    def _fill_mcp(self, servers: list[dict]) -> None:
        self.mcp_table.setRowCount(0)
        for entry in servers or []:
            r = self.mcp_table.rowCount()
            self.mcp_table.insertRow(r)
            mtype = entry.get("type", "stdio")
            target = entry.get("url") if mtype == "sdk" else entry.get("command")
            env = entry.get("env") or {}
            env_str = ";".join(f"{k}={v}" for k, v in env.items())
            for c, val in enumerate([entry.get("name", ""), mtype, target or "", env_str]):
                item = QTableWidgetItem(str(val))
                self.mcp_table.setItem(r, c, item)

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
        cfg = self._config
        # 工具 —— 从权威勾选集收集（搜索过滤只是显示，不改变该集合）
        cfg.allowed_tools = [t for t in _tool_catalog(self._config) if t in self._tool_checked]
        # 权限
        cfg.disallowed_tools = [line.strip() for line in self.perm_deny.toPlainText().splitlines() if line.strip()]
        cfg.permission_mode = self.permission_mode.currentData()
        cfg.permission_prompt_tool_name = self.permission_prompt_tool.text().strip()
        # 技能
        cfg.skills = [self.skill_list.item(i).data(Qt.ItemDataRole.UserRole)
                      for i in range(self.skill_list.count())
                      if self.skill_list.item(i).checkState() == Qt.CheckState.Checked
                      and self.skill_list.item(i).data(Qt.ItemDataRole.UserRole)]
        # 项目规格
        cfg.project_spec = self.spec_text.toPlainText()
        # 提示词
        cfg.system_prompt_preset = self.prompt_preset.currentText()
        cfg.system_prompt_append = self.prompt_append.toPlainText()
        # MCP
        cfg.mcp_servers = self._mcp_collect()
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
        return cfg

    # ============================================================
    # 动作
    # ============================================================

    def _validate(self, cfg: AIProjectConfig) -> str | None:
        if not cfg.model.strip():
            return "model 不能为空"
        if cfg.max_budget_usd is not None and cfg.max_budget_usd < 0:
            return "max_budget_usd 不能为负数"
        for e in cfg.mcp_servers:
            if e.get("type") == "sdk" and "url" not in e:
                return f"MCP 服务器 {e.get('name','')} 缺少 url"
        for e in cfg.env_vars:
            if not str(e.get("key", "")).strip():
                return "环境变量存在空 key"
        return None

    def _on_apply(self) -> None:
        cfg = self._collect_all()
        err = self._validate(cfg)
        if err:
            QMessageBox.warning(self, "校验失败", err)
            return
        try:
            path = ai_config.save_config(self._project_dir, cfg)
        except Exception as e:  # noqa: BLE001
            QMessageBox.critical(self, "保存失败", str(e))
            return
        self._config = cfg
        self._baseline = ai_config.to_dict(cfg)
        self._dirty = False
        self._update_dirty_label()
        QMessageBox.information(self, "已保存", f"配置已写入:\n{path}")

    def _on_restart_session(self) -> None:
        self.restart_session_requested.emit()
        self.accept()

    def _on_export(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "导出配置", "ai_config.json",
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
            QMessageBox.information(self, "已导出", f"已导出到:\n{path}")
        except Exception as e:  # noqa: BLE001
            QMessageBox.critical(self, "导出失败", str(e))

    def _on_preset_load(self) -> None:
        name = self.preset_combo.currentText()
        self._reload_config(ai_config.apply_preset(name, self._config))

    def _on_preset_save(self) -> None:
        from PyQt6.QtWidgets import QInputDialog
        name, ok = QInputDialog.getText(self, "存为预设", "预设名称:")
        if not ok or not name.strip():
            return
        ai_config.save_as_preset(name.strip(), self._collect_all())
        self.preset_combo.clear()
        self.preset_combo.addItems(ai_config.list_presets())
        self.preset_combo.setCurrentText(name.strip())

    def _on_preset_import(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "导入预设", "", "JSON (*.json);;YAML (*.yaml)")
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f) if path.lower().endswith(".json") else __import__("yaml").safe_load(f)
            if isinstance(data, dict):
                ai_config.save_as_preset(os.path.basename(path).rsplit(".", 1)[0], ai_config.from_dict(data))
                self._refresh_preset_combo()
        except Exception as e:  # noqa: BLE001
            QMessageBox.warning(self, "导入失败", str(e))

    def _on_preset_export(self) -> None:
        name = self.preset_combo.currentText()
        path, _ = QFileDialog.getSaveFileName(self, "导出预设", f"{name}.json", "JSON (*.json);;YAML (*.yaml)")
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
            QMessageBox.warning(self, "导出失败", str(e))

    def _refresh_preset_combo(self) -> None:
        self.preset_combo.clear()
        self.preset_combo.addItems(ai_config.list_presets())

    def _reload_config(self, cfg: AIProjectConfig) -> None:
        self._config = cfg
        self._baseline = ai_config.to_dict(cfg)
        self._load_pages()
        self._mark_dirty()

    # ============================================================
    # 连接状态
    # ============================================================

    def _start_ping_timer(self) -> None:
        self._timer = QTimer(self)
        self._timer.setInterval(30_000)
        self._timer.timeout.connect(self._ping)
        self._timer.start()
        self._ping()

    def _ping(self) -> None:
        self._endpoint = ai_config.resolve_endpoint(self._config)
        if not self._endpoint:
            self._set_status("gray", "未配置 ANTHROPIC_BASE_URL", "在环境变量页配置 ANTHROPIC_BASE_URL 后即可监测")
            return
        ok, ms, detail = ai_config.ping_endpoint(self._endpoint, timeout=3.0)
        if not ok:
            self._set_status("red", "不可达", f"{self._endpoint}\n{detail}")
        elif ms < 300:
            self._set_status("green", f"正常 ({int(ms)}ms)", f"{self._endpoint}\n{detail}")
        elif ms < 1000:
            self._set_status("yellow", f"延迟高 ({int(ms)}ms)", f"{self._endpoint}\n{detail}")
        else:
            self._set_status("yellow", f"延迟高 ({int(ms)}ms)", f"{self._endpoint}\n{detail}")

    def _set_status(self, color: str, text: str, tooltip: str) -> None:
        self._last_status = (color, text, tooltip)
        self.status_dot.setStyleSheet(f"color: {color};")
        self.status_label.setText(f"连接状态: {text}")
        self.status_label.setToolTip(tooltip)

    # ============================================================
    # 脏标记
    # ============================================================

    def _hook_dirty(self, ctrl) -> None:
        """把任意控件的可编辑信号接到脏标记。"""
        s = getattr(ctrl, "editingFinished", None)
        if s is not None:
            s.connect(self._mark_dirty)
        s = getattr(ctrl, "textChanged", None)
        if s is not None:
            s.connect(self._mark_dirty)
        s = getattr(ctrl, "currentTextChanged", None)
        if s is not None:
            s.connect(self._mark_dirty)
        s = getattr(ctrl, "toggled", None)
        if s is not None:
            s.connect(self._mark_dirty)
        s = getattr(ctrl, "itemChanged", None)
        if s is not None:
            s.connect(self._mark_dirty)
        s = getattr(ctrl, "cellChanged", None)
        if s is not None:
            s.connect(self._mark_dirty)

    def _mark_dirty(self, *a) -> None:
        if self._loading:
            return
        self._dirty = True
        self._update_dirty_label()

    def _update_dirty_label(self) -> None:
        self.dirty_label.setVisible(self._dirty)
