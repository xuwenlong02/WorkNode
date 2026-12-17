"""主窗口 - 左侧菜单、顶部工具栏、中间工作区、底部Dock输出窗口"""

from ui.i18n import bind, language, tr
import os
import json
import threading
import time
from functools import partial
from ui.widgets.qt import (
    QMainWindow, QWidget,
    QStackedWidget, QToolBar,
    QMessageBox, QInputDialog,
    QDockWidget, QApplication,
    QSizePolicy, QTabWidget, QTabBar,
    QMenuBar, QMenu, QPushButton, QHBoxLayout,
)
from typing import Callable, Optional
from PyQt6.QtCore import Qt, QSize, pyqtSignal, QSettings, QByteArray, QTimer, QUrl
from PyQt6.QtGui import QAction, QActionGroup, QIcon, QKeySequence, QTextDocument

from ui.start_work import StartWorkPanel
from ui.project_picker import ProjectPickerPage
from ui.settings_panel import SettingsPanel
from ui.window_placement import inspect_geometry_blob, restore_window_geometry, save_window_geometry
from ui.settings_store import app_settings
from ui.workbench_plugins import PluginRuntime, PluginPage, release_plugin
from ui.file_browser import FileBrowserPage
from ui.plugin_designer import PluginDesigner
# from ui.knowledge_base_panel import KnowledgeBasePanel
from ui.terminal_widget import TerminalWidget
from core.terminal.profiles import TerminalProfile, discover_profiles, validate_profile
from config.terminal_profiles import load_terminal_profiles, save_terminal_profiles
from utils.async_worker import run_cpu
from ui.widgets.markdown_preview import MarkdownPreview
from ui.components.desktop_toast import DesktopToast
from ui.components.card_notification import CardNotificationWindow
from ui.widgets.count_badge import CountBadge
from ui.components.terminal_tabs import TerminalTabs
from ui.components.nav_sidebar import (
    NavSidebar,
    NAV_DEFAULT_EXPANDED_WIDTH,
    NAV_EXPANDED_MAX,
    NAV_EXPANDED_MIN,
)
from ui.editor import EditorPanel
from ui.project_workspace import ProjectWorkspace
from ui.components.project_work_tab import ProjectWorkTab, VIEW_CODE
from ui.widgets.elided_label import directory_label
from core.ai_module import (
    run_claude,
    stop_claude,
    is_claude_running,
    remove_client,
    run_client_key,
    ClaudeConfig,
)
from core.ai_module.task_queue import TASK_TOOLS
from core.ai_module.utils import sanitize_output_text
from core.ai_module.constants import DEFAULT_AUTO_HANDOFF_TOKENS
from core.ai_module.last_run import write_last_run
from core.ai_module.ai_output import (
    append_session_output,
    migrate_legacy_ai_out,
)
from core.ai_module.ai_run_group import build_run_end_marker, build_run_marker
import core.ai_module.ai_config as ai_config
import core.ai_module.flow_run_store as flow_run_store


# ──────────────────────── 「💻 代码」视图动作条 ────────────────────────

# (动作键, 按钮标签, tooltip)。顺序即按钮从左到右 = 「开始工作」任务视图同款
# 六动作（扫描项目/AI 配置/会话管理/AI 协助/上下文/可用技能）。业务实现只在
# StartWorkPanel 一份（公开 façade），MainWindow 只路由到**激活 workspace**。
_CODE_DEV_ACTIONS: list[tuple[str, str, str]] = [
    ("scan", "🔄 扫描项目", "使用 Spec Kit 扫描项目并生成默认项目配置，保留用户修改"),
    ("ai_config", "⚙️ AI 配置", "编辑本项目 AI 配置（模型/工具权限/提示词/环境变量等）"),
    ("session", "📋 会话管理", "管理 Claude 会话：查看、切换历史会话"),
    ("ai", "🤖 AI 协助", "打开 AI 协助悬浮窗口"),
    ("context", "🧭 上下文", "查看/编辑上下文清单（项目规格·技能·教训·继承结论·范围文件）"),
    ("skills", "🛠️ SKILL", "选择本次会话使用的技能"),
]

# 会话按钮紫色 = AIAssistant.session_manage_btn 同款（功能色不随主题）；
# AI 按钮常态绿同 ai_float_btn，运行态由 _sync_code_dev_actions 从面板镜像。
_CODE_DEV_SESSION_QSS = (
    "background-color: #6c5ce7; color: white; font-weight: bold; padding: 6px 12px;"
)
_CODE_DEV_AI_IDLE_QSS = (
    "background-color: #10a37f; color: white; font-weight: bold; padding: 6px 16px;"
)


#: Dock 布局状态版本：v1 = 每终端类型一个 Dock（PowerShell/WSL/Git Bash 三个），
#: v2 = 单个「终端」Dock + 标签页。restoreState 对 Dock 集合变化极其敏感，
#: 存量 v1 状态在 v2 Dock 集合上必失配 → 版本不符一律走默认布局。
#: v3 = 中央占位塌 0 + resizeDocks 显式默认尺寸。v2 期存出来的 state 是
#: 「中央占位吞掉上千像素、左右 Dock 挤到边缘」的坏布局（真机事故过），
#: 旧 v2 state 里保存的分割条位置就是坏的，必须作废重摆。
#: v4 = 「代码编辑器」Dock 移除（编辑器改「代码开发」独立页，见
#: stacked_widget 第 1 页），存量 state 含已删 Dock，作废重摆。
#: v5 = 存量 v4 的 geometry+state 组合在真机/沙箱均复现原生 access violation
#: （restoreState 后首次 show() 必崩，CrBrowserMain 只是受害者线程；单独丢
#: state 或单独丢 geometry 都不崩，二者合用才触发——diag_startup_stages.py
#: stage 6a/6s/6g 二分实证）。新代码自存的 v5 布局保存/还原往返无恙（同脚本
#: stage 7a/7b），毒 blob 为历史一次性产物，版本门槛作废即可根治。
#: v5 二次毒案（2026-09-16，真机 `python .\main.py` 启动即崩，同签名）：v5 期
#: blob 再度有毒——交叉实验（用户 geometry×新 state 崩 / 新 geometry×用户
#: state 过）实锤**毒在 geometry 半边**：保存于最大化态的 blob（状态字
#: 0x02000000 + 还原中的小客户区矩形，字段映射见 _inspect_geometry_blob 注）
#: 经 restoreGeometry+restoreState 后首次 show() 触发 Chromium 合成器原生崩。
#: 版本门槛拦不住（Dock 结构没变、版本号没动），故再加一道**几何校验门槛**
#: （_inspect_geometry_blob 拒最大化态/畸形 blob）+ 保存卫生（最大化时不覆写
#: geometry、单独记 layout_maximized 键）。毒 blob 留在注册表里惰性。
_LAYOUT_VERSION = 5

#: 输出 Dock 空闲自动隐藏时长：连续 3 分钟「无人使用」（无在飞 AI run、焦点
#: 不在输出 Dock 内、无输出到达、无切页）就收起输出窗口，把空间还给主视图。
#: 见 _on_output_idle_timeout / _touch_output_activity（Key Design #21）。
_OUTPUT_AUTO_HIDE_MS = 3 * 60 * 1000

#: 输出抽屉条高度：开始工作页窗口底部常驻一条小横条，居中一枚方向按钮——
#: 输出区展开时 ⬇（点击整体向下收起、工作界面占满），收起时 ⬆（点击展开
#: 回默认高度）。收起 ≠ 消失（见 _create_drawer_strip）。
_DRAWER_STRIP_H = 14


class MainWindow(QMainWindow):
    """WorkNode 主窗口类"""

    # 页面切换信号，参数为页面索引
    page_changed = pyqtSignal(int)
    # AI 输出跨线程投递信号（后台 asyncio 线程 → 主线程，安全操作 Qt 控件）。
    # 首参为 ProjectWorkspace（ctx）隔离项目，第二参 run_id 隔离**同一项目内的
    # 并发 run**（ctx.runs 里各持一份 RunState，见 ui/project_workspace.py）。
    # 槽侧守卫固定为「ctx 已关 or 该 run 已结束 → 丢弃」（对齐既有的 _ws_alive 惯例）。
    ai_output_signal = pyqtSignal(object, str, str, str)   # (ctx, run_id, text, subtype)
    ai_error_signal = pyqtSignal(object, str, str)         # (ctx, run_id, text)
    ai_finished_signal = pyqtSignal(object, str, int)      # (ctx, run_id, exit_code)
    ai_usage_signal = pyqtSignal(object, str, dict)        # (ctx, run_id, usage_dict)
    # AI 提问信号（后台线程 → 主线程渲染问题卡片）：(ctx, run_id, question_id, payload_json)
    ai_ask_user_signal = pyqtSignal(object, str, str, str)
    # 权限请求信号（SDK 线程 → 主线程渲染内联卡片）：(ctx, run_id, request_id, payload_json)
    ai_permission_signal = pyqtSignal(object, str, str, str)
    # 任务列表快照信号（后台 asyncio 线程 → 主线程渲染任务看板）：(ctx, run_id, items_json)
    ai_task_list_signal = pyqtSignal(object, str, str)
    # 会话绑定信号（SDK 线程 init 回传会话 id → 主线程改绑 run 的输出标签）：
    # (ctx, run_id, session_id)。on_session_id 在 client 线程触发，UI 侧的标签
    # 改键/回退 flush 必须经队列信号回主线程（对齐既有跨线程信号惯例）。
    ai_session_bound_signal = pyqtSignal(object, str, str)
    # 代码修改审阅卡信号（SDK 线程 ChangeTracker → 主线程渲染）：(ctx, run_id,
    # change_id, change_json)。json 带 before/after 快照与 reason，主线程组装
    # 按原因分组的类 PR 审阅卡（接受=留痕 / 拒绝=回退文件，见 code_changes.py）
    ai_code_change_signal = pyqtSignal(object, str, str, str)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("WorkNode")
        self.resize(1400, 900)

        # 当前命令进程引用
        self._cmd_process = None

        # 多项目并行：每项目一个 workspace（key 同时是 AI client_key），
        # 输出控件与 run 级状态随 ctx 隔离。"_default" 为过渡期唯一开始
        # 工作面板的 ctx；"_skill" 为 SKILL 面板的轻量 ctx（无输出控件）
        self._workspaces: dict[str, ProjectWorkspace] = {}
        self._active_key: str | None = None
        self._terminal_profiles: list[TerminalProfile] = []
        self._terminal_discovery_pending = False
        self._terminal_discovery_again = False
        self._terminal_discovered = False
        self._terminal_profile_worker = None
        # 挂起中的权限请求元信息 {request_id: (ctx, run_id, 渲染目标控件, 工具名)}。
        # request_id 全局唯一，作答/回收按 id 跨 workspace 路由。
        # **run_id 必须收进来（勿回退）**：回收时若只按 ctx 过滤，同项目里 A run
        # 结束会把 B run 正在等答复的卡片标成「未响应」并把元信息 pop 掉，而 B 的
        # can_use_tool Future 仍在挂起 → B 永久卡死（只能强杀）。
        self._pending_permission_meta: dict[str, tuple[ProjectWorkspace, str, MarkdownPreview, str]] = {}
        # 提问卡的同类元信息（作答后标记隐藏面板里的那张为已决，与权限卡对称）
        self._pending_ask_meta: dict[str, tuple[ProjectWorkspace, str, MarkdownPreview]] = {}
        # 代码修改审阅卡元信息 {change_id: (ctx, run_id, target, record)}：作答路由
        # + tool_diff 抑制判定（卡已登记 → 不再重复渲染旧工具 diff）。**不随 run
        # 结束回收**——审阅允许 run 结束后再作答（meta 只在作答时 pop 释放快照）。
        self._code_change_meta: dict[str, tuple[ProjectWorkspace, str, object, dict]] = {}
        # 按 (run_id, reason_key) 的组卡 {gkey: {group_id, target, changes, pending}}：
        # 同 run 同原因的后续文件并入同一张卡（update_change_card 就地重建）
        self._code_change_groups: dict[tuple[str, str], dict] = {}
        # 已挂接 AskUser/权限作答信号的输出控件（按 id 去重）。
        # Qt.UniqueConnection 对 PyQt6 绑定方法无法判重（会抛 "connection is
        # not unique"），改用显式集合在连接前判重
        self._answer_targets: set[int] = set()
        # 桌面右下角卡片通知：界面隐藏时提醒 AI 提问/权限请求，点「查看」调回前台。
        # 单实例复用（最新覆盖旧），不阻塞、不抢焦点；screen=N主窗口所在屏
        self._toast: DesktopToast | None = None
        # 可交互卡片通知（内嵌 MarkdownPreview，可直接在通知上作答）：懒建
        self._card_notif: CardNotificationWindow | None = None
        # 通知中未决 card_id → 类型；用于同步主窗口与通知里的卡片状态。
        self._notif_pending: dict[str, str] = {}
        # 非阻塞 AskUserQuestion 卡片：专用窗口（懒建，全局单窗口按项目分组）。
        # 这些卡片**不渲染进 AI 输出面板**——面板是流式追加的，后续消息会把卡片
        # 冲走，用户再也找不到（见 ui/pending_questions_window.py 的模块说明）。
        self._pending_window = None
        # archify 交互图查看器（懒建、全局单例复用；WebEngine 不可用时降级
        # webbrowser.open，见 _ensure_archify_window / open_archify_viewer）
        self._archify_window = None
        # 围栏插件使用帮助对话框（懒建、非模态可复用）：右键菜单与「帮助」
        # 菜单两个入口共用同一份实例（内容是静态 TEMPLATES，无需刷新）
        self._plugin_help_dialog = None
        self._testing_help_dialog = None
        self._codegraph_help_dialog = None
        # 非阻塞提问 id → 所属项目目录（作答后回落盘用），以及活跃 id 集合
        # （运行结束时的「未响应」扫描必须跳过它们：非阻塞卡片「未响应」是设计态）
        self._pending_qid_project: dict[str, str] = {}
        self._pending_nonblocking: set[str] = set()
        # Dock 显隐**意图**（objectName → 用户想不想看到它）。写入只走
        # toggleViewAction().toggled（菜单勾选与标题栏 ✕ 都汇到它），**绝不读
        # visibilityChanged**——tabified Dock 切标签也会发 visibilityChanged(False)，
        # 那不是关闭；toggleViewAction 对 tab 化 Dock 保持 checked，天然免疫。
        # 程序性显隐期间用 _dock_vis_guard 挡住，不误记意图。
        # 独立持久化（dock_intent，不随 saveState 走）：state 记录的是含页面门控
        # 的瞬时可见性，从设置页退出会把意图全染 False——曾踩过的坑。
        self._dock_visible_intent: dict[str, bool] = {}
        self._dock_vis_guard: bool = False
        # 输出 Dock 空闲自动隐藏层（勿回退为「写进 _dock_visible_intent」）：
        # 这是空闲产生的**瞬时**状态，不是用户意图——写意图会污染持久化的
        # dock_intent（闲置 3 分钟后退出 → 重启后输出 Dock 全消失）。故与
        # 页面门控平级的第三层：有效可见性 = 页面门控 ∧ 用户意图 ∧ ¬自动隐藏。
        self._output_auto_hidden: bool = False

        self._setup_ui()
        language.changed.connect(self._retranslate)
        self._connect_signals()
        self._setup_workspaces()
        self.plugin_runtime.changed.connect(self._reload_workbench_plugins)

        # 桌面通知卡片：界面隐藏时提醒 AI 提问/权限请求，避免多窗口时卡住
        try:
            from ui.widgets.qt import QApplication
            self._toast = DesktopToast(screen=self.screen() or QApplication.primaryScreen())
            self._toast.requested_focus.connect(self._on_toast_focus)
        except Exception:  # noqa: BLE001 - 通知失败不阻塞主流程
            self._toast = None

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

        # 隐藏中央部件（所有区域都用 Dock）。占位必须塌成 0 尺寸：QMainWindow
        # 的内部布局把剩余空间优先分给中央占位（普通 QWidget 能吞掉上千像素），
        # 左右两列 Dock 全被挤到边缘——中间一大片空白（v2 默认布局真机事故）
        _central_placeholder = QWidget()
        _central_placeholder.setFixedSize(0, 0)
        self.setCentralWidget(_central_placeholder)

        # 设置固定在左侧导航底部，顶部工具栏保留工作页和常用动作。
        self.toolbar = bind(QToolBar(), "主工具栏", 'windowTitle')
        self.toolbar.setObjectName("主工具栏")
        self.toolbar.setMovable(False)
        self.toolbar.setFloatable(False)
        self.addToolBar(self.toolbar)

        # 页面导航动作组（开始工作/工作产出/仓库管理/SKILL管理/设置）。
        # 「代码开发」已合并进「开始工作」的项目 Tab（任务/代码切换），不再是独立页
        self._page_actions: dict[str, QAction] = {}
        self.plugin_runtime = PluginRuntime(self)
        self._plugin_pages = {}
        self._build_page_actions()

        self.toolbar.addAction(self._page_actions["start"])
        self.toolbar.addAction(self._page_actions["files"])
        self.toolbar.addAction(self._page_actions["design"])

        self.toolbar.addSeparator()
        self.action_refresh = bind(QAction(self), "🔄 刷新")
        self.toolbar.addAction(self.action_refresh)

        self.action_theme = bind(QAction(self), "🌓 主题")
        self.toolbar.addAction(self.action_theme)

        self.toolbar.addSeparator()
        # 非阻塞确认卡片的入口：AI 输出面板留不住这些卡片（流式输出会冲走），
        # 它们只在专用窗口里等用户处理，这里给一个随时能打开的入口 + 未处理数角标
        self.action_pending = bind(QAction(self), "📋 待确认卡片")
        bind(self.action_pending, "查看 AI 登记的非阻塞确认项（不阻塞 AI 运行）", 'toolTip')
        self.action_pending.triggered.connect(self._on_pending_focus)
        self.toolbar.addAction(self.action_pending)
        # 数字气泡贴按钮右上角（红底白字，0 隐藏 / >99 显示 99+）：文案保持常量、
        # 工具栏不随数字变宽抖动；挂在按钮内不出界、对鼠标透明不挡点击
        pending_btn = self.toolbar.widgetForAction(self.action_pending)
        self._pending_badge = CountBadge(pending_btn) if pending_btn is not None else None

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
        self.project_tabs.addTab(self.project_picker, tr("🏠 首页"))
        # 选择页固定不可关闭（只有项目 Tab 能关）
        self.project_tabs.tabBar().setTabButton(
            0, QTabBar.ButtonPosition.RightSide, None
        )
        self.project_tabs.tabCloseRequested.connect(self._on_tab_close_requested)
        self.project_tabs.currentChanged.connect(self._on_tab_changed)
        # Tab 切换也走输出区门控收敛（与 _on_tab_changed 的 workspace 激活
        # 分工）：🏠 首页（Tab 0）输出 Dock/抽屉条全隐，切回项目 Tab 按意图
        # 恢复（用户拍板「在首页，输出窗口应该自动隐藏」）
        self.project_tabs.currentChanged.connect(self._on_output_area_context_changed)

        self.settings_panel = SettingsPanel()
        self.file_browser = FileBrowserPage(self)
        self.plugin_designer = PluginDesigner(self, self.plugin_runtime)
        # 代码编辑器不再在此创建：多项目并行后随 workspace 惰性创建
        # （挂进各项目 Tab 的 ProjectWorkTab「代码」视图页，见 _ensure_editor）

        # 中间工作区（堆叠部件）。「代码开发」已合并进「开始工作」：每个项目
        # Tab 的内容 = ProjectWorkTab（顶部「📋 任务 / 💻 代码」切换，默认任务；
        # 编辑器住在「代码」视图页）。输出 Dock 不受视图切换影响（两视图都
        # 可见，门控见 _output_area_visible）
        self.stacked_widget = QStackedWidget()
        self.stacked_widget.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.stacked_widget.addWidget(self.project_tabs)          # 0 - 开始工作（项目 Tab 页）
        self.stacked_widget.addWidget(self.file_browser)
        self.stacked_widget.addWidget(self.plugin_designer)
        self.stacked_widget.addWidget(self.settings_panel)

        # ===== 左侧导航栏 Dock =====
        # 列表 + 底部折叠按钮 + 折叠/悬停/每页偏好状态机都在 NavSidebar
        # （ui/components/nav_sidebar.py）；Dock 宽度/持久化/菜单在本文件。
        self.nav_sidebar = NavSidebar()
        # 别名：既有 currentRowChanged / setCurrentRow 代码全部不变
        self.menu_list = self.nav_sidebar.menu_list
        self._reload_workbench_plugins()

        self.dock_nav = self._create_dock(
            "导航",
            QDockWidget.DockWidgetFeature.DockWidgetMovable |
            QDockWidget.DockWidgetFeature.DockWidgetClosable,
            Qt.DockWidgetArea.LeftDockWidgetArea,
            self.nav_sidebar,
        )
        # 标题栏常隐（与 dock_center 一致）：折叠成 56px 图标条后「导航」二字
        # 放不下；悬停临时展开不换标题栏才不闪。拖宽走 Dock 分隔条，不受影响。
        self.dock_nav.setTitleBarWidget(QWidget())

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

        # ===== 「代码」视图共享动作条（六按钮 + 停驻容器，合并后与任务视图共用）=====
        self._build_code_dev_action_parking()
        self._sync_code_dev_actions()  # 初始无项目：置灰停驻（激活链后续维护）

        # ===== 菜单栏 =====
        # 必须在 5 个 Dock 全部建好之后：🪛 窗口子菜单按 _all_docks() 逐个取
        # toggleViewAction（先建菜单时 dock_nav 尚不存在 → AttributeError 启动崩溃）
        self._build_menu_bar()

    def showEvent(self, event) -> None:
        """首次显示恢复上次打开的全部项目和选中项；无记录时停留首页。"""
        super().showEvent(event)
        # 延迟触发一次，确保所有 UI 初始化完成
        # 只在首次显示时设置默认页面，避免隐藏/最小化后切回时重置
        if not hasattr(self, '_first_shown'):
            def _first_show():
                self.menu_list.setCurrentRow(0)
                self._restore_startup_project()
                self._restore_mobile_companion()

            QTimer.singleShot(0, _first_show)
            self._first_shown = True

    @staticmethod
    def _session_settings() -> QSettings:
        """会话位置独立于窗口布局，重置布局不会改变启动项目。"""
        return app_settings('Session',factory=QSettings)

    def _restore_startup_project(self) -> None:
        """按标签顺序恢复上次的项目会话，跳过已移除或失效的项目。"""
        if self.project_tabs.count() > 1:
            return  # 保留首次显示前已经主动打开的项目
        self.project_tabs.setCurrentIndex(0)
        settings = self._session_settings()
        has_session = settings.contains("startup_projects")
        raw = settings.value("startup_projects" if has_session else "startup_project", "")
        if not isinstance(raw, str) or not raw:
            return
        try:
            session = json.loads(raw)
            if not isinstance(session, dict):
                return
            if has_session:
                records = session.get("projects")
                active_path = session.get("active_path", "")
            else:
                # 兼容旧版只记住一个项目的会话；下次退出会写入完整会话。
                records = [session]
                active_path = session.get("path", "")
            if not isinstance(records, list):
                return
        except (ValueError, OSError, TypeError):
            return  # 损坏的记录或不可访问目录不影响首页启动

        seen = set()
        for record in records:
            try:
                if not isinstance(record, dict):
                    continue
                path, name = record.get("path"), record.get("name", "")
                if not isinstance(path, str) or not os.path.isabs(path) or not isinstance(name, str):
                    continue
                key = os.path.normcase(os.path.abspath(path))
                if key in seen or not os.path.isdir(path):
                    continue
                # 项目被移除但空目录尚在时不能自动重建它。
                if not any(os.path.isfile(os.path.join(path, metadata, "schedule.md"))
                           for metadata in (".worknode", ".workbuddy")):
                    continue
                if name:
                    current = self._project_dir(name)
                    if not current or os.path.normcase(os.path.abspath(current)) != key:
                        continue  # 工作目录已切换，不打开同名的其他项目
                    seen.add(key)
                    self.open_project(name)
                else:
                    seen.add(key)
                    self.open_project_dir(path)
            except (ValueError, OSError, TypeError):
                continue  # 单个目录失效不妨碍其余项目恢复

        # 用路径定位选中项，前面的失效项目被跳过后也不会选错标签。
        self.project_tabs.setCurrentIndex(0)
        if isinstance(active_path, str) and os.path.isabs(active_path):
            active_key = os.path.normcase(os.path.abspath(active_path))
            for index in range(1, self.project_tabs.count()):
                ctx = getattr(self.project_tabs.widget(index), "_workspace", None)
                path = getattr(ctx, "ai_out_project_dir", "") if ctx is not None else ""
                if path and os.path.normcase(os.path.abspath(path)) == active_key:
                    self.project_tabs.setCurrentIndex(index)
                    break

    def _save_startup_project(self) -> None:
        """记住所有已打开项目的顺序，以及退出时选中的项目或首页。"""
        selected = self.project_tabs.currentIndex()
        records, seen = [], set()
        active_path = ""
        for index in range(self.project_tabs.count()):
            ctx = getattr(self.project_tabs.widget(index), "_workspace", None)
            path = getattr(ctx, "ai_out_project_dir", "") if ctx is not None else ""
            if not isinstance(path, str) or not path:
                continue
            path = os.path.abspath(path)
            if index == selected:
                active_path = path
            key = os.path.normcase(path)
            if key in seen:
                continue
            seen.add(key)
            records.append({"path": path, "name": ctx.registered_name})
        settings = self._session_settings()
        settings.setValue("startup_projects", json.dumps(
            {"projects": records, "active_path": active_path}, ensure_ascii=False))
        settings.remove("startup_project")
        settings.sync()

    def _setup_dock_output(self) -> None:
        """设置底部 Dock 输出面板（参考 MainWindow.cpp 的 createDock 模式）

        所有输出 Dock（AI 输出 / Log / 终端）在「开始工作」页的项目 Tab
        **任务/代码两个视图**下共享同一组实例显示（门控见
        _output_area_visible，切换经 _on_output_area_context_changed 收敛），
        其余页面全隐。代码编辑器**不是** Dock——它住在各项目 Tab 的
        ProjectWorkTab「代码」视图页（见 _ensure_editor）。

        多项目并行（勿回退）：Dock 集合与 objectName 固定（saveState 不受影响），
        内容固定为 QStackedWidget——各 workspace 的同名控件作为 page 挂入，
        切 workspace = setCurrentWidget（零 reparent/零销毁，绝不能用
        dock.setWidget 换装：旧控件会变成孤儿顶层窗口）。隐藏页的
        QWebEngineView/PTY 照常运行，后台项目的流式输出继续写自己的面板。

        动态终端（勿回退为「每类型一个 Dock」）：终端是**单个** Dock（objectName
        固定「终端」），内容 stack 的每 workspace 一页 = TerminalTabs（默认 0 个
        终端，➕ 手动创建、不限个数，关标签 = 停 PTY，见 _ensure_terminal_tabs）。
        编辑器控件按 workspace 惰性创建（首次激活时，见 _ensure_editor）。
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

        # --- 终端 Dock（单个；动态多实例由 TerminalTabs 标签页承载）---
        self._terminal_stack = QStackedWidget()
        self.dock_terminal = self._create_dock(
            "终端",
            QDockWidget.DockWidgetFeature.DockWidgetMovable |
            QDockWidget.DockWidgetFeature.DockWidgetClosable,
            Qt.DockWidgetArea.RightDockWidgetArea,
            self._terminal_stack,
        )
        self._output_docks.append(self.dock_terminal)

        # 输出抽屉条（开始工作页底部常驻的 ⬆/⬇ 双向开关，见 _create_drawer_strip）。
        # 必须先于 _apply_default_dock_layout 创建：收敛函数会引用 _drawer_strip
        self._create_drawer_strip()

        # 默认摆放（可重入；视图菜单「重置为默认布局」复用同一份实现）
        self._apply_default_dock_layout()

        # 空闲自动隐藏计时（单发；仅鼠标/焦点进入输出 Dock 时重置——AI 活动
        # 不算使用。起始即武装——启动落在「开始工作」页、闲置 3 分钟收起）
        self._output_idle_timer = QTimer(self)
        self._output_idle_timer.setSingleShot(True)
        self._output_idle_timer.timeout.connect(self._on_output_idle_timeout)
        self._restart_output_idle_timer()
        # 焦点进入输出 Dock = 用户正在使用（看/操作 Log、终端等），重置空闲计时
        QApplication.instance().focusChanged.connect(self._on_app_focus_changed)

    def _all_docks(self) -> list[QDockWidget]:
        """全部 5 个 Dock（导航/主视图/输出系），窗口/布局/意图操作的对象集。

        代码编辑器不在内——它是项目 Tab 内「💻 代码」视图，不参与 Dock 布局。
        """
        return [self.dock_nav, self.dock_center, self.dock_ai_output,
                self.dock_log_output, self.dock_terminal]

    def _apply_default_dock_layout(self) -> None:
        """把 6 个 Dock 摆回默认位置（可重入：remove→re-add 不销毁控件）。

        视图菜单「↩️ 重置为默认布局」复用本方法。removeDockWidget 只摘不毁，
        Dock 里的 QStackedWidget 及其 page 全部原样保留。
        """
        self._dock_vis_guard = True
        try:
            for dock in self._all_docks():
                self.removeDockWidget(dock)
            # 抽屉条一并摘下重挂（勿用 splitDockWidget 定位它——对 tabified
            # 的 Log·终端 组 split 会产出畸形布局，真机/offscreen 可复现）
            self.removeDockWidget(self._drawer_strip)
            self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, self.dock_nav)
            self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.dock_center)
            self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.dock_ai_output)
            self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.dock_log_output)
            self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.dock_terminal)
            # 抽屉把手最后 addDockWidget（追加 = 右列最底，输出组正下方）——
            # 把手长在输出区自身，不落主窗口底部 Dock 区
            self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea,
                               self._drawer_strip)
            # removeDockWidget 会把 Dock 置为显式隐藏、addDockWidget 不自动恢复，
            # 且 split/tabify 对显式隐藏的 Dock **静默失效**（Qt 行为，offscreen
            # 可复现）——必须先统一恢复可见再摆位，否则重置后导航/主视图消失、
            # 输出 Dock 也不叠标签
            for dock in self._all_docks():
                dock.setVisible(True)
            self._drawer_strip.setVisible(True)
            # 主视图在上、输出面板在下
            self.splitDockWidget(self.dock_center, self.dock_ai_output, Qt.Orientation.Vertical)
            # Log / 终端 叠成一组标签
            self.tabifyDockWidget(self.dock_log_output, self.dock_terminal)
            # 默认尺寸：Qt 不给 Dock 显式尺寸时按内容 sizeHint 分配——空 stack
            # 的 hint 极小，右侧整列被压到百来像素、空白全留给中央占位（即使占位
            # 已塌 0）。按窗口当前尺寸给一组目标值（resizeDocks 会自动适配可用空间）
            _w = max(self.width(), 700)
            self.resizeDocks(
                [self.dock_nav, self.dock_center],
                [min(180, _w // 4), _w],
                Qt.Orientation.Horizontal,
            )
            self._resize_output_docks_default()
            # 重置即全亮（意图复位；随后按当前页面门控收敛）
            for dock in self._all_docks():
                self._dock_visible_intent[dock.objectName()] = True
        finally:
            self._dock_vis_guard = False
        self._apply_dock_visibility_for_page(self._output_area_visible())
        # 重置只摆位、不清导航折叠偏好（同 output_auto_hide 与重置无关的先例）；
        # 上面默认给了 180 展开宽——若当前页偏好是折叠，这里纠正回 56
        self._apply_nav_width_if_needed()

    def _resize_output_docks_default(self) -> None:
        """右侧列（主视图 / 输出面板）按窗口当前尺寸给**默认高度**。

        _apply_default_dock_layout 的摆位与抽屉「展开」共用——用户拍板
        「输出窗口展开回到默认的高度」，不是收起前的旧高度。隐藏态 Dock
        的 resizeDocks 是 no-op，展开路径必须等 Dock 可见后再调。
        """
        _h = max(self.height(), 500)
        self.resizeDocks(
            [self.dock_center, self.dock_ai_output, self.dock_log_output],
            [int(_h * 0.55), int(_h * 0.25), int(_h * 0.20)],
            Qt.Orientation.Vertical,
        )

    def _is_start_page(self) -> bool:
        """当前是否在「开始工作」页**且激活的是项目 Tab**（输出 Dock 门控条件）。

        🏠 首页（项目选择页，Tab 0）不算（用户拍板「在首页，输出窗口应该
        自动隐藏」）：首页是纯浏览态，输出 Dock 挂在右列会把项目卡片矩阵
        挤成单列（用户报过「第二列一个都没显示」）——首页
        输出 Dock + 抽屉条全隐，右侧整列让给卡片矩阵；切回项目 Tab 按用户
        意图恢复（见 _on_output_area_context_changed）。
        """
        if self.stacked_widget.currentIndex() != 0:
            return False
        return self.project_tabs.currentIndex() > 0

    def _output_area_visible(self) -> bool:
        """当前页面是否允许显示输出 Dock（AI 输出/Log/终端三件套）。

        「代码开发」合并进项目 Tab 后门控只剩一条：开始工作页 ∧ 项目 Tab
        （🏠 首页 Tab 0 不算，见 _is_start_page）——Tab 内任务/代码**两个
        视图共享同一组 Dock 实例**（内容 stack 按 workspace 换页，零
        reparent），视图切换不影响输出区。其余页面一律全隐。
        """
        return self._is_start_page()

    def _build_code_dev_action_parking(self) -> None:
        """建「代码」视图动作按钮及隐藏停驻容器。

        合并后任务/代码两视图**共用**同一套动作入口：任务视图用面板自己的
        按钮；扫描项目和 AI 配置由项目 Tab 顶部共享栏提供，其余动作由
        _sync_code_dev_actions 重挂进激活 workspace 编辑器的
        session_actions_layout（无项目时停驻本容器并隐藏）。
        """
        self._codedev_btns: dict[str, QPushButton] = {}
        self._codedev_action_parking = QWidget(self)
        self._codedev_action_parking.hide()
        for key, label, tip in _CODE_DEV_ACTIONS:
            btn = QPushButton(label, self._codedev_action_parking)
            btn.setToolTip(tip)
            if key == "session":
                btn.setStyleSheet(_CODE_DEV_SESSION_QSS)
            # 零参语义：clicked 会带 checked，默认参数吃掉它
            btn.clicked.connect(lambda _checked=False, k=key: self._on_code_dev_action(k))
            self._codedev_btns[key] = btn

    def _on_code_dev_action(self, key: str) -> None:
        """「代码」视图动作条点击：路由到激活 workspace 面板的同一份业务实现。

        与「任务」视图按钮同源（面板 façade 方法 / ai_assistant 公开入口），
        零平行实现；无激活项目时按钮本就置灰，这里是双保险。
        """
        ctx = self._active_workspace()
        panel = ctx.panel if ctx is not None else None
        if panel is None:
            return
        if key == "scan":
            panel.scan_project()
        elif key == "ai_config":
            panel.open_ai_config()
        elif key == "session":
            panel.open_session_manager()
        elif key == "ai":
            panel.ai_assistant.trigger()
        elif key == "context":
            panel.open_context_mirror()
        elif key == "skills":
            panel.pick_temp_skills()

    def open_project_ai_config(self, project_dir: str, *, parent=None, initial_page: str = "") -> None:
        """Open the selected project's requested settings page without changing the active tab."""
        if not project_dir:
            return
        key = os.path.normcase(os.path.abspath(project_dir))
        ctx = self._workspaces.get(key)
        if ctx is not None and ctx.panel is not None:
            ctx.panel.open_ai_config(initial_page=initial_page)
            return
        from ui.ai_config_dialog import AIConfigDialog
        from core.ai_module.main_sessions import clear_main_sessions

        dialog = AIConfigDialog(project_dir, parent=parent or self, initial_page=initial_page)
        dialog.restart_session_requested.connect(lambda: clear_main_sessions(project_dir))
        dialog.exec()
        dialog.deleteLater()

    def _sync_code_dev_actions(self) -> None:
        """动作条按钮态跟随激活 workspace：有项目才可用；AI 按钮镜像面板按钮。

        AI 协助按钮的文案/tooltip/样式直接复制面板 ``ai_assistant.ai_float_btn``
        的当前值（运行蓝配动画图标 / 悬浮窗开「🤖 AI 协助 ✓」/ 闲置绿），
        面板按钮变化经 ``button_state_changed`` 通知本函数，两个按钮永远同态；
        无激活项目时回落闲置态字面量。
        """
        # __dict__ 直查：__new__ 验证壳上 getattr 会落 PyQt 元对象回退直接
        # RuntimeError（构造期才赋实例属性，__dict__ 语义等价且免炸，勿改回 getattr）
        btns = self.__dict__.get("_codedev_btns")
        if not btns:
            return  # 构造期/验证桩未建动作条（防御，勿删）
        panel = None
        try:
            ctx = self._active_workspace()
            panel = ctx.panel if ctx is not None else None
        except Exception:
            panel = None
        target_editor = getattr(ctx, "editor_panel", None) if panel is not None else None
        # 代码页底部只摆会话/AI/上下文/技能；项目级操作在共用顶部栏。
        for key in ("scan", "ai_config", "skills", "context", "session", "ai"):
            btn = btns.get(key)
            if btn is None:
                continue
            # 扫描项目 / AI 配置由 ProjectWorkTab 的共享项目栏提供，
            # 代码视图底部不再重复摆放这两颗镜像按钮。
            target = (getattr(target_editor, "session_actions_layout", None)
                      if key not in ("scan", "ai_config") else None)
            if target is not None:
                if key in ("skills", "context"):
                    target.insertWidget(0 if key == "skills" else 1, btn)
                else:
                    target.addWidget(btn)
                btn.show()
            elif self.__dict__.get("_codedev_action_parking") is not None:
                btn.setParent(self._codedev_action_parking)
                btn.hide()
        editor = getattr(panel, "editor", None) if panel is not None else None
        assistant = getattr(panel, "ai_assistant", None) if panel is not None else None
        # Mirror the actual Start Work buttons, so labels, tooltips and styles
        # follow future changes there instead of drifting between two copies.
        sources = {
            "scan": getattr(panel, "update_repo_btn", None),
            "ai_config": getattr(panel, "ai_config_btn", None),
            "session": getattr(assistant, "session_manage_btn", None),
            "context": getattr(editor, "context_btn", None),
            "skills": getattr(editor, "skills_btn", None),
        }
        for key, btn in btns.items():
            source = sources.get(key)
            btn.setEnabled(panel is not None and (source is None or source.isEnabled()))
            if source is not None:
                btn.setText(source.text())
                btn.setToolTip(source.toolTip())
                btn.setStyleSheet(source.styleSheet())
                btn.setObjectName(source.objectName())
        ai_btn = btns.get("ai")
        if ai_btn is None:
            return
        src = getattr(panel, "ai_assistant", None) if panel is not None else None
        src_btn = getattr(src, "ai_float_btn", None) if src is not None else None
        if src_btn is not None:
            ai_btn.setEnabled(src_btn.isEnabled())
            ai_btn.setText(src_btn.text())
            ai_btn.setIcon(src_btn.icon())
            ai_btn.setIconSize(src_btn.iconSize())
            ai_btn.setToolTip(src_btn.toolTip())
            ai_btn.setStyleSheet(src_btn.styleSheet())
        else:
            ai_btn.setText(tr("🤖 AI 协助"))
            ai_btn.setIcon(QIcon())
            bind(ai_btn, "打开 AI 协助悬浮窗口", 'toolTip')
            ai_btn.setStyleSheet(_CODE_DEV_AI_IDLE_QSS)

    def _sync_code_dev_ai_icon(self, ctx: ProjectWorkspace) -> None:
        """动画帧仅更新当前项目的镜像图标，不触发动作栏重排。"""
        btn = self.__dict__.get("_codedev_btns", {}).get("ai")
        if btn is not None and ctx is self._active_workspace():
            btn.setIcon(ctx.panel.ai_assistant.ai_float_btn.icon())

    def _on_output_area_context_changed(self) -> None:
        """输出区显隐的统一收敛点（左导航切页 / 项目 Tab 切换两处共用）。

        切页/切 Tab 都是用户活动：撤销空闲自动隐藏层（回输出页态按意图
        恢复）；输出页态（_output_area_visible——开始工作页 ∧ 项目 Tab，
        任务/代码两视图同权）提升 AI 输出并续空闲计时，否则停表
        （门控本就把输出 Dock 全隐）。
        """
        # 构造期防御：本收敛点依赖 _output_idle_timer / _output_docks /
        # dock_ai_output（_setup_dock_output 创建，晚于 currentChanged 连接）。
        # 现状 addTab("首页") 先于连接、不会中途触发；但任何后续重构把
        # addTab/setCurrentWidget 挪到连接之后都会在构造期打进这里——
        # 缺属性异常在 PyQt6 槽内是 qFatal 原生中止（无 traceback），提前返回。
        # （__dict__ 直查而非 hasattr：__new__ 壳上缺属性时 hasattr 会落进
        # PyQt 元对象回退直接 RuntimeError）
        if "_output_idle_timer" not in self.__dict__:
            return
        self._output_auto_hidden = False
        outputs_visible = self._output_area_visible()
        self._apply_dock_visibility_for_page(outputs_visible)
        if outputs_visible and hasattr(self, "dock_ai_output"):
            self.dock_ai_output.raise_()
        if outputs_visible:
            self._restart_output_idle_timer()
        else:
            self._output_idle_timer.stop()

    def _create_dock(
        self,
        title: str,
        features: QDockWidget.DockWidgetFeature,
        area: Qt.DockWidgetArea,
        widget: QWidget,
    ) -> QDockWidget:
        """创建 Dock 部件（参考 MainWindow.cpp 的 createDock）"""
        dock = bind(QDockWidget(self), title, 'windowTitle')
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

        # 左侧导航折叠：偏好翻转/悬停临时展开 → 宿主调 Dock 宽度与持久化；
        # 空白区双击 = 折叠开关的第四个入口（按钮/Ctrl+B/菜单之外）
        self.nav_sidebar.collapsed_changed.connect(self._on_nav_collapsed_changed)
        self.nav_sidebar.hover_expand_changed.connect(self._on_nav_hover_expand_changed)
        self.nav_sidebar.menu_list.empty_area_double_clicked.connect(self._toggle_nav_fold)

        # 工具栏按钮
        self.action_refresh.triggered.connect(self._on_refresh)

        # TerminalWidget 的信号由 TerminalWidget 自身处理，无需外部连接

        # 与 workspace 无关的面板日志 → 当前激活 workspace 的 Log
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
        # 会话绑定 → 该 run 的输出标签改绑到会话键（backlog flush）
        self.ai_session_bound_signal.connect(self._handle_session_bound)
        # 代码修改（Write/Edit/MultiEdit）→ 渲染类 PR 审阅卡（按原因分卡）
        self.ai_code_change_signal.connect(self._handle_code_change)
        # 开始工作面板 / AI 输出页的信号接线随 workspace 创建进行（_wire_workspace）

    # ===== 菜单栏 / 工具栏动作 =====

    def _retranslate(self):
        self._build_page_actions()
        self._sync_code_dev_actions()
        self.project_tabs.setTabText(self.project_tabs.indexOf(self.project_picker), tr("🏠 首页"))
        bind(self.dock_nav.toggleViewAction(), '切换左侧导航栏')

    def _build_page_actions(self) -> None:
        """Actions follow stable page keys; plugin count never changes their target."""
        for key, name, icon in self._navigation_items():
            if key not in self._page_actions:
                act = QAction(icon + ' ' + tr(name), self)
                act.triggered.connect(lambda _=False, page=key: self.switch_page_key(page))
                self._page_actions[key] = act
            else:
                self._page_actions[key].setText(icon + ' ' + tr(name))

    def _navigation_items(self):
        from ui.components.nav_sidebar import NAV_ITEMS
        return [*NAV_ITEMS[:3], *[(spec.id, spec.name, spec.icon)
                for spec in self.plugin_runtime.specs('navigation')], NAV_ITEMS[-1]]

    def _reload_workbench_plugins(self):
        specs = self.plugin_runtime.specs('navigation')
        wanted = {spec.id: spec for spec in specs}
        for key, page in list(self._plugin_pages.items()):
            spec = wanted.get(key)
            stamp = spec.fingerprint() if spec else None
            if spec is None or stamp != page._plugin_stamp:
                if not release_plugin(page):
                    self.statusBar().showMessage('插件仍在使用，停止操作后再次刷新：' + page.spec.name)
                    return
                self.stacked_widget.removeWidget(page)
                page.deleteLater()
                self._plugin_pages.pop(key)
        for spec in specs:
            if spec.id not in self._plugin_pages:
                page = PluginPage(self.plugin_runtime, spec, self)
                page._plugin_stamp = spec.fingerprint()
                ctx = self._active_workspace() if self._active_key else None
                page.set_workspace(getattr(ctx, 'ai_out_project_dir', '') or '')
                self._plugin_pages[spec.id] = page
        # Keep core widget identity and project tabs; only extension order is rebuilt.
        for page in [*self._plugin_pages.values(), self.settings_panel]:
            self.stacked_widget.removeWidget(page)
        for spec in specs:
            self.stacked_widget.addWidget(self._plugin_pages[spec.id])
        self.stacked_widget.addWidget(self.settings_panel)
        self.nav_sidebar.set_items(self._navigation_items())
        self.stacked_widget.setCurrentIndex(self.menu_list.currentRow())
        self._build_page_actions()
        if hasattr(self, '_view_pages_menu'):
            self._view_pages_menu.clear()
            for key, _name, _icon in self._navigation_items():
                self._view_pages_menu.addAction(self._page_actions[key])
            self._on_menu_changed(self.menu_list.currentRow())

    def release_workbench_plugin(self, plugin_id):
        spec = self.plugin_runtime.registry.find(plugin_id)
        if spec and spec.kind == 'ai_tool' and any(is_claude_running(ctx.key) for ctx in self._workspaces.values()):
            self.plugin_designer.status.setText(tr('AI 正在运行，请在本次运行结束后停用或卸载工具插件。'))
            return False
        page = self._plugin_pages.get(plugin_id)
        if page is not None and not release_plugin(page):
            return False
        for ctx in self._workspaces.values():
            bar = getattr(getattr(ctx, 'panel', None), 'project_plugins', None)
            if bar is not None and not bar.release(plugin_id):
                return False
        return True

    def _plugin_lifecycle(self, method, *args):
        results = [page.call(method, *args) is not False for page in self._plugin_pages.values()]
        if method in ('before_save_layout', 'confirm_close'):
            for ctx in getattr(self, '_workspaces', {}).values():
                bar = getattr(getattr(ctx, 'panel', None), 'project_plugins', None)
                if bar is not None:
                    results.append(bar.call_pages(method, *args))
        return all(results)

    def switch_page_key(self, key):
        for row in range(self.menu_list.count()):
            if self.menu_list.item(row).data(Qt.ItemDataRole.UserRole) == key:
                self.switch_page(row)
                return

    def _build_menu_bar(self) -> None:
        """构建菜单栏：文件 / 视图 / 工具 / 帮助（功能骨架，后续补充）。"""
        menu_bar = self.menuBar()
        menu_bar.setObjectName("mainMenuBar")

        # ---- 文件 ----
        file_menu = bind(menu_bar.addMenu(''), "文件(&F)", 'title')
        act_open = bind(QAction(self), "打开项目…")
        act_open.triggered.connect(self._menu_open_project)
        file_menu.addAction(act_open)

        act_new = bind(QAction(self), "新建项目…")
        act_new.triggered.connect(self._menu_new_project)
        file_menu.addAction(act_new)

        act_scan = bind(QAction(self), "扫描项目")
        act_scan.triggered.connect(self._on_refresh)
        file_menu.addAction(act_scan)

        file_menu.addSeparator()
        act_exit = bind(QAction(self), "退出")
        act_exit.triggered.connect(self.close)
        file_menu.addAction(act_exit)

        # ---- 视图 ----
        view_menu = bind(menu_bar.addMenu(''), "视图(&V)", 'title')
        self._view_pages_menu = bind(view_menu.addMenu(''), '工作台与插件', 'title')
        for key, _name, _icon in self._navigation_items():
            self._view_pages_menu.addAction(self._page_actions[key])

        view_menu.addSeparator()
        view_menu.addAction(self.action_pending)
        bind(view_menu.addAction('', self._show_mobile_companion), '手机协作…')

        view_menu.addSeparator()

        # ---- 切换左侧导航栏：整栏显隐开关 ----
        # 复用 dock_nav 的同一个 toggleViewAction 实例：本菜单与 🪛 窗口子
        # 菜单各放一份，勾选态天然同步；子菜单循环里的
        # toggled→_on_dock_action_toggled 接线白拿 → intent 持久化/
        # restoreState 全免费。子菜单里该条文案随之变「切换左侧导航栏」
        # ——可接受（同一开关、两处入口）。绝不接 visibilityChanged（守卫）。
        # 原 Ctrl+B 绑在这条上；2026-09 折叠改版后快捷键让位给 action_nav_fold
        # （折叠才是主交互，整栏显隐留菜单入口即可）。
        nav_toggle = self.dock_nav.toggleViewAction()
        bind(nav_toggle, "切换左侧导航栏")
        view_menu.addAction(nav_toggle)

        # ---- ◀ 折叠导航：Ctrl+B（折叠成 56px 图标条，非整栏隐藏）----
        # checkable 勾选态跟随当前页折叠偏好，切页时 _sync_nav_action_checked
        # 同步；triggered（非 toggled）+ 显式回写，避免 setChecked 反向触发
        self.action_nav_fold = bind(QAction(self, checkable=True), "◀ 收起导航")
        self.action_nav_fold.setShortcut(QKeySequence("Ctrl+B"))
        self.action_nav_fold.triggered.connect(self._toggle_nav_fold)
        view_menu.addAction(self.action_nav_fold)

        view_menu.addSeparator()

        # ---- 🪛 窗口：每 Dock 一个显隐勾选（Dock 关掉后从这里找回）----
        # toggleViewAction 是 Qt 自带的「勾选=显示」动作，菜单与标题栏 ✕ 同源；
        # toggled 是显隐**意图**的唯一写入点（守卫/页面门控见 _on_dock_action_toggled）
        window_menu = bind(view_menu.addMenu(''), "🪛 窗口", 'title')
        for dock in self._all_docks():
            act = dock.toggleViewAction()
            act.toggled.connect(partial(self._on_dock_action_toggled, dock))
            window_menu.addAction(act)
        # ---- ⏱ 输出窗口空闲自动隐藏（可关；状态经 _layout_settings 持久化）----
        # 与 Dock 显隐同住 🪛 窗口子菜单：都是「输出窗口看得见与否」的开关
        window_menu.addSeparator()
        self.action_auto_hide = bind(QAction(self, checkable=True), "⏱ 空闲 3 分钟自动隐藏输出窗口")
        self.action_auto_hide.setChecked(self._auto_hide_enabled())
        self.action_auto_hide.toggled.connect(self._on_auto_hide_toggled)
        window_menu.addAction(self.action_auto_hide)

        # ---- 📐 布局：保存 / 还原 / 重置（拖乱后的后悔药）----
        layout_menu = bind(view_menu.addMenu(''), "📐 布局", 'title')
        act_save_layout = bind(QAction(self), "💾 保存当前布局")
        act_save_layout.triggered.connect(self._on_save_layout_action)
        layout_menu.addAction(act_save_layout)
        act_restore_layout = bind(QAction(self), "🔄 还原已保存布局")
        act_restore_layout.triggered.connect(self._load_layout)
        layout_menu.addAction(act_restore_layout)
        act_reset_layout = bind(QAction(self), "↩️ 重置为默认布局")
        act_reset_layout.triggered.connect(self._on_reset_layout_action)
        layout_menu.addAction(act_reset_layout)

        view_menu.addSeparator()
        theme_menu = bind(view_menu.addMenu(''), "主题", 'title')
        theme_group = QActionGroup(self)
        theme_group.setExclusive(True)
        act_light = bind(QAction(self, checkable=True), "亮色")
        act_dark = bind(QAction(self, checkable=True), "暗色")
        from ui.widgets.theme import THEMES, current_theme_name
        current = current_theme_name(self)
        (act_light if current == "light" else act_dark).setChecked(True)
        act_light.triggered.connect(lambda: self._switch_theme("light"))
        act_dark.triggered.connect(lambda: self._switch_theme("dark"))
        for a in (act_light, act_dark):
            theme_group.addAction(a)
            theme_menu.addAction(a)

        # ---- 工具（占位）----
        tools_menu = bind(menu_bar.addMenu(''), "工具(&T)", 'title')
        tools_menu.addAction(self.action_refresh)
        tools_menu.addAction(self.action_theme)  # 占位：主题切换，后续复用
        editor_plugins = bind(QAction(self), '文件编辑器插件管理…')
        editor_plugins.triggered.connect(self.show_file_editor_plugins)
        tools_menu.addAction(editor_plugins)

        # ---- 帮助 ----
        help_menu = bind(menu_bar.addMenu(''), "帮助(&H)", 'title')
        act_plugin_help = bind(QAction(self), "📖 围栏插件使用帮助")
        act_plugin_help.triggered.connect(self.show_plugin_help)
        help_menu.addAction(act_plugin_help)
        act_graph_help = bind(QAction(self), '代码知识图谱使用说明')
        act_graph_help.triggered.connect(self.show_codegraph_help)
        help_menu.addAction(act_graph_help)
        act_testing_help = bind(QAction(self), "批量测试与人工验收使用说明")
        act_testing_help.triggered.connect(self.show_testing_help)
        help_menu.addAction(act_testing_help)
        act_skill_help = bind(QAction(self), '技能管理使用说明')
        act_skill_help.triggered.connect(lambda: self.switch_page_key('skills'))
        help_menu.addAction(act_skill_help)
        act_about = bind(QAction(self), "关于 WorkNode")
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
            self, tr("关于 WorkNode"),
            "<b>WorkNode</b><br>多项目并行开发工作台。<br>"
            "基于 PyQt6 + Claude Agent SDK。<br>"
            "AI 输出 / 终端 / 编辑器 / 日志按项目独立。",
        )

    def show_file_editor_plugins(self) -> None:
        from core.file_editors.registry import EditorRegistry
        from ui.file_editors.host import FileEditorHost, release_plugin_editors
        from ui.file_editors.manager import EditorPluginManager
        hosts = self.findChildren(FileEditorHost)
        registry = hosts[0].registry if hosts else EditorRegistry()
        dialog = EditorPluginManager(registry, self,
            before_change=lambda plugin_id: all(host.before_plugin_change(plugin_id) for host in hosts),
            release=lambda plugin_id: release_plugin_editors(hosts, plugin_id))
        dialog.changed.connect(lambda plugin_id: [host._plugins_changed(plugin_id) for host in hosts])
        dialog.exec()
        dialog.deleteLater()

    def show_plugin_help(self) -> None:
        """打开围栏插件使用帮助（非模态、可复用）。

        两个入口共用同一份实例：「帮助 → 📖 围栏插件使用帮助」与任务树右键
        「🧩 添加插件 ▸ ❓ 插件使用帮助…」（面板经 ``_on_tree_plugin_help``
        转到这里）。内容是静态 TEMPLATES，重开就是当前数据，无需刷新。
        """
        from ui.components.plugin_help_dialog import PluginHelpDialog

        if self._plugin_help_dialog is None:
            self._plugin_help_dialog = PluginHelpDialog(self)
        self._plugin_help_dialog.show()
        self._plugin_help_dialog.raise_()
        self._plugin_help_dialog.activateWindow()

    def show_testing_help(self) -> None:
        """帮助菜单中打开测试说明，复用窗口并读取最新文档。"""
        from ui.components.testing_help_dialog import TestingHelpDialog

        if self._testing_help_dialog is None:
            self._testing_help_dialog = TestingHelpDialog(self)
        self._testing_help_dialog.refresh()
        self._testing_help_dialog.show()
        self._testing_help_dialog.raise_()
        self._testing_help_dialog.activateWindow()

    def show_codegraph_help(self) -> None:
        from ui.components.codegraph_help_dialog import CodeGraphHelpDialog
        if self._codegraph_help_dialog is None:
            self._codegraph_help_dialog = CodeGraphHelpDialog(self)
        self._codegraph_help_dialog.refresh()
        self._codegraph_help_dialog.show()
        self._codegraph_help_dialog.raise_()
        self._codegraph_help_dialog.activateWindow()

    def _switch_theme(self, name: str) -> None:
        """切换主题并持久化（菜单 / 设置面板共用）。"""
        from ui.widgets.theme import apply_theme
        app = QApplication.instance()
        # 选中样式由主题 QSS 的 :selected 呈现；apply_theme 触发 repolish 自动刷新
        apply_theme(app, name, persist=True)

    # ===== workspace 管理（多项目并行）=====

    def _setup_workspaces(self) -> None:
        """Notebook and plugin AI workspaces are created only when opened or used."""
        # Plugins obtain lightweight AI workspaces lazily through run_ai.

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

        发送方控件随 workspace 销毁而销毁，连接自动断开；跨线程的 8 个
        AI 信号在槽侧另有存活校验（_ws_alive）。
        """
        # AskUser/权限卡片作答：id 全局唯一，resolve_any 跨 workspace 路由。
        # 走 _connect_target_answer_signals 统一判重（记录到 _answer_targets）
        # （预览内代码块执行已改为预览内部一次性执行，不再路由 Dock 终端）
        self._connect_target_answer_signals(ctx.ai_output)
        ctx.ai_output.file_link_requested.connect(partial(self._open_output_file_link, ctx),
                                                  type=Qt.ConnectionType.QueuedConnection)
        ctx.log_output.edit_requested.connect(partial(self._open_console_file, ctx))
        ctx.log_output.location_requested.connect(partial(self._open_problem_location, ctx))
        ctx.log_output.environment_requested.connect(partial(self._configure_development_environment, ctx))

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
        # 「代码」视图动作条的 AI 协助镜像按钮跟随面板按钮态（运行/悬浮窗/闲置）。
        # 发送方（面板）随 workspace 销毁自动断开，切项目互不串台。
        ctx.panel.ai_assistant.button_state_changed.connect(
            self._sync_code_dev_actions
        )
        ctx.panel.ai_assistant.button_icon_changed.connect(
            partial(self._sync_code_dev_ai_icon, ctx)
        )

    # ===== 项目 Tab 管理（多项目并行）=====

    def _mobile_companion(self):
        from ui.mobile_companion import CompanionDialog
        if not self.__dict__.get('_companion_dialog'):
            self._companion_dialog = CompanionDialog(self)
        return self._companion_dialog

    def _restore_mobile_companion(self) -> None:
        from core.companion import settings as relay_settings
        if relay_settings.should_connect():
            self._mobile_companion().restore_connection()

    def _show_mobile_companion(self) -> None:
        dialog = self._mobile_companion()
        dialog.show()
        dialog.raise_()
        dialog.activateWindow()

    def open_project(self, name: str, *, initialize_ai: bool = True) -> None:
        """打开（或切换到）一个项目的 Tab。

        每项目一个 StartWorkPanel + ProjectWorkspace（key = 项目目录
        normcase(abspath)，同一路径形态不同不会开双 Tab）；同名项目已打开
        则只切换到既有 Tab。
        """
        if os.path.isabs(name):
            self.open_project_dir(name)
            return
        settings_path = self._project_dir(name)
        if settings_path is None:
            QMessageBox.warning(self, tr("提示"), tr("请先在设置中配置工作目录"))
            return
        key = os.path.normcase(os.path.abspath(settings_path))
        existing = self._workspaces.get(key)
        if existing is not None and existing.panel is not None:
            self.project_tabs.setCurrentWidget(existing.tab_view or existing.panel)
            return

        options = {} if initialize_ai else {'initialize_ai': False}
        panel = StartWorkPanel(name, main_window=self, **options)
        ctx = self._create_workspace(key, panel=panel)
        ctx.registered_name = name
        panel.set_workspace(ctx)
        self._bind_workspace_project(ctx, settings_path)
        # Tab 页 = ProjectWorkTab 容器（顶部「任务/代码」切换，默认任务）；
        # _workspace 属性挂在容器上（_on_tab_changed 据此激活 workspace）
        tab_view = ProjectWorkTab(panel)
        tab_view._workspace = ctx
        ctx.tab_view = tab_view
        self.project_tabs.addTab(tab_view, name)
        self.project_tabs.setCurrentWidget(tab_view)  # 触发 _on_tab_changed → activate_workspace

    def open_project_dir(self, path: str) -> None:
        """把任意目录作为一个独立项目空间打开（不注册进项目列表）。

        复用 open_project 的完整 7 步（StartWorkPanel + ProjectWorkspace + 绑定 +
        ai_out 装载 + 加 Tab + 激活），但：
        - 项目目录 = 传入的绝对路径（不要求 workspace_dir 已配置）；
        - workspace key = normcase(abspath(path))，与 open_project 一致，既是
          _workspaces 键也是 AI client_key —— 同一目录重复设置为独立项目直接切回；
        - 长路径标签只显示末级目录，悬停查看完整路径。
        """
        if not path or not os.path.isdir(path):
            return
        path = os.path.abspath(path)
        key = os.path.normcase(os.path.abspath(path))
        existing = self._workspaces.get(key)
        if existing is not None and existing.panel is not None:
            # 已作为独立项目打开过：直接切到对应 Tab（同一目录 = 同一独立项目）
            self.project_tabs.setCurrentWidget(existing.tab_view or existing.panel)
            return

        from core.project.project_manager import ensure_project
        ensure_project(path)

        panel = StartWorkPanel(path, main_window=self, project_dir=path)
        ctx = self._create_workspace(key, panel=panel)
        panel.set_workspace(ctx)
        self._bind_workspace_project(ctx, path)
        # 标签仅用于显示，打开、去重及重启恢复始终以完整路径为准。
        tab_view = ProjectWorkTab(panel)
        tab_view._workspace = ctx
        ctx.tab_view = tab_view
        label = directory_label(path, self.project_tabs.tabBar().fontMetrics())
        index = self.project_tabs.addTab(tab_view, label.replace("&", "&&"))
        self.project_tabs.setTabToolTip(index, path)
        self.project_tabs.setCurrentWidget(tab_view)  # 触发 _on_tab_changed → activate_workspace

    def _project_dir(self, name: str) -> str | None:
        """项目名 → 工作区下的目录（工作区未配置返回 None）。"""
        from config.settings import load_settings

        workspace = load_settings().workspace_dir
        if not workspace:
            return None
        return os.path.join(workspace, name)

    def _bind_workspace_project(self, ctx: ProjectWorkspace, project_dir: str) -> None:
        """workspace 绑定项目：AI 输出页只装载主线会话标签。

        面板构造即绑定项目（一 Tab 一项目），workspace 不会中途换项目，
        无需旧的项目切换停止逻辑。旧单文件 ai_out.md 首次绑定时迁移成
        `ai_out/_legacy.md`（幂等）；非主线会话不装成标签——经各任务/
        卡片的「查看AI分析」独立窗口查看（docs/任务AI分析窗口.md）。
        """
        ctx.ai_out_project_dir = project_dir if project_dir else None
        if project_dir and ctx.log_output is not None:
            project = getattr(ctx.panel, "_project", None)
            ctx.log_output.set_workspace(getattr(project, "local_path", "") or project_dir)
        if project_dir:
            migrate_legacy_ai_out(project_dir)
        # 会话标题映射（流水线运行的任务标题，存于 flow_runs/*/meta.json）
        # 一并喂给容器：重开项目后会话标签仍显示任务标题而非 id 前 8 位
        titles = flow_run_store.session_titles(project_dir) if project_dir else {}
        ctx.ai_output.load_sessions(
            project_dir, mainline_sid=self._session_id_of(ctx), titles=titles
        )
        ctx.ai_output_shown = True  # 已装载历史记录，本轮流式输出不再抢 Dock

    def _on_tab_changed(self, index: int) -> None:
        """项目 Tab 切换：激活对应 workspace（Dock 内容换页 + 惰性补建）。"""
        widget = self.project_tabs.widget(index)
        ctx = getattr(widget, "_workspace", None)
        if ctx is not None:
            self.activate_workspace(ctx.key)
        else:
            self._plugin_lifecycle('on_workspace_deactivated')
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
                self, tr("关闭项目"),
                f"项目「{name}」的 AI 正在运行，关闭将停止该项目的 AI。\n确定关闭？",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if answer != QMessageBox.StandardButton.Yes:
                return

        if ctx is not None and ctx.editor_panel is not None and not ctx.editor_panel.confirm_close():
            return
        bar = getattr(getattr(ctx, 'panel', None), 'project_plugins', None)
        if bar is not None and not bar.shutdown():
            self.statusBar().showMessage(tr('插件操作仍在运行，停止后再关闭笔记。'))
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
        self._plugin_lifecycle('close_workspace', ctx.ai_out_project_dir or '')
        if ctx.log_output is not None:
            ctx.log_output.shutdown()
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

        # 摘 Dock 栈页（控件随 ctx/panel deleteLater 一并销毁）；编辑器不住
        # Dock 栈——它随所属项目 Tab 的 ProjectWorkTab 容器一并销毁
        self._ai_output_stack.removeWidget(ctx.ai_output)
        self._log_stack.removeWidget(ctx.log_output)
        if ctx.terminal_tabs is not None:
            self._terminal_stack.removeWidget(ctx.terminal_tabs)
        ctx.terminals.clear()

        # 大文档渲染的临时 HTML 文件随 clear 释放（否则项目关了 temp 残留）
        try:
            ctx.ai_output.clear()
            ctx.ai_output._cleanup_temp_html()
        except Exception:
            pass

        panel = ctx.panel
        # 流水线执行器显式中止：_ws_alive 会把这个 ctx 的排队 finish 信号全部丢掉，
        # 不显式中止的话执行器会一直等在「正在飞」的那个节点上（僵着不结束）。
        if panel is not None:
            try:
                panel.stop_pipeline("工作区已关闭")
            except Exception:
                pass
        ctx.deleteLater()
        if panel is not None:
            panel.deleteLater()
        if ctx.tab_view is not None:
            ctx.tab_view.deleteLater()  # 容器销毁 = panel/编辑器（其子控件）一并回收
        # 关掉的可能不是当前 Tab（后台 Tab 关闭不触发 activate_workspace）：
        # 项目全关后 currentChanged 不发信号，输出 Dock 会滞留可见——重算一次
        # 门控收敛（幂等）；动作条按钮回落停驻态
        self._on_output_area_context_changed()
        self._sync_code_dev_actions()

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
        """切换激活的 workspace：各 Dock 的 stack 换页 + 惰性补建终端页/编辑器。"""
        ctx = self._workspaces.get(key)
        if ctx is None or ctx.lightweight:
            return
        self._active_key = key
        self._ai_output_stack.setCurrentWidget(ctx.ai_output)
        self._log_stack.setCurrentWidget(ctx.log_output)
        # 终端：只换到本 workspace 的标签容器页（TerminalTabs 零 PTY、便宜，
        # 首次激活即建；终端实例本身默认 0 个，用户经 ➕ 手动创建，见
        # _ensure_terminal_tabs/_create_terminal——切项目绝不自动拉 shell）
        tabs = self._ensure_terminal_tabs(ctx)
        self._terminal_stack.setCurrentWidget(tabs)
        # 编辑器：随所属项目 Tab 的 ProjectWorkTab 展示（首次激活即建，挂进
        # 容器的「代码」视图页；任务/代码切换在容器内部，与 Dock 换页无关）
        self._ensure_editor(ctx)
        # 「代码」视图动作条跟随激活项（六按钮重挂进该 workspace 编辑器）
        self._sync_code_dev_actions()
        self._plugin_lifecycle('set_workspace', ctx.ai_out_project_dir or '')
        self.file_browser.set_workspace(ctx.ai_out_project_dir or '')

    def _ensure_terminal_tabs(self, ctx: ProjectWorkspace) -> TerminalTabs:
        """惰性创建该 workspace 的终端标签容器并挂入终端 Dock 的 stack。

        TerminalTabs 是纯 UI 组件（零 PTY）；后台发现结果供所有 workspace 共用。
        """
        if ctx.terminal_tabs is None:
            tabs = TerminalTabs()
            tabs.set_available_types(self._terminal_types(ctx))
            tabs.set_discovering(self._terminal_discovery_pending)
            tabs.terminal_create_requested.connect(
                partial(self._on_terminal_create_requested, ctx))
            tabs.terminal_close_requested.connect(
                partial(self._on_terminal_close_requested, ctx))
            tabs.terminal_refresh_requested.connect(self._refresh_terminal_profiles)
            tabs.terminal_profiles_requested.connect(self._configure_terminal_profiles)
            ctx.terminal_tabs = tabs
            self._terminal_stack.addWidget(tabs)
            if not self._terminal_discovered and not self._terminal_discovery_pending:
                self._refresh_terminal_profiles()
        return ctx.terminal_tabs

    def _terminal_types(self, ctx):
        types = [(profile.key, profile.display_name) for profile in self._terminal_profiles]
        client = getattr(ctx, "remote_client", None)
        if client is not None and not client.closed and "pty" in client.hello.get("capabilities", []):
            types.append(("remote", "远程终端"))
        return types

    def _update_terminal_menus(self):
        for ctx in self._workspaces.values():
            if ctx.terminal_tabs is not None:
                ctx.terminal_tabs.set_available_types(self._terminal_types(ctx))
                ctx.terminal_tabs.set_discovering(self._terminal_discovery_pending)

    def _refresh_terminal_profiles(self):
        if self._terminal_discovery_pending:
            self._terminal_discovery_again = True
            return
        self._terminal_discovery_pending = True
        self._update_terminal_menus()
        custom = load_terminal_profiles()

        def finished(profiles):
            self._terminal_profiles = profiles
            self._terminal_discovery_pending = False
            self._terminal_discovered = True
            self._update_terminal_menus()
            if self._terminal_discovery_again:
                self._terminal_discovery_again = False
                self._refresh_terminal_profiles()

        def failed(error):
            self._terminal_discovery_pending = False
            self._update_terminal_menus()
            QMessageBox.warning(self, tr("终端检测失败"), error)

        self._terminal_profile_worker = run_cpu(lambda: discover_profiles(custom), finished, failed)

    def _configure_terminal_profiles(self):
        from ui.components.terminal_profiles_dialog import TerminalProfilesDialog
        dialog = TerminalProfilesDialog(load_terminal_profiles(), self)
        if dialog.exec() != dialog.DialogCode.Accepted:
            return
        try:
            save_terminal_profiles(dialog.profiles)
        except OSError as error:
            QMessageBox.warning(self, tr("终端配置保存失败"), str(error))
            return
        self._refresh_terminal_profiles()

    def _create_terminal(self, ctx: ProjectWorkspace, entry: TerminalProfile) -> TerminalWidget:
        """创建一个终端实例（➕ 请求触发）并挂进本 workspace 的标签容器。

        tid = "<类型>-<序号>"（ctx.terminal_seq 自增，跨类型不撞）；标签名同类型
        第 2 个起加「 2」「 3」后缀。首建即对齐该 workspace 的项目目录。
        """
        ctx.terminal_seq += 1
        tid = f"{entry.key}-{ctx.terminal_seq}"
        widget = TerminalWidget(entry.display_name, entry.program, list(entry.args),
                                family=entry.family, env=entry.env)
        widget.link_activated.connect(partial(self._open_terminal_link, ctx, widget),
                                      type=Qt.ConnectionType.QueuedConnection)
        project = getattr(ctx.panel, "_project", None) if ctx.panel is not None else None
        editor = getattr(ctx, "editor_panel", None)
        tree = getattr(editor, "file_tree", None) if editor is not None else None
        directory = tree._root_path if tree is not None else ""
        directory = directory or (getattr(project, "local_path", "") if project is not None else "")
        if directory:
            widget.set_working_directory(directory)
        ctx.terminals[tid] = widget
        tabs = self._ensure_terminal_tabs(ctx)
        same = [t for t in ctx.terminals if t.startswith(f"{entry.key}-")]
        label = entry.display_name if len(same) <= 1 else f"{entry.display_name} {len(same)}"
        tabs.add_terminal(tid, widget, label)
        return widget

    def _on_terminal_create_requested(self, ctx: ProjectWorkspace, key: str) -> None:
        """➕ 新建终端：类型可用性复核后建实例（workspace 已关则忽略）。"""
        if not self._ws_alive(ctx):
            return
        if key == "remote":
            self._create_remote_terminal(ctx)
            return
        entry = next((profile for profile in self._terminal_profiles if profile.matches(key)), None)
        if entry is None:
            return
        try:
            entry = validate_profile(entry)
        except ValueError as error:
            QMessageBox.warning(self, tr("终端不可用"), str(error))
            self._refresh_terminal_profiles()
            return
        self._create_terminal(ctx, entry)
        # 新终端立刻可见：抬终端 Dock（仅激活 workspace 抢焦点）
        if ctx is self._active_workspace() and hasattr(self, "dock_terminal"):
            self.dock_terminal.raise_()

    def _on_terminal_close_requested(self, ctx: ProjectWorkspace, tid: str) -> None:
        """标签 ✕：停 PTY + 摘标签 + 注销 + 回收（WebEngine 内存必须显式释放）。"""
        widget = ctx.terminals.get(tid)
        if widget is None:
            return
        try:
            widget.stop()
        except Exception:  # noqa: BLE001 - 死 PTY 的 stop 不阻塞关闭流程
            pass
        if ctx.terminal_tabs is not None:
            ctx.terminal_tabs.remove_terminal(tid)
        ctx.terminals.pop(tid, None)
        widget.deleteLater()

    def _ensure_editor(self, ctx: ProjectWorkspace) -> EditorPanel | None:
        """惰性创建 workspace 的代码编辑器并挂进项目 Tab 容器的「代码」视图页。"""
        if ctx.lightweight:
            return None
        if ctx.editor_panel is not None:
            return ctx.editor_panel
        editor = EditorPanel()
        ctx.editor_panel = editor
        editor.document_changed.connect(ctx.log_output.document_changed)
        editor.diagnostics_ready.connect(ctx.log_output.publish_diagnostics)
        editor.file_saved.connect(lambda *_: ctx.log_output.reload_tasks())
        tab_view = getattr(ctx, "tab_view", None)
        if tab_view is not None:
            tab_view.set_editor(editor)
        editor.base_dir_selected.connect(partial(self._on_editor_base_dir_selected, ctx))
        editor.base_dir_as_project_selected.connect(partial(self._on_editor_base_dir_as_project, ctx))
        # 面板已加载项目时同步编辑器根目录
        project = getattr(ctx.panel, "_project", None) if ctx.panel is not None else None
        if project is not None and getattr(project, "local_path", ""):
            editor.set_project_path(project.local_path)
        return editor

    def _open_console_file(self, ctx, path):
        self._open_problem_location(ctx, path, 1, 1)

    def _open_output_file_link(self, ctx, target, terminal=None):
        if not self._ws_alive(ctx):
            return
        from core.documents.source_links import parse_source_link, resolve_source_link
        reference = target.toString(QUrl.ComponentFormattingOption.FullyEncoded) if isinstance(target, QUrl) else str(target)
        project = getattr(ctx.panel, '_project', None)
        directory = getattr(project, 'local_path', '') or ctx.ai_out_project_dir or ''
        if terminal is not None:
            if terminal not in ctx.terminals.values():
                return
            directory = terminal.get_link_directory() or directory
            client = getattr(terminal, 'client', None)
            if client is not None:
                if client is not getattr(ctx, 'remote_client', None) or client.closed:
                    self.statusBar().showMessage(tr('远程连接已变化，请重新打开此终端的文件链接'), 6000)
                    return
                import posixpath
                location = parse_source_link(reference)
                if location is not None:
                    path = posixpath.normpath(posixpath.join(directory, location.path.replace('\\', '/')))
                    self._open_problem_location(ctx, client.uri(path), location.line, location.column)
                return
        location = resolve_source_link(reference, directory)
        if location is None:
            return
        if not os.path.isfile(location.path):
            self.statusBar().showMessage('文件不存在，无法打开：' + location.path, 6000)
            return
        self._open_problem_location(ctx, location.path, location.line, location.column)

    def _open_terminal_link(self, ctx, terminal, reference):
        if not self._ws_alive(ctx) or terminal not in ctx.terminals.values():
            return
        url = QUrl(reference)
        if url.scheme().lower() in ('http', 'https'):
            from PyQt6.QtGui import QDesktopServices
            QDesktopServices.openUrl(url)
            return
        self._open_output_file_link(ctx, reference, terminal)

    def _configure_development_environment(self, ctx):
        from ui.remote_development import DevelopmentEnvironmentDialog
        console = ctx.log_output
        if any(not run.done.is_set() for run in console.runs.values()):
            QMessageBox.information(self, tr("任务正在运行"), tr("请先完成或停止构建任务，再切换开发环境。"))
            return
        dialog = DevelopmentEnvironmentDialog(console.workspace, getattr(ctx, "remote_client", None), self)
        def connected(client, config):
            from core.remote.client import RemoteExecutor
            ctx.remote_client = client
            console.executor = RemoteExecutor(client, console.workspace)
            if ctx.editor_panel is not None:
                for uri in ctx.editor_panel._providers:
                    if uri.startswith("worknode-remote://" + client.session + "/"):
                        ctx.editor_panel._providers[uri] = client
            console.environment_label.setText(f"{config.kind.upper()} · {config.target} · {client.hello['root']}（AI/语言服务仍在本机）")
            tabs = self._ensure_terminal_tabs(ctx)
            if "pty" in client.hello["capabilities"]:
                tabs.set_available_types([(key, label) for key, label in tabs._available_types if key != "remote"] + [("remote", "远程终端")])
        def disconnect():
            for tid in list(ctx.terminals):
                if tid.startswith("remote-"):
                    self._on_terminal_close_requested(ctx, tid)
            executor, console.executor = console.executor, None
            ctx.remote_client = None
            console.environment_label.setText(tr("本机 · 远程连接已断开，编辑内容仍保留"))
            if executor:
                import threading
                threading.Thread(target=executor.close, daemon=True).start()
            if ctx.terminal_tabs is not None:
                tabs = ctx.terminal_tabs
                tabs.set_available_types([(key, label) for key, label in tabs._available_types if key != "remote"])
        dialog.connected.connect(connected)
        dialog.disconnect_requested.connect(disconnect)
        dialog.file_requested.connect(partial(self._open_remote_document, ctx))
        dialog.terminal_requested.connect(partial(self._create_remote_terminal, ctx))
        dialog.exec()

    def _open_remote_document(self, ctx, uri, line=1, column=1):
        client = getattr(ctx, "remote_client", None)
        if client is None:
            raise ValueError("请通过 Tasks → 开发环境手动连接对应远程工作区")
        client.path(uri)
        editor = self._ensure_editor(ctx)
        if ctx.tab_view is not None:
            self.project_tabs.setCurrentWidget(ctx.tab_view)
            self.switch_page(0)
            ctx.tab_view.set_view(VIEW_CODE)
        editor.open_remote_file(uri, client, line, column)

    def _create_remote_terminal(self, ctx):
        from ui.remote_terminal import RemoteTerminalWidget
        client = getattr(ctx, "remote_client", None)
        if client is None or "pty" not in client.hello["capabilities"]:
            return
        ctx.terminal_seq += 1
        tid = f"remote-{ctx.terminal_seq}"
        widget = RemoteTerminalWidget(client)
        widget.link_activated.connect(partial(self._open_terminal_link, ctx, widget),
                                      type=Qt.ConnectionType.QueuedConnection)
        ctx.terminals[tid] = widget
        self._ensure_terminal_tabs(ctx).add_terminal(tid, widget, "远程终端")
        self.dock_terminal.raise_()

    def _open_assistant_location(self, workspace, path, line, column):
        ctx = self._workspaces.get(os.path.normcase(os.path.abspath(workspace)))
        candidate = path if os.path.isabs(path) else os.path.join(workspace, path)
        if ctx is None or '://' in path or not os.path.isfile(candidate):
            self.statusBar().showMessage('未找到此调用栈对应的本地源码：' + path, 6000)
            return
        self._open_problem_location(ctx, os.path.abspath(candidate), line, column)

    def _open_problem_location(self, ctx, uri, line, column):
        if not self._ws_alive(ctx):
            return
        from core.documents.working_copy import local_path
        try:
            path = local_path(uri) if uri.startswith("file://") else uri
            if "://" in path:
                self._open_remote_document(ctx, path, line, column)
                return
            editor = self._ensure_editor(ctx)
            if ctx.tab_view is not None:
                self.project_tabs.setCurrentWidget(ctx.tab_view)
                self.switch_page(0)
                ctx.tab_view.set_view(VIEW_CODE)
            editor.open_location(path, line, column)
        except (OSError, ValueError) as exc:
            QMessageBox.warning(self, tr("无法打开位置"), str(exc))

    def _on_menu_changed(self, index: int) -> None:
        """菜单项切换时更新中间工作区"""
        if index < 0 or index >= self.stacked_widget.count():
            return

        previous = self.stacked_widget.currentWidget()
        if previous is not self.stacked_widget.widget(index) and hasattr(previous, 'on_leave'):
            previous.on_leave()
        self.stacked_widget.setCurrentIndex(index)
        self.page_changed.emit(index)

        # 左侧导航：按本页折叠偏好应用 56px 图标条 ↔ 展开互切
        self._apply_nav_page_state(index)

        # 输出 Dock（AI 输出 / Log / 终端）仅「开始工作」界面且激活项目 Tab
        # 时显示（🏠 首页不算，见 _is_start_page）；显隐按「页面门控 ∧ 用户
        # 意图」收敛（意图不被页面切换污染）。切页本身是用户活动：撤销空闲
        # 自动隐藏层（回开始工作页按意图恢复），并只在真开始工作态续计时。
        self._on_output_area_context_changed()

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

    # ── Dock 显隐意图跟踪 + 页面门控 ──

    def _on_dock_action_toggled(self, dock: QDockWidget, checked: bool) -> None:
        """用户显隐意图的**唯一**写入点（toggleViewAction().toggled）。

        菜单勾选、标题栏 ✕、抽屉按钮（_on_drawer_strip_clicked 里的
        setChecked）都汇到 toggleViewAction，tab 化 Dock 切标签**不会**
        触发它（checked 保持 True）——这正是选它而非 visibilityChanged 的原因。
        程序性显隐期间（_dock_vis_guard）不改意图。
        """
        if self._dock_vis_guard:
            return
        self._dock_visible_intent[dock.objectName()] = checked
        if self.__dict__.get('_drawer_layout_batch', False):
            if checked:
                self._output_auto_hidden = False
            return  # 抽屉统一切换完成后再收敛布局，不逐个 Dock 重排
        if checked:
            # 用户主动勾选找回：撤销自动隐藏层（否则立即又被收回去，勾选像失灵）
            self._output_auto_hidden = False
            self._apply_dock_visibility_for_page(self._output_area_visible())
            self._restart_output_idle_timer()
            if dock is self.dock_nav:
                # 导航被整栏隐藏期间宽度可能失配（隐藏态 resizeDocks 是 no-op）
                # ——勾回时按当前页折叠偏好校正（只挂 toggled，绝不 visibilityChanged）
                self._apply_nav_width_if_needed()
        elif dock in self._output_docks:
            # 关掉输出 Dock：收敛一次只为翻转抽屉按钮方向——关满三个（全隐）
            # 时箭头要从 ⬇ 翻成 ⬆。Dock 本身 Qt 已随 action 收起，apply 对
            # 它是幂等 no-op，其余 Dock 可见性不变
            self._apply_dock_visibility_for_page(self._output_area_visible())

    def _apply_dock_visibility_for_page(self, outputs_allowed: bool) -> None:
        """按「页面门控 ∧ 用户意图 ∧ ¬空闲自动隐藏」收敛输出 Dock 显隐。

        页面门控 = _output_area_visible（开始工作页 ∧ 项目 Tab——Tab 内
        任务/代码两视图共享同一组 Dock 实例）；非输出页态（其它导航页、
        🏠 首页）把输出 Dock 的 toggleViewAction 置灰（防用户从视图菜单
        把 Dock 拉进无关页面）；全程守卫，程序性 setVisible 不写意图。

        抽屉条（勿回退为「全隐才出现」的单向把手）：输出页态上**常驻**
        窗口底部的方向按钮——输出区展开时 ⬇（点击整体收起、工作界面占满）、
        全隐（自动收起或手动全关）时 ⬆（点击展开回默认高度），双向手动
        可切（见 _sync_drawer_strip_arrow / _on_drawer_strip_clicked）。
        """
        transition = getattr(self, "_drawer_transition", None)
        if not outputs_allowed and transition is not None:
            transition.animation.stop()
            transition.hide()
            transition.deleteLater()
            self._drawer_transition = None
        self._dock_vis_guard = True
        try:
            all_output_hidden = True
            for dock in self._output_docks:
                name = dock.objectName()
                visible = (outputs_allowed
                           and self._dock_visible_intent.get(name, True)
                           and not self._output_auto_hidden)
                dock.setVisible(visible)
                dock.toggleViewAction().setEnabled(outputs_allowed)
                if visible:
                    all_output_hidden = False
            self._drawer_strip.setVisible(outputs_allowed)
            self._sync_drawer_strip_arrow(all_output_hidden)
        finally:
            self._dock_vis_guard = False

    def _create_drawer_strip(self) -> None:
        """输出抽屉把手：开始工作页**输出区自身**底部的常驻方向按钮（⬆/⬇）。

        形态 = 右列（主视图 / AI 输出 / Log·终端 同列）最底部一条 30px 横条，
        内容只有居中小按钮——把手长在抽屉上。刻意不放主窗口底部 Dock 区：
        输出窗口是「开始工作」页右列的一块，整窗宽横条横跨左导航、与输出区
        无关且不随页面消失（用户原话「输出是在开始工作界面独立的，把抽屉放
        主界面怎么隐藏」）。刻意不进 _all_docks()/_output_docks：不进 🪛
        窗口菜单、不参与意图持久化——它只是输出区的抽屉开关，不是一个窗口。

        **高度必须钉在 QDockWidget 本体（勿只钉 body）**：真机事故——只钉
        body 时 Dock 本身无上限，主窗口布局把它拉成 ~280px 的大空白带、按钮
        居中漂在里面（用户截图报障的根因）。
        """
        strip = QDockWidget("输出抽屉", self)
        strip.setObjectName("输出抽屉")
        # 无标题栏（对齐 dock_nav 先例）+ 全特性关闭：不可关/不可拖/不可浮
        strip.setTitleBarWidget(QWidget())
        strip.setFeatures(QDockWidget.DockWidgetFeature.NoDockWidgetFeatures)
        # 高度钉在 Dock 本体；body 只填内容（再钉 body 高会与标题栏挤碰）
        strip.setFixedHeight(_DRAWER_STRIP_H)
        # 不进 QMainWindow 的 Dock 右键菜单
        strip.toggleViewAction().setVisible(False)
        body = QWidget()
        body.setObjectName("outputDrawerStrip")
        lay = QHBoxLayout(body)
        lay.setContentsMargins(0, 0, 0, 0)
        from ui.components.drawer_transition import DrawerHandle
        pill = DrawerHandle()
        pill.setObjectName("outputDrawerHandle")
        bind(pill, "收起输出窗口", 'accessibleName')
        bind(pill, "收起输出窗口（AI 输出 / Log / 终端）", 'toolTip')
        pill.setCursor(Qt.CursorShape.PointingHandCursor)
        pill.clicked.connect(self._on_drawer_strip_clicked)
        lay.addStretch(1)
        lay.addWidget(pill)
        lay.addStretch(1)
        strip.setWidget(body)
        # 初始就落右列（与输出 Dock 同列）；_apply_default_dock_layout /
        # _load_layout 再 splitDockWidget 到 Log·终端 标签组正下方
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, strip)
        # 默认隐藏：可见性只由 _apply_dock_visibility_for_page 收敛（开始
        # 工作页常驻）；箭头方向由 _sync_drawer_strip_arrow 翻转
        strip.hide()
        self._drawer_strip = strip
        self._drawer_handle = pill
        self._drawer_transition = None

    def _sync_drawer_strip_arrow(self, all_output_hidden: bool) -> None:
        """按输出区收起态翻转抽屉按钮：全隐 → ⬆（展开），有可见 → ⬇（收起）。"""
        if all_output_hidden:
            bind(self._drawer_handle, "展开输出窗口", 'accessibleName')
            bind(self._drawer_handle, "展开输出窗口（AI 输出 / Log / 终端）", 'toolTip')
        else:
            bind(self._drawer_handle, "收起输出窗口", 'accessibleName')
            bind(self._drawer_handle, "收起输出窗口（AI 输出 / Log / 终端）", 'toolTip')

    def _on_drawer_strip_clicked(self) -> None:
        """抽屉按钮 = 双向手动开关（用户操作，经唯一意图写入点）。

        展开态（任一输出 Dock 可见）→ 整体向下收起：三个 setChecked(False)
        走 _on_dock_action_toggled 写意图，输出 Dock 全隐后工作界面（主视图）
        自动占满让出的空间。收起态（全隐）→ 展开：三个 setChecked(True)
        同样走唯一写入点（写意图、清自动收起层、重启空闲计时），随后
        _resize_output_docks_default 把输出面板拉回**默认高度**（用户拍板
        「展开回到默认的高度」）。**不写平行展开/收起逻辑**。
        """
        collapsed = all(d.isHidden() for d in self._output_docks)
        previous = getattr(self, "_drawer_transition", None)
        if previous is not None:
            previous.animation.stop()
            previous.hide()
            previous.deleteLater()
            self._drawer_transition = None
        # WebEngine/终端原生渲染表面不能可靠地截入 QWidget 快照：会产生黑框。
        # 不再叠加截图、淡入或滑动遮罩，直接提交一次最终布局。
        self.setAnimated(False)
        updates_enabled = self.updatesEnabled()
        self.setUpdatesEnabled(False)
        try:
            self._drawer_layout_batch = True
            try:
                for dock in self._output_docks:
                    dock.toggleViewAction().setChecked(collapsed)
            finally:
                self._drawer_layout_batch = False
            self._apply_dock_visibility_for_page(self._output_area_visible())
            if collapsed:
                self._resize_output_docks_default()
                self._restart_output_idle_timer()
            self.layout().activate()
        finally:
            self.setUpdatesEnabled(updates_enabled)
        self.append_log("📤 输出窗口已展开\n" if collapsed else "📥 输出窗口已收起\n")

    # ===== 输出 Dock 空闲自动隐藏（页面门控 ∧ 用户意图之外的第三层）=====
    # 「使用」的唯一判据是**鼠标/焦点在输出 Dock 上**（用户原话：AI 活动、
    # AI 起跑不算使用、也不自动恢复——AI 流式输出再热闹，只要没人在看就照常
    # 收起；只有鼠标在 AI 输出上查看信息才保持活动状态）。

    def _output_docks_in_use(self) -> bool:
        """输出窗口是否「正在被使用」：焦点在某个输出 Dock 内。

        用户正在看/操作 AI 输出、Log、终端（点进去、往里打字都算——焦点
        一直停在 Dock 内时 focusChanged 不再触发，靠到点复查兜住）。
        """
        focused = QApplication.focusWidget()
        if focused is None:
            return False
        return any(dock.isAncestorOf(focused) for dock in self._output_docks)

    def _restart_output_idle_timer(self) -> None:
        """重置空闲计时（仅输出页态计时——项目 Tab 的任务/代码两视图共享；
        其它页输出 Dock 本就全隐）。"""
        if not self._output_area_visible():
            return
        self._output_idle_timer.start(_OUTPUT_AUTO_HIDE_MS)

    def _touch_output_activity(self) -> None:
        """用户操作了输出窗口（焦点进入）：重置空闲计时。"""
        self._restart_output_idle_timer()

    def _set_output_auto_hidden(self, hidden: bool) -> None:
        """翻转自动隐藏层（程序性，不写用户意图）并按当前页收敛可见性。"""
        if self._output_auto_hidden == hidden:
            return
        self._output_auto_hidden = hidden
        self._apply_dock_visibility_for_page(self._output_area_visible())

    def _on_output_idle_timeout(self) -> None:
        """空闲 3 分钟到点：鼠标仍在输出窗口上则续期；否则收起输出 Dock。

        收起只动自动隐藏层（程序性、不持久化、不写意图），收起后底部抽屉
        按钮翻成 ⬆（见 _apply_dock_visibility_for_page）：点击按钮、
        「视图 → 🪛 窗口」勾选、切换页面（都是用户操作）会把窗口还回来；
        AI 起跑/输出到达**不**恢复也不续期（没人在看就保持收起，见节首注释）。
        """
        if not self._output_area_visible() or not self._auto_hide_enabled():
            return
        if self._output_docks_in_use():
            self._restart_output_idle_timer()
            return
        if all(d.isHidden() for d in self._output_docks):
            return
        self._set_output_auto_hidden(True)
        self.append_log(
            "⏱ 输出窗口已收起（3 分钟无操作）；点击底部「⬆」按钮或"
            "「视图 → 🪛 窗口」勾选展开\n"
        )

    def _on_app_focus_changed(self, _old: QWidget, new: QWidget) -> None:
        """焦点进入输出 Dock = 用户正在使用，重置空闲计时。"""
        if new is None:
            return
        for dock in getattr(self, "_output_docks", []):
            if dock.isAncestorOf(new):
                self._touch_output_activity()
                return

    def _auto_hide_enabled(self) -> bool:
        """空闲自动隐藏开关（QSettings 持久化，默认开；坏值容错回默认）。

        IniFormat 后端会把 bool 存成 "true"/"false" 字符串——bool("false")
        是 True，必须显式解析，不能直接 bool()。
        """
        try:
            val = self._layout_settings().value("output_auto_hide", True)
        except Exception:  # noqa: BLE001 - 坏值按默认开处理
            return True
        if isinstance(val, str):
            return val.strip().lower() in ("true", "1", "yes", "on")
        return bool(val)

    def _on_auto_hide_toggled(self, checked: bool) -> None:
        """「⏱ 空闲 3 分钟自动隐藏输出窗口」勾选：持久化 + 即时生效。"""
        self._layout_settings().setValue("output_auto_hide", bool(checked))
        if checked:
            self._restart_output_idle_timer()
        else:
            self._output_idle_timer.stop()
            # 关掉开关时撤销已生效的自动隐藏（把窗口还给用户）
            self._set_output_auto_hidden(False)

    # ===== 左侧导航折叠（56px 图标条；组件见 ui/components/nav_sidebar.py）=====

    def _nav_key_for_index(self, index: int) -> str:
        """页面索引 → 导航键（越界 / 未定（-1，启动期）回落 "start"）。"""
        if 0 <= index < self.menu_list.count():
            key = self.menu_list.item(index).data(Qt.ItemDataRole.UserRole)
            if key:
                return str(key)
        return "start"

    def _apply_nav_page_state(self, index: int) -> None:
        """切页应用该页折叠偏好（_on_menu_changed 唯一调用点）。

        ① 吸收规则：dock 可见且宽度落在展开区间 → 记为记忆展开宽。没有它，
        用户拖到 250 后每切一页都会被拽回记忆值 180（snap-back）。
        ② sidebar.set_page 应用视觉与偏好（有效态翻转时内部发 collapsed_changed）。
        ③ 宽差 > 2px 才 resizeDocks（恒等调用是噪音）。
        ④ 同步「◀ 收起导航」菜单勾选。
        """
        if not hasattr(self, "nav_sidebar"):
            return
        if self.dock_nav.isVisible():
            w = self.dock_nav.width()
            if NAV_EXPANDED_MIN <= w <= NAV_EXPANDED_MAX:
                self.nav_sidebar.set_expanded_width(w)
        self.nav_sidebar.set_page(self._nav_key_for_index(index))
        self._apply_nav_width_if_needed()
        self._sync_nav_action_checked()

    def _apply_nav_width_if_needed(self) -> None:
        """按 sidebar.desired_width() 校正 dock_nav 宽度（差 > 2px 才动）。

        调用点：切页（_apply_nav_page_state）、布局恢复/重摆后（纠正
        saveState 焐熟的 56px 旧宽或默认 180）、整栏隐藏再勾回（toggled 自愈）。
        """
        if not hasattr(self, "nav_sidebar") or not hasattr(self, "dock_nav"):
            return
        target = self.nav_sidebar.desired_width()
        if abs(self.dock_nav.width() - target) > 2:
            self._resize_nav_dock(target)

    def _toggle_nav_fold(self) -> None:
        """Ctrl+B / 视图菜单 / 底部按钮 / 导航空白双击 的统一入口。"""
        self.nav_sidebar.toggle()

    def _on_nav_collapsed_changed(self, collapsed: bool) -> None:
        """collapsed_changed 槽：调 Dock 宽度 + 持久化 + 同步菜单勾选。

        折叠时先吸收当前 dock 宽为记忆展开宽（只收展开区间的值，56 不收）；
        展开/临时展开方向 desired_width 已是记忆宽，resize 是 no-op。
        """
        if collapsed and self.dock_nav.isVisible():
            w = self.dock_nav.width()
            if NAV_EXPANDED_MIN <= w <= NAV_EXPANDED_MAX:
                self.nav_sidebar.set_expanded_width(w)
        self._apply_nav_width_if_needed()
        self._save_nav_prefs()
        self._sync_nav_action_checked()

    def _on_nav_hover_expand_changed(self, _temp: bool) -> None:
        """hover_expand_changed 槽：只调宽度，绝不写偏好/不持久化（临时态）。"""
        self._apply_nav_width_if_needed()

    def _resize_nav_dock(self, width: int) -> None:
        self.resizeDocks([self.dock_nav], [width], Qt.Orientation.Horizontal)

    def _sync_nav_action_checked(self) -> None:
        act = getattr(self, "action_nav_fold", None)
        if act is not None:
            act.setChecked(self.nav_sidebar.is_collapsed())

    def _nav_state_payload(self) -> dict:
        return {"collapsed": self.nav_sidebar.page_prefs(),
                "expanded_width": self.nav_sidebar.expanded_width()}

    def _load_nav_prefs(self) -> dict:
        """读导航折叠偏好（JSON，照 dock_intent 模式；坏值回默认——
        默认全展开，用户原则「不要默认隐藏」）。"""
        try:
            raw = self._layout_settings().value("nav_page_collapsed", "")
            if isinstance(raw, str) and raw:
                loaded = json.loads(raw)
                if isinstance(loaded, dict):
                    collapsed = loaded.get("collapsed")
                    width = loaded.get("expanded_width")
                    return {
                        "collapsed": collapsed if isinstance(collapsed, dict) else {},
                        "expanded_width": width if isinstance(width, int)
                        else NAV_DEFAULT_EXPANDED_WIDTH,
                    }
        except (ValueError, TypeError):
            pass
        return {"collapsed": {}, "expanded_width": NAV_DEFAULT_EXPANDED_WIDTH}

    def _save_nav_prefs(self) -> None:
        self._layout_settings().setValue(
            "nav_page_collapsed", json.dumps(self._nav_state_payload()))

    def _restore_nav_prefs(self) -> None:
        """启动/布局恢复后应用盘上偏好（纠正 restoreState 焐熟的旧宽度）。"""
        payload = self._load_nav_prefs()
        self.nav_sidebar.set_page_prefs(payload["collapsed"])
        self.nav_sidebar.set_expanded_width(payload["expanded_width"])
        self._apply_nav_width_if_needed()
        self._sync_nav_action_checked()

    # ===== 布局保存与恢复（参考 MainWindow.cpp 的 saveLayout/loadLayout） =====

    @staticmethod
    def _layout_settings() -> QSettings:
        """布局持久化 QSettings（验证脚本覆写点：注入临时 ini 隔离真实配置）。"""
        return app_settings('Layout',factory=QSettings)

    @staticmethod
    def _inspect_geometry_blob(geometry: QByteArray) -> tuple:
        """兼容既有调用；窗口几何校验由独立模块统一处理。"""
        return inspect_geometry_blob(geometry)

    def _save_layout(self) -> None:
        """保存窗口布局（Dock 状态 + 意图字典 + 版本号）。

        最大化态**不覆写 geometry**：saveGeometry 会把「状态字=最大化 +
        还原中的小窗矩形」的错位组合写进 blob，下次还原 + 首次 show() 原生
        崩（见 _inspect_geometry_blob 注）。保留上一份正常态 blob 不动，
        最大化偏好单独记 layout_maximized 键，size 落还原矩形（非全屏）。
        """
        self._plugin_lifecycle('before_save_layout')
        settings = self._layout_settings()
        save_window_geometry(self, settings)
        settings.setValue("state", self.saveState())
        settings.setValue("layout_version", _LAYOUT_VERSION)
        # 意图独立于 saveState 持久化：state 里的可见性含页面门控（从设置页
        # 退出时全隐藏），照抄会把意图全染 False（Dock「复活失败」的根因）
        settings.setValue("dock_intent", json.dumps(self._dock_visible_intent))
        # 导航折叠偏好随布局一起落盘（顺手吸收本次会话拖出的展开宽——
        # 只在退出/手动保存时兜底吸收，拖宽后没切页就退出也不会重启回弹）
        if getattr(self, "nav_sidebar", None) is not None and self.dock_nav.isVisible():
            _nw = self.dock_nav.width()
            if NAV_EXPANDED_MIN <= _nw <= NAV_EXPANDED_MAX:
                self.nav_sidebar.set_expanded_width(_nw)
        self._save_nav_prefs()

    def _load_layout(self) -> None:
        """先还原正常窗口位置和 Dock 布局，最后应用最大化偏好。

        不能在 restoreState 前 setWindowState(Maximized)：Qt 6.11.1 真机上
        此顺序会让首次 show() 原生崩溃，正常 geometry 校验无法阻止它。
        """
        settings = self._layout_settings()
        maximized = restore_window_geometry(self, settings)
        self._restore_dock_layout(settings)
        if maximized:
            self.setWindowState(Qt.WindowState.WindowMaximized)

    def _restore_dock_layout(self, settings) -> None:
        """恢复窗口布局。

        state 双门槛：版本不符（v1 = 每终端类型一 Dock 的存量状态，在 v2 的
        Dock 集合上必失配）或 restoreState 返回 False → 走默认布局。
        恢复期间守卫打开（restoreState 会程序性改 Dock 可见性，不写意图）。
        """
        state = settings.value("state")
        version = settings.value("layout_version", 0)
        restored = False
        if (state and isinstance(state, QByteArray) and not state.isEmpty()
                and int(version) == _LAYOUT_VERSION):
            self._dock_vis_guard = True
            try:
                restored = self.restoreState(state)
            finally:
                self._dock_vis_guard = False
            # v4 存量 state 不含抽屉条：restore 后重新挂回右列最底（输出组
            # 正下方；对已停靠的它重复 addDockWidget = 幂等挪到列尾，勿用
            # splitDockWidget——对 tabified 组 split 会产出畸形布局；可见性
            # 由下方收敛函数归一）
            self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea,
                               self._drawer_strip)
        # 导航折叠偏好独立于 state blob 先恢复：blob 会把退出时的 56px 折叠宽
        # 焐熟进 state，restoreState 后 dock 是 56——按盘上偏好纠宽（该展开的
        # 展开回记忆宽）。放在回退分支之前，默认摆位末尾的校正同样吃到偏好。
        if hasattr(self, "nav_sidebar"):
            self._restore_nav_prefs()
        if not restored:
            # 无存量 / 版本不符 / 状态失配 → 默认摆放（含意图复位 + 页面门控）
            self._apply_default_dock_layout()
            return
        # 意图从独立字典恢复（不走「意图 ← isVisible」同步，见 _save_layout）
        intent_raw = settings.value("dock_intent", "")
        if isinstance(intent_raw, str) and intent_raw:
            try:
                loaded = json.loads(intent_raw)
                if isinstance(loaded, dict):
                    self._dock_visible_intent.update(loaded)
            except (ValueError, TypeError):
                pass
        self._apply_dock_visibility_for_page(self._output_area_visible())

    def _on_save_layout_action(self) -> None:
        """视图菜单「💾 保存当前布局」。"""
        self._save_layout()
        self.append_log("📐 布局已保存\n")

    def _on_reset_layout_action(self) -> None:
        """视图菜单「↩️ 重置为默认布局」（重摆 + 保存，下次启动也是默认位）。"""
        self._apply_default_dock_layout()
        self._save_layout()
        self.append_log("📐 布局已重置为默认并保存\n")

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
        """追加无 run 上下文的横幅（Markdown 渲染）并持久化到主线会话文件。

        提示词预览 / 流水线起跑提示 / 会话切换通知等 ~60 处 emit 都走这里：
        落**主线会话**标签与文件（无主线会话 id 时落 `_main.md`「通用」）。
        """
        if ctx.ai_out_project_dir:
            append_session_output(ctx.ai_out_project_dir, self._session_id_of(ctx), text)
        ctx.ai_output.append_shared(text)
        self._maybe_raise_ai_dock(ctx)

    def _persist_ai_text(self, ctx: ProjectWorkspace, rs, text: str) -> None:
        """该 run 持久化文本的**单一通道**（顺序 = 调用序）。

        会话 id 已知 → 追加进该会话文件；未知（新会话等 init 回传）→ 积压在
        ``rs.file_backlog``，绑定时按序 flush。rs 为 None（run 已结束的留痕
        等路径）→ 按主线会话落盘（空主线 id 落 `_main.md`）。
        自定义目标声明 ``_ai_output_path`` 时直接写其输出文件，不依赖会话 id。
        """
        output_path = getattr(rs.target, '_ai_output_path', '') if rs is not None else ''
        if output_path and text:
            from core.ai_module.ai_output import append_output_file
            try:
                append_output_file(output_path, text)
            except OSError as exc:
                message = f'AI 输出保存失败（{output_path}）：{exc}'
                if getattr(rs, 'output_save_error', '') != message:
                    rs.output_save_error = message
                    self.append_log(message + '\n')
                    if report := getattr(rs.target, '_ai_output_error', None):
                        report(message)
            return
        if not text or not ctx.ai_out_project_dir:
            return
        sid = rs.session_id if rs is not None else self._session_id_of(ctx)
        if sid:
            append_session_output(ctx.ai_out_project_dir, sid, text)
        elif rs is not None:
            rs.file_backlog.append(text)
        else:
            append_session_output(ctx.ai_out_project_dir, "", text)

    def _maybe_raise_ai_dock(self, ctx: ProjectWorkspace, target=None) -> None:
        """首次输出时提升 AI 输出 Dock 并切到 target 所在标签（一次为限）。

        后台 workspace 不抢占 Dock 焦点；此后用户手动切走的标签不会被流式
        输出抢回（本方法受 ctx.ai_output_shown 单次闸门保护）。提升时面板若
        已被**空闲自动隐藏层**（瞬态，非用户意图）收起，先清层再 raise——
        ``raise_()`` 对隐藏 Dock 是空操作，不清层等于没提升。用户显式关闭的
        （意图关）不在此恢复：流式输出不覆盖用户意图（见 _on_output_idle_timeout）。
        """
        if getattr(target, '_ai_output_path', ''):
            return
        if not ctx.ai_output_shown and ctx is self._active_workspace():
            if (self.dock_ai_output.isHidden()
                    and self._output_auto_hidden
                    and self.dock_ai_output.toggleViewAction().isChecked()):
                self._set_output_auto_hidden(False)
            self.dock_ai_output.raise_()
            ctx.ai_output.show_view(target)
            ctx.ai_output_shown = True

    def ensure_ai_output_visible(self) -> None:
        """用户主动动作（▶ 执行流程等）的反馈面板必须可见（勿回退）。

        输出 Dock 有三层收起：页面门控（非输出页态——开始工作页项目 Tab
        之外，本方法对其直接让位）、空闲自动隐藏层
        （3 分钟无人看，瞬态）、用户意图（手动关闭/抽屉 ⬇ 收起）。
        真机报过「点击开始流水线没反应」：⛔ 失败横幅落进被收起的 AI 输出面板，
        界面上没有任何变化。这里按隐藏成因分流恢复：

        - 意图是开、只是被自动隐藏层收起 → 只清瞬态层
          （``_set_output_auto_hidden(False)``，不写用户意图）。**不能只调
          ``setChecked(True)``**——action 本就勾选时它不发 toggled，自动隐藏
          层不会被清，面板保持收起；
        - 意图是关（action 未勾选）→ 经 ``setChecked(True)`` 走**唯一意图
          写入点**（True 分支顺带清自动隐藏层 + 重启空闲计时，与抽屉 ⬆ 的
          「展开」同一语义）。

        隐藏态 resizeDocks 是 no-op，恢复可见后按默认高度重摆（对齐抽屉 ⬆），
        末尾 ``raise_()`` 把可能 tab 化的面板提到所在标签组前面。
        """
        if not self._output_area_visible() or not hasattr(self, "dock_ai_output"):
            return
        if not self.dock_ai_output.isHidden():
            return
        if self.dock_ai_output.toggleViewAction().isChecked():
            self._set_output_auto_hidden(False)
        else:
            self.dock_ai_output.toggleViewAction().setChecked(True)
        self._resize_output_docks_default()
        self.dock_ai_output.raise_()

    def _handle_session_bound(self, ctx: ProjectWorkspace, run_id: str, session_id: str) -> None:
        """主线程槽：init 回传会话 id，把该 run 的临时标签绑定到会话键。

        run 已结束（秒败/取消）→ 丢弃（backlog 已由 _handle_ai_finished 兜底
        落 `_main.md`，不二次拆分）。调用方回调也在主线程执行：它可能回填
        流程状态或渲染分析日志。先更新主线指针，再绑定输出标签。
        """
        rs = self._take_run(ctx, run_id)
        if rs is None or not session_id:
            return
        callback = getattr(rs, "on_session_id", None)
        if callback is not None:
            try:
                callback(session_id)
            except Exception:
                from core.ai_module.logger import logger
                logger.exception("会话初始化回调失败: run=%s", run_id)
        rs.session_id = session_id
        # 轻量 ctx（"_skill"）无 AI 输出容器：会话标签三连全部跳过
        # （此类 run 从不持久化，backlog 恒空，flush 是 no-op）
        has_tabs = ctx.ai_output is not None
        # 流水线新会话路径的会话标题注册：bind_run_session 原地改键时
        # _label_for / _tooltip_for 即可命中标题（任务标题作为会话标题）
        if rs.session_title and has_tabs:
            ctx.ai_output.set_session_title(session_id, rs.session_title)
        # SKILL 面板等自定义目标的 run 不改绑（它的输出区不是会话标签）
        if has_tabs and ctx.ai_output.owns(rs.target):
            rs.target = ctx.ai_output.bind_run_session(run_id, session_id, label_hint=rs.label)
        if has_tabs and self._session_id_of(ctx) == session_id:
            ctx.ai_output.set_mainline(session_id)
        # 积压按调用序 flush（至多 run 分组开始标记 + init 行）
        backlog, rs.file_backlog = rs.file_backlog, []
        for chunk in backlog:
            self._persist_ai_text(ctx, rs, chunk)

    def _begin_run_group(self, ctx: ProjectWorkspace, rs) -> None:
        """开一次 run 的输出分组：写开始标记（落盘）+ 注入分组容器。

        分组标记是 HTML 注释（预览不可见、留在原文里），沿用仓库既有的
        ``<!-- /tasks -->`` / ``<!-- MDPLUGIN_N -->`` 惯例——这样重开项目 Tab
        时 `wrap_run_groups` 能从会话文件零额外状态地复原分组。

        持久化条件与 `_display_ai` 一致：会话标签写会话文件，声明输出路径的
        自定义控件写各自文件；其余自定义输出区只显示。
        """
        target = ctx.display_target(rs.run_id)
        if target is None:
            return
        signal = getattr(target, 'ai_append_requested', None)
        if signal is not None and not getattr(target, '_wb_append_bound', False):
            signal.connect(lambda rid, view=target: self._open_append_task(view, rid))
            target._wb_append_bound = True
        # 轻量 ctx（"_skill"）无 AI 输出容器 → owns 判定恒 False（不持久化，
        # 只走下面 target 自身的分组注入）
        if ((ctx.ai_output is not None and ctx.ai_output.owns(target))
                or getattr(target, '_ai_output_path', '')):
            self._persist_ai_text(ctx, rs, build_run_marker(rs.run_id, rs.label, rs.color_idx))
        if hasattr(target, "begin_run_group"):
            target.begin_run_group(rs.run_id, rs.label, rs.color_idx)

    def _end_run_group(self, ctx: ProjectWorkspace, target, rs, run_id: str, state: str) -> None:
        """收尾一次 run 的输出分组（幂等；target/rs 由调用方在 run 还有效时先取好）。"""
        if target is None:
            return
        if ((ctx.ai_output is not None and ctx.ai_output.owns(target))
                or getattr(target, '_ai_output_path', '')):
            self._persist_ai_text(ctx, rs, build_run_end_marker(state))
        if hasattr(target, "end_run_group"):
            target.end_run_group(run_id, state)

    def _display_ai(self, ctx: ProjectWorkspace, text: str, run_id: str = "") -> None:
        """把 AI 文本输出到该 run 的目标控件（该 run 会话的标签页）。

        会话标签持久化到该 run 的会话文件（sid 未知时进 backlog，见
        `_persist_ai_text`）；声明 ``_ai_output_path`` 的自定义目标写独立文件，
        其余自定义目标只显示。

        ``run_id`` 决定这段文本落进哪个输出分组：**必须在 append 之前紧邻
        set_active_run**（同一个 UI 线程槽内连续两句，Qt 信号槽串行投递，
        中间不会插进另一条 run 的槽），故单值字段足够、无需给每个 append_*
        加一个 run 形参。

        ``set_active_run`` 的返回值是本次**归属切换**要补的标记行（并发 run 的
        交错输出靠它复原分组，见 ``MarkdownPreview._switch_run_marker``）。标记
        由控件产出、这里连同正文一起落盘，保证会话文件与内存 ``_buffer``
        逐字同源——两边各判一次「要不要写标记」迟早会判岔。
        """
        target = ctx.display_target(run_id)
        if target is None:
            return
        rs = ctx.run(run_id)
        marker = target.set_active_run(run_id) if hasattr(target, "set_active_run") else ""
        if ((ctx.ai_output is not None and ctx.ai_output.owns(target))
                or getattr(target, '_ai_output_path', '')):
            if marker:
                self._persist_ai_text(ctx, rs, marker)
            self._persist_ai_text(ctx, rs, text)
            target.append_markdown(text)
            self._maybe_raise_ai_dock(ctx, target)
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
        self._maybe_raise_ai_dock(ctx)

    def append_tool_result(self, tool_id: str, content: str, summary: str = "", is_error: bool = False, expanded: bool = True) -> None:
        """追加工具执行结果（当前激活 workspace 的外部入口）"""
        ctx = self._active_workspace()
        if ctx is not None:
            self._append_tool_result_ctx(ctx, tool_id, content, summary, is_error, expanded)

    def _append_tool_result_ctx(self, ctx: ProjectWorkspace, tool_id: str, content: str, summary: str = "", is_error: bool = False, expanded: bool = True) -> None:
        """追加工具执行结果到指定 workspace。"""
        ctx.ai_output.append_tool_result(tool_id, content, summary, is_error, expanded)
        self._maybe_raise_ai_dock(ctx)

    # ── 终端工作目录同步（预览内代码块执行已改为预览内部一次性执行，
    #    不再往 Dock 终端路由命令；这两个方法只剩目录对齐用途） ──

    def sync_all_terminals_cwd(self, path: str, ctx: ProjectWorkspace | None = None) -> None:
        """Compatibility hook: directory navigation only affects newly created shells.

        Existing shells may be in a REPL or contain partially typed input, so
        file-tree navigation must never inject a cd into their input stream.
        """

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
        skill_descriptions: dict | None = None,
        skill_context_mode: str = "on_demand",
        tool_output_limit: int = 12000,
        auto_handoff_tokens: int = DEFAULT_AUTO_HANDOFF_TOKENS,
        mcp_servers: list[dict] | None = None,
        enable_hypium: bool = True,
        enable_user_tool: bool = True,
        enable_code_analysis: bool = False,
        enable_ask_user: bool = True,
        enable_history: bool = True,
        enable_actions: bool = True,
        mcp_prompts: dict | None = None,
        add_dirs_note: str | None = None,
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
        on_finished: Callable[[int, str], None] | None = None,
        output_widget: MarkdownPreview | None = None,
        assistant=None,
        assistant_scope=None,
        workspace_key: str | None = None,
        run_label: str = "",
        session_title: str = "",
        on_output: Callable[[str, str], None] | None = None,
        on_append: Callable[[str], bool] | None = None,
        report_role: str = '',
        report_parent_session_id: str = '',
        provider: str = 'claude',
        codex_cli_path: str | None = None,
        enable_harmony_docs: bool = True,
        # 项目记忆（agentmemory）：只有带项目上下文的调用方显式传入项目 AI 配置里的开关；
        # 技能工作台等无项目语境的 run 不传 = 不接入。
        enable_agent_memory: bool = False,
        agent_memory_handoff: bool = True,
        codex_request_timeout: float = 60.0,
        enable_session_store: bool = True,
        tier_models: dict | None = None,
        opencode_options: dict | None = None,
        spec_review_enabled: bool = True,
        provider_options: dict | None = None,
        extensions: dict | None = None,
        specification_context: dict | None = None,
        readonly_task: bool = False,
        project_root: str | None = None,
        # 可写范围：非空时这条 run 的 Write/Edit 只能改这些目录里的文件（自动任务划边界用）
        write_scope: tuple[str, ...] | None = None,
    ) -> str | None:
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
            on_finished: 运行结束回调（入参退出码 + 错误文本，空串 = 无错误）。
                ⚠️ 退出码 0 兼表「跑完」与「用户取消」，不可用判定成功——串行执行器
                （ui/pipeline_runner.py）先查自己的停止标志再看码。回调在 on_result
                **之后**触发。
            max_turns: 最大对话轮数，默认 None（不限制）
            model: 指定模型（sonnet/opus/haiku 或全名）
            init: 是否执行 init 等价操作（重新扫描生成 CLAUDE.md）
            compact: 是否压缩对话历史以节省上下文
            output_widget: 自定义流式输出目标（如 SKILL 管理面板自带输出区）。
                None 时输出到「开始工作」的 AI 输出 Dock（并持久化到 ai_out.md）。
            workspace_key: 多项目并行时的工作区键。None 时路由到当前激活 workspace。
            run_label: 本次 run 在 AI 输出里所属分组的表头文字（流水线节点传
                "流水线名 · 节点名"；普通 run 传用户输入首行）。空则只显示颜色前缀。
            session_title: 会话标签的显示名（流水线运行：任务标题作为会话标题，
                纯展示、不进任何键）。空 = 标签照旧用 id 前 8 位。
        """
        # 解析 workspace：run 级状态（输出目标/结果收集/回调）随 ctx 隔离，
        # 两个并发 run 互不覆盖。未指定 key 时路由到当前激活 workspace
        # （无项目 Tab 打开时无 workspace，直接报错返回）
        ctx = (
            self._workspaces.get(workspace_key)
            if workspace_key is not None
            else self._active_workspace()
        )
        if ctx is None and workspace_key is not None and output_widget is not None:
            ctx = self._create_workspace(workspace_key, lightweight=True)
        if ctx is None:
            self.append_log("[错误] 无可用工作区（请先打开一个项目）\n")
            return
        # 每次 run 一份 RunState（并发 run 各持一份；run_id 同时是 client key 后缀
        # 与输出分组 id）。run 标签由调用方给（流水线节点 = 流水线名 · 节点名）
        rs = ctx.begin_run(
            output_widget=output_widget,
            on_result=on_result,
            on_usage=on_usage,
            on_finished=on_finished,
            label=run_label,
            # 起跑即知的会话 id 才绑标签：resume（非 fork）的 session_id 就是
            # 本会话；**fork 的 session_id 是分叉源 id**，init 回传的才是新会话
            # id，起跑即绑会把输出写进老会话文件——fork/新会话/分支一律走
            # 「新会话」临时标签，等 init 绑定。
            session_id=(session_id or "") if (resume and not fork_session) else "",
            session_title=session_title,
        )
        run_id = rs.run_id
        rs.usage_config = ai_config.load_config(cwd or self._project_dir_of(ctx))
        rs.output_observer = on_output
        rs.append_handler = on_append
        report_root = self._project_dir_of(ctx)
        rs.report_root = report_root
        rs.report_role = report_role
        rs.report_parent = report_parent_session_id
        rs.report_ids = []
        report_request = user_prompt
        rs.result_root = self._project_dir_of(ctx)
        rs.result_task = report_request
        try:
            if report_root:
                from core.ai_module import session_reports
                if report_role and report_role != 'card':
                    report_text, rs.report_ids = session_reports.collect(
                        report_root, session_id if resume and not fork_session else '', main=report_role == 'main')
                    if report_text:
                        user_prompt += '\n\n' + report_text
                if report_role == 'child':
                    session_reports.publish(report_root, f'run:{run_id}:request', parent=report_parent_session_id,
                        source=session_id or '', title=run_label or '子会话任务要求', status='开始处理',
                        content=report_request)
        except Exception as exc:
            rs.report_ids = []
            self.append_log(f'[会话回报暂未同步] {exc}\n')
        # 开输出分组：先写开始标记（落 ai_out.md）再注入分组容器，
        # 之后这条 run 的 append 都经 set_active_run(run_id) 落进它的组里
        self._begin_run_group(ctx, rs)

        def _on_output(text: str, subtype: str = "") -> None:
            # 后台线程：只发信号（携带 ctx + run_id），由主线程槽安全操作控件
            self.ai_output_signal.emit(ctx, run_id, text, subtype)

        def _on_error(text: str) -> None:
            self.ai_error_signal.emit(ctx, run_id, text)

        def _on_finished(code: int) -> None:
            self.ai_finished_signal.emit(ctx, run_id, code)

        def _on_usage(usage: dict) -> None:
            self.ai_usage_signal.emit(ctx, run_id, {**usage, 'provider': provider})

        def _on_ask_user(question_id: str, payload: dict) -> None:
            # 后台线程：把问题序列化后投递到主线程渲染
            import json as _json
            try:
                self.ai_ask_user_signal.emit(ctx, run_id, question_id, _json.dumps(payload, ensure_ascii=False))
            except Exception as e:
                print(f"[DEBUG] on_ask_user 投递失败: {e}")

        def _on_permission_request(request_id: str, payload: dict) -> None:
            # SDK 线程：把权限请求投递到主线程渲染内联卡片（不注册
            # can_use_tool 时 headless SDK 会把白名单外命令直接自动拒绝）
            import json as _json
            try:
                self.ai_permission_signal.emit(ctx, run_id, request_id, _json.dumps(payload, ensure_ascii=False))
            except Exception as e:
                print(f"[DEBUG] on_permission_request 投递失败: {e}")

        def _on_code_change(change: dict) -> None:
            # SDK 线程（ChangeTracker）：Write/Edit/MultiEdit 的前后快照到达，
            # 序列化投递主线程渲染类 PR 审阅卡（按原因分组、拒绝=回退文件）
            import json as _json
            try:
                cid = str(change.get("change_id") or "")
                if cid:
                    self.ai_code_change_signal.emit(
                        ctx, run_id, cid, _json.dumps(change, ensure_ascii=False))
            except Exception as e:
                print(f"[DEBUG] on_code_change 投递失败: {e}")

        def _on_task_list(items: list[dict]) -> None:
            # 后台 asyncio 线程：任务快照序列化后投递到主线程渲染看板
            import json as _json
            try:
                self.ai_task_list_signal.emit(ctx, run_id, _json.dumps(items, ensure_ascii=False))
            except Exception as e:
                print(f"[DEBUG] on_task_list 投递失败: {e}")

        rs.on_session_id = on_session_id

        def _on_session_id(new_sid: str) -> None:
            # SDK 线程仅保存会话归属并投递信号；调用方闭包可能操作 WebEngine，
            # 必须由 _handle_session_bound 在主线程执行。
            if report_root and new_sid:
                from core.ai_module import session_reports
                rs.report_session_id = new_sid
                try:
                    session_reports.bind(report_root, new_sid, parent=report_parent_session_id,
                                         main=report_role == 'main')
                except Exception as exc:
                    from core.ai_module.logger import logger
                    logger.warning('会话归属保存失败: %s', exc)
            if new_sid:
                self.ai_session_bound_signal.emit(ctx, run_id, new_sid)

        # 构建 ClaudeConfig
        if extensions is None or provider_options is None or (provider == 'opencode' and opencode_options is None):
            from core.ai_module.service_profiles import config_for_service
            resolved = config_for_service(ai_config.load_config(cwd or self._project_dir_of(ctx)), provider)
            if opencode_options is None:
                opencode_options = resolved.opencode_options
            if provider_options is None:
                provider_options = resolved.provider_options
            if extensions is None:
                extensions = resolved.extensions
        from core.ai_path_context import with_path_context
        system_prompt = with_path_context(system_prompt, self._project_dir_of(ctx) or cwd, cwd)
        config = ClaudeConfig(
            project_root=project_root or (self._project_dir_of(ctx) if not cwd else None),
            provider=provider,
            spec_review_enabled=spec_review_enabled,
            specification_context=specification_context,
            write_scope=tuple(write_scope or ()),
            opencode_options=opencode_options or {},
            provider_options=provider_options or {},
            extensions=extensions or {},
            codex_cli_path=codex_cli_path,
            codex_request_timeout=codex_request_timeout,
            enable_session_store=enable_session_store,
            tier_models=tier_models,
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
            skill_context_mode=skill_context_mode,
            tool_output_limit=tool_output_limit,
            auto_handoff_tokens=auto_handoff_tokens,
            skill_descriptions=skill_descriptions,
            mcp_servers=mcp_servers,
            enable_hypium=enable_hypium,
            enable_user_tool=enable_user_tool,
            enable_code_analysis=enable_code_analysis,
            enable_ask_user=enable_ask_user,
            enable_history=enable_history,
            enable_actions=enable_actions,
            enable_harmony_docs=enable_harmony_docs,
            enable_agent_memory=enable_agent_memory,
            agent_memory_handoff=agent_memory_handoff,
            mcp_prompts=mcp_prompts,
            env_vars=env_vars,
            add_dirs_note=add_dirs_note,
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
            on_code_change=_on_code_change,
        )

        if readonly_task:
            from core.ai_module.readonly import readonly_config
            # plan_mode=False：内容生成型只读 run 不进计划工作流（plan 模式会要求
            # 「退出计划模式等审批」，headless 无审批人 → 无限探索/交付计划而非
            # JSON；真机事故 2026-11-18/19 两起）。读写约束由 allowed/disallowed
            # 清单承担，与 plan 模式等强。
            config = readonly_config(config, system_prompt or '只读必要资料，在最终答复输出文档，不修改项目文件。',
                                     plan_mode=False)

        # 调用底层 run_claude。client_key = "<workspace key>::<run_id>"：
        # - 跨项目：前缀不同 → 各项目独立的 client/TaskQueue/AskUser/权限桥；
        # - 同项目并发 run：后缀不同 → 各自独立实例，不会撞上 ClaudeAIClient.run()
        #   开头那句 "if self.is_running(): self.stop()"（它只该终止**同一个** run
        #   的上一轮，不是同项目别的 run）；
        # - 传 workspace key 的既有调用方（stop/查询/关 Tab）经注册表前缀匹配
        #   仍然一次覆盖该项目的全部 run，无需逐处改。
        rs.run_config = config
        run_claude(
            user_prompt=user_prompt,
            config=config,
            on_output=_on_output,
            on_error=_on_error,
            on_finished=_on_finished,
            on_session_id=_on_session_id,
            on_usage=_on_usage,
            client_key=run_client_key(ctx.key, run_id),
        )
        if assistant is not None:
            rs.assistant = assistant
            assistant.bind_prompt_run(run_id, scope=assistant_scope if assistant_scope is not None else assistant._submission_scope(),
                append=lambda text: self.append_ai_task(ctx, run_id, text),
                stop=lambda: stop_claude(run_client_key(ctx.key, run_id)), label=run_label)

        return run_id

    def append_ai_task(self, ctx, run_id, text):
        """Append to one live conversation, keeping its project and output target unchanged."""
        rs = self._take_run(ctx, run_id)
        if rs is None:
            return False
        from core.ai_module.client import append_ai_prompt
        handler = getattr(rs, 'append_handler', None)
        accepted = handler(text) if handler is not None else append_ai_prompt(run_client_key(ctx.key, run_id), text)
        if not accepted:
            return False
        from core.output_phases import fenced_output
        rs.result_task = getattr(rs, 'result_task', '') + '\n\n追加任务：\n' + text
        self._display_ai(ctx, '\n\n**追加内容待送达，当前任务继续执行。**\n' + fenced_output(text), run_id)
        return True

    def _open_append_task(self, target, run_id):
        """Every output surface, including skill and device AI, can append to its own live run."""
        ctx = next((ctx for ctx in self._workspaces.values()
                    if ctx.run(run_id) is not None and ctx.display_target(run_id) is target), None)
        if ctx is None:
            self.append_log('该执行已结束，未追加任务。\n')
            return
        rs = ctx.run(run_id)
        popup = getattr(rs, 'append_assistant', None)
        if popup is None:
            from ui.components.ai_assistant import AIAssistant
            popup = rs.append_assistant = AIAssistant(self)
            popup.hide()
            popup.set_scope((ctx.key, run_id))
            if owner := getattr(rs, 'assistant', None):
                popup.run_stop_requested.connect(owner.run_stop_requested.emit)
        popup.request_execution('追加任务 · ' + rs.label,
            lambda text, _permission, _options: self.append_ai_task(ctx, run_id, text))
        if config := getattr(rs, 'run_config', None):
            window = popup._ai_window
            window.set_service_model_defaults(config.provider, config.model, config.effort, config.permission_mode)
            window._provider_combo.setCurrentIndex(window._provider_combo.findData(config.provider))
            popup.set_model_choices(config.model, [config.model] if config.model else [], config.effort)
            window.spec_review_cb.setChecked(config.spec_review_enabled)
        popup.bind_prompt_run(run_id, scope=popup._submission_scope(),
            append=lambda text: self.append_ai_task(ctx, run_id, text),
            stop=lambda: stop_claude(run_client_key(ctx.key, run_id)), label=rs.label)

    # ===== AI 跨线程输出槽（主线程执行，安全操作 Qt 控件；首参 ctx、次参 run_id）=====
    def _take_run(self, ctx: ProjectWorkspace, run_id: str):
        """槽侧统一守卫：workspace 已关或该 run 已结束 → None（丢弃迟到的排队信号）。

        与 `_ws_alive` 同构的第二层——run 结束后 `ctx.runs` 里就没它了，此时
        任何还在排队的信号都不该再往面板上写（否则会落到别的 run 的分组里）。
        """
        if not self._ws_alive(ctx):
            return None
        return ctx.run(run_id)

    def _handle_ai_output(self, ctx: ProjectWorkspace, run_id: str, text: str, subtype: str) -> None:
        """主线程槽：处理 AI 输出（路由到该 run 的目标控件）"""
        rs = self._take_run(ctx, run_id)
        if rs is None:
            return
        # 工具输出可能带裸 ANSI 颜色码 / C0 控制字节（DevEco hvigorw 等构建工具），
        # 原样落盘会把 ai_out/<sid>.md 变「binary 乱码」——入口统一清理，
        # 显示 / 持久化 / result_parts / observer 全走净化后的文本
        text = sanitize_output_text(text)
        if subtype.startswith('assistant_stream('):
            from hashlib import sha256
            target = ctx.display_target(run_id)
            if target is not None:
                key = run_id + ':stream:' + sha256(subtype.encode()).hexdigest()[:24]
                if hasattr(target, 'set_active_run'):
                    target.set_active_run(run_id)
                if text and hasattr(target, 'update_stream'):
                    target.update_stream(key, text)
                elif not text and hasattr(target, 'remove_transient'):
                    target.remove_transient(key)
            return
        if subtype == 'system:waiting':
            # 等后台任务的进度块：原地刷新、不持久化（首行概况，其余是任务最近的输出；
            # 空文本 = 收起），见 core/ai_module/claude/background_wait.py
            target = ctx.display_target(run_id)
            if target is not None and hasattr(target, 'update_wait_status'):
                if hasattr(target, 'set_active_run'):
                    target.set_active_run(run_id)
                headline, _, tail = text.strip().partition('\n')
                target.update_wait_status(run_id, headline, tail.strip())
            return
        if subtype in ('system:status', 'system:progress', 'system:thinking_tokens', 'system:api_retry'):
            line = text.strip()
            if line:
                # 照记按 run 去重字段（否则这些子类型改道后 last_system_line
                # 恒空，其他 system 子类型的去重比较失去共同基线）。
                # 只记账不节流——update_run_status 是就地翻状态，重复行无害，
                # 节流会改变该路径的刷新节奏
                rs.last_system_line = line
                ts_map = getattr(rs, 'last_system_ts', None)
                if ts_map is not None:
                    ts_map[subtype[len('system:'):]] = time.monotonic()
            target = ctx.display_target(run_id)
            if target is not None and hasattr(target, 'update_run_status'):
                target.update_run_status(run_id, line)
            return
        observer = getattr(rs, 'output_observer', None)
        if observer is not None:
            try:
                observer(text, subtype)
            except Exception as exc:
                self.append_log(f'[卡片处理记录保存失败] {exc}\n')
        target = ctx.display_target(run_id)
        if target is None:
            return
        if hasattr(target, 'update_run_status') and (subtype in ('assistant', 'thinking', 'success') or subtype.startswith('tool_use(')):
            target.update_run_status(run_id, '')
        # 只收集 success 类型的输出作为最终结果
        if subtype == "success":
            rs.result_parts.append(text)
            if text.strip():
                self._set_output_phase(ctx, run_id, "summary")
                self._display_ai(ctx, text, run_id)
        elif subtype == 'code_changes':
            rs.code_changes_report = text
            self._set_output_phase(ctx, run_id, 'development')
            self._display_ai(ctx, text, run_id)
        # 处理操作调用占位符
        elif subtype.startswith("tool_use("):
            action_id = subtype[9:-1]
            summary = text.strip().lstrip("🔧 ").strip()
            # Task 工具的调用不单独展示，统一进任务看板
            if self._is_task_tool_summary(summary):
                rs.task_tool_ids.add(action_id)
            else:
                self._set_output_phase(ctx, run_id, "analysis")
                target.append_action_placeholder(action_id, summary)
                from core.output_phases import fenced_output
                self._persist_ai_text(ctx, rs, fenced_output(summary))
        # 处理操作结果
        elif subtype.startswith("tool_result("):
            action_id = subtype[12:-1]
            if action_id in rs.task_tool_ids:
                return  # Task 工具结果同样只进看板
            lines = text.strip().split("\n", 1)
            content = lines[1] if len(lines) > 1 else text.strip()
            is_error = lines[0].startswith("❌") if lines else False
            self._set_output_phase(ctx, run_id, "analysis")
            target.append_action_result(action_id, content, is_error=is_error)
            from core.output_phases import fenced_output
            self._persist_ai_text(ctx, rs, fenced_output(content))
        # 处理文件修改差异（Edit/Write）
        elif subtype.startswith("tool_diff("):
            action_id = subtype[10:-1]
            if action_id in rs.task_tool_ids:
                return
            if action_id in self._code_change_meta:
                # 已生成审阅卡（卡内可展开同一 diff + 接受/拒绝），不再重复
                # 渲染旧工具 diff。抑制只对已登记的卡生效——未捕获路径
                # （超大/解码失败/无变化）仍走下面的兜底渲染，逐字节不变。
                return
            self._set_output_phase(ctx, run_id, "development")
            target.append_action_diff(action_id, text.strip())
            from core.output_phases import fenced_output
            self._persist_ai_text(ctx, rs, fenced_output(text.strip(), "diff"))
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
                if line == rs.last_system_line:
                    return
                if now - rs.last_system_ts.get(sys_sub, 0.0) < 1.2:
                    return
            elif line == rs.last_system_line:
                return
            rs.last_system_line = line
            rs.last_system_ts[sys_sub] = now
            if sys_sub == "thinking_tokens":
                # 思考令牌遥测：原地更新**该 run 自己那一行**（不换行堆积），
                # 且不持久化到 ai_out.md。key 必须带 run 前缀——两条并发 run 的
                # 瞬态 key 相同的话，querySelector 会取到文档序第一个匹配，
                # 互相覆盖对方的行。
                if hasattr(target, "update_transient"):
                    target.update_transient(f"{run_id}:system:{sys_sub}", line)
                return
            self._display_ai(ctx, f"> {line}\n", run_id)
        else:
            if subtype == "assistant":
                if text.strip():
                    rs.last_assistant_text = text
                self._set_output_phase(ctx, run_id, "analysis")
                self._display_ai(ctx, text, run_id)
            elif subtype == "thinking":
                self._set_output_phase(ctx, run_id, "analysis")
                # 思考过程：渲染为引用块，逐行加 > 前缀保持多段仍在一个块内
                quote = "\n".join(
                    f"> {ln}" if ln.strip() else ">"
                    for ln in text.strip().splitlines()
                )
                self._display_ai(ctx, quote + "\n", run_id)
            else:
                self._display_ai(ctx, f"[{subtype}] {text}" if subtype else text, run_id)

    def _set_output_phase(self, ctx, run_id: str, phase: str) -> None:
        from core.output_phases import phase_marker
        rs = ctx.run(run_id)
        if rs is None:
            return
        if getattr(rs, "output_phase", "plain") == phase:
            # 同阶段切回并发 run 也要持久化归属切换，不能只改 live DOM。
            self._display_ai(ctx, "", run_id)
            return
        rs.output_phase = phase
        rs.output_phase_seq = getattr(rs, "output_phase_seq", 0) + 1
        self._display_ai(ctx, phase_marker(phase), run_id)

    @staticmethod
    def _is_task_tool_summary(summary: str) -> bool:
        """判断工具摘要是否属于 Task 系列工具（格式如 "TaskCreate: xxx" 或裸名）"""
        tool_name = summary.split(":", 1)[0].strip()
        return tool_name in TASK_TOOLS

    def _handle_ai_error(self, ctx: ProjectWorkspace, run_id: str, text: str) -> None:
        """主线程槽：处理 AI 错误。

        空 text 是 client 的 finished 占位触发（``emit_error("")``），非真实错误——
        不渲染，避免在「AI 调用完成」横幅前冒出空「[错误] 」行。

        非空文本会记进 ``rs.error_text``：错误信号先于完成信号入队（client 的
        ``_emit_error`` 先调 on_error 再调 on_finished，同线程排队 FIFO），故
        ``_handle_ai_finished`` 里随 ``on_finished(code, error_text)`` 带出的
        一定是本 run 的最终错误（串行执行器据此识别 400 会话过长并自动重置续跑）。
        """
        rs = self._take_run(ctx, run_id)
        if rs is None:
            return
        # 错误文本同样可能裹着 ANSI/控制字节（先于空判净化：纯 ANSI 的错误
        # 文本应判空跳过，而不是渲染一行看不见的控制字符）
        text = sanitize_output_text(text)
        if not text or not text.strip():
            return  # 空内容占位，跳过（无需显示错误）
        rs.error_text = text
        self._set_output_phase(ctx, run_id, "plain")
        self._display_ai(ctx, f"[错误] {text}", run_id)

    def _handle_ai_finished(self, ctx: ProjectWorkspace, run_id: str, code: int) -> None:
        """主线程槽：处理 AI 完成，触发 on_result"""
        cards = self.__dict__.get('_specification_cards')
        if cards is not None:
            cards.close_run(run_id)
        rs = self._take_run(ctx, run_id)
        if rs is None:
            return
        report_root = getattr(rs, 'report_root', '')
        source = getattr(rs, 'report_session_id', '') or rs.session_id
        result = ''.join(rs.result_parts)
        from core.ai_module.run_outcome import run_outcome
        outcome = run_outcome(code, rs.error_text, result)
        succeeded, status = outcome.succeeded, outcome.status
        conclusion_path = ''
        try:
            from core.session_results import append_result
            saved = append_result(getattr(rs, 'result_root', ''), source or ('run-' + run_id), run_id,
                task=getattr(rs, 'result_task', ''), conclusion=result,
                changes=getattr(rs, 'code_changes_report', ''),
                title=rs.label or rs.session_title, status=status,
                role=getattr(rs, 'report_role', ''), error=rs.error_text)
            if saved:
                conclusion_path = str(saved)
                # 路径放进行内代码：Markdown 把 `\.` 当转义，裸写时预览里 `E:\x\.worknode\results`
                # 显示并被复制成 `E:\x.worknode\results`（少一个反斜杠，按它找不到文件）
                self._display_ai(ctx, f'\n[结果已保存] `{saved}`\n', run_id)
        except Exception as exc:
            self.append_log(f'[会话结论保存失败] {exc}\n')
        if report_root:
            from core.ai_module import session_reports
            try:
                if rs.report_role in ('child', ''):
                    session_reports.publish(report_root, f'run:{run_id}:result', parent=rs.report_parent,
                        source=source, title=rs.label or '子会话处理结果',
                        status=status,
                        content=result + ('\n错误：' + rs.error_text if rs.error_text else ''),
                        task=getattr(rs, 'result_task', ''),
                        evidence=conclusion_path or getattr(rs.target, '_ai_output_path', '') or (os.path.join(report_root, '.worknode', 'ai_out', source + '.md') if source else ''))
                if succeeded:
                    session_reports.acknowledge(report_root, source, rs.report_ids)
                    if rs.report_role == 'main':
                        session_reports.acknowledge(report_root, 'main', rs.report_ids)
                if rs.report_ids:
                    self._display_ai(ctx, f"\n> 会话回报：{len(rs.report_ids)} 条{'已同步' if succeeded else '未确认接收，下次重试'}。\n", run_id)
            except Exception as exc:
                self.append_log(f'[会话回报保存失败] {exc}\n')
        # 先把目标取好：finish_run 之后 display_target(run_id) 会回退到 AI 输出页，
        # 而这条 run 可能是 SKILL 面板的自定义输出区（回退会让收尾落在错控件上）
        target = ctx.display_target(run_id)
        self._set_output_phase(ctx, run_id, "plain")
        self._display_ai(ctx, f"\n=== {outcome.message} ===\n", run_id)
        self._append_session_cards_link(ctx, run_id, rs)
        # 回收本次 run 未响应的权限卡片（运行结束/停止后 Future 已被取消，
        # 卡片不再可作答）。**按 (ctx, run_id) 双条件收窄（勿回退为只比 ctx）**：
        # 同项目另一条 run 的卡片可能还挂着等答复（它的 can_use_tool Future 仍
        # 在挂起），只按 ctx 过滤会把那张卡标成「未响应」并把元信息 pop 掉 →
        # 那条 run 永久卡死。
        for request_id, meta in list(self._pending_permission_meta.items()):
            meta_ctx, meta_run_id, meta_target, _tool = meta
            if meta_ctx is not ctx or meta_run_id != run_id:
                continue
            try:
                meta_target.mark_permission_state(request_id, "⚠️ 未响应（运行已结束）")
            except Exception:
                pass
            self._pending_permission_meta.pop(request_id, None)
            self._pop_notif_pending(request_id, "⚠️ 未响应（运行已结束）")
        # 提问卡同款回收：运行结束未作答的也标记 + 清通知待决
        for qid, meta in list(self._pending_ask_meta.items()):
            meta_ctx, meta_run_id, meta_target = meta
            if meta_ctx is not ctx or meta_run_id != run_id:
                continue
            try:
                meta_target.mark_ask_user_state(qid, "⚠️ 未响应（运行已结束）")
            except Exception:
                pass
            self._pending_ask_meta.pop(qid, None)
            self._pop_notif_pending(qid, "⚠️ 未响应（运行已结束）")
        # 非阻塞卡片**不能**这样回收：「未响应」正是它的设计态，它活在专用窗口里，
        # 由用户决定何时处理（新卡片到达也不弹窗，只动工具栏角标）。
        self._refresh_pending_badge()
        # 顺序固定：**先给文本（下一个节点的「前序结论」要用），再给退出码**。
        # 退出码 0 兼表「跑完」与「用户取消」，串行执行器先查自己的停止标志再看码。
        # try/finally 保证回调抛异常也一定把 run 摘掉——否则 ctx.runs 泄漏，
        # 且残留的 run_id 会让迟到信号继续往面板上写。
        try:
            if rs.on_result is not None:
                rs.on_result("".join(rs.result_parts))
            if rs.on_finished is not None:
                rs.on_finished(code, rs.error_text)
        finally:
            if assistant := getattr(rs, 'assistant', None):
                assistant.remove_run(run_id)
            if popup := getattr(rs, 'append_assistant', None):
                popup.remove_run(run_id)
                if popup._ai_window:
                    popup._ai_window._on_close()
                popup.deleteLater()
            ctx.finish_run(run_id)
            # 收尾标记先持久化（rs 局部引用在 finish_run 后仍存活），再兜底
            # flush——顺序反了的话结束标记会落进已 flush 过的孤儿 backlog，
            # 永远到不了文件。
            self._end_run_group(ctx, target, rs, run_id, outcome.group_state)
            # 首页卡片 🟠报错 徽章数据源：落盘最近一次 run 结果。ok = 退出码
            # 0 且无错误文本（退出码 0 兼表跑完与用户取消 → 都算 ok，取消不是
            # 报错）；轻量 ctx（SKILL，ai_out_project_dir None）天然跳过。
            # best-effort 落盘，绝不影响收尾链路；首页 5s 轮询经缓存指纹
            # （含 last_run.json mtime）拿到新态，无需主动刷新 picker。
            if ctx.ai_out_project_dir:
                _err = rs.error_text.strip()
                write_last_run(
                    ctx.ai_out_project_dir,
                    ok=(code == 0 and not _err),
                    error=_err[:200],
                )
            # 新会话 run 在 init 回传前就结束（失败/取消）：backlog 里的
            # begin 标记等按序兜底落 `_main.md`；此后迟到的绑定信号会被
            # _take_run 丢弃，不会拆分已落盘内容。
            if not rs.session_id and rs.file_backlog:
                for text in rs.file_backlog:
                    append_session_output(ctx.ai_out_project_dir, "", text)
                rs.file_backlog.clear()
            # per-run client key 若不摘除，_clients 会随 run 数无界增长
            # （remove_client 按前缀匹配，正好摘掉这一个 run 的实例）。
            # ⚠️ 必须在后台线程执行：remove_client → stop() 最坏 join 5+5 秒，
            # 放 UI 线程会把收尾槽冻住（停止竞态时 run 线程还活着、真会等）；
            # 防泄漏不赶时间，daemon 线程顺手做了即可。
            threading.Thread(
                target=remove_client,
                args=(run_client_key(ctx.key, run_id),),
                daemon=True,
            ).start()
            self._note_output_sync(ctx, rs)

    def _note_output_sync(self, ctx: ProjectWorkspace, rs) -> None:
        """Broadcast changed files; each loaded plugin decides how to respond."""
        if not ctx.ai_out_project_dir or not getattr(rs, "changed_files", None):
            return
        try:
            self._plugin_lifecycle('on_run_finished', ctx.ai_out_project_dir, rs.changed_files, rs.label)
            bar = getattr(getattr(ctx, 'panel', None), 'project_plugins', None)
            if bar is not None:
                bar.call_pages('on_run_finished', ctx.ai_out_project_dir, rs.changed_files, rs.label)
        except Exception as exc:
            self.append_log(f'[产出文档同步] 触发失败: {exc}\n')

    def _handle_ai_usage(self, ctx: ProjectWorkspace, run_id: str, usage: dict) -> None:
        """主线程槽：处理 AI usage（token 用量等），显示到面板并触发 on_usage 回调。

        只展示用户关心的 4 项：模型 / 输入输出 token 用量 / 缓存命中率 / 费用，
        不把 SDK 原始 usage 里的全部内部键一股脑用表格往外浮（信息过载）。
        入参为 message_handler.build_usage_summary 精简后的字段集。
        """
        rs = self._take_run(ctx, run_id)
        if rs is None:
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
        from core.ai_module.pricing import usage_cost
        cost, cost_basis = usage_cost(usage, getattr(rs, 'usage_config', None) or cfg)
        usage = {**usage, 'cost_usd': cost, 'cost_basis': cost_basis, 'cost_resolved': True}

        usage_label = {'auto_handoff': '自动交接摘要用量（独立请求）',
                       'specification': '规格规划用量（独立请求）'}.get(usage.get('phase'), '用量统计')
        lines = [f"\n---\n**{usage_label}**\n"]
        if model:
            lines.append(f"- 模型: `{model}`")
        from core.ai_module.providers import provider_family
        family = provider_family(usage.get('provider'))
        if family == 'opencode':
            lines.append('- 统计范围: 当前会话及已发现子会话的可见消息，不含后台请求')
            if usage.get('child_usage_incomplete'):
                lines.append('- 子会话用量读取不完整，当前统计仅包含已读取部分')
        # 轮数合并一行：SDK 轮数 · 模型请求次数（opencode） · 工具调用次数
        round_parts = []
        num_turns = usage.get("num_turns", 0)
        if num_turns:
            round_label = '调用轮数' if family == 'opencode' else 'SDK 轮数'
            round_parts.append(f"{round_label}: `{num_turns}`")
        if "model_requests" in usage:
            label = '模型请求次数'
            if usage.get('model_requests_complete') is False:
                label = '可见模型回复次数'
            round_parts.append(f"{label}: `{usage['model_requests']}`")
        if "tool_calls" in usage:
            round_parts.append(f"工具调用次数: `{usage['tool_calls']}`")
        if round_parts:
            lines.append("- " + " · ".join(round_parts))
        for key, label in (("first_request_tokens", "首次请求输入 token（含缓存）"),
                           ("last_request_tokens", "末次请求输入 token（含缓存）")):
            if key in usage:
                lines.append(f"- {label}: `{usage[key]}`")
        # token 消耗合并一行：输入（有缓存时附拆分）· 输出
        total_in = inp + cr + cc
        token_line = f"- token 消耗: 输入 `{total_in}`"
        if cr or cc:
            token_line += f"（新增 `{inp}` + 缓存命中 `{cr}` + 缓存写入 `{cc}`）"
        token_line += f" · 输出 `{out}`"
        lines.append(token_line)
        denom = inp + cr + cc
        if denom > 0 and cr:
            lines.append(f"- 缓存命中率: `{cr / denom * 100:.1f}%`")
        else:
            lines.append("- 缓存命中率: `—`")
        if usage.get("output_tps") is not None:
            # 输出 token ÷ 等模型的时间（工具执行、等后台任务不算在内），见 core.ai_module.run_metrics
            lines.append(f"- 输出速度: `{usage['output_tps']:.1f} token/s`")
        if cost is not None:
            lines.append(f"- 费用: `${cost:.4f}`")
        self._display_ai(ctx, "\n".join(lines) + "\n", run_id)
        # 触发外部 on_usage 回调（用量落盘的唯一入口，见 CLAUDE.md #15）
        if rs.on_usage is not None:
            rs.on_usage(usage)

    def _handle_task_list(self, ctx: ProjectWorkspace, run_id: str, items_json: str) -> None:
        """主线程槽：渲染任务看板（完整任务列表 + 各项状态）"""
        if self._take_run(ctx, run_id) is None:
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
        #
        # ⚠️ 已知限制：任务看板是**每 workspace 一份**、就地重渲（update_task_list）。
        # 同项目两条并发 run 若都大量调 Task 工具，看板会互相覆盖。本就不该在同一
        # 项目里并发跑两个重度用 Task 工具的 run；不额外做按 run 的任务板。
        target = ctx.display_target(run_id)
        if target is None:
            return
        if ctx.ai_output is not None and ctx.ai_output.owns(target) and ctx is self._active_workspace():
            self.dock_ai_output.raise_()
        target.update_task_list(items)

    def _card_ui_hidden(self, target) -> bool:
        """卡片是否对用户不可见 —— 需要弹桌面通知提醒。

        两种情况：
        1. 主窗口隐藏/最小化/未聚焦（用户在其它应用或窗口切走）→ 整界面看不见。
        2. 主窗口在前，但目标输出面板被隐藏（如停在设置页，AI 输出 Dock setVisible(False)）
           → 卡片渲染了但用户看不到。
        只要任一成立就通知，避免 AI 提问/权限请求在后台干等（"多窗口卡住"）。
        """
        if not self.isVisible() or self.isMinimized() or not self.isActiveWindow():
            return True
        if target is not None:
            try:
                return not target.isVisible()
            except Exception:  # noqa: BLE001
                return True
        return False

    def _notify_card(self, title: str, text: str) -> None:
        """界面隐藏时弹桌面右下角通知卡片（单实例复用；失败静默）。"""
        if self._toast is None:
            return
        try:
            self._toast.show_message(title, text)
        except Exception:  # noqa: BLE001
            pass

    def _show_card_notif(self, kind: str, card_id: str, payload: dict, title: str) -> None:
        """界面隐藏时把 AI 提问/权限卡渲染进**可交互**通知窗（与面板同一渲染器）。

        kind: "ask" | "perm"。卡片 id 全局唯一，登记类型到 ``_notif_pending``；
        作答后同步通知副本的状态，全部处理完则隐藏，下批请求到来时清空旧内容。
        构造失败/渲染异常时降级为纯文本 toast（仍提示，不阻塞）。
        """
        try:
            if self._card_notif is None:
                self._card_notif = CardNotificationWindow()
                self._card_notif.connect_answers(self._on_ask_user_answered, self._on_permission_answered)
            if not self._notif_pending:
                self._card_notif.clear()
            if card_id in self._notif_pending:
                return
            if kind == "perm":
                self._card_notif.show_permission(card_id, payload)
            else:
                self._card_notif.show_ask_user(card_id, payload)
            self._notif_pending[card_id] = kind
        except Exception:  # noqa: BLE001 - WebEngine 异常不阻塞主流程
            self._card_notif = None
            self._notif_pending.clear()
            text = (self._permission_toast_text(payload) if kind == "perm"
                    else self._ask_user_toast_text(payload))
            self._notify_card(title, text)

    def _pop_notif_pending(self, card_id: str, note: str = "✅ 已处理") -> None:
        """同步通知副本的已决状态；全部处理完则隐藏通知窗。"""
        kind = self._notif_pending.pop(card_id, None)
        if kind is None or self._card_notif is None:
            return
        try:
            self._card_notif.mark_resolved(kind, card_id, note)
        except Exception:  # noqa: BLE001
            pass
        if not self._notif_pending:
            try:
                self._card_notif.hide()
            except Exception:  # noqa: BLE001
                pass

    def _ask_user_toast_text(self, payload: dict) -> str:
        questions = payload.get("questions") if isinstance(payload, dict) else None
        if not isinstance(questions, list) or not questions:
            return "AI 有事需要你确认。" + ("（未提供可选选项）" if questions == [] else "")
        q0 = str(questions[0].get("question") or "").strip()
        snippet = q0 if len(q0) <= 60 else q0[:60] + "…"
        if len(questions) > 1:
            return f"{snippet}（共 {len(questions)} 题）"
        return snippet or "AI 有事需要你确认。"

    def _permission_toast_text(self, payload: dict) -> str:
        tool = str((payload or {}).get("tool_name") or "").strip() or "工具"
        preview = str((payload or {}).get("input_preview") or "").strip()
        snippet = preview if len(preview) <= 60 else preview[:60] + "…"
        return f"{tool} 请求权限" + (f"：{snippet}" if snippet else "")

    # ------------------------------------------------------------------
    # 非阻塞 AskUserQuestion 卡片（专用窗口）
    # ------------------------------------------------------------------
    def _handle_pending_question(self, ctx: ProjectWorkspace, question_id: str, payload: dict,
                                 run_session_id: str = "") -> None:
        """登记一张非阻塞卡片：落盘 + 追加进专用窗口 + 刷工具栏角标。

        **不弹窗、不 toast**（用户拍板：新卡片到达靠数字气泡变化提示就够了）。
        **不往 AI 输出面板渲染**——面板是流式追加的，后续消息会把卡片冲走。

        ``run_session_id`` = 提问 run 自己的会话 id（``RunState.session_id``，
        ``_handle_session_bound`` 对**所有** run 含流水线节点都会绑定，init 又先于
        AskUserQuestion 到达）。「▶ 立即处理」按它恢复同一会话——记成主线指针
        会让流水线卡片串进主线会话（真机报过）。空则兜底主线指针（init 尚未
        绑定的理论场景，最坏退化为旧行为）。
        """
        from core.ai_module import pending_questions as pq

        project_dir = self._project_dir_of(ctx)
        if not project_dir:
            return
        # base64 截图在落盘时物化成文件，JSON 里只留路径（run 线程不为图片 I/O 停）
        images = pq.materialize_images(project_dir, question_id, payload.get("_images") or [])
        for q in payload.get("questions") or []:
            if isinstance(q, dict) and isinstance(q.get("images"), list):
                q["images"] = pq.materialize_images(project_dir, question_id, q["images"])
        record = pq.new_record(
            question_id,
            project=self._project_name_of(ctx),
            run_key=ctx.key,
            session_id=(run_session_id or self._session_id_of(ctx)),
            questions=payload.get("questions") or [],
            images=images,
        )
        try:
            pq.add_pending(project_dir, record)
        except Exception as e:  # noqa: BLE001 - 落盘失败不影响 AI 继续跑
            print(f"[DEBUG] 待确认卡片落盘失败: {e}")
        self._pending_qid_project[question_id] = project_dir
        self._pending_nonblocking.add(question_id)
        # 只追加进窗口 + 刷角标，**不弹窗、不 toast**（用户拍板：新卡片到达靠
        # 工具栏数字气泡变化提示就够了，窗口由用户自己从「视图/工具栏」打开）
        win = self._ensure_pending_window()
        if win is not None:
            win.add_record(self._project_name_of(ctx), project_dir, record)
        self._refresh_pending_badge()

    def _project_dir_of(self, ctx: ProjectWorkspace) -> str:
        """取 workspace 对应的项目目录。"""
        panel = getattr(ctx, "panel", None)
        project = getattr(panel, "_project", None)
        return getattr(project, "local_path", "") or ""

    def _project_name_of(self, ctx: ProjectWorkspace) -> str:
        panel = getattr(ctx, "panel", None)
        project = getattr(panel, "_project", None)
        name = getattr(project, "name", "") or ""
        if name:
            return name
        return os.path.basename(self._project_dir_of(ctx)) or "未命名项目"

    def _session_id_of(self, ctx: ProjectWorkspace) -> str:
        """取该 workspace 当前项目的会话 id（「立即处理」要续接同一会话）。"""
        project = getattr(getattr(ctx, "panel", None), "_project", None)
        return getattr(project, "session_id", "") or ""

    def _ensure_pending_window(self):
        """懒建待确认窗口并接上四个回调（失败降级为 None，不影响 run）。"""
        if self._pending_window is not None:
            return self._pending_window
        try:
            from ui.pending_questions_window import PendingQuestionsWindow
            win = PendingQuestionsWindow()
            win.connect_answers(
                self._on_ask_user_answered,
                self._on_pending_process,
                self._on_pending_delete,
                self._on_pending_repro,
            )
            win.pending_ignore_requested.connect(self._on_pending_ignore)
            win.set_refresh_slot(self._on_pending_refresh)
            win.hide_answered_changed.connect(lambda _c: self._on_pending_refresh())
            self._pending_window = win
        except Exception as e:  # noqa: BLE001 - WebEngine 不可用时不影响主流程
            print(f"[DEBUG] 待确认窗口创建失败: {e}")
            self._pending_window = None
        return self._pending_window

    def _ensure_archify_window(self):
        """懒建 archify 交互图查看器（失败降级为 None，不影响主流程）。"""
        if self._archify_window is not None:
            return self._archify_window
        try:
            from ui.archify_viewer import ArchifyViewerWindow
            self._archify_window = ArchifyViewerWindow()
        except Exception as e:  # noqa: BLE001 - WebEngine 不可用时走 webbrowser 兜底
            print(f"[DEBUG] archify 查看器创建失败: {e}")
            self._archify_window = None
        return self._archify_window

    def open_archify_viewer(self, path: str) -> None:
        """在独立窗口打开一张 archify 自包含 HTML（查看器不可用时系统浏览器兜底）。"""
        if not path:
            return
        win = self._ensure_archify_window()
        if win is not None:
            win.show_path(path)
            return
        import webbrowser
        try:
            webbrowser.open(path)
        except Exception as e:  # noqa: BLE001 - 兜底路径，失败仅提示
            print(f"[DEBUG] archify 查看器兜底打开失败: {e}")

    def _on_pending_refresh(self) -> None:
        """从盘上重读所有已打开项目的待确认卡片，整页重渲。"""
        win = self._pending_window
        if win is None:
            return
        groups = []
        for ctx in self._workspaces.values():
            project_dir = self._project_dir_of(ctx)
            if not project_dir:
                continue
            try:
                from core.ai_module import pending_questions as pq
                records = pq.read_pending(project_dir)
            except Exception:  # noqa: BLE001
                continue
            if records:
                groups.append((self._project_name_of(ctx), project_dir, records))
                # 回灌 id → 项目目录映射：重启后卡片只从盘上来（没有新卡到达
                # 路径的登记），不回灌则 ▶/🗑/复现/作答落盘全部查不到项目、
                # 静默早退（作答直接丢，真机踩过）。
                for r in records:
                    qid = str(r.get("id") or "")
                    if qid:
                        self._pending_qid_project[qid] = project_dir
        scope = getattr(win, '_session_scope', None)
        if scope and not any(directory == scope[0] for _, directory, _ in groups):
            from core.ai_module import pending_questions as pq
            records = pq.read_pending(scope[0])
            groups.append((os.path.basename(scope[0]), scope[0], records))
            for record in records:
                if record.get('id') and record.get('session_id') == scope[1]:
                    self._pending_qid_project[record['id']] = scope[0]
        win.set_records(groups)
        self._refresh_pending_badge()

    def _on_pending_ignore(self, question_id: str) -> None:
        from core.ai_module import pending_questions as pq
        project_dir = self._pending_qid_project.get(question_id, "")
        if not project_dir or not pq.mark_ignored(project_dir, question_id):
            self._display_pending_hint("忽略未保存，请刷新后重试。")
            return
        self._pending_nonblocking.discard(question_id)
        if self._pending_window is not None:
            self._pending_window.mark_ignored(question_id)
        self._refresh_pending_badge()

    def _on_pending_delete(self, question_id: str) -> None:
        """「🗑 删除」：删记录 + 移卡片。"""
        project_dir = self._pending_qid_project.get(question_id, "")
        if project_dir:
            try:
                from core.ai_module import pending_questions as pq
                pq.delete_pending(project_dir, question_id)
            except Exception:  # noqa: BLE001
                pass
        self._pending_qid_project.pop(question_id, None)
        self._pending_nonblocking.discard(question_id)
        if self._pending_window is not None:
            self._pending_window.remove_card(question_id)
        self._refresh_pending_badge()

    def _on_pending_process(self, question_id: str) -> None:
        """Toggle persisted queue pause; never launch synchronously from a card."""
        project_dir = self._pending_qid_project.get(question_id, "")
        if not project_dir:
            return
        from core.ai_module import pending_questions as pq
        record = pq.find_pending(project_dir, question_id)
        if not record:
            return
        if record.get("status") == "consumed":
            self._display_pending_hint("这张卡片已提交给 AI，无需重复处理。")
            return
        if record.get('status') not in ('pending', 'answered'):
            return
        paused = not record.get('queue_paused', False)
        if not pq.set_queue_paused(project_dir, question_id, paused):
            return
        self._on_pending_refresh()
        panel = self._panel_for_project_dir(project_dir)
        if panel is None:
            self._display_pending_hint('已暂不执行。' if paused else '已恢复排队，打开该项目后会话空闲时处理。')
            return
        # 带上卡片记录的会话 id：面板按它恢复提问时的那个会话（流水线卡片不再
        # 串进主线）。空串 = 存量旧卡片 → 面板走原主线路径。
        if not paused and record.get('status') == 'answered':
            panel.handle_pending_answers([question_id], session_id=str(record.get('session_id') or ''))

    def _on_pending_repro(self, question_id: str) -> None:
        """「🔄 复现」：resume 该卡片所在会话，让 AI 按它留下的复现指令重现场景。

        不做 status 门控（pending/answered/consumed 都可复现——复现是给用户
        当场看场景，与答复状态无关）；无 repro 指令的卡片不渲染该按钮，但存量
        记录/异常路径仍可能走进来，找不到 repro 时提示一句即可。
        """
        project_dir = self._pending_qid_project.get(question_id, "")
        if not project_dir:
            return
        from core.ai_module import pending_questions as pq
        record = pq.find_pending(project_dir, question_id)
        if not record:
            return
        repro = ""
        for q in record.get("questions") or []:
            if isinstance(q, dict):
                repro = str(q.get("repro") or "").strip()
                if repro:
                    break
        if not repro:
            self._display_pending_hint("这张卡片没有留下复现指令，无法复现。")
            return
        panel = self._panel_for_project_dir(project_dir)
        if panel is None:
            self._display_pending_hint("该项目的工作界面未打开，无法发起复现。")
            return
        test_case = next((q.get("test_case") for q in record.get("questions", [])
                          if isinstance(q, dict) and isinstance(q.get("test_case"), dict)), None)
        if test_case is not None:
            device_sn, accepted = QInputDialog.getText(
                self, tr("真机复现"), tr("请输入本次要操作的真机设备 SN（可用 hdc list targets 查看）："))
            if not accepted or not device_sn.strip():
                return
            from core.testing.test_evidence import replay_prompt
            repro = replay_prompt(test_case, device_sn.strip())
        panel.handle_pending_repro(
            question_id,
            session_id=str(record.get("session_id") or ""),
            repro=repro,
        )

    def notify_pending_consumed(self, question_ids) -> None:
        """答复已被注入提示词后就地翻卡（「✅ 已提交给 AI」+ 置灰「▶ 立即处理」）。

        消费点在面板 ``_consume_pending_answers``（``_dispatch_ai_run`` 末尾，与
        点击「▶ 立即处理」同一个调用栈）——就地更新让用户当场看到状态切换，
        而不是关窗重开才从盘上读到 consumed。窗口未创建时不动作（打开时会
        从盘重渲，状态天然正确）。
        """
        win = self._pending_window
        if win is None:
            return
        for qid in question_ids or []:
            if qid:
                try:
                    win.mark_consumed(qid)
                except Exception:  # noqa: BLE001 - 翻卡失败不影响 run
                    pass

    def _panel_for_project_dir(self, project_dir: str):
        """按项目目录找对应的「开始工作」面板。"""
        for ctx in self._workspaces.values():
            if self._project_dir_of(ctx) == project_dir:
                return getattr(ctx, "panel", None)
        return None

    def _display_pending_hint(self, text: str) -> None:
        """把一句提示同时送到 AI 输出与本窗口标题（用户可能正看着任一处）。"""
        ctx = self._active_workspace()
        if ctx is not None:
            self._display_ai(ctx, f"\n> {text}\n")
        self._notify_card("📋 待确认卡片", text)

    def _refresh_pending_badge(self) -> None:
        """刷新工具栏按钮右上角的未处理数气泡（遍历已打开项目，不只是本次 run 碰过的）。"""
        action = getattr(self, "action_pending", None)
        if action is None:
            return
        from core.ai_module import pending_questions as pq
        total = 0
        seen: set[str] = set()
        for ctx in list(self._workspaces.values()):
            project_dir = self._project_dir_of(ctx)
            if not project_dir or project_dir in seen:
                continue
            seen.add(project_dir)
            try:
                total += sum(1 for r in pq.read_pending(project_dir) if r.get("status") == "pending")
            except Exception:  # noqa: BLE001
                continue
        # 数字交给右上角气泡（红底白字），文案保持常量：不再把 (N) 拼进
        # 文本——按钮宽度会随数字变宽抖动整个工具栏，且气泡比文本后缀醒目
        badge = getattr(self, "_pending_badge", None)
        if badge is not None:
            badge.set_count(total)
        else:
            # 气泡挂不上（widgetForAction 没拿到按钮）时退回文本后缀兜底
            action.setText(tr("📋 待确认卡片") + (f" ({total})" if total else ""))

    def _on_pending_focus(self) -> None:
        """入口动作：打开（或聚焦）待确认窗口并刷新。"""
        win = self._ensure_pending_window()
        if win is None:
            return
        win.set_session_scope()
        self._on_pending_refresh()
        try:
            win.show()
            win.raise_()
            win.activateWindow()
        except Exception:  # noqa: BLE001
            pass

    def _append_session_cards_link(self, ctx, run_id, rs) -> None:
        from core.ai_module import pending_questions as pq
        import html
        project_dir = self._project_dir_of(ctx)
        sid = rs.session_id
        if not project_dir or not sid:
            return
        try:
            records = [r for r in pq.read_pending(project_dir) if r.get('session_id') == sid]
            count = sum(r.get('status') == 'pending' for r in records)
            if not count:
                return
            target = ctx.display_target(run_id)
            self._connect_target_answer_signals(target)
            args = ','.join(json.dumps(v, ensure_ascii=True) for v in (project_dir, sid))
            action = html.escape('if(bridge) bridge.onSessionCards(' + args + '); return false;', quote=True)
            self._display_ai(ctx, f'\n<p>📋 本会话有 {count} 项待确认：'
                             f'<a href="#" onclick="{action}">查看本会话待确认卡片</a></p>\n', run_id)
        except Exception as exc:
            self.append_log(f'[会话待确认入口生成失败] {exc}\n')

    def _on_session_cards(self, project_dir: str, session_id: str) -> None:
        if not project_dir or not session_id:
            return
        win = self._ensure_pending_window()
        win.set_session_scope(project_dir, session_id)
        self._on_pending_refresh()
        # 历史输出中的入口在项目标签关闭后仍可读取原会话的卡片。
        from core.ai_module import pending_questions as pq
        records = pq.read_pending(project_dir)
        for record in records:
            if record.get('id') and record.get('session_id') == session_id:
                self._pending_qid_project[record['id']] = project_dir
        win.set_records([(os.path.basename(project_dir), project_dir, records)])
        win.show()
        win.raise_()
        win.activateWindow()

    def _on_toast_focus(self) -> None:
        """toast 点「查看」：把主窗口调回前台并抬升 AI 输出面板。"""
        if self.isMinimized():
            self.showNormal()
        self.raise_()
        self.activateWindow()
        if hasattr(self, "dock_ai_output") and self.dock_ai_output:
            self.dock_ai_output.raise_()

    def _handle_ask_user(self, ctx: ProjectWorkspace, run_id: str, question_id: str, payload_json: str) -> None:
        """主线程槽：渲染 AI 提问卡片（按 ``_blocking`` 分派两种模式）。"""
        rs = self._take_run(ctx, run_id)
        if rs is None:
            return
        import json as _json
        try:
            payload = _json.loads(payload_json)
        except Exception as e:
            self._display_ai(ctx, f"\n[错误] 解析 AI 提问失败: {e}\n", run_id)
            return
        if isinstance(payload, dict) and payload.get('_kind') == 'specification':
            from ui.components.specification_card import SpecificationCards
            if '_specification_cards' not in self.__dict__:
                self._specification_cards = SpecificationCards(self)
            self._specification_cards.show_question(question_id,
                {**payload, 'context': rs.label or rs.session_title or '当前任务'}, run_id=run_id)
            return
        # 非阻塞：登记到待确认窗口落盘，**不进 AI 输出面板**（会被后续流式输出冲走）。
        # 带上提问 run 自己的会话 id（rs.session_id）：「▶ 立即处理」按它恢复同一会话
        if isinstance(payload, dict) and payload.get("_blocking") is False:
            self._handle_pending_question(
                ctx, question_id, payload,
                run_session_id=str(getattr(rs, "session_id", "") or ""),
            )
            return
        target = ctx.display_target(run_id)
        if target is None:
            return
        # 阻塞卡片到达即切到它的会话标签（V6）：后台会话 tab 的 isVisible()
        # 恒为 False，不切的话每张卡都会被 _card_ui_hidden 判成「不可见」
        # 弹桌面通知；且用户正在别的标签上看输出，提问就真的看不见了。
        if ctx.ai_output is not None and ctx.ai_output.owns(target):
            ctx.ai_output.show_view(target)
            if ctx is self._active_workspace():
                self.dock_ai_output.raise_()
        if getattr(target, '_source_analysis_dialog', None) is not None:
            target._source_analysis_dialog.show()
            target._source_analysis_dialog.raise_()
        # 卡片渲染在哪个控件上，就把作答信号连到哪个控件（自定义目标也要能作答）
        self._connect_target_answer_signals(target)
        # 记录所属 ctx/run/target：作答后标记隐藏面板里的那张为已决（与权限卡对称）。
        # run_id 用于收尾时**只回收本 run**的卡片（见 _handle_ai_finished）。
        self._pending_ask_meta[question_id] = (ctx, run_id, target)
        self._set_output_phase(ctx, run_id, "plain")
        target.append_ask_user(question_id, payload)
        # 界面隐藏（窗口切走 / 输出面板不可见）时弹可交互卡片通知，可直接在通知上作答
        if self._card_ui_hidden(target):
            self._show_card_notif("ask", question_id, payload, "🤖 AI 提问")

    def _connect_target_answer_signals(self, target: MarkdownPreview) -> None:
        """把提问/权限卡片的作答信号连接到对应输出控件（按控件 id 判重）。

        默认 AI 输出 Dock 在 _wire_workspace 里已连接；自定义目标（如 SKILL
        面板的自带输出区）此前没连 → 卡片渲染上去也点不动，这里按需补连。
        用 id 集合防重复：Qt.UniqueConnection 对 PyQt6 绑定方法判重会抛
        "connection is not unique"，故不用它。
        """
        # V7：会话标签容器物化子 preview 时已把三信号续接到容器同名信号
        # （宿主只连容器一次），这里再连就会把同一次作答投递两遍。
        if getattr(target, "_wb_answer_relay", False):
            return
        if id(target) in self._answer_targets:
            return
        self._answer_targets.add(id(target))
        sig = getattr(target, "session_cards_requested", None)
        if sig is not None:
            sig.connect(self._on_session_cards)
        target.ask_user_answered.connect(self._on_ask_user_answered)
        target.permission_answered.connect(self._on_permission_answered)
        # 代码审阅卡作答信号：getattr 守卫——不带该信号的旧 Fake 桩不破
        sig = getattr(target, "change_answered", None)
        if sig is not None:
            sig.connect(self._on_change_answered)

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
            from core.bridge.ask_user import resolve_any
            ok = resolve_any(question_id, answer)
            if not ok:
                # 非阻塞卡片没有等待中的 Future，resolve_any 必然返回 False —— 这不是
                # 「失效」，而是它的正常归宿：答复落盘，等下次 run 注入或用户点「▶ 立即处理」。
                if not self._save_pending_answer(question_id, answer):
                    print(f"[DEBUG] AskUserQuestion 已失效或超时，忽略回答: {question_id}")
        except Exception as e:
            print(f"[DEBUG] 回传用户回答失败: {e}")
        # 通知卡收尾：隐藏通知窗 + 标记隐藏面板里的那张为已决（面板作答时是 no-op）
        self._pop_notif_pending(question_id)
        meta = self._pending_ask_meta.pop(question_id, None)
        if meta is not None:
            _ask_ctx, _ask_run_id, target = meta
            try:
                target.mark_ask_user_state(question_id, "✅ 已在通知中处理")
            except Exception:  # noqa: BLE001
                pass

    def _save_pending_answer(self, question_id: str, answer: dict) -> bool:
        """非阻塞卡片的作答落盘（``status="answered"``，等注入或立即处理）。

        返回是否命中一条待确认记录——未命中说明这个 id 既没有等待中的 Future
        也不是非阻塞卡片（当作失效），保持改动前的行为不变。
        """
        project_dir = self._pending_qid_project.get(question_id, "")
        if not project_dir:
            return False
        from core.ai_module import pending_questions as pq
        hit = pq.mark_answered(project_dir, question_id, answer)
        if not hit:
            return False
        self._pending_nonblocking.discard(question_id)
        record = pq.find_pending(project_dir, question_id)
        if self._pending_window is not None:
            from core.ai_module.pending_execution import status_label
            self._pending_window._mark_status(question_id, record['status'], status_label(record))
        self._refresh_pending_badge()
        record = pq.find_pending(project_dir, question_id)
        panel = self._panel_for_project_dir(project_dir)
        if panel is not None and record and pq.answer_ready(record):
            panel.handle_pending_answers([question_id], session_id=str(record.get('session_id') or ''))
        return True

    def _handle_permission_request(self, ctx: ProjectWorkspace, run_id: str, request_id: str, payload_json: str) -> None:
        """主线程槽：把 can_use_tool 权限请求渲染为 AI 输出里的内联卡片。

        不弹模态窗（弹窗阻塞 UI、并发请求会叠窗）；用户在卡片上点
        「允许/拒绝」后经 QWebChannel 回传 _on_permission_answered 再唤醒 SDK
        （此前 headless 模式未注册 can_use_tool，白名单外命令一律自动拒绝，
        用户在聊天里同意也无效）。
        """
        import json as _json
        from core.bridge.permission import resolve_any as resolve_perm_any, format_tool_input

        if self._take_run(ctx, run_id) is None:
            # run 已结束：SDK 侧的 Future 已随之取消，直接按拒绝放行收尾
            resolve_perm_any(request_id, {"allow": False, "message": "该运行已结束"})
            return
        try:
            payload = _json.loads(payload_json)
        except Exception as e:
            resolve_perm_any(request_id, {"allow": False, "message": f"payload 解析失败: {e}"})
            return

        tool_name = str(payload.get("tool_name") or "")
        # 工具输入预格式化为可读文本（卡片里折叠展示）
        payload["input_preview"] = format_tool_input(payload.get("input"))

        target = ctx.display_target(run_id)
        if target is None:
            resolve_perm_any(request_id, {"allow": False, "message": "无可用输出目标"})
            return
        # 阻塞卡片到达即切到它的会话标签（V6，与 _handle_ask_user 同理）
        if ctx.ai_output is not None and ctx.ai_output.owns(target):
            ctx.ai_output.show_view(target)
            if ctx is self._active_workspace():
                self.dock_ai_output.raise_()
        self._connect_target_answer_signals(target)
        if getattr(target, '_source_analysis_dialog', None) is not None:
            target._source_analysis_dialog.show()
            target._source_analysis_dialog.raise_()
        # 记录元信息（含所属 ctx/run）：作答后写留痕行、运行结束时**只回收本 run**
        # 的未响应卡片（同项目另一条 run 的卡片可能仍在等答复）
        self._pending_permission_meta[request_id] = (ctx, run_id, target, tool_name)
        self._set_output_phase(ctx, run_id, "plain")
        target.append_permission(request_id, payload)
        # 界面隐藏时弹可交互卡片通知，可直接在通知上作答
        if self._card_ui_hidden(target):
            self._show_card_notif("perm", request_id, payload, "🔐 权限请求")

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
            from core.bridge.permission import resolve_any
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
        always_note = "（本次运行内全部允许）" if always else ""
        state = f"✅ 已允许{always_note}" if allow else "❌ 已拒绝"
        meta = self._pending_permission_meta.pop(request_id, None)
        if meta is not None:
            meta_ctx, meta_run_id, target, tool_name = meta
            if self._ws_alive(meta_ctx):
                # 留痕落到该请求所属的 run 分组里（run 已结束时 display_target 回退
                # 到 AI 输出页，仍会持久化到 ai_out.md）
                self._display_ai(
                    meta_ctx, f"\n> 🔐 权限请求 [{tool_name}] {state}\n", meta_run_id
                )
        # 通知卡收尾：隐藏通知窗 + 标记隐藏面板里的那张为已决（面板作答时是 no-op）
        self._pop_notif_pending(request_id, state)
        if meta is not None:
            try:
                target.mark_permission_state(request_id, state)
            except Exception:  # noqa: BLE001
                pass

    # ===== 代码修改审阅卡（类 PR，见 core/ai_module/code_changes.py）=====

    def _handle_code_change(self, ctx: ProjectWorkspace, run_id: str,
                            change_id: str, change_json: str) -> None:
        """主线程槽：Write/Edit/MultiEdit 的前后快照到达，渲染类 PR 审阅卡。

        按原因（该轮 AssistantMessage 的说明文字）分组：同 run 同 reason_key
        的后续文件并入同一张卡（update_change_card 就地重建），卡内逐文件
        ✅接受 / ❌拒绝，拒绝 = 回退到本次修改前的盘上快照（apply_reject，
        冲突时弹确认）。未捕获的修改（超大/解码失败/无变化）不进本槽，
        tool_diff 兜底渲染照旧。
        """
        import json as _json
        from core.ai_module import code_changes as cc

        rs = self._take_run(ctx, run_id)
        if rs is None:
            return  # run 已结束/工作区已关：卡片无归宿（tool_diff 兜底不受影响）
        try:
            record = _json.loads(change_json)
        except Exception as e:
            print(f"[DEBUG] 解析代码修改记录失败: {e}")
            return
        if not isinstance(record, dict) or record.get("change_id") != change_id:
            return
        for key in ("file_path", "before", "after", "reason_key"):
            if key not in record:
                return
        changed = str(record["file_path"])
        if changed not in rs.changed_files:
            rs.changed_files.append(changed)   # run 收尾时交给「产出文档同步」判定算不算改了代码

        target = ctx.display_target(run_id)
        if target is None:
            return
        # 卡片经 _append_html 落进该 run 的 AI_RUN 分组（须在 append 前设置）
        self._connect_target_answer_signals(target)

        # 展示字段：相对路径 + diff + 统计（与卡内展示同一份 diff，数字同源）
        from core.output_phases import phase_for_change
        self._set_output_phase(ctx, run_id, phase_for_change(record))
        abs_path = str(record["file_path"])
        project_dir = self._project_dir_of(ctx)
        rel_path = abs_path
        if project_dir:
            try:
                cand = os.path.relpath(abs_path, project_dir)
                if not cand.startswith(".."):
                    rel_path = cand
            except ValueError:
                pass  # 跨盘符等：保持绝对路径
        diff_text = cc.build_change_diff(record["before"], record["after"], rel_path)
        added, removed = cc.diff_stat(diff_text)
        view = {
            "change_id": change_id,
            "path": rel_path.replace("\\", "/"),
            "abs_path": abs_path,
            "diff": diff_text,
            "added": added,
            "removed": removed,
        }
        self._code_change_meta[change_id] = (ctx, run_id, target, record)

        # 原因只展示 AI 自己写的说明；没有就空着，不编造「变更说明」占位行
        shown_reason = str(record.get("reason") or "").strip()
        reason_key = str(record["reason_key"])
        gkey = (run_id, f"{reason_key}:{getattr(rs, 'output_phase_seq', 0)}")
        group = self._code_change_groups.get(gkey)
        if group is not None and group["target"] is target and group["pending"]:
            # 同组并入：已作答行按 state="answered" 保留渲染，只新增 pending 行
            group["changes"][change_id] = view
            group["pending"].add(change_id)
            target.update_change_card(group["group_id"], run_id, shown_reason,
                                      list(group["changes"].values()))
        else:
            # 新组（或旧组已全作答 → 换 group_id 后缀，不往已决卡塞未决行）
            import hashlib
            base = f"{run_id}-{hashlib.sha1(reason_key.encode('utf-8')).hexdigest()[:8]}"
            group_id = base
            suffix = 2
            while any(g["group_id"] == group_id for g in self._code_change_groups.values()):
                group_id = f"{base}-{suffix}"
                suffix += 1
            group = {"group_id": group_id, "target": target,
                     "changes": {change_id: view}, "pending": {change_id}}
            self._code_change_groups[gkey] = group
            target.append_change_card(group_id, run_id, shown_reason, [view])
        # 实时卡片已包含完整修改；历史记录保存同一份原因、路径和差异。
        from core.output_phases import fenced_output
        import html
        reason_line = f"修改原因：{html.escape(shown_reason)}\n" if shown_reason else ""
        self._persist_ai_text(ctx, rs,
            f"\n### {html.escape(view['path'])}（+{added} -{removed}）\n\n"
            + reason_line + fenced_output(diff_text, "diff"))

    def _on_change_answered(self, change_id: str, answer_json: str) -> None:
        """主线程槽：用户在审阅卡上作了 ✅接受 / ❌拒绝。

        不调 _take_run——审阅允许 run 结束后进行（meta 不随 finish 回收）。
        拒绝走 apply_reject：盘上现状与 after 一致才自动回退；此后又被改过
        （AI 后续写 / 用户手改）→ 冲突弹窗确认（默认 No，绝不盲目覆盖）。
        """
        import json as _json
        from core.ai_module.code_changes import (
            RESULT_CONFLICT, RESULT_MISSING, RESULT_NOOP, RESULT_REVERTED, apply_reject,
        )

        try:
            answer = _json.loads(answer_json)
        except Exception as e:
            print(f"[DEBUG] 解析审阅卡回答失败: {e}")
            return
        meta = self._code_change_meta.get(change_id)
        if meta is None:
            return  # 已作答/失效：幂等返回
        accept = bool(answer.get("accept"))
        ctx, run_id, target, record = meta
        path = str(record.get("file_path") or "")
        alive = self._ws_alive(ctx)

        # 找到该变更所在的组（取消回退时要把 change_id 放回 pending）
        group = None
        for g in self._code_change_groups.values():
            if change_id in g["changes"]:
                group = g
                break

        def _mark(note: str, state: str = "answered") -> None:
            if not alive:
                return
            try:
                target.mark_change_state(change_id, note, state=state)
            except Exception:  # noqa: BLE001
                pass

        def _trace(text: str) -> None:
            if alive:
                self._display_ai(ctx, text, run_id)

        if accept:
            self._code_change_meta.pop(change_id, None)
            if group is not None:
                group["pending"].discard(change_id)
            _mark("✅ 已接受")
            _trace(f"\n> ✅ 已接受修改 {path}\n")
            return

        # 拒绝 = 回退文件
        try:
            result = apply_reject(record)
        except Exception as e:  # noqa: BLE001
            _mark(f"⚠️ 回退失败（{e}）")
            _trace(f"\n> ⚠️ 回退失败 {path}（{e}）\n")
            self._code_change_meta.pop(change_id, None)
            return
        if result == RESULT_CONFLICT:
            conflict_message = (
                f"{path}\n检测期间有并发命令，无法确定修改的唯一来源。\n"
                "回退到该命令执行前的快照可能覆盖其他修改，是否继续？"
                if record.get("attribution_uncertain") else
                f"{path}\n在本次修改后又被改动过。\n"
                "强制回退将丢失这些后续改动，是否继续？"
            )
            ret = QMessageBox.question(
                self,
                tr("强制回退确认"),
                conflict_message,
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if ret == QMessageBox.StandardButton.Yes:
                try:
                    result = apply_reject(record, force=True)
                except Exception as e:  # noqa: BLE001
                    result = ""
                    _mark(f"⚠️ 强制回退失败（{e}）")
                if result == RESULT_REVERTED:
                    self._code_change_meta.pop(change_id, None)
                    if group is not None:
                        group["pending"].discard(change_id)
                    _mark("⌛ 已强制回退（丢弃后续改动）")
                    _trace(f"\n> ⌛ 已强制回退 {path}\n")
                elif result:
                    self._code_change_meta.pop(change_id, None)
                    if group is not None:
                        group["pending"].discard(change_id)
                    _mark(f"⚠️ 回退失败（{result}）")
                    _trace(f"\n> ⚠️ 回退失败 {path}（{result}）\n")
            else:
                # 不回退：复位待决，用户可重新选择（meta/组均保留）
                _mark("已取消回退，可重新选择", state="pending")
                if group is not None:
                    group["pending"].add(change_id)
            return
        if result == RESULT_REVERTED:
            self._code_change_meta.pop(change_id, None)
            if group is not None:
                group["pending"].discard(change_id)
            if not record.get("existed_before"):
                _mark("⌛ 已回退（新建文件已删除，备份在 .worknode/review_rejects/）")
            else:
                _mark("⌛ 已回退")
            _trace(f"\n> ⌛ 已回退 {path}\n")
        elif result == RESULT_MISSING:
            self._code_change_meta.pop(change_id, None)
            if group is not None:
                group["pending"].discard(change_id)
            _mark("⚠️ 文件已不存在，无法回退")
            _trace(f"\n> ⚠️ {path} 已不存在，无法回退\n")
        elif result == RESULT_NOOP:
            self._code_change_meta.pop(change_id, None)
            if group is not None:
                group["pending"].discard(change_id)
            _mark("文件已不存在，无需回退")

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
        """代码编辑器基准目录切换（回到上一级 / 回到根目录，轻量导航）。

        文件树已由 FileTreeWidget 内部 set_root_path 重载；新终端取其目录。
        注意不能调用 editor_panel.set_project_path
        —— 那会把基准目录记成项目根，清掉「回到根目录」的原始根记录。
        """
        if not path or not os.path.isdir(path):
            return
        self._append_log_ctx(ctx, f"[代码编辑器] 基准目录已切换为: {path}（新建终端时生效）\n")

    def _on_editor_base_dir_as_project(self, ctx: ProjectWorkspace, path: str) -> None:
        """「设置基目录 → 作为独立项目空间打开」。

        把所点目录当作一个全新独立项目（独立工作界面/控制台/AI/环境变量/会话），
        在「开始工作」里打开为新的 Tab，且不注册进项目列表。不要在这里同步当前
        workspace 终端 —— 新项目自己的终端会以该目录为根（_ensure_terminal）。
        """
        if not path or not os.path.isdir(path):
            return
        from core.project.config_inheritance import inherit_parent_config
        from core.ai_module.ai_config import load_config
        try:
            parent_project = inherit_parent_config(path)
        except Exception as exc:
            QMessageBox.warning(self, tr('继承父项目配置失败'), str(exc))
            return
        self.open_project_dir(path)
        if parent_project is not None:
            # open_project_dir may merely activate an existing tab; invalidate its config cache too.
            workspace = self._workspaces.get(os.path.normcase(os.path.abspath(path)))
            if workspace is not None and workspace.panel is not None:
                workspace.panel._ai_cfg = load_config(path)
            self.append_log(f'已继承父项目配置：{parent_project} → {os.path.abspath(path)}\n')

    def open_editor_file(self, file_path: str) -> None:
        """在代码编辑器中打开文件（当前激活 workspace，切到其「代码」视图）。"""
        ctx = self._active_workspace()
        if ctx is None:
            return
        editor = self._ensure_editor(ctx)
        if editor is None:
            return
        tab_view = getattr(ctx, "tab_view", None)
        if tab_view is not None:
            # 回开始工作页 + 激活该项目的 Tab（已在则 no-op）+ 切「代码」视图
            self.project_tabs.setCurrentWidget(tab_view)
            self.switch_page(0)
            tab_view.set_view(VIEW_CODE)
        editor.open_file(file_path)

    def closeEvent(self, event) -> None:
        """窗口关闭事件，保存布局并清理进程"""
        from ui.ai_config_dialog import close_ai_config_dialogs
        if not close_ai_config_dialogs(self):
            event.ignore()
            return
        for ctx in list(self._workspaces.values()):
            if ctx.editor_panel is not None and not ctx.editor_panel.confirm_close():
                event.ignore()
                return
        if not self.plugin_designer.confirm_close() or not self._plugin_lifecycle('confirm_close'):
            event.ignore()
            return
        # Finish media containers before letting the Qt event loop exit.
        tools_ready = self._plugin_lifecycle('shutdown') and self.plugin_designer.shutdown()
        for ctx in self._workspaces.values():
            bar = getattr(getattr(ctx, 'panel', None), 'project_plugins', None)
            if bar is not None and not bar.shutdown():
                tools_ready = False
        if not tools_ready:
            event.ignore()
            self.statusBar().showMessage(tr('正在停止设备操作并完成录屏文件…'))
            if not self.__dict__.get('_tools_quit_pending', False):
                self._tools_quit_pending = True
                self.setEnabled(False)
                threading.Thread(target=stop_claude, args=(None,), daemon=True).start()
            QTimer.singleShot(100, self.close)
            return
        if companion := self.__dict__.get('_companion_dialog'):
            companion.disable()
        # 保存布局
        # 编辑器面板（💻 代码视图）同款收尾：还原铺满/纵向全屏再存布局，
        # 否则铺满态 saveState 会把被隐藏的 Dock 存进布局
        for ctx in list(self._workspaces.values()):
            if ctx.editor_panel is not None:
                ctx.editor_panel.shutdown_display()
        self._save_startup_project()
        self._save_layout()
        # 停止所有 workspace 的 AI 调用与终端进程（此前只停 ps/wsl，漏 GitBash）
        try:
            stop_claude(None)
        except Exception:
            pass
        for ctx in list(self._workspaces.values()):
            if ctx.log_output is not None:
                ctx.log_output.shutdown()
            for widget in ctx.terminals.values():
                try:
                    widget.stop()
                except Exception:
                    pass
        super().closeEvent(event)
