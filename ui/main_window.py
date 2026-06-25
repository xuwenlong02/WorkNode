"""主窗口 - 左侧菜单、顶部工具栏、中间工作区、底部Dock输出窗口"""

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QStackedWidget, QToolBar, QLabel, QFrame, QApplication,
    QMessageBox, QListWidget, QListWidgetItem, QTextEdit, QPlainTextEdit,
    QComboBox, QLineEdit, QTabWidget, QDockWidget, QSplitter,
)
from PyQt6.QtCore import Qt, QSize, pyqtSignal, QProcess
from PyQt6.QtGui import QAction, QFont

from ui.start_work import StartWorkPanel
from ui.work_products import WorkProductsPanel
from ui.repo_manager import RepoManagerPanel
from ui.skill_manager import SkillManagerPanel
from ui.settings_panel import SettingsPanel


class MainWindow(QMainWindow):
    """WorkBuddy 主窗口类"""

    # 页面切换信号，参数为页面索引
    page_changed = pyqtSignal(int)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("WorkBuddy")
        self.resize(1400, 900)

        # 当前命令进程引用
        self._cmd_process: QProcess | None = None

        self._setup_ui()
        self._connect_signals()

    def _setup_ui(self) -> None:
        """初始化用户界面"""
        # 创建中央部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        # 主水平布局：左侧菜单 + 右侧内容区
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # ===== 左侧固定菜单栏（QListWidget） =====
        self.menu_list = QListWidget()
        self.menu_list.setFixedWidth(160)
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

        main_layout.addWidget(self.menu_list)

        # ===== 右侧垂直布局：工具栏 + 工作区 =====
        right_layout = QVBoxLayout()
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(0)

        # 顶部工具栏
        self.toolbar = QToolBar("主工具栏")
        self.toolbar.setMovable(False)
        self.toolbar.setFloatable(False)
        self.addToolBar(self.toolbar)

        # 添加工具栏按钮
        self.action_refresh = QAction("🔄 刷新", self)
        self.toolbar.addAction(self.action_refresh)

        self.action_settings = QAction("⚙️ 设置", self)
        self.toolbar.addAction(self.action_settings)

        # 中间工作区（堆叠部件）
        self.stacked_widget = QStackedWidget()

        # 创建5个页面对应5个菜单项
        self.start_work_panel = StartWorkPanel()
        self.work_products_panel = WorkProductsPanel()
        self.repo_manager_panel = RepoManagerPanel()
        self.skill_manager_panel = SkillManagerPanel()
        self.settings_panel = SettingsPanel()

        # 添加页面到堆叠部件
        self.stacked_widget.addWidget(self.start_work_panel)      # 0 - 开始工作
        self.stacked_widget.addWidget(self.work_products_panel)   # 1 - 工作产出
        self.stacked_widget.addWidget(self.repo_manager_panel)    # 2 - 库管理
        self.stacked_widget.addWidget(self.skill_manager_panel)   # 3 - SKILL管理
        self.stacked_widget.addWidget(self.settings_panel)        # 4 - 设置

        right_layout.addWidget(self.stacked_widget, 1)

        main_layout.addLayout(right_layout, 1)

        # ===== 底部 Dock 输出面板 =====
        self._setup_dock_output()

    def showEvent(self, event) -> None:
        """窗口首次显示时触发，确保第一个菜单项的 on_show 被调用"""
        super().showEvent(event)
        # 延迟触发一次，确保所有 UI 初始化完成
        from PyQt6.QtCore import QTimer
        QTimer.singleShot(0, lambda: self.menu_list.setCurrentRow(0))

    def _setup_dock_output(self) -> None:
        """设置底部 Dock 输出面板"""
        # 创建 Dock 部件
        self.output_dock = QDockWidget("输出面板", self)
        self.output_dock.setAllowedAreas(Qt.DockWidgetArea.BottomDockWidgetArea)
        self.output_dock.setFeatures(
            QDockWidget.DockWidgetFeature.DockWidgetMovable |
            QDockWidget.DockWidgetFeature.DockWidgetFloatable
        )

        # Dock 内容部件
        dock_content = QWidget()
        dock_layout = QVBoxLayout(dock_content)
        dock_layout.setContentsMargins(0, 0, 0, 0)
        dock_layout.setSpacing(0)

        # 输出面板标签页
        self.output_tabs = QTabWidget()

        # --- PowerShell 命令窗口 Tab ---
        self.ps_tab = self._create_shell_tab("PowerShell", "powershell.exe", [])
        self.output_tabs.addTab(self.ps_tab["widget"], "PowerShell")

        # --- WSL 命令窗口 Tab ---
        self.wsl_tab = self._create_shell_tab("WSL", "wsl.exe", [])
        self.output_tabs.addTab(self.wsl_tab["widget"], "WSL")

        # --- Log 信息 Tab ---
        self.log_output = QTextEdit()
        self.log_output.setReadOnly(True)
        self.log_output.setStyleSheet(
            "font-family: Consolas, monospace; font-size: 12px; background-color: #f8f9fa;"
        )
        self.output_tabs.addTab(self.log_output, "Log")

        # --- AI 输出 Tab ---
        self.ai_output = QTextEdit()
        self.ai_output.setReadOnly(True)
        self.ai_output.setStyleSheet(
            "font-family: Consolas, monospace; font-size: 12px; background-color: #f8f9fa;"
        )
        self.output_tabs.addTab(self.ai_output, "AI 输出")

        dock_layout.addWidget(self.output_tabs)
        self.output_dock.setWidget(dock_content)

        # 添加到底部 Dock
        self.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, self.output_dock)

        # 设置 Dock 高度：允许用户自由调整，默认 350px
        self.output_dock.setMinimumHeight(150)
        self.resizeDocks([self.output_dock], [350], Qt.Orientation.Vertical)

    def _create_shell_tab(self, name: str, program: str, args: list[str]) -> dict:
        """创建交互式命令窗口 Tab"""
        tab_widget = QWidget()
        layout = QVBoxLayout(tab_widget)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(4)

        # 命令输出区域（只读显示）
        output = QPlainTextEdit()
        output.setReadOnly(True)
        output.setStyleSheet(
            "background-color: #1e1e1e; color: #d4d4d4; font-family: Consolas, monospace; font-size: 12px;"
        )
        layout.addWidget(output)

        # 命令输入区域
        cmd_input_layout = QHBoxLayout()
        cmd_input_layout.setSpacing(4)

        cmd_input = QLineEdit()
        cmd_input.setPlaceholderText(f"输入 {name} 命令并回车执行...")
        cmd_input_layout.addWidget(cmd_input)

        exec_btn = QPushButton("执行")
        exec_btn.setFixedWidth(60)
        cmd_input_layout.addWidget(exec_btn)

        layout.addLayout(cmd_input_layout)

        return {
            "widget": tab_widget,
            "output": output,
            "input": cmd_input,
            "exec_btn": exec_btn,
            "program": program,
            "args": args,
            "name": name,
            "process": None,
        }

    def _connect_signals(self) -> None:
        """连接信号与槽"""
        # 菜单切换 -> 切换页面
        self.menu_list.currentRowChanged.connect(self._on_menu_changed)

        # 工具栏按钮
        self.action_refresh.triggered.connect(self._on_refresh)
        self.action_settings.triggered.connect(lambda: self.switch_page(4))

        # 命令执行
        self.ps_tab["input"].returnPressed.connect(lambda: self._execute_shell(self.ps_tab))
        self.ps_tab["exec_btn"].clicked.connect(lambda: self._execute_shell(self.ps_tab))
        self.wsl_tab["input"].returnPressed.connect(lambda: self._execute_shell(self.wsl_tab))
        self.wsl_tab["exec_btn"].clicked.connect(lambda: self._execute_shell(self.wsl_tab))

        # 子面板信号连接到底部输出
        self.start_work_panel.log_signal.connect(self.append_log)
        self.start_work_panel.ai_output_signal.connect(self.append_ai_output)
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

    # ===== 输出面板公共方法 =====

    def append_log(self, text: str) -> None:
        """追加 Log 信息"""
        self.log_output.append(text)
        # 自动切换到 Log 标签页
        self.output_tabs.setCurrentIndex(2)

    def append_ai_output(self, text: str) -> None:
        """追加 AI 输出"""
        self.ai_output.append(text)
        # 自动切换到 AI 输出标签页
        self.output_tabs.setCurrentIndex(3)

    def append_shell_output(self, tab: dict, text: str) -> None:
        """追加命令输出到指定 shell tab"""
        tab["output"].appendPlainText(text)
        # 自动滚动到底部
        scrollbar = tab["output"].verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())

    # ===== 命令执行 =====

    def _start_interactive_shell(self, tab: dict) -> None:
        """启动交互式 shell 进程（如果尚未启动）"""
        if tab.get("process") is not None:
            return

        process = QProcess(self)
        process.setProgram(tab["program"])
        if tab["args"]:
            process.setArguments(tab["args"])

        # 使用 lambda 捕获当前 tab，避免闭包问题
        _tab = tab
        process.readyReadStandardOutput.connect(
            lambda: self._on_process_output(process, _tab)
        )
        process.readyReadStandardError.connect(
            lambda: self._on_process_error(process, _tab)
        )
        process.finished.connect(
            lambda code, _tab=_tab: self._on_process_finished(code, _tab)
        )

        process.start()
        if process.state() == QProcess.ProcessState.NotRunning:
            self.append_shell_output(tab, f"[错误] 无法启动 {tab['name']}\n")
            return

        tab["process"] = process
        self.append_shell_output(tab, f"[{tab['name']}] 交互式会话已启动\n")

    def _execute_shell(self, tab: dict) -> None:
        """向交互式 shell 发送命令"""
        cmd = tab["input"].text().strip()
        if not cmd:
            return

        tab["input"].clear()
        name = tab["name"]

        # 确保交互式 shell 已启动
        self._start_interactive_shell(tab)

        process = tab["process"]
        if process and process.state() != QProcess.ProcessState.NotRunning:
            # 写入命令到进程的 stdin
            process.write(cmd.encode("utf-8"))
            process.write(b"\n")
        else:
            self.append_shell_output(tab, f"[{name}] shell 未运行，无法执行命令\n")

    def _on_process_output(self, process: QProcess, tab: dict) -> None:
        """处理进程标准输出"""
        data = process.readAllStandardOutput().data().decode("utf-8", errors="replace")
        if data:
            self.append_shell_output(tab, data.rstrip("\n"))

    def _on_process_error(self, process: QProcess, tab: dict) -> None:
        """处理进程标准错误"""
        data = process.readAllStandardError().data().decode("utf-8", errors="replace")
        if data:
            self.append_shell_output(tab, f"[stderr] {data.rstrip(chr(10))}")

    def _on_process_finished(self, exit_code: int, tab: dict) -> None:
        """进程结束回调"""
        self.append_shell_output(tab, f"\n[{tab['name']}] 进程结束，退出码: {exit_code}\n")
        tab["process"] = None

    def closeEvent(self, event) -> None:
        """窗口关闭事件，清理进程"""
        # 关闭所有交互式 shell 进程
        for tab in [self.ps_tab, self.wsl_tab]:
            proc = tab.get("process")
            if proc and proc.state() != QProcess.ProcessState.NotRunning:
                proc.terminate()
                proc.waitForFinished(3000)
        super().closeEvent(event)
