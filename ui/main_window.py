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
from core.ai_module.task_tracker import TaskTracker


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

    def __init__(self):
        super().__init__()
        self.setWindowTitle("WorkBuddy")
        self.resize(1400, 900)

        # 当前命令进程引用
        self._cmd_process = None

        # TaskTracker 实例（延迟初始化）
        self._task_tracker = None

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
        """设置底部 Dock 输出面板（参考 MainWindow.cpp 的 createDock 模式）"""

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
        self.start_work_panel.ai_assistant.tool_placeholder_signal.connect(self.append_tool_placeholder)
        self.start_work_panel.ai_assistant.tool_result_signal.connect(self.append_tool_result)
        self.work_products_panel.log_signal.connect(self.append_log)
        self.repo_manager_panel.log_signal.connect(self.append_log)
        self.skill_manager_panel.log_signal.connect(self.append_log)
        self.skill_manager_panel.ai_output_signal.connect(self.append_ai_output)
        # self.knowledge_base_panel.log_signal.connect(self.append_log)

        # AI 跨线程输出信号 → 主线程槽（QueuedConnection 由默认连接自动处理跨线程）
        self.ai_output_signal.connect(self._handle_ai_output)
        self.ai_error_signal.connect(self._handle_ai_error)
        self.ai_finished_signal.connect(self._handle_ai_finished)
        self.ai_usage_signal.connect(self._handle_ai_usage)

    def _on_menu_changed(self, index: int) -> None:
        """菜单项切换时更新中间工作区"""
        if index < 0 or index >= self.stacked_widget.count():
            return

        self.stacked_widget.setCurrentIndex(index)
        self.page_changed.emit(index)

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
        """追加 AI 输出（支持 Markdown 渲染）"""
        self.ai_output.append_markdown(text)
        # 自动切换到 AI 输出标签页（只在首次输出时切换，避免频繁切换导致卡顿）
        if not hasattr(self, '_ai_output_shown') or not self._ai_output_shown:
            self.dock_ai_output.raise_()
            self._ai_output_shown = True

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
        on_task_event: Callable[[str, dict, str], None] | None = None,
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
        """
        # 收集 AI 输出（用于最终结果）—— 在主线程槽里收集
        self._ai_result_parts: list[str] = []
        # 保存 on_result / on_usage，供主线程槽调用
        self._ai_on_result: Optional[Callable[[str], None]] = on_result
        self._ai_on_usage: Optional[Callable[[dict], None]] = on_usage

        def _on_output(text: str, subtype: str = "") -> None:
            # 后台线程：只发信号，由主线程槽安全操作控件
            self.ai_output_signal.emit(text, subtype)

        def _on_error(text: str) -> None:
            self.ai_error_signal.emit(text)

        def _on_finished(code: int) -> None:
            self.ai_finished_signal.emit(code)

        def _on_usage(usage: dict) -> None:
            self.ai_usage_signal.emit(usage)

        # 初始化 TaskTracker（如果尚未初始化）
        if self._task_tracker is None:
            self._task_tracker = TaskTracker(self.ai_output)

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
            on_task_event=self._task_tracker.on_task_event,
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
        """主线程槽：处理 AI 输出"""
        # 只收集 success 类型的输出作为最终结果
        if subtype == "success":
            self._ai_result_parts.append(text)
        # 处理操作调用占位符
        elif subtype.startswith("tool_use("):
            action_id = subtype[9:-1]
            summary = text.strip().lstrip("🔧 ").strip()
            self.ai_output.append_action_placeholder(action_id, summary)
        # 处理操作结果
        elif subtype.startswith("tool_result("):
            action_id = subtype[12:-1]
            lines = text.strip().split("\n", 1)
            content = lines[1] if len(lines) > 1 else text.strip()
            is_error = lines[0].startswith("❌") if lines else False
            self.ai_output.append_action_result(action_id, content, is_error=is_error)
        # 显示到 AI 输出面板（过滤 system:status 等）
        elif not subtype.startswith("system:"):
            if subtype == "assistant":
                self.append_ai_output(text)
            else:
                self.append_ai_output(f"[{subtype}] {text}")

    def _handle_ai_error(self, text: str) -> None:
        """主线程槽：处理 AI 错误"""
        self.append_ai_output(f"[错误] {text}")

    def _handle_ai_finished(self, code: int) -> None:
        """主线程槽：处理 AI 完成，触发 on_result"""
        self.append_ai_output(f"\n=== AI 调用完成（退出码: {code}）===\n")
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
        self.append_ai_output("\n".join(lines) + "\n")
        # 触发外部 on_usage 回调
        if getattr(self, "_ai_on_usage", None):
            self._ai_on_usage(usage)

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
