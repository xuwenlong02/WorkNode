"""主窗口 - 左侧菜单、顶部工具栏、中间工作区、底部Dock输出窗口"""

import os
import shutil
import time
from dataclasses import dataclass, field
from functools import partial
from PyQt6.QtWidgets import (
    QMainWindow, QWidget,
    QStackedWidget, QToolBar, QLabel, QFrame,
    QMessageBox, QListWidget, QListWidgetItem,
    QDockWidget,
    QSizePolicy, QTabWidget, QTabBar,
    QMenuBar, QMenu,
)
from typing import Callable, Optional
from PyQt6.QtCore import Qt, QSize, pyqtSignal, QSettings, QByteArray, QTimer
from PyQt6.QtGui import QAction, QActionGroup, QFont, QTextDocument

from ui.start_work import StartWorkPanel
from ui.project_picker import ProjectPickerPage
from ui.work_products import WorkProductsPanel
from ui.repo_manager import RepoManagerPanel
from ui.skill_manager import SkillManagerPanel
from ui.settings_panel import SettingsPanel
# from ui.knowledge_base_panel import KnowledgeBasePanel
from ui.terminal_widget import TerminalWidget, find_git_bash
from ui.markdown_preview import MarkdownPreview
from ui.editor import EditorPanel
from ui.project_workspace import ProjectWorkspace
from core.ai_module import run_claude, stop_claude, is_claude_running, ClaudeConfig
from core.ai_module.task_queue import TASK_TOOLS
from core.ai_output import (
    read_ai_output,
    append_ai_output as append_ai_out_file,
)
import core.ai_config as ai_config


# ──────────────────────────── 终端注册表 ────────────────────────────

@dataclass
class TerminalEntry:
    """单个终端的注册信息（可用性检查 + 构造器描述，多项目并行后 Dock 与
    控件按 workspace 惰性创建，不再挂 MainWindow 属性）。

    新增终端类型只需在 TERMINAL_REGISTRY 中添加一项即可，无需修改其他代码。
    """
    key: str                          # 内部标识（如 "powershell"）
    display_name: str                 # 显示名称（如 "PowerShell"）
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


def find_terminal_entry(terminal_type: str) -> TerminalEntry | None:
    """按终端类型字符串（含别名）查注册表项。"""
    for entry in TERMINAL_REGISTRY:
        if entry.matches(terminal_type):
            return entry
    return None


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
        "powerShell", "PowerShell",
        aliases=["ps", "pwsh"],
        check_available=_check_powershell_available,
        build_widget=_build_powershell_widget,
    ),
    TerminalEntry(
        "wsl", "WSL",
        check_available=_check_wsl_available,
        build_widget=_build_wsl_widget,
    ),
    TerminalEntry(
        "gitbash", "Git Bash",
        aliases=["git_bash", "git-bash", "bash"],
        check_available=_check_gitbash_available,
        build_widget=_build_gitbash_widget,
    ),
]


class MainWindow(QMainWindow):
    """WorkBuddy 主窗口类"""

    # 页面切换信号，参数为页面索引
    page_changed = pyqtSignal(int)
    # AI 输出跨线程投递信号（后台 asyncio 线程 → 主线程，安全操作 Qt 控件）。
    # 多项目并行后首参为 ProjectWorkspace（ctx），各 workspace 的输出互不串台
    ai_output_signal = pyqtSignal(object, str, str)   # (ctx, text, subtype)
    ai_error_signal = pyqtSignal(object, str)         # (ctx, text)
    ai_finished_signal = pyqtSignal(object, int)      # (ctx, exit_code)
    ai_usage_signal = pyqtSignal(object, dict)        # (ctx, usage_dict)
    # AI 提问信号（后台线程 → 主线程渲染问题卡片）：(ctx, question_id, payload_json)
    ai_ask_user_signal = pyqtSignal(object, str, str)
    # 权限请求信号（SDK 线程 → 主线程渲染内联卡片）：(ctx, request_id, payload_json)
    ai_permission_signal = pyqtSignal(object, str, str)
    # 任务列表快照信号（后台 asyncio 线程 → 主线程渲染任务看板）：(ctx, items_json)
    ai_task_list_signal = pyqtSignal(object, str)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("WorkBuddy")
        self.resize(1400, 900)

        # 当前命令进程引用
        self._cmd_process = None

        # 多项目并行：每项目一个 workspace（key 同时是 AI client_key），
        # 输出控件与 run 级状态随 ctx 隔离。"_default" 为过渡期唯一开始
        # 工作面板的 ctx；"_skill" 为 SKILL 面板的轻量 ctx（无输出控件）
        self._workspaces: dict[str, ProjectWorkspace] = {}
        self._active_key: str | None = None
        # 挂起中的权限请求元信息 {request_id: (ctx, 渲染目标控件, 工具名)}。
        # request_id 全局唯一，作答/回收按 id 跨 workspace 路由
        self._pending_permission_meta: dict[str, tuple[ProjectWorkspace, MarkdownPreview, str]] = {}
        # 已挂接 AskUser/权限作答信号的输出控件（按 id 去重）。
        # Qt.UniqueConnection 对 PyQt6 绑定方法无法判重（会抛 "connection is
        # not unique"），改用显式集合在连接前判重
        self._answer_targets: set[int] = set()

        self._setup_ui()
        self._connect_signals()
        self._setup_workspaces()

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

        # ===== 顶部工具栏（页面导航 + 刷新 + 主题切换 + 设置） =====
        self.toolbar = QToolBar("主工具栏")
        self.toolbar.setObjectName("主工具栏")
        self.toolbar.setMovable(False)
        self.toolbar.setFloatable(False)
        self.addToolBar(self.toolbar)

        # 页面导航动作组（开始工作/工作产出/库管理/SKILL管理/设置）
        self._page_actions: dict[str, QAction] = {}
        self._build_page_actions()

        self.toolbar.addAction(self._page_actions["start"])
        self.toolbar.addAction(self._page_actions["products"])
        self.toolbar.addAction(self._page_actions["repos"])
        self.toolbar.addAction(self._page_actions["skills"])
        self.toolbar.addSeparator()
        self.toolbar.addAction(self._page_actions["skill_settings"])

        self.toolbar.addSeparator()
        self.action_refresh = QAction("🔄 刷新", self)
        self.toolbar.addAction(self.action_refresh)

        self.action_theme = QAction("🌓 主题", self)
        self.toolbar.addAction(self.action_theme)

        # ===== 菜单栏 =====
        self._build_menu_bar()

        # ===== 创建面板 =====
        # 开始工作页 = 项目 Tab 页（第 0 个固定 Tab 是项目选择页，每打开一个
        # 项目追加一个 StartWorkPanel Tab——多项目并行，各自独立的 AI client/
        # 输出/终端/编辑器。面板不再单例，随 open_project 按项目创建）
        self.project_tabs = QTabWidget()
        self.project_tabs.setTabsClosable(True)
        self.project_tabs.setMovable(True)
        self.project_tabs.setObjectName("projectTabs")  # 主题 QSS 全局统一样式
        self.project_picker = ProjectPickerPage()
        self.project_picker.open_project_requested.connect(self.open_project)
        self.project_tabs.addTab(self.project_picker, "📁 项目")
        # 选择页固定不可关闭（只有项目 Tab 能关）
        self.project_tabs.tabBar().setTabButton(
            0, QTabBar.ButtonPosition.RightSide, None
        )
        self.project_tabs.tabCloseRequested.connect(self._on_tab_close_requested)
        self.project_tabs.currentChanged.connect(self._on_tab_changed)

        self.work_products_panel = WorkProductsPanel()
        self.repo_manager_panel = RepoManagerPanel()
        self.skill_manager_panel = SkillManagerPanel(main_window=self)
        # self.knowledge_base_panel = KnowledgeBasePanel()
        self.settings_panel = SettingsPanel()
        # 代码编辑器不再在此创建：多项目并行后随 workspace 惰性创建
        # （_setup_dock_output 只建 Dock 骨架，见 _ensure_editor）

        # 中间工作区（堆叠部件）
        self.stacked_widget = QStackedWidget()
        self.stacked_widget.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.stacked_widget.addWidget(self.project_tabs)          # 0 - 开始工作（项目 Tab 页）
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

        # 导航样式交给主题 QSS（#leftNav 亮暗两套），不再硬编码
        self.menu_list.setObjectName("leftNav")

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
        """窗口首次显示时触发：进入开始工作页并自动打开第一个项目"""
        super().showEvent(event)
        # 延迟触发一次，确保所有 UI 初始化完成
        # 只在首次显示时设置默认页面，避免隐藏/最小化后切回时重置
        if not hasattr(self, '_first_shown'):
            def _first_show():
                self.menu_list.setCurrentRow(0)
                self._auto_open_first_project()

            QTimer.singleShot(0, _first_show)
            self._first_shown = True

    def _auto_open_first_project(self) -> None:
        """启动时自动打开工作区第一个项目（用户确认的行为）。"""
        if self.project_tabs.count() > 1:
            return  # 已有项目 Tab（布局恢复等场景）
        first = self.project_picker.first_project()
        if first:
            self.open_project(first)

    def _setup_dock_output(self) -> None:
        """设置底部 Dock 输出面板（参考 MainWindow.cpp 的 createDock 模式）

        所有输出 Dock（AI 输出 / Log / 终端 / 代码编辑器）仅在「开始工作」界面显示，
        切换其它页面时由 _on_menu_changed 隐藏。

        多项目并行（勿回退）：Dock 集合与 objectName 固定（saveState 不受影响），
        内容固定为 QStackedWidget——各 workspace 的同名控件作为 page 挂入，
        切 workspace = setCurrentWidget（零 reparent/零销毁，绝不能用
        dock.setWidget 换装：旧控件会变成孤儿顶层窗口）。隐藏页的
        QWebEngineView/PTY 照常运行，后台项目的流式输出继续写自己的面板。
        终端/编辑器控件按 workspace 惰性创建（首次激活时，见
        _ensure_terminal/_ensure_editor），避免开 N 项目 = 3N 个 shell。
        """
        self._output_docks: list[QDockWidget] = []

        # --- AI 输出 Dock ---
        self._ai_output_stack = QStackedWidget()
        self.dock_ai_output = self._create_dock(
            "AI 输出",
            QDockWidget.DockWidgetFeature.DockWidgetMovable |
            QDockWidget.DockWidgetFeature.DockWidgetClosable,
            Qt.DockWidgetArea.RightDockWidgetArea,
            self._ai_output_stack,
        )
        self._output_docks.append(self.dock_ai_output)

        # --- Log 输出 Dock ---
        self._log_stack = QStackedWidget()
        self.dock_log_output = self._create_dock(
            "Log",
            QDockWidget.DockWidgetFeature.DockWidgetMovable |
            QDockWidget.DockWidgetFeature.DockWidgetClosable,
            Qt.DockWidgetArea.RightDockWidgetArea,
            self._log_stack,
        )
        self._output_docks.append(self.dock_log_output)

        # --- 终端命令窗口 Docks（注册表驱动，自动跳过不可用的终端；
        #     Dock 固定，内容 stack 的 page 按 workspace 惰性填入）---
        self._terminal_stacks: dict[str, QStackedWidget] = {}
        self._terminal_docks: dict[str, QDockWidget] = {}
        _prev_dock = self.dock_log_output
        for entry in TERMINAL_REGISTRY:
            if entry.check_available is not None and not entry.check_available():
                continue  # 终端不可用，跳过
            stack = QStackedWidget()
            dock = self._create_dock(
                entry.display_name,
                QDockWidget.DockWidgetFeature.DockWidgetMovable |
                QDockWidget.DockWidgetFeature.DockWidgetClosable,
                Qt.DockWidgetArea.RightDockWidgetArea,
                stack,
            )
            self._terminal_stacks[entry.key] = stack
            self._terminal_docks[entry.key] = dock
            self.tabifyDockWidget(_prev_dock, dock)
            self._output_docks.append(dock)
            _prev_dock = dock

        # --- 代码编辑器 Dock ---
        self._editor_stack = QStackedWidget()
        self.dock_editor = self._create_dock(
            "代码编辑器",
            QDockWidget.DockWidgetFeature.DockWidgetMovable |
            QDockWidget.DockWidgetFeature.DockWidgetClosable,
            Qt.DockWidgetArea.RightDockWidgetArea,
            self._editor_stack,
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

        # TerminalWidget 的信号由 TerminalWidget 自身处理，无需外部连接

        # 与 workspace 无关的面板日志 → 当前激活 workspace 的 Log
        self.work_products_panel.log_signal.connect(self.append_log)
        self.repo_manager_panel.log_signal.connect(self.append_log)
        # SKILL 管理界面的 AI 输出独立（自带输出区），不连接到底部输出 Dock
        # self.knowledge_base_panel.log_signal.connect(self.append_log)

        # AI 跨线程输出信号（首参 ctx）→ 主线程槽（默认连接自动处理跨线程排队）
        self.ai_output_signal.connect(self._handle_ai_output)
        self.ai_error_signal.connect(self._handle_ai_error)
        self.ai_finished_signal.connect(self._handle_ai_finished)
        self.ai_usage_signal.connect(self._handle_ai_usage)
        # AI 提问信号 → 渲染问题卡片
        self.ai_ask_user_signal.connect(self._handle_ask_user)
        # 权限请求 → 渲染内联权限卡片（详见 core/ai_module/permission_tool.py 模块头）
        self.ai_permission_signal.connect(self._handle_permission_request)
        # 任务列表快照 → 渲染任务看板
        self.ai_task_list_signal.connect(self._handle_task_list)
        # 开始工作面板 / AI 输出页的信号接线随 workspace 创建进行（_wire_workspace）

    # ===== 菜单栏 / 工具栏动作 =====

    def _build_page_actions(self) -> None:
        """建页面导航动作（供工具栏 / 菜单共用）。索引与 stacked_widget 一致。"""
        pages = [
            ("start", "🚀 开始工作", 0),
            ("products", "📦 工作产出", 1),
            ("repos", "📚 库管理", 2),
            ("skills", "🧩 SKILL管理", 3),
            ("skill_settings", "⚙️ 设置", 4),
        ]
        for key, label, index in pages:
            act = QAction(label, self)
            act.triggered.connect(lambda _=False, idx=index: self.switch_page(idx))
            self._page_actions[key] = act

    def _build_menu_bar(self) -> None:
        """构建菜单栏：文件 / 视图 / 工具 / 帮助（功能骨架，后续补充）。"""
        menu_bar = self.menuBar()
        menu_bar.setObjectName("mainMenuBar")

        # ---- 文件 ----
        file_menu = menu_bar.addMenu("文件(&F)")
        act_open = QAction("打开项目…", self)
        act_open.triggered.connect(self._menu_open_project)
        file_menu.addAction(act_open)

        act_new = QAction("新建项目…", self)
        act_new.triggered.connect(self._menu_new_project)
        file_menu.addAction(act_new)

        act_scan = QAction("扫描项目", self)
        act_scan.triggered.connect(self._on_refresh)
        file_menu.addAction(act_scan)

        file_menu.addSeparator()
        act_exit = QAction("退出", self)
        act_exit.triggered.connect(self.close)
        file_menu.addAction(act_exit)

        # ---- 视图 ----
        view_menu = menu_bar.addMenu("视图(&V)")
        view_menu.addAction(self._page_actions["start"])
        view_menu.addAction(self._page_actions["products"])
        view_menu.addAction(self._page_actions["repos"])
        view_menu.addAction(self._page_actions["skills"])
        view_menu.addSeparator()
        view_menu.addAction(self._page_actions["skill_settings"])

        view_menu.addSeparator()
        theme_menu = view_menu.addMenu("主题")
        theme_group = QActionGroup(self)
        theme_group.setExclusive(True)
        act_light = QAction("亮色", self, checkable=True)
        act_dark = QAction("暗色", self, checkable=True)
        from ui.theme import THEMES, current_theme_name
        current = current_theme_name(self)
        (act_light if current == "light" else act_dark).setChecked(True)
        act_light.triggered.connect(lambda: self._switch_theme("light"))
        act_dark.triggered.connect(lambda: self._switch_theme("dark"))
        for a in (act_light, act_dark):
            theme_group.addAction(a)
            theme_menu.addAction(a)

        # ---- 工具（占位）----
        tools_menu = menu_bar.addMenu("工具(&T)")
        tools_menu.addAction(self.action_refresh)
        tools_menu.addAction(self.action_theme)  # 占位：主题切换，后续复用

        # ---- 帮助 ----
        help_menu = menu_bar.addMenu("帮助(&H)")
        act_about = QAction("关于 WorkBuddy", self)
        act_about.triggered.connect(self._menu_about)
        help_menu.addAction(act_about)

    def _menu_open_project(self) -> None:
        """菜单「打开项目…」：切到开始工作页并刷新项目选择列表。"""
        self.switch_page(0)
        self.project_picker.refresh()

    def _menu_new_project(self) -> None:
        """菜单「新建项目…」：切到开始工作页并打开新建对话框。"""
        self.switch_page(0)
        self.project_picker._create_project()

    def _menu_about(self) -> None:
        """菜单「关于」对话框。"""
        QMessageBox.about(
            self, "关于 WorkBuddy",
            "<b>WorkBuddy</b><br>多项目并行开发工作台。<br>"
            "基于 PyQt6 + Claude Agent SDK。<br>"
            "AI 输出 / 终端 / 编辑器 / 日志按项目独立。",
        )

    def _switch_theme(self, name: str) -> None:
        """切换主题并持久化（菜单 / 设置面板共用）。"""
        from ui.theme import apply_theme
        app = QApplication.instance()
        # 选中样式由主题 QSS 的 :selected 呈现；apply_theme 触发 repolish 自动刷新
        apply_theme(app, name, persist=True)

    # ===== workspace 管理（多项目并行）=====

    def _setup_workspaces(self) -> None:
        """创建初始 workspace。

        项目 workspace 随 open_project 按需创建（key = 项目目录
        normcase(abspath)）；这里只建 SKILL 面板的轻量 "_skill"（无输出
        控件，流式输出走其自带预览区）。初始无激活 workspace，打开第一个
        项目 Tab 后才有。
        """
        self._create_workspace("_skill", lightweight=True)

    def _create_workspace(
        self,
        key: str,
        panel: StartWorkPanel | None = None,
        lightweight: bool = False,
    ) -> ProjectWorkspace:
        """创建 workspace 并把它的输出控件挂进各 Dock 的 stack。"""
        ctx = ProjectWorkspace(key, self, panel=panel, lightweight=lightweight)
        self._workspaces[key] = ctx
        if not lightweight:
            self._ai_output_stack.addWidget(ctx.ai_output)
            self._log_stack.addWidget(ctx.log_output)
            self._wire_workspace(ctx)
        return ctx

    def _wire_workspace(self, ctx: ProjectWorkspace) -> None:
        """workspace 的面板/控件信号 → 主窗口槽（ctx 经 partial 固定）。

        发送方控件随 workspace 销毁而销毁，连接自动断开；跨线程的 7 个
        AI 信号在槽侧另有存活校验（_ws_alive）。
        """
        # AI 输出页内代码块执行 → 路由到该 workspace 自己的终端
        ctx.ai_output.execute_command.connect(partial(self._on_execute_command, ctx))
        # AskUser/权限卡片作答：id 全局唯一，resolve_any 跨 workspace 路由。
        # 走 _connect_target_answer_signals 统一判重（记录到 _answer_targets）
        self._connect_target_answer_signals(ctx.ai_output)

        if ctx.panel is None:
            return
        ctx.panel.log_signal.connect(partial(self._append_log_ctx, ctx))
        ctx.panel.ai_output_signal.connect(partial(self._append_ai_output_ctx, ctx))
        ctx.panel.ai_assistant.tool_placeholder_signal.connect(
            partial(self._append_tool_placeholder_ctx, ctx)
        )
        ctx.panel.ai_assistant.tool_result_signal.connect(
            partial(self._append_tool_result_ctx, ctx)
        )

    # ===== 项目 Tab 管理（多项目并行）=====

    def open_project(self, name: str) -> None:
        """打开（或切换到）一个项目的 Tab。

        每项目一个 StartWorkPanel + ProjectWorkspace（key = 项目目录
        normcase(abspath)，同一路径形态不同不会开双 Tab）；同名项目已打开
        则只切换到既有 Tab。
        """
        settings_path = self._project_dir(name)
        if settings_path is None:
            QMessageBox.warning(self, "提示", "请先在设置中配置工作目录")
            return
        key = os.path.normcase(os.path.abspath(settings_path))
        existing = self._workspaces.get(key)
        if existing is not None and existing.panel is not None:
            self.project_tabs.setCurrentWidget(existing.panel)
            return

        panel = StartWorkPanel(name, main_window=self)
        ctx = self._create_workspace(key, panel=panel)
        panel.set_workspace(ctx)
        self._bind_workspace_project(ctx, settings_path)
        self.project_tabs.addTab(panel, name)
        self.project_tabs.setCurrentWidget(panel)  # 触发 _on_tab_changed → activate_workspace

    def _project_dir(self, name: str) -> str | None:
        """项目名 → 工作区下的目录（工作区未配置返回 None）。"""
        from config.settings import load_settings

        workspace = load_settings().workspace_dir
        if not workspace:
            return None
        return os.path.join(workspace, name)

    def _bind_workspace_project(self, ctx: ProjectWorkspace, project_dir: str) -> None:
        """workspace 绑定项目：装载该项目的 ai_out.md 到 AI 输出页。

        面板构造即绑定项目（一 Tab 一项目），workspace 不会中途换项目，
        无需旧的项目切换停止逻辑。
        """
        ctx.ai_out_project_dir = project_dir if project_dir else None
        content = read_ai_output(project_dir) if project_dir else ""
        ctx.ai_output.set_markdown(content if content else "*暂无 AI 输出记录*")
        ctx.ai_output_shown = True  # 已装载历史记录，本轮流式输出不再抢 Dock

    def _on_tab_changed(self, index: int) -> None:
        """项目 Tab 切换：激活对应 workspace（Dock 内容换页 + 惰性补建）。"""
        widget = self.project_tabs.widget(index)
        ctx = getattr(widget, "_workspace", None)
        if ctx is not None:
            self.activate_workspace(ctx.key)
        # 选择页（index 0）不改变激活 workspace：Dock 保持上一项目内容

    def _on_tab_close_requested(self, index: int) -> None:
        """关闭项目 Tab：确认 → 停该项目 AI → 拆 workspace。"""
        if index == 0:
            return  # 项目选择页不可关
        panel = self.project_tabs.widget(index)
        ctx = getattr(panel, "_workspace", None)
        name = self.project_tabs.tabText(index)

        # AI 在跑时提示（stop 有 join，会中断流式）
        if ctx is not None and is_claude_running(ctx.key):
            answer = QMessageBox.question(
                self, "关闭项目",
                f"项目「{name}」的 AI 正在运行，关闭将停止该项目的 AI。\n确定关闭？",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if answer != QMessageBox.StandardButton.Yes:
                return

        self.project_tabs.removeTab(index)

        if ctx is None:
            panel.deleteLater()
            return
        self._close_workspace(ctx)

    def _close_workspace(self, ctx: ProjectWorkspace) -> None:
        """销毁一个 workspace：先摘注册（在飞信号判死），再逐项清理。

        顺序有讲究：_workspaces 先删（跨线程排队信号经 _ws_alive 判死丢弃，
        不会碰正在拆的控件）→ 停 AI（延迟一拍，避免 join 卡 UI）→ 停终端 →
        各 Dock 栈摘页 → 大文档临时文件清理 → deleteLater。
        """
        self._workspaces.pop(ctx.key, None)
        if self._active_key == ctx.key:
            self._active_key = None
            # 切到另一个仍打开的项目 Tab（有则激活，无则回到选择页）
            for i in range(1, self.project_tabs.count()):
                other = getattr(self.project_tabs.widget(i), "_workspace", None)
                if other is not None:
                    self.project_tabs.setCurrentIndex(i)
                    break

        def _do_stop():
            try:
                stop_claude(ctx.key)
            except Exception:
                pass

        # stop_claude 内部有 thread.join(timeout=5) 可能卡 UI，延迟到下一事件循环
        QTimer.singleShot(0, _do_stop)

        for widget in ctx.terminals.values():
            try:
                widget.stop()
            except Exception:
                pass

        # 摘 Dock 栈页（控件随 ctx/panel deleteLater 一并销毁）
        self._ai_output_stack.removeWidget(ctx.ai_output)
        self._log_stack.removeWidget(ctx.log_output)
        if ctx.editor_panel is not None:
            self._editor_stack.removeWidget(ctx.editor_panel)
        for stack in self._terminal_stacks.values():
            for widget in ctx.terminals.values():
                stack.removeWidget(widget)

        # 大文档渲染的临时 HTML 文件随 clear 释放（否则项目关了 temp 残留）
        try:
            ctx.ai_output.clear()
            ctx.ai_output._cleanup_temp_html()
        except Exception:
            pass

        panel = ctx.panel
        ctx.deleteLater()
        if panel is not None:
            panel.deleteLater()

    def _active_workspace(self) -> ProjectWorkspace | None:
        """当前激活的 workspace。"""
        return self._workspaces.get(self._active_key or "")

    def _ws_alive(self, ctx) -> bool:
        """跨线程排队信号到达时的存活校验（workspace 可能已被关闭销毁）。"""
        if ctx is None:
            return False
        try:
            from PyQt6 import sip
            if sip.isdeleted(ctx):
                return False
        except Exception:
            pass
        return self._workspaces.get(ctx.key, None) is ctx

    def activate_workspace(self, key: str) -> None:
        """切换激活的 workspace：各 Dock 的 stack 换页 + 惰性补建终端/编辑器。"""
        ctx = self._workspaces.get(key)
        if ctx is None or ctx.lightweight:
            return
        self._active_key = key
        self._ai_output_stack.setCurrentWidget(ctx.ai_output)
        self._log_stack.setCurrentWidget(ctx.log_output)
        # 终端惰性创建 + 换页：仅本机可用 + 本 ctx 尚未创建的（TerminalWidget
        # 构造即拉起 PTY，与可见性无关，不惰性则开 N 项目 = 3N 个 shell）。
        # 关键是换页——终端必须随 workspace 隔离，切项目时栈要指到本项目的页，
        # 否则 Dock 停在上个项目（用户终点名反馈「终端共用」的根因）
        for entry in TERMINAL_REGISTRY:
            if entry.key not in self._terminal_stacks:
                continue
            widget = self._ensure_terminal(ctx, entry)
            self._terminal_stacks[entry.key].setCurrentWidget(widget)
        editor = self._ensure_editor(ctx)
        if editor is not None:
            self._editor_stack.setCurrentWidget(editor)

    def _ensure_terminal(self, ctx: ProjectWorkspace, entry: TerminalEntry) -> TerminalWidget:
        """惰性创建 workspace 的某个终端并挂入 Dock stack。"""
        widget = ctx.terminals.get(entry.key)
        if widget is not None:
            return widget
        widget = entry.build_widget() if entry.build_widget else TerminalWidget(entry.key, entry.key, [])
        # 首建即对齐该 workspace 的项目目录
        project = getattr(ctx.panel, "_project", None) if ctx.panel is not None else None
        if project is not None and getattr(project, "local_path", ""):
            widget.set_working_directory(project.local_path)
        ctx.terminals[entry.key] = widget
        self._terminal_stacks[entry.key].addWidget(widget)
        widget.command_finished.connect(partial(self._on_command_finished, ctx))
        return widget

    def _ensure_editor(self, ctx: ProjectWorkspace) -> EditorPanel | None:
        """惰性创建 workspace 的代码编辑器并挂入 Dock stack。"""
        if ctx.lightweight:
            return None
        if ctx.editor_panel is not None:
            return ctx.editor_panel
        editor = EditorPanel()
        ctx.editor_panel = editor
        self._editor_stack.addWidget(editor)
        editor.base_dir_selected.connect(partial(self._on_editor_base_dir_selected, ctx))
        # 面板已加载项目时同步编辑器根目录
        project = getattr(ctx.panel, "_project", None) if ctx.panel is not None else None
        if project is not None and getattr(project, "local_path", ""):
            editor.set_project_path(project.local_path)
        return editor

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
        elif index == 0:
            # 开始工作页 = 项目 Tab 页：进入时刷新项目选择页列表
            self.project_picker.refresh()

        # 选中样式已交给主题 QSS 的 :selected（不再硬编码 setBackground）；切主题时
        # Qt 会发送 StyleChange/repolish，应用级 setStyleSheet 会自动重刷选中态。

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

    # ===== 输出面板公共方法（ctx 路由）=====

    def append_log(self, text: str) -> None:
        """追加 Log 信息到当前激活的 workspace（无 ctx 的外部面板入口）。"""
        ctx = self._active_workspace()
        if ctx is not None and ctx.log_output is not None:
            ctx.log_output.append(text)
        # 不自动切换到 Log 标签页，保持当前标签页

    def _append_log_ctx(self, ctx: ProjectWorkspace, text: str) -> None:
        """追加 Log 信息到指定 workspace。"""
        if ctx.log_output is not None:
            ctx.log_output.append(text)

    def append_ai_output(self, text: str) -> None:
        """追加 AI 输出到当前激活的 workspace（外部入口，等同旧单面板行为）。"""
        ctx = self._active_workspace()
        if ctx is not None:
            self._append_ai_output_ctx(ctx, text)

    def _append_ai_output_ctx(self, ctx: ProjectWorkspace, text: str) -> None:
        """追加 AI 输出（Markdown 渲染）并持久化到该 workspace 项目的 ai_out.md。"""
        # 记录 AI 分析过程到项目文件（无当前项目时不持久化）
        if ctx.ai_out_project_dir:
            append_ai_out_file(ctx.ai_out_project_dir, text)
        ctx.ai_output.append_markdown(text)
        # 自动切换到 AI 输出标签页（只在首次输出时切换；后台 workspace
        # 不抢占 Dock 焦点）
        if not ctx.ai_output_shown and ctx is self._active_workspace():
            self.dock_ai_output.raise_()
            ctx.ai_output_shown = True

    def _display_ai(self, ctx: ProjectWorkspace, text: str) -> None:
        """把 AI 文本输出到该 workspace 的当前目标。

        默认（目标为本 ctx 的 AI 输出页）走 _append_ai_output_ctx：含
        ai_out.md 持久化与 dock 提升；SKILL 等自定义目标只显示到该控件。
        """
        target = ctx.display_target()
        if target is None:
            return
        if target is ctx.ai_output:
            self._append_ai_output_ctx(ctx, text)
        else:
            target.append_markdown(text)

    def append_tool_placeholder(self, tool_id: str, summary: str) -> None:
        """追加工具调用占位符（当前激活 workspace 的外部入口）"""
        ctx = self._active_workspace()
        if ctx is not None:
            self._append_tool_placeholder_ctx(ctx, tool_id, summary)

    def _append_tool_placeholder_ctx(self, ctx: ProjectWorkspace, tool_id: str, summary: str) -> None:
        """追加工具调用占位符到指定 workspace。"""
        ctx.ai_output.append_tool_placeholder(tool_id, summary)
        if not ctx.ai_output_shown and ctx is self._active_workspace():
            self.dock_ai_output.raise_()
            ctx.ai_output_shown = True

    def append_tool_result(self, tool_id: str, content: str, summary: str = "", is_error: bool = False, expanded: bool = True) -> None:
        """追加工具执行结果（当前激活 workspace 的外部入口）"""
        ctx = self._active_workspace()
        if ctx is not None:
            self._append_tool_result_ctx(ctx, tool_id, content, summary, is_error, expanded)

    def _append_tool_result_ctx(self, ctx: ProjectWorkspace, tool_id: str, content: str, summary: str = "", is_error: bool = False, expanded: bool = True) -> None:
        """追加工具执行结果到指定 workspace。"""
        ctx.ai_output.append_tool_result(tool_id, content, summary, is_error, expanded)
        if not ctx.ai_output_shown and ctx is self._active_workspace():
            self.dock_ai_output.raise_()
            ctx.ai_output_shown = True

    # ── 终端路由（统一入口，外部通过此方法执行命令） ──

    def route_command_to_terminal(
        self, command: str, terminal_type: str,
        project_path: str = "", step_title: str = "",
        ctx: ProjectWorkspace | None = None,
    ) -> bool:
        """将命令路由到对应 workspace 的终端执行。

        ctx=None 时路由到当前激活 workspace（无 ctx 的外部调用入口）。
        新增终端类型无需修改此方法。

        Returns:
            True 表示成功路由，False 表示未找到匹配终端。
        """
        if ctx is None:
            ctx = self._active_workspace()
        if ctx is None:
            self.append_log("[警告] 无可用工作区，命令未执行\n")
            return False
        entry = find_terminal_entry(terminal_type)
        if entry is None or entry.key not in self._terminal_stacks:
            self._append_log_ctx(ctx, f"[警告] 未知的终端类型: {terminal_type}\n")
            return False
        widget = self._ensure_terminal(ctx, entry)

        # 命令发到哪个终端，就把对应 Dock 栈指到该终端页（否则只 raise dock，
        # 栈里还是上项目的页，命令的输出来不到前台）
        self._terminal_stacks[entry.key].setCurrentWidget(widget)
        dock = self._terminal_docks.get(entry.key)
        if dock is not None and ctx is self._active_workspace():
            dock.raise_()
        widget.set_project_info(project_path, step_title)
        widget.execute_command_directly(command)
        return True

    def sync_all_terminals_cwd(self, path: str, ctx: ProjectWorkspace | None = None) -> None:
        """同步某个 workspace 已创建终端的当前工作目录（ctx=None = 激活页）。

        惰性未建的终端在 _ensure_terminal 创建时按项目目录初始化。
        新增终端类型无需修改此方法。
        """
        if ctx is None:
            ctx = self._active_workspace()
        if ctx is None:
            return
        for widget in ctx.terminals.values():
            widget.set_working_directory(path)

    # ── 内部命令执行处理 ──

    def _on_execute_command(self, ctx: ProjectWorkspace, command: str, terminal_type: str) -> None:
        """处理 Markdown 预览中代码块的执行请求（该 workspace 的 AI 输出页）"""
        project_path = ""
        step_title = ""
        if ctx.panel is not None and ctx.panel._project:
            project_path = ctx.panel._project.local_path
            if ctx.panel.editor.current_step:
                step_title = ctx.panel.editor.current_step.title
        self.route_command_to_terminal(
            command, terminal_type, project_path, step_title, ctx=ctx
        )

    def _on_command_finished(self, ctx: ProjectWorkspace, command: str, filepath: str) -> None:
        """处理命令执行完成事件（从 TerminalWidget 的 command_finished 信号）"""
        if not filepath:
            return
        # 将结果添加到该 workspace 面板的当前步骤
        if ctx.panel is not None:
            ctx.panel._on_command_finished(command, filepath)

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
        fork_session: bool = False,
        # ——— 每项目 AI 配置字段（P0+P1，默认 None/空，不影响现有调用）———
        fallback_model: str | None = None,
        disallowed_tools: list[str] | None = None,
        permission_prompt_tool_name: str | None = None,
        system_prompt_preset: str | None = None,
        system_prompt_append: str = "",
        skills: list[str] | None = None,
        mcp_servers: list[dict] | None = None,
        env_vars: list[dict] | None = None,
        max_budget_usd: float | None = None,
        continue_conversation: bool = False,
        max_thinking_tokens: int | None = None,
        thinking: bool = False,
        effort: str | None = None,
        output_format: str | None = None,
        session_store_flush: str | None = None,
        on_session_id: Callable[[str], None] | None = None,
        on_usage: Callable[[dict], None] | None = None,
        output_widget: MarkdownPreview | None = None,
        workspace_key: str | None = None,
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
            workspace_key: 多项目并行时的工作区键（同时是 AI client_key）。
                None 时用 "_default"（过渡期唯一开始工作面板）。
        """
        # 解析 workspace：run 级状态（输出目标/结果收集/回调）随 ctx 隔离，
        # 两个并发 run 互不覆盖。未指定 key 时路由到当前激活 workspace
        # （无项目 Tab 打开时无 workspace，直接报错返回）
        ctx = (
            self._workspaces.get(workspace_key)
            if workspace_key is not None
            else self._active_workspace()
        )
        if ctx is None:
            self.append_log("[错误] 无可用工作区（请先打开一个项目）\n")
            return
        ctx.begin_run(output_widget=output_widget, on_result=on_result, on_usage=on_usage)

        def _on_output(text: str, subtype: str = "") -> None:
            # 后台线程：只发信号（携带 ctx），由主线程槽安全操作控件
            self.ai_output_signal.emit(ctx, text, subtype)

        def _on_error(text: str) -> None:
            self.ai_error_signal.emit(ctx, text)

        def _on_finished(code: int) -> None:
            self.ai_finished_signal.emit(ctx, code)

        def _on_usage(usage: dict) -> None:
            self.ai_usage_signal.emit(ctx, usage)

        def _on_ask_user(question_id: str, payload: dict) -> None:
            # 后台线程：把问题序列化后投递到主线程渲染
            import json as _json
            try:
                self.ai_ask_user_signal.emit(ctx, question_id, _json.dumps(payload, ensure_ascii=False))
            except Exception as e:
                print(f"[DEBUG] on_ask_user 投递失败: {e}")

        def _on_permission_request(request_id: str, payload: dict) -> None:
            # SDK 线程：把权限请求投递到主线程渲染内联卡片（不注册
            # can_use_tool 时 headless SDK 会把白名单外命令直接自动拒绝）
            import json as _json
            try:
                self.ai_permission_signal.emit(ctx, request_id, _json.dumps(payload, ensure_ascii=False))
            except Exception as e:
                print(f"[DEBUG] on_permission_request 投递失败: {e}")

        def _on_task_list(items: list[dict]) -> None:
            # 后台 asyncio 线程：任务快照序列化后投递到主线程渲染看板
            import json as _json
            try:
                self.ai_task_list_signal.emit(ctx, _json.dumps(items, ensure_ascii=False))
            except Exception as e:
                print(f"[DEBUG] on_task_list 投递失败: {e}")

        # 构建 ClaudeConfig
        config = ClaudeConfig(
            system_prompt=system_prompt,
            session_id=session_id,
            resume=resume,
            fork_session=fork_session,
            cwd=cwd,
            add_dirs=add_dirs,
            model=model,
            compact=compact,
            init=init,
            strict=strict,
            permission_mode=permission_mode,
            allowed_tools=allowed_tools,
            max_turns=max_turns,
            # ——— 每项目 AI 配置字段 ———
            fallback_model=fallback_model,
            disallowed_tools=disallowed_tools,
            permission_prompt_tool_name=permission_prompt_tool_name,
            system_prompt_preset=system_prompt_preset,
            system_prompt_append=system_prompt_append,
            skills=skills,
            mcp_servers=mcp_servers,
            env_vars=env_vars,
            max_budget_usd=max_budget_usd,
            continue_conversation=continue_conversation,
            max_thinking_tokens=max_thinking_tokens,
            thinking=thinking,
            effort=effort,
            output_format=output_format or "stream-json",
            session_store_flush=session_store_flush,
            on_task_list=_on_task_list,
            on_ask_user=_on_ask_user,
            on_permission_request=_on_permission_request,
        )

        # 调用底层 run_claude（client_key = workspace key：每项目独立
        # client/TaskQueue/AskUser/权限桥，多项目并行互不干扰）
        run_claude(
            user_prompt=user_prompt,
            config=config,
            on_output=_on_output,
            on_error=_on_error,
            on_finished=_on_finished,
            on_session_id=on_session_id,
            on_usage=_on_usage,
            client_key=ctx.key,
        )

    # ===== AI 跨线程输出槽（主线程执行，安全操作 Qt 控件；首参 ctx）=====
    def _handle_ai_output(self, ctx: ProjectWorkspace, text: str, subtype: str) -> None:
        """主线程槽：处理 AI 输出（路由到该 workspace 的目标控件）"""
        if not self._ws_alive(ctx):
            return  # workspace 已关闭，丢弃在飞的排队信号
        target = ctx.display_target()
        if target is None:
            return
        # 只收集 success 类型的输出作为最终结果
        if subtype == "success":
            ctx.ai_result_parts.append(text)
        # 处理操作调用占位符
        elif subtype.startswith("tool_use("):
            action_id = subtype[9:-1]
            summary = text.strip().lstrip("🔧 ").strip()
            # Task 工具的调用不单独展示，统一进任务看板
            if self._is_task_tool_summary(summary):
                ctx.task_tool_ids.add(action_id)
            else:
                target.append_action_placeholder(action_id, summary)
        # 处理操作结果
        elif subtype.startswith("tool_result("):
            action_id = subtype[12:-1]
            if action_id in ctx.task_tool_ids:
                return  # Task 工具结果同样只进看板
            lines = text.strip().split("\n", 1)
            content = lines[1] if len(lines) > 1 else text.strip()
            is_error = lines[0].startswith("❌") if lines else False
            target.append_action_result(action_id, content, is_error=is_error)
        # 处理文件修改差异（Edit/Write）
        elif subtype.startswith("tool_diff("):
            action_id = subtype[10:-1]
            if action_id in ctx.task_tool_ids:
                return
            target.append_action_diff(action_id, text.strip())
        # 显示到 AI 输出面板
        elif subtype.startswith("system:"):
            # SystemMessage 状态行：连续相同去重，避免刷屏；
            # status/progress/thinking_tokens 等高频子类型额外按时间节流（1.2s），
            # 其余子类型（init/informational/compact 等）始终展示
            line = text.strip()
            if not line:
                return
            sys_sub = subtype[len("system:"):]
            now = time.monotonic()
            if sys_sub in ("status", "progress", "thinking_tokens"):
                if line == ctx.last_system_line:
                    return
                if now - ctx.last_system_ts.get(sys_sub, 0.0) < 1.2:
                    return
            elif line == ctx.last_system_line:
                return
            ctx.last_system_line = line
            ctx.last_system_ts[sys_sub] = now
            if sys_sub == "thinking_tokens":
                # 思考令牌遥测：原地更新同一行（不换行堆积），且不持久化到 ai_out.md
                if hasattr(target, "update_transient"):
                    target.update_transient(f"system:{sys_sub}", line)
                return
            self._display_ai(ctx, f"> {line}\n")
        else:
            if subtype == "assistant":
                self._display_ai(ctx, text)
            elif subtype == "thinking":
                # 思考过程：渲染为引用块，逐行加 > 前缀保持多段仍在一个块内
                quote = "\n".join(
                    f"> {ln}" if ln.strip() else ">"
                    for ln in text.strip().splitlines()
                )
                self._display_ai(ctx, quote + "\n")
            else:
                self._display_ai(ctx, f"[{subtype}] {text}")

    @staticmethod
    def _is_task_tool_summary(summary: str) -> bool:
        """判断工具摘要是否属于 Task 系列工具（格式如 "TaskCreate: xxx" 或裸名）"""
        tool_name = summary.split(":", 1)[0].strip()
        return tool_name in TASK_TOOLS

    def _handle_ai_error(self, ctx: ProjectWorkspace, text: str) -> None:
        """主线程槽：处理 AI 错误"""
        if not self._ws_alive(ctx):
            return
        self._display_ai(ctx, f"[错误] {text}")

    def _handle_ai_finished(self, ctx: ProjectWorkspace, code: int) -> None:
        """主线程槽：处理 AI 完成，触发 on_result"""
        if not self._ws_alive(ctx):
            return
        self._display_ai(ctx, f"\n=== AI 调用完成（退出码: {code}）===\n")
        # 回收该 workspace 未响应的权限卡片（运行结束/停止后 Future 已被
        # 取消，卡片不再可作答）
        for request_id, (meta_ctx, target, _tool) in list(self._pending_permission_meta.items()):
            if meta_ctx is not ctx:
                continue
            try:
                target.mark_permission_state(request_id, "⚠️ 未响应（运行已结束）")
            except Exception:
                pass
            self._pending_permission_meta.pop(request_id, None)
        if ctx.ai_on_result is not None:
            full_result = "".join(ctx.ai_result_parts)
            ctx.ai_on_result(full_result)

    def _handle_ai_usage(self, ctx: ProjectWorkspace, usage: dict) -> None:
        """主线程槽：处理 AI usage（token 用量等），显示到面板并触发 on_usage 回调。

        只展示用户关心的 4 项：模型 / 输入输出 token 用量 / 缓存命中率 / 费用，
        不把 SDK 原始 usage 里的全部内部键一股脑用表格往外浮（信息过载）。
        入参为 message_handler.build_usage_summary 精简后的字段集。
        """
        if not self._ws_alive(ctx):
            return
        inp = usage.get("input_tokens", 0)
        out = usage.get("output_tokens", 0)
        cr = usage.get("cache_read_tokens", 0)
        cc = usage.get("cache_creation_tokens", 0)
        model = usage.get("model", "")
        cost = usage.get("cost_usd")

        # 费用：优先用项目配置的真实单价自算（网关上报的 total_cost_usd 常按
        # Claude 价/加倍率，对自有便宜模型虚高）；未配置单价则回退网关注。
        cost_basis = "配置单价计算"
        cfg = getattr(ctx.panel, "_ai_cfg", None) if ctx.panel else None
        computed = ai_config.compute_cost(usage, cfg, fallback=None)
        if computed is not None:
            cost = computed
        else:
            cost_basis = "网关注"

        lines = ["\n---\n**用量统计**\n"]
        if model:
            lines.append(f"- 模型: `{model}`")
        in_detail = f"`{inp}`"
        if cr or cc:
            in_detail += f"（缓存命中 `{cr}` · 缓存写入 `{cc}`）"
        lines.append(f"- 输入 tokens: {in_detail}")
        lines.append(f"- 输出 tokens: `{out}`")
        denom = inp + cr + cc
        if denom > 0 and cr:
            lines.append(f"- 缓存命中率: `{cr / denom * 100:.1f}%`")
        else:
            lines.append("- 缓存命中率: `—`")
        if cost is not None:
            lines.append(f"- 费用: `${cost:.4f}`（{cost_basis}）")
        self._display_ai(ctx, "\n".join(lines) + "\n")
        # 触发外部 on_usage 回调
        if ctx.ai_on_usage is not None:
            ctx.ai_on_usage(usage)

    def _handle_task_list(self, ctx: ProjectWorkspace, items_json: str) -> None:
        """主线程槽：渲染任务看板（完整任务列表 + 各项状态）"""
        if not self._ws_alive(ctx):
            return
        import json as _json
        try:
            items = _json.loads(items_json)
        except Exception as e:
            print(f"[DEBUG] 解析任务快照失败: {e}")
            return
        if not isinstance(items, list) or not items:
            return
        # 确保 AI 输出面板可见（仅激活 workspace 的默认目标才提升 Dock，
        # 后台 workspace 的看板静默更新）
        target = ctx.display_target()
        if target is None:
            return
        if target is ctx.ai_output and ctx is self._active_workspace():
            self.dock_ai_output.raise_()
        target.update_task_list(items)

    def _handle_ask_user(self, ctx: ProjectWorkspace, question_id: str, payload_json: str) -> None:
        """主线程槽：渲染 AI 提问卡片。"""
        if not self._ws_alive(ctx):
            return
        import json as _json
        try:
            payload = _json.loads(payload_json)
        except Exception as e:
            self._display_ai(ctx, f"\n[错误] 解析 AI 提问失败: {e}\n")
            return
        target = ctx.display_target()
        if target is None:
            return
        if target is ctx.ai_output and ctx is self._active_workspace():
            self.dock_ai_output.raise_()
        # 卡片渲染在哪个控件上，就把作答信号连到哪个控件（自定义目标也要能作答）
        self._connect_target_answer_signals(target)
        target.append_ask_user(question_id, payload)

    def _connect_target_answer_signals(self, target: MarkdownPreview) -> None:
        """把提问/权限卡片的作答信号连接到对应输出控件（按控件 id 判重）。

        默认 AI 输出 Dock 在 _wire_workspace 里已连接；自定义目标（如 SKILL
        面板的自带输出区）此前没连 → 卡片渲染上去也点不动，这里按需补连。
        用 id 集合防重复：Qt.UniqueConnection 对 PyQt6 绑定方法判重会抛
        "connection is not unique"，故不用它。
        """
        if id(target) in self._answer_targets:
            return
        self._answer_targets.add(id(target))
        target.ask_user_answered.connect(self._on_ask_user_answered)
        target.permission_answered.connect(self._on_permission_answered)

    def _on_ask_user_answered(self, question_id: str, answer_json: str) -> None:
        """主线程槽：用户已作答，把答案回传给等待中的 SDK 工具 handler。

        多项目并行：question_id 全局唯一，resolve_any 遍历所有活跃 run 的
        AskUserBridge 找到持有者（无需知道问题来自哪个 workspace）。
        """
        import json as _json
        try:
            answer = _json.loads(answer_json)
        except Exception as e:
            print(f"[DEBUG] 解析用户回答失败: {e}")
            return
        try:
            from core.ai_module.ask_user_tool import resolve_any
            ok = resolve_any(question_id, answer)
            if not ok:
                print(f"[DEBUG] AskUserQuestion 已失效或超时，忽略回答: {question_id}")
        except Exception as e:
            print(f"[DEBUG] 回传用户回答失败: {e}")

    def _handle_permission_request(self, ctx: ProjectWorkspace, request_id: str, payload_json: str) -> None:
        """主线程槽：把 can_use_tool 权限请求渲染为 AI 输出里的内联卡片。

        不弹模态窗（弹窗阻塞 UI、并发请求会叠窗）；用户在卡片上点
        「允许/拒绝」后经 QWebChannel 回传 _on_permission_answered 再唤醒 SDK
        （此前 headless 模式未注册 can_use_tool，白名单外命令一律自动拒绝，
        用户在聊天里同意也无效）。
        """
        import json as _json
        from core.ai_module.permission_tool import resolve_any as resolve_perm_any, format_tool_input

        if not self._ws_alive(ctx):
            return
        try:
            payload = _json.loads(payload_json)
        except Exception as e:
            resolve_perm_any(request_id, {"allow": False, "message": f"payload 解析失败: {e}"})
            return

        tool_name = str(payload.get("tool_name") or "")
        # 工具输入预格式化为可读文本（卡片里折叠展示）
        payload["input_preview"] = format_tool_input(payload.get("input"))

        target = ctx.display_target()
        if target is None:
            resolve_perm_any(request_id, {"allow": False, "message": "无可用输出目标"})
            return
        if target is ctx.ai_output and ctx is self._active_workspace():
            self.dock_ai_output.raise_()
        self._connect_target_answer_signals(target)
        # 记录元信息（含所属 ctx）：作答后写留痕行、运行结束时回收未响应卡片
        self._pending_permission_meta[request_id] = (ctx, target, tool_name)
        target.append_permission(request_id, payload)

    def _on_permission_answered(self, request_id: str, decision_json: str) -> None:
        """主线程槽：用户已在权限卡片上作答，把决定回传等待中的 can_use_tool Future。

        request_id 全局唯一，resolve_any 跨 workspace 路由到持有该请求的桥。
        """
        import json as _json
        try:
            decision = _json.loads(decision_json)
        except Exception as e:
            print(f"[DEBUG] 解析权限决定失败: {e}")
            return

        allow = bool(decision.get("allow"))
        always = bool(decision.get("always"))
        try:
            from core.ai_module.permission_tool import resolve_any
            ok = resolve_any(request_id, {
                "allow": allow,
                "always": always,
                "message": "" if allow else "用户拒绝了本次工具调用",
            })
            if not ok:
                print(f"[DEBUG] 权限请求已失效或超时，忽略决定: {request_id}")
        except Exception as e:
            print(f"[DEBUG] 回传权限决定失败: {e}")

        # 留痕到该请求所属 workspace 的 AI 输出（含 ai_out.md 持久化），
        # 方便回看哪些命令被批准过
        meta = self._pending_permission_meta.pop(request_id, None)
        if meta is not None:
            meta_ctx, _target, tool_name = meta
            if self._ws_alive(meta_ctx):
                always_note = "（本次运行内全部允许）" if always else ""
                state = f"✅ 已允许{always_note}" if allow else "❌ 已拒绝"
                self._display_ai(meta_ctx, f"\n> 🔐 权限请求 [{tool_name}] {state}\n")

    def set_editor_project_path(self, path: str, ctx: ProjectWorkspace | None = None) -> None:
        """设置代码编辑器的项目路径（ctx=None = 当前激活 workspace）"""
        if ctx is None:
            ctx = self._active_workspace()
        if ctx is None:
            return
        editor = self._ensure_editor(ctx)
        if editor is not None:
            editor.set_project_path(path)

    def _on_editor_base_dir_selected(self, ctx: ProjectWorkspace, path: str) -> None:
        """代码编辑器基准目录切换（设置基目录 / 回到上一级 / 回到根目录）。

        文件树已由 FileTreeWidget 内部 set_root_path 重载，这里只需同步该
        workspace 终端的工作目录。注意不能调用 editor_panel.set_project_path
        —— 那会把基准目录记成项目根，清掉「回到根目录」的原始根记录。
        """
        if not path or not os.path.isdir(path):
            return
        self.sync_all_terminals_cwd(path, ctx=ctx)
        self._append_log_ctx(ctx, f"[代码编辑器] 基准目录已切换为: {path}\n")

    def open_editor_file(self, file_path: str) -> None:
        """在代码编辑器中打开文件（当前激活 workspace 的编辑器）"""
        ctx = self._active_workspace()
        if ctx is None:
            return
        editor = self._ensure_editor(ctx)
        if editor is None:
            return
        # 切换到代码编辑器标签页
        self.dock_editor.raise_()
        editor.open_file(file_path)

    def closeEvent(self, event) -> None:
        """窗口关闭事件，保存布局并清理进程"""
        # 保存布局
        self._save_layout()
        # 停止所有 workspace 的 AI 调用与终端进程（此前只停 ps/wsl，漏 GitBash）
        try:
            stop_claude(None)
        except Exception:
            pass
        for ctx in list(self._workspaces.values()):
            for widget in ctx.terminals.values():
                try:
                    widget.stop()
                except Exception:
                    pass
        super().closeEvent(event)
