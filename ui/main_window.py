"""主窗口 - 左侧菜单、顶部工具栏、中间工作区、底部Dock输出窗口"""

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QTextEdit,
    QStackedWidget, QToolBar, QLabel, QFrame,
    QMessageBox, QListWidget, QListWidgetItem,
    QDockWidget,
    QSizePolicy,
)
from PyQt6.QtCore import Qt, QSize, pyqtSignal, QSettings, QByteArray, QProcess
from PyQt6.QtGui import QAction, QFont, QTextDocument

from ui.start_work import StartWorkPanel
from ui.work_products import WorkProductsPanel
from ui.repo_manager import RepoManagerPanel
from ui.skill_manager import SkillManagerPanel
from ui.settings_panel import SettingsPanel
from ui.terminal_widget import TerminalWidget
from ui.markdown_preview import MarkdownPreview


class MainWindow(QMainWindow):
    """WorkBuddy 主窗口类"""

    # 页面切换信号，参数为页面索引
    page_changed = pyqtSignal(int)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("WorkBuddy")
        self.resize(1400, 900)

        # 当前命令进程引用
        self._cmd_process = None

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

        # ===== 创建5个面板 =====
        self.start_work_panel = StartWorkPanel()
        self.work_products_panel = WorkProductsPanel()
        self.repo_manager_panel = RepoManagerPanel()
        self.skill_manager_panel = SkillManagerPanel()
        self.settings_panel = SettingsPanel()

        # 中间工作区（堆叠部件）
        self.stacked_widget = QStackedWidget()
        self.stacked_widget.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.stacked_widget.addWidget(self.start_work_panel)      # 0 - 开始工作
        self.stacked_widget.addWidget(self.work_products_panel)   # 1 - 工作产出
        self.stacked_widget.addWidget(self.repo_manager_panel)    # 2 - 库管理
        self.stacked_widget.addWidget(self.skill_manager_panel)   # 3 - SKILL管理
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
        from PyQt6.QtCore import QTimer
        QTimer.singleShot(0, lambda: self.menu_list.setCurrentRow(0))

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

        # --- PowerShell 命令窗口 Dock ---
        self.ps_widget = TerminalWidget("PowerShell", "powershell.exe", [])
        self.dock_ps = self._create_dock(
            "PowerShell",
            QDockWidget.DockWidgetFeature.DockWidgetMovable |
            QDockWidget.DockWidgetFeature.DockWidgetClosable,
            Qt.DockWidgetArea.RightDockWidgetArea,
            self.ps_widget,
        )

        # --- WSL 命令窗口 Dock ---
        self.wsl_widget = TerminalWidget("WSL", "wsl.exe", [])
        self.dock_wsl = self._create_dock(
            "WSL",
            QDockWidget.DockWidgetFeature.DockWidgetMovable |
            QDockWidget.DockWidgetFeature.DockWidgetClosable,
            Qt.DockWidgetArea.RightDockWidgetArea,
            self.wsl_widget,
        )

        # 将 Log、PowerShell、WSL 标签化（参考 tabifyDockWidget）
        self.tabifyDockWidget(self.dock_ai_output, self.dock_log_output)
        self.tabifyDockWidget(self.dock_log_output, self.dock_ps)
        self.tabifyDockWidget(self.dock_ps, self.dock_wsl)

        # 用 splitDockWidget 垂直分割：主视图在上，输出面板在下
        self.splitDockWidget(self.dock_center, self.dock_ai_output, Qt.Orientation.Vertical)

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
        self.action_settings.triggered.connect(lambda: self.switch_page(4))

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
        """追加 Log 信息"""
        self.log_output.append(text)
        # 自动切换到 Log 标签页（只在首次输出时切换）
        if not hasattr(self, '_log_shown') or not self._log_shown:
            self.dock_log_output.raise_()
            self._log_shown = True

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

    def _on_execute_command(self, command: str, terminal_type: str) -> None:
        """处理 Markdown 预览中代码块的执行请求"""
        if terminal_type == "wsl":
            # 切换到 WSL 标签页并执行命令
            self.dock_wsl.raise_()
            if self.wsl_widget.process and self.wsl_widget.process.state() != QProcess.ProcessState.NotRunning:
                self.wsl_widget.process.write((command + "\n").encode("utf-8"))
            else:
                self.append_log("[错误] WSL 进程未运行\n")
        elif terminal_type in ("powershell", "ps", "pwsh"):
            # 切换到 PowerShell 标签页并执行命令
            self.dock_ps.raise_()
            if self.ps_widget.process and self.ps_widget.process.state() != QProcess.ProcessState.NotRunning:
                self.ps_widget.process.write((command + "\n").encode("utf-8"))
            else:
                self.append_log("[错误] PowerShell 进程未运行\n")
        else:
            self.append_log(f"[警告] 未知的终端类型: {terminal_type}\n")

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
