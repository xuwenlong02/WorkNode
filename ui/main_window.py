"""主窗口 - 左侧菜单、顶部工具栏、中间工作区、底部Dock输出窗口"""

import os
import shutil
from dataclasses import dataclass, field
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QTextEdit,
    QStackedWidget, QToolBar, QLabel, QFrame,
    QMessageBox, QListWidget, QListWidgetItem,
    QDockWidget,
    QSizePolicy,
)
from typing import Callable, Optional
from PyQt6.QtCore import Qt, QSize, pyqtSignal, QSettings, QByteArray, QTimer
from PyQt6.QtGui import QAction, QFont, QTextDocument

from ui.start_work import StartWorkPanel
from ui.work_products import WorkProductsPanel
from ui.repo_manager import RepoManagerPanel
from ui.skill_manager import SkillManagerPanel
from ui.settings_panel import SettingsPanel
# from ui.knowledge_base_panel import KnowledgeBasePanel
from ui.terminal_widget import TerminalWidget, find_git_bash
from ui.markdown_preview import MarkdownPreview
from ui.editor import EditorPanel
from core.ai_module import run_claude, ClaudeConfig
from core.ai_module.task_queue import TASK_TOOLS
from core.ai_output import (
    read_ai_output,
    append_ai_output as append_ai_out_file,
)


# ──────────────────────────── 终端注册表 ────────────────────────────

@dataclass
class TerminalEntry:
    """单个终端的注册信息。

    新增终端类型只需在 TERMINAL_REGISTRY 中添加一项即可，无需修改其他代码。
    """
    key: str                          # 内部标识（如 "powershell"）
    display_name: str                 # 显示名称（如 "PowerShell"）
    widget_attr: str                  # MainWindow 上的 widget 属性名
    dock_attr: str                    # MainWindow 上的 dock 属性名
    aliases: list[str] = field(default_factory=list)  # 外部别名（如 ["ps", "pwsh"]）
    # check_available: 返回 True 表示终端可用；None 表示始终可用
    check_available: Callable[[], bool] | None = None
    # build_widget: 创建 TerminalWidget 实例；None 表示使用默认构建方式
    build_widget: Callable[[], TerminalWidget] | None = None

    def matches(self, terminal_type: str) -> bool:
        """判断给定的终端类型字符串是否匹配此终端。"""
        t = terminal_type.lower()
        if t == self.key.lower():
            return True
        for alias in self.aliases:
            if t == alias.lower():
                return True
        return False


# ── 可用性检查函数 ──

def _check_powershell_available() -> bool:
    return shutil.which("powershell.exe") is not None


def _check_wsl_available() -> bool:
    return shutil.which("wsl.exe") is not None


def _check_gitbash_available() -> bool:
    path = find_git_bash()
    return path != "bash" and os.path.isfile(path)


def _build_powershell_widget() -> TerminalWidget:
    return TerminalWidget("PowerShell", "powershell.exe", [])


def _build_wsl_widget() -> TerminalWidget:
    return TerminalWidget("WSL", "wsl.exe", [])


def _build_gitbash_widget() -> TerminalWidget:
    return TerminalWidget("GitBash", find_git_bash(), ["--login", "-i"])


# 全局终端注册表：新增终端只需在此列表中添加一项
TERMINAL_REGISTRY: list[TerminalEntry] = [
    TerminalEntry(
        "powerShell", "PowerShell", "ps_widget", "dock_ps",
        aliases=["ps", "pwsh"],
        check_available=_check_powershell_available,
        build_widget=_build_powershell_widget,
    ),
    TerminalEntry(
        "wsl", "WSL", "wsl_widget", "dock_wsl",
        check_available=_check_wsl_available,
        build_widget=_build_wsl_widget,
    ),
    TerminalEntry(
        "gitbash", "Git Bash", "gitbash_widget", "dock_gitbash",
        aliases=["git_bash", "git-bash", "bash"],
        check_available=_check_gitbash_available,
        build_widget=_build_gitbash_widget,
    ),
]


def _resolve_terminal(main_window, terminal_type: str) -> tuple[TerminalEntry | None,
                                                                  QDockWidget | None,
                                                                  TerminalWidget | None]:
    """根据终端类型字符串，从 MainWindow 中查找对应的终端组件。"""
    for entry in TERMINAL_REGISTRY:
        if entry.matches(terminal_type):
            dock = getattr(main_window, entry.dock_attr, None)
            widget = getattr(main_window, entry.widget_attr, None)
            return entry, dock, widget
    return None, None, None


class MainWindow(QMainWindow):
    """WorkBuddy 主窗口类"""

    # 页面切换信号，参数为页面索引
    page_changed = pyqtSignal(int)
    # AI 输出跨线程投递信号（后台 asyncio 线程 → 主线程，安全操作 Qt 控件）
    ai_output_signal = pyqtSignal(str, str)   # (text, subtype)
    ai_error_signal = pyqtSignal(str)         # (text)
    ai_finished_signal = pyqtSignal(int)      # (exit_code)
    ai_usage_signal = pyqtSignal(dict)        # (usage_dict)
    # AI 提问信号（后台线程 → 主线程渲染问题卡片）：(question_id, payload_json)
    ai_ask_user_signal = pyqtSignal(str, str)
    # 任务列表快照信号（后台 asyncio 线程 → 主线程渲染任务看板）：(items_json)
    ai_task_list_signal = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("WorkBuddy")
        self.resize(1400, 900)

        # 当前命令进程引用
        self._cmd_process = None

        # Task 工具调用的 action_id 集合（这些工具的零散块不展示，统一进任务看板）
        self._task_tool_ids: set[str] = set()
        # 上次展示的 SystemMessage 状态行（连续相同去重，避免刷屏）
        self._last_system_line = ""
        # 当前项目 AI 输出记录文件路径（未加载项目时为 None，不持久化）
        self._ai_out_project_dir: str | None = None
        # AI 输出目标控件：默认 None = 开始工作的 AI 输出 Dock（含文件持久化）；
        # 非 None（如 SKILL 面板的自带输出区）时流式输出路由到该控件
        self._ai_output_target: MarkdownPreview | None = None

        self._setup_ui()
        self._connect_signals()

        # 加载保存的布局
        self._load_layout()

    def _setup_ui(self) -> None:
        """初始化用户界面 - 全部使用 Dock 布局，支持自由调整"""
        # 启用 Dock 嵌套和标签化
        self.setDockNestingEnabled(True)
        self.setDockOptions(
            QMainWindow.DockOption.AllowNestedDocks |
            QMainWindow.DockOption.AllowTabbedDocks
        )

        # 设置角落：左下角归属底部 Dock 区域
        self.setCorner(Qt.Corner.BottomLeftCorner, Qt.DockWidgetArea.BottomDockWidgetArea)

        # 隐藏中央部件（所有区域都用 Dock）
        self.setCentralWidget(QWidget())

        # ===== 顶部工具栏 =====
        self.toolbar = QToolBar("主工具栏")
        self.toolbar.setObjectName("主工具栏")
        self.toolbar.setMovable(False)
        self.toolbar.setFloatable(False)
        self.addToolBar(self.toolbar)

        # 添加工具栏按钮
        self.action_refresh = QAction("🔄 刷新", self)
        self.toolbar.addAction(self.action_refresh)

        self.action_settings = QAction("⚙️ 设置", self)
        self.toolbar.addAction(self.action_settings)

        # ===== 创建面板 =====
        self.start_work_panel = StartWorkPanel()
        self.work_products_panel = WorkProductsPanel()
        self.repo_manager_panel = RepoManagerPanel()
        self.skill_manager_panel = SkillManagerPanel()
        # self.knowledge_base_panel = KnowledgeBasePanel()
        self.settings_panel = SettingsPanel()
        self.editor_panel = EditorPanel()

        # 中间工作区（堆叠部件）
        self.stacked_widget = QStackedWidget()
        self.stacked_widget.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.stacked_widget.addWidget(self.start_work_panel)      # 0 - 开始工作
        self.stacked_widget.addWidget(self.work_products_panel)   # 1 - 工作产出
        self.stacked_widget.addWidget(self.repo_manager_panel)    # 2 - 库管理
        self.stacked_widget.addWidget(self.skill_manager_panel)   # 3 - SKILL管理
        # self.stacked_widget.addWidget(self.knowledge_base_panel)  # 4 - 知识库
        self.stacked_widget.addWidget(self.settings_panel)        # 4 - 设置

        # ===== 左侧导航栏 Dock =====
        self.menu_list = QListWidget()
        self.menu_list.setMaximumWidth(180)
        self.menu_list.setMinimumWidth(120)
        self.menu_list.setFrameShape(QFrame.Shape.NoFrame)
        self.menu_list.setSpacing(4)
        self.menu_list.setFont(QFont("Microsoft YaHei", 11))

        # 添加菜单项
        menu_items = [
            ("开始工作", "start"),
            ("工作产出", "products"),
            ("库管理", "repos"),
            ("SKILL管理", "skills"),
            # ("知识库", "knowledge"),
            ("设置", "settings"),
        ]
        for text, data in menu_items:
            item = QListWidgetItem(text)
            item.setData(Qt.ItemDataRole.UserRole, data)
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.menu_list.addItem(item)

        # 设置菜单样式
        self.menu_list.setStyleSheet("""
            QListWidget {
                background-color: #2c3e50;
                color: #ecf0f1;
                padding: 8px;
            }
            QListWidget::item {
                padding: 12px;
                border-radius: 4px;
                margin: 2px 0;
            }
            QListWidget::item:selected {
                background-color: #3498db;
                color: white;
            }
            QListWidget::item:hover {
                background-color: #34495e;
            }
        """)

        self.dock_nav = self._create_dock(
            "导航",
            QDockWidget.DockWidgetFeature.DockWidgetMovable |
            QDockWidget.DockWidgetFeature.DockWidgetClosable,
            Qt.DockWidgetArea.LeftDockWidgetArea,
            self.menu_list,
        )

        # ===== 中间主视图 Dock =====
        self.dock_center = self._create_dock(
            "主视图",
            QDockWidget.DockWidgetFeature.DockWidgetMovable |
            QDockWidget.DockWidgetFeature.DockWidgetClosable,
            Qt.DockWidgetArea.RightDockWidgetArea,
            self.stacked_widget,
        )
        # 隐藏主视图 Dock 的标题栏，节省空间
        self.dock_center.setTitleBarWidget(QWidget())

        # ===== 底部输出 Dock =====
        self._setup_dock_output()

    def showEvent(self, event) -> None:
        """窗口首次显示时触发，确保第一个菜单项的 on_show 被调用"""
        super().showEvent(event)
        # 延迟触发一次，确保所有 UI 初始化完成
        # 只在首次显示时设置默认页面，避免隐藏/最小化后切回时重置
        if not hasattr(self, '_first_shown'):
            QTimer.singleShot(0, lambda: self.menu_list.setCurrentRow(0))
            self._first_shown = True

    def _setup_dock_output(self) -> None:
        """设置底部 Dock 输出面板（参考 MainWindow.cpp 的 createDock 模式）

        所有输出 Dock（AI 输出 / Log / 终端 / 代码编辑器）仅在「开始工作」界面显示，
        切换其它页面时由 _on_menu_changed 隐藏。
        """
        self._output_docks: list[QDockWidget] = []

        # --- AI 输出 Dock ---
        self.ai_output = MarkdownPreview()
        self.ai_output.execute_command.connect(self._on_execute_command)
        self.dock_ai_output = self._create_dock(
            "AI 输出",
            QDockWidget.DockWidgetFeature.DockWidgetMovable |
            QDockWidget.DockWidgetFeature.DockWidgetClosable,
            Qt.DockWidgetArea.RightDockWidgetArea,
            self.ai_output,
        )
        self._output_docks.append(self.dock_ai_output)

        # --- Log 输出 Dock ---
        self.log_output = QTextEdit()
        self.log_output.setReadOnly(True)
        self.log_output.setStyleSheet(
            "font-family: Consolas, monospace; font-size: 12px; background-color: #f8f9fa;"
        )
        self.dock_log_output = self._create_dock(
            "Log",
            QDockWidget.DockWidgetFeature.DockWidgetMovable |
            QDockWidget.DockWidgetFeature.DockWidgetClosable,
            Qt.DockWidgetArea.RightDockWidgetArea,
            self.log_output,
        )
        self._output_docks.append(self.dock_log_output)

        # --- 终端命令窗口 Docks（由注册表驱动，自动跳过不可用的终端） ---
        _prev_dock = self.dock_log_output
        for entry in TERMINAL_REGISTRY:
            if entry.check_available is not None and not entry.check_available():
                continue  # 终端不可用，跳过
            widget = entry.build_widget() if entry.build_widget else TerminalWidget(entry.key, entry.key, [])
            dock = self._create_dock(
                entry.display_name,
                QDockWidget.DockWidgetFeature.DockWidgetMovable |
                QDockWidget.DockWidgetFeature.DockWidgetClosable,
                Qt.DockWidgetArea.RightDockWidgetArea,
                widget,
            )
            setattr(self, entry.widget_attr, widget)
            setattr(self, entry.dock_attr, dock)
            self.tabifyDockWidget(_prev_dock, dock)
            self._output_docks.append(dock)
            _prev_dock = dock

        # --- 代码编辑器 Dock ---
        self.editor_panel = EditorPanel()
        self.dock_editor = self._create_dock(
            "代码编辑器",
            QDockWidget.DockWidgetFeature.DockWidgetMovable |
            QDockWidget.DockWidgetFeature.DockWidgetClosable,
            Qt.DockWidgetArea.RightDockWidgetArea,
            self.editor_panel,
        )
        self.tabifyDockWidget(_prev_dock, self.dock_editor)
        self._output_docks.append(self.dock_editor)

        # 用 splitDockWidget 垂直分割：主视图在上，输出面板在下
        self.splitDockWidget(self.dock_center, self.dock_ai_output, Qt.Orientation.Vertical)

        # 初始默认激活 AI 输出 tab（而非 Log），避免启动停在日志页
        self.dock_ai_output.raise_()

    def _create_dock(
        self,
        title: str,
        features: QDockWidget.DockWidgetFeature,
        area: Qt.DockWidgetArea,
        widget: QWidget,
    ) -> QDockWidget:
        """创建 Dock 部件（参考 MainWindow.cpp 的 createDock）"""
        dock = QDockWidget(title, self)
        dock.setObjectName(title)
        dock.setFeatures(features)
        widget.setMinimumHeight(5)
        widget.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        dock.setWidget(widget)
        self.addDockWidget(area, dock)
        return dock


    def _connect_signals(self) -> None:
        """连接信号与槽"""
        # 菜单切换 -> 切换页面
        self.menu_list.currentRowChanged.connect(self._on_menu_changed)

        # 工具栏按钮
        self.action_refresh.triggered.connect(self._on_refresh)
        self.action_settings.triggered.connect(lambda: self.switch_page(5))

        # TerminalWidget 的信号由 TerminalWidget 自身处理，无需外部连接

        # 子面板信号连接到底部输出
        self.start_work_panel.log_signal.connect(self.append_log)
        self.start_work_panel.ai_output_signal.connect(self.append_ai_output)
        self.start_work_panel.project_loaded.connect(self._on_project_loaded)
        self.start_work_panel.ai_assistant.tool_placeholder_signal.connect(self.append_tool_placeholder)
        self.start_work_panel.ai_assistant.tool_result_signal.connect(self.append_tool_result)
        self.work_products_panel.log_signal.connect(self.append_log)
        self.repo_manager_panel.log_signal.connect(self.append_log)
        # SKILL 管理界面的 AI 输出独立（自带输出区），不连接到底部输出 Dock
        # self.knowledge_base_panel.log_signal.connect(self.append_log)

        # AI 跨线程输出信号 → 主线程槽（QueuedConnection 由默认连接自动处理跨线程）
        self.ai_output_signal.connect(self._handle_ai_output)
        self.ai_error_signal.connect(self._handle_ai_error)
        self.ai_finished_signal.connect(self._handle_ai_finished)
        self.ai_usage_signal.connect(self._handle_ai_usage)
        # AI 提问信号 → 渲染问题卡片
        self.ai_ask_user_signal.connect(self._handle_ask_user)
        # 用户作答 → 唤醒 SDK 等待中的工具 handler
        self.ai_output.ask_user_answered.connect(self._on_ask_user_answered)
        # 任务列表快照 → 渲染任务看板
        self.ai_task_list_signal.connect(self._handle_task_list)

    def _on_menu_changed(self, index: int) -> None:
        """菜单项切换时更新中间工作区"""
        if index < 0 or index >= self.stacked_widget.count():
            return

        self.stacked_widget.setCurrentIndex(index)
        self.page_changed.emit(index)

        # 输出 Dock（AI 输出 / Log / 终端 / 代码编辑器）仅「开始工作」界面显示
        is_start_page = (index == 0)
        for dock in self._output_docks:
            dock.setVisible(is_start_page)
        if is_start_page and hasattr(self, "dock_ai_output"):
            self.dock_ai_output.raise_()

        # 调用对应面板的 on_show 方法
        current_widget = self.stacked_widget.currentWidget()
        if hasattr(current_widget, 'on_show') and callable(getattr(current_widget, 'on_show')):
            current_widget.on_show()

        # 更新菜单选中样式
        for i in range(self.menu_list.count()):
            item = self.menu_list.item(i)
            if i == index:
                item.setBackground(Qt.GlobalColor.blue)
                item.setForeground(Qt.GlobalColor.white)
            else:
                item.setBackground(Qt.GlobalColor.transparent)
                item.setForeground(Qt.GlobalColor.white)

    def _on_refresh(self) -> None:
        """刷新当前页面"""
        current_widget = self.stacked_widget.currentWidget()
        if hasattr(current_widget, 'on_show') and callable(getattr(current_widget, 'on_show')):
            current_widget.on_show()
        self.append_log("页面已刷新\n")

    def switch_page(self, index: int) -> None:
        """切换到指定页面"""
        if 0 <= index < self.stacked_widget.count():
            self.menu_list.setCurrentRow(index)

    # ===== 布局保存与恢复（参考 MainWindow.cpp 的 saveLayout/loadLayout） =====

    def _save_layout(self) -> None:
        """保存窗口布局"""
        settings = QSettings("WorkBuddy", "Layout")
        settings.setValue("geometry", self.saveGeometry())
        settings.setValue("state", self.saveState())
        settings.setValue("size", self.size())

    def _load_layout(self) -> None:
        """恢复窗口布局"""
        settings = QSettings("WorkBuddy", "Layout")
        size = settings.value("size")
        if size and isinstance(size, QSize) and size.isValid():
            self.resize(size)
        geometry = settings.value("geometry")
        if geometry and isinstance(geometry, QByteArray) and not geometry.isEmpty():
            self.restoreGeometry(geometry)
        state = settings.value("state")
        if state and isinstance(state, QByteArray) and not state.isEmpty():
            self.restoreState(state)

    # ===== 输出面板公共方法 =====

    def append_log(self, text: str) -> None:
        """追加 Log 信息（不自动切换标签页，Log 优先级最低）"""
        self.log_output.append(text)
        # 不自动切换到 Log 标签页，保持当前标签页

    def append_ai_output(self, text: str) -> None:
        """追加 AI 输出（支持 Markdown 渲染），并持久化到当前项目的 ai_out.md"""
        # 记录 AI 分析过程到项目文件（无当前项目时不持久化）
        if self._ai_out_project_dir:
            append_ai_out_file(self._ai_out_project_dir, text)
        self.ai_output.append_markdown(text)
        # 自动切换到 AI 输出标签页（只在首次输出时切换，避免频繁切换导致卡顿）
        if not hasattr(self, '_ai_output_shown') or not self._ai_output_shown:
            self.dock_ai_output.raise_()
            self._ai_output_shown = True

    def _display_ai(self, text: str) -> None:
        """把 AI 文本输出到当前目标。

        默认（目标为开始工作的 AI 输出 Dock）走 append_ai_output：含 ai_out.md
        持久化与 dock 提升；SKILL 等自定义目标只显示到该控件。
        """
        target = self._ai_output_target or self.ai_output
        if target is self.ai_output:
            self.append_ai_output(text)
        else:
            target.append_markdown(text)

    def _on_project_loaded(self, project_dir: str) -> None:
        """项目切换：把 AI 输出切换到新项目的 ai_out.md 并重新加载显示。

        在 StartWorkPanel.load_project 之前触发，确保加载期间的初始化消息
        写入新项目文件，而不是残留到上一个项目。
        """
        self._ai_out_project_dir = project_dir if project_dir else None
        content = read_ai_output(project_dir) if project_dir else ""
        self.ai_output.set_markdown(content if content else "*暂无 AI 输出记录*")
        self._ai_output_shown = True
        if hasattr(self, 'dock_ai_output'):
            self.dock_ai_output.raise_()

    def append_tool_placeholder(self, tool_id: str, summary: str) -> None:
        """追加工具调用占位符"""
        self.ai_output.append_tool_placeholder(tool_id, summary)
        if not hasattr(self, '_ai_output_shown') or not self._ai_output_shown:
            self.dock_ai_output.raise_()
            self._ai_output_shown = True

    def append_tool_result(self, tool_id: str, content: str, summary: str = "", is_error: bool = False, expanded: bool = True) -> None:
        """追加工具执行结果"""
        self.ai_output.append_tool_result(tool_id, content, summary, is_error, expanded)
        if not hasattr(self, '_ai_output_shown') or not self._ai_output_shown:
            self.dock_ai_output.raise_()
            self._ai_output_shown = True

    # ── 终端路由（统一入口，外部通过此方法执行命令） ──

    def route_command_to_terminal(
        self, command: str, terminal_type: str,
        project_path: str = "", step_title: str = "",
    ) -> bool:
        """将命令路由到对应终端执行。

        新增终端类型无需修改此方法。

        Returns:
            True 表示成功路由，False 表示未找到匹配终端。
        """
        entry, dock, widget = _resolve_terminal(self, terminal_type)
        if entry is None or widget is None:
            self.append_log(f"[警告] 未知的终端类型: {terminal_type}\n")
            return False

        if dock is not None:
            dock.raise_()
        widget.set_project_info(project_path, step_title)
        # 连接命令完成信号（只连接一次）
        if not hasattr(widget, '_mw_command_connected'):
            widget.command_finished.connect(self._on_command_finished)
            widget._mw_command_connected = True
        widget.execute_command_directly(command)
        return True

    def sync_all_terminals_cwd(self, path: str) -> None:
        """同步所有终端的当前工作目录。

        新增终端类型无需修改此方法。
        """
        for entry in TERMINAL_REGISTRY:
            widget = getattr(self, entry.widget_attr, None)
            if widget is not None:
                widget.set_working_directory(path)

    # ── 内部命令执行处理 ──

    def _on_execute_command(self, command: str, terminal_type: str) -> None:
        """处理 Markdown 预览中代码块的执行请求（底部 AI 输出面板）"""
        project_path = ""
        step_title = ""
        if hasattr(self, 'start_work_panel') and self.start_work_panel._project:
            project_path = self.start_work_panel._project.local_path
            if self.start_work_panel.editor.current_step:
                step_title = self.start_work_panel.editor.current_step.title
        self.route_command_to_terminal(command, terminal_type, project_path, step_title)

    def _on_command_finished(self, command: str, filepath: str) -> None:
        """处理命令执行完成事件（从 TerminalWidget 的 command_finished 信号）"""
        if not filepath:
            return
        # 将结果添加到当前步骤
        if hasattr(self, 'start_work_panel'):
            self.start_work_panel._on_command_finished(command, filepath)

    def run_ai(
        self,
        user_prompt: str,
        system_prompt: str = "",
        cwd: str | None = None,
        add_dirs: list[str] | None = None,
        allowed_tools: list[str] | None = None,
        on_result: Callable[[str], None] | None = None,
        max_turns: int | None = None,
        model: str | None = None,
        init: bool = False,
        compact: bool = False,
        strict: bool = False,
        permission_mode: str = "acceptEdits",
        session_id: str | None = None,
        resume: bool = False,
        on_session_id: Callable[[str], None] | None = None,
        on_usage: Callable[[dict], None] | None = None,
        output_widget: MarkdownPreview | None = None,
    ) -> None:
        """
        统一的 AI 调用接口。

        封装 run_claude，自动处理：
        - system_prompt 通过 --system-prompt 传入
        - 流式输出显示到 AI 输出面板
        - subtype 过滤（只显示 assistant/success/tool 等，过滤 system:status）
        - 最终结果通过 on_result 回调返回

        Args:
            user_prompt: 用户提示词（必填）
            system_prompt: 系统提示词（通过 --system-prompt 传入）
            cwd: 工作目录，Claude 将在此目录下执行
            add_dirs: 额外要加载的目录列表
            allowed_tools: 允许的工具白名单，默认使用 DEFAULT_ALLOWED_TOOLS
            on_result: 最终结果回调（当 subtype="success" 时触发）
            max_turns: 最大对话轮数，默认 None（不限制）
            model: 指定模型（sonnet/opus/haiku 或全名）
            init: 是否执行 init 等价操作（重新扫描生成 CLAUDE.md）
            compact: 是否压缩对话历史以节省上下文
            output_widget: 自定义流式输出目标（如 SKILL 管理面板自带输出区）。
                None 时输出到「开始工作」的 AI 输出 Dock（并持久化到 ai_out.md）。
        """
        # 收集 AI 输出（用于最终结果）—— 在主线程槽里收集
        self._ai_result_parts: list[str] = []
        # 设置本次调用的输出目标（None = 默认 AI 输出 Dock）
        self._ai_output_target = output_widget
        # 保存 on_result / on_usage，供主线程槽调用
        self._ai_on_result: Optional[Callable[[str], None]] = on_result
        self._ai_on_usage: Optional[Callable[[dict], None]] = on_usage
        # 新一轮调用重置状态行去重缓存
        self._last_system_line = ""

        def _on_output(text: str, subtype: str = "") -> None:
            # 后台线程：只发信号，由主线程槽安全操作控件
            self.ai_output_signal.emit(text, subtype)

        def _on_error(text: str) -> None:
            self.ai_error_signal.emit(text)

        def _on_finished(code: int) -> None:
            self.ai_finished_signal.emit(code)

        def _on_usage(usage: dict) -> None:
            self.ai_usage_signal.emit(usage)

        def _on_ask_user(question_id: str, payload: dict) -> None:
            # 后台线程：把问题序列化后投递到主线程渲染
            import json as _json
            try:
                self.ai_ask_user_signal.emit(question_id, _json.dumps(payload, ensure_ascii=False))
            except Exception as e:
                print(f"[DEBUG] on_ask_user 投递失败: {e}")

        def _on_task_list(items: list[dict]) -> None:
            # 后台 asyncio 线程：任务快照序列化后投递到主线程渲染看板
            import json as _json
            try:
                self.ai_task_list_signal.emit(_json.dumps(items, ensure_ascii=False))
            except Exception as e:
                print(f"[DEBUG] on_task_list 投递失败: {e}")

        # 构建 ClaudeConfig
        config = ClaudeConfig(
            system_prompt=system_prompt,
            session_id=session_id,
            resume=resume,
            cwd=cwd,
            add_dirs=add_dirs,
            model=model,
            compact=compact,
            init=init,
            strict=strict,
            permission_mode=permission_mode,
            allowed_tools=allowed_tools,
            max_turns=max_turns,
            on_task_list=_on_task_list,
            on_ask_user=_on_ask_user,
        )

        # 调用底层 run_claude
        run_claude(
            user_prompt=user_prompt,
            config=config,
            on_output=_on_output,
            on_error=_on_error,
            on_finished=_on_finished,
            on_session_id=on_session_id,
            on_usage=_on_usage,
        )

    # ===== AI 跨线程输出槽（主线程执行，安全操作 Qt 控件）=====
    def _handle_ai_output(self, text: str, subtype: str) -> None:
        """主线程槽：处理 AI 输出（路由到当前目标：默认 AI 输出 Dock 或自定义控件）"""
        target = self._ai_output_target or self.ai_output
        # 只收集 success 类型的输出作为最终结果
        if subtype == "success":
            self._ai_result_parts.append(text)
        # 处理操作调用占位符
        elif subtype.startswith("tool_use("):
            action_id = subtype[9:-1]
            summary = text.strip().lstrip("🔧 ").strip()
            # Task 工具的调用不单独展示，统一进任务看板
            if self._is_task_tool_summary(summary):
                self._task_tool_ids.add(action_id)
            else:
                target.append_action_placeholder(action_id, summary)
        # 处理操作结果
        elif subtype.startswith("tool_result("):
            action_id = subtype[12:-1]
            if action_id in self._task_tool_ids:
                return  # Task 工具结果同样只进看板
            lines = text.strip().split("\n", 1)
            content = lines[1] if len(lines) > 1 else text.strip()
            is_error = lines[0].startswith("❌") if lines else False
            target.append_action_result(action_id, content, is_error=is_error)
        # 处理文件修改差异（Edit/Write）
        elif subtype.startswith("tool_diff("):
            action_id = subtype[10:-1]
            if action_id in self._task_tool_ids:
                return
            target.append_action_diff(action_id, text.strip())
        # 显示到 AI 输出面板
        elif subtype.startswith("system:"):
            # SystemMessage 状态行：连续相同去重，避免刷屏；
            # 保留变化的状态，让用户看到 AI 在持续工作而非无响应
            line = text.strip()
            if line and line != self._last_system_line:
                self._last_system_line = line
                self._display_ai(f"> {line}\n")
        else:
            if subtype == "assistant":
                self._display_ai(text)
            elif subtype == "thinking":
                # 思考过程：渲染为引用块，逐行加 > 前缀保持多段仍在一个块内
                quote = "\n".join(
                    f"> {ln}" if ln.strip() else ">"
                    for ln in text.strip().splitlines()
                )
                self._display_ai(quote + "\n")
            else:
                self._display_ai(f"[{subtype}] {text}")

    @staticmethod
    def _is_task_tool_summary(summary: str) -> bool:
        """判断工具摘要是否属于 Task 系列工具（格式如 "TaskCreate: xxx" 或裸名）"""
        tool_name = summary.split(":", 1)[0].strip()
        return tool_name in TASK_TOOLS

    def _handle_ai_error(self, text: str) -> None:
        """主线程槽：处理 AI 错误"""
        self._display_ai(f"[错误] {text}")

    def _handle_ai_finished(self, code: int) -> None:
        """主线程槽：处理 AI 完成，触发 on_result"""
        self._display_ai(f"\n=== AI 调用完成（退出码: {code}）===\n")
        if getattr(self, "_ai_on_result", None):
            full_result = "".join(self._ai_result_parts)
            self._ai_on_result(full_result)

    def _handle_ai_usage(self, usage: dict) -> None:
        """主线程槽：处理 AI usage（token 用量等），显示到面板并触发 on_usage 回调"""
        # 格式化 usage 为 Markdown 表格
        lines = ["\n---\n**Token 用量统计**\n"]
        lines.append("| 指标 | 值 |")
        lines.append("|---|---|")
        for key, value in usage.items():
            if key == "iterations":
                continue
            lines.append(f"| {key} | `{value}` |")
        self._display_ai("\n".join(lines) + "\n")
        # 触发外部 on_usage 回调
        if getattr(self, "_ai_on_usage", None):
            self._ai_on_usage(usage)

    def _handle_task_list(self, items_json: str) -> None:
        """主线程槽：渲染任务看板（完整任务列表 + 各项状态）"""
        import json as _json
        try:
            items = _json.loads(items_json)
        except Exception as e:
            print(f"[DEBUG] 解析任务快照失败: {e}")
            return
        if not isinstance(items, list) or not items:
            return
        # 确保 AI 输出面板可见（默认目标才提升 Dock）
        target = self._ai_output_target or self.ai_output
        if target is self.ai_output:
            self.dock_ai_output.raise_()
        target.update_task_list(items)

    def _handle_ask_user(self, question_id: str, payload_json: str) -> None:
        """主线程槽：渲染 AI 提问卡片。"""
        import json as _json
        try:
            payload = _json.loads(payload_json)
        except Exception as e:
            self._display_ai(f"\n[错误] 解析 AI 提问失败: {e}\n")
            return
        # 确保 AI 输出面板可见（默认目标才提升 Dock）
        target = self._ai_output_target or self.ai_output
        if target is self.ai_output:
            self.dock_ai_output.raise_()
        target.append_ask_user(question_id, payload)

    def _on_ask_user_answered(self, question_id: str, answer_json: str) -> None:
        """主线程槽：用户已作答，把答案回传给等待中的 SDK 工具 handler。"""
        import json as _json
        try:
            answer = _json.loads(answer_json)
        except Exception as e:
            print(f"[DEBUG] 解析用户回答失败: {e}")
            return
        try:
            from core.ai_module.ask_user_tool import get_bridge
            ok = get_bridge().resolve(question_id, answer)
            if not ok:
                print(f"[DEBUG] AskUserQuestion 已失效或超时，忽略回答: {question_id}")
        except Exception as e:
            print(f"[DEBUG] 回传用户回答失败: {e}")

    def set_editor_project_path(self, path: str) -> None:
        """设置代码编辑器的项目路径"""
        if hasattr(self, 'editor_panel'):
            self.editor_panel.set_project_path(path)

    def open_editor_file(self, file_path: str) -> None:
        """在代码编辑器中打开文件"""
        if hasattr(self, 'editor_panel'):
            # 切换到代码编辑器标签页
            self.dock_editor.raise_()
            self.editor_panel.open_file(file_path)

    def closeEvent(self, event) -> None:
        """窗口关闭事件，保存布局并清理进程"""
        # 保存布局
        self._save_layout()
        # 关闭所有终端进程
        if hasattr(self, 'ps_widget'):
            self.ps_widget.stop()
        if hasattr(self, 'wsl_widget'):
            self.wsl_widget.stop()
        super().closeEvent(event)
