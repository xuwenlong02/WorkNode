"""开始工作界面"""

import os

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QComboBox,
    QTextEdit, QLabel, QSplitter,
    QInputDialog, QFileDialog, QMessageBox, QDialog,
    QFormLayout, QLineEdit, QTabWidget, QStackedWidget, QListWidget,
    QListWidgetItem,
)
from PyQt6.QtCore import Qt, pyqtSignal, QProcess

from models.data_models import Project, WorkStep, WorkStatus
from core.project_manager import (
    create_project, load_project, list_projects, clone_project_repo,
)
from config.settings import load_settings

from ui.components.work_tree_widget import WorkTreeWidget
from ui.components.schedule_editor import ScheduleEditor
from ui.components.ai_assistant import AIAssistant


class StartWorkPanel(QWidget):
    """开始工作界面 — 组合 WorkTreeWidget、ScheduleEditor、AIAssistant"""

    ai_output_signal = pyqtSignal(str)
    log_signal = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._project: Project | None = None
        self._ai_session_started: bool = False
        self._cached_projects: list[str] | None = None
        self._cached_workspace: str = ""
        self._setup_ui()

    # ============================================================
    # UI 构建
    # ============================================================

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)

        # ---- 顶部：项目选择 ----
        top_layout = QHBoxLayout()
        top_layout.addWidget(QLabel("项目:"))

        self.project_combo = QComboBox()
        self.project_combo.setMinimumWidth(200)
        self.project_combo.currentTextChanged.connect(self._on_project_selected)
        top_layout.addWidget(self.project_combo)

        refresh_btn = QPushButton("刷新")
        refresh_btn.clicked.connect(self._force_refresh_projects)
        top_layout.addWidget(refresh_btn)

        new_btn = QPushButton("新建项目")
        new_btn.clicked.connect(self._create_project)
        top_layout.addWidget(new_btn)

        self.update_repo_btn = QPushButton("🔄 更新项目")
        self.update_repo_btn.setToolTip("执行 git clone / git pull 更新代码")
        self.update_repo_btn.clicked.connect(self._update_project_repo)
        top_layout.addWidget(self.update_repo_btn)

        top_layout.addStretch()
        layout.addLayout(top_layout)

        # ---- 中间：分割器（左侧树 + 右侧编辑区） ----
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # 左侧：工作树
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.addWidget(QLabel("工作流程"))

        self.work_tree = WorkTreeWidget()
        self.work_tree.step_clicked.connect(self._on_step_clicked)
        left_layout.addWidget(self.work_tree)
        splitter.addWidget(left_widget)

        # 右侧：编辑区 + AI 按钮
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(4, 4, 4, 4)

        self.editor = ScheduleEditor()
        self.editor.saved.connect(self._on_step_saved)
        self.editor.log_message.connect(self.log_signal.emit)
        self.editor.detail_preview.execute_command.connect(
            self._on_preview_execute_command
        )
        # AI 协助按钮嵌入编辑器按钮栏
        self.ai_assistant = AIAssistant()
        self.ai_assistant.ai_output_signal.connect(self.ai_output_signal.emit)
        self.ai_assistant.ai_run_requested.connect(self._run_ai_with_prompt)
        self.editor.add_ai_button(self.ai_assistant)

        right_layout.addWidget(self.editor, 1)

        splitter.addWidget(right_widget)
        splitter.setSizes([300, 500])
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 1)
        layout.addWidget(splitter, 1)

    # ============================================================
    # 项目加载 / 创建
    # ============================================================

    def on_show(self) -> None:
        self._refresh_projects()
        if self.project_combo.count() > 0:
            from PyQt6.QtCore import QTimer
            QTimer.singleShot(0, lambda: self.project_combo.setCurrentIndex(0))

    def _refresh_projects(self) -> None:
        settings = load_settings()
        if (
            self._cached_workspace == settings.workspace_dir
            and self._cached_projects is not None
        ):
            return
        self._cached_workspace = settings.workspace_dir
        projects = list_projects(settings.workspace_dir)
        self._cached_projects = [p for p in projects if p != "WorkBuddy"]
        self.project_combo.clear()
        self.project_combo.addItems(self._cached_projects)

    def _force_refresh_projects(self) -> None:
        """强制刷新项目列表（绕过缓存）"""
        self._cached_workspace = ""
        self._cached_projects = None
        self._refresh_projects()

    def _on_project_selected(self, name: str) -> None:
        if not name:
            return
        settings = load_settings()
        project_dir = os.path.join(settings.workspace_dir, name)

        def on_log(msg: str) -> None:
            self.ai_output_signal.emit(f"[Claude 初始化] {msg}\n")

        self._project = load_project(project_dir, on_log=on_log)
        self._ai_session_started = bool(
            self._project and self._project.session_id
        )  # 项目已有 session_id 表示已初始化过，后续用 --resume
        if self._project:
            self.work_tree.build(self._project.name, self._project.root_step)
            self.log_signal.emit(f"已加载项目: {name}\n")
            self._sync_terminal_cwd(self._project.local_path)

    def _create_project(self) -> None:
        import markdown as md_lib

        dialog = QDialog(self)
        dialog.setWindowTitle("创建新项目")
        dialog.resize(800, 600)
        dialog.setMinimumWidth(700)
        dialog.setMinimumHeight(450)

        layout = QVBoxLayout(dialog)
        layout.setSpacing(12)
        layout.setContentsMargins(16, 16, 16, 16)

        form_layout = QFormLayout()
        form_layout.setSpacing(10)
        name_edit = QLineEdit()
        name_edit.setPlaceholderText("项目英文名称")
        form_layout.addRow("项目名称:", name_edit)
        url_edit = QLineEdit()
        url_edit.setPlaceholderText("Git clone URL (可选)")
        form_layout.addRow("Git URL:", url_edit)
        layout.addLayout(form_layout)

        layout.addWidget(QLabel("工作计划 (schedule.md):"))
        tab_widget = QTabWidget()

        edit_tab = QWidget()
        edit_layout = QVBoxLayout(edit_tab)
        edit_layout.setContentsMargins(4, 4, 4, 4)
        schedule_edit = QTextEdit()
        schedule_edit.setPlaceholderText(
            "# 第一步\nSTATUS: 未开始\n## 子步骤1\nSTATUS: 未开始\n> 注意事项\n工作内容描述\n"
        )
        schedule_edit.setStyleSheet(
            "font-family: Consolas, monospace; font-size: 13px;"
        )
        edit_layout.addWidget(schedule_edit)
        tab_widget.addTab(edit_tab, "📝 编辑")

        preview_tab = QWidget()
        preview_layout = QVBoxLayout(preview_tab)
        preview_layout.setContentsMargins(4, 4, 4, 4)
        preview_browser = QTextEdit()
        preview_browser.setReadOnly(True)
        preview_browser.setStyleSheet(
            "background-color: #fafafa; font-size: 13px;"
        )
        preview_layout.addWidget(preview_browser)
        tab_widget.addTab(preview_tab, "👁 预览")

        def _update_preview():
            raw = schedule_edit.toPlainText()
            if raw.strip():
                html = md_lib.markdown(
                    raw, extensions=["nl2br", "tables", "fenced_code"]
                )
                # 使用 str.replace 转义花括号，避免 f-string 将用户输入中的 {} 误解析
                styled_html = (
                    """<style>
                    body { font-family: "Microsoft YaHei", sans-serif; font-size: 14px; line-height: 1.6; color: #333; }
                    h1 { color: #2c3e50; border-bottom: 2px solid #3498db; padding-bottom: 4px; }
                    h2 { color: #34495e; border-bottom: 1px solid #bdc3c7; padding-bottom: 2px; }
                    h3 { color: #7f8c8d; }
                    code { background: #f0f0f0; padding: 2px 6px; border-radius: 3px; font-family: Consolas, monospace; }
                    pre { background: #f8f9fa; padding: 10px; border-radius: 4px; overflow-x: auto; }
                    blockquote { border-left: 4px solid #3498db; margin: 0; padding-left: 12px; color: #555; }
                    table { border-collapse: collapse; width: 100%; }
                    th, td { border: 1px solid #ddd; padding: 6px; }
                    th { background: #f2f2f2; }
                </style>
                <body>__HTML_PLACEHOLDER__</body>
                """.replace("__HTML_PLACEHOLDER__", html)
                )
                preview_browser.setHtml(styled_html)
            else:
                preview_browser.setPlainText("（空内容，请输入 Markdown 文本）")

        tab_widget.currentChanged.connect(
            lambda idx: _update_preview() if idx == 1 else None
        )
        schedule_edit.textChanged.connect(
            lambda: _update_preview()
            if tab_widget.currentIndex() == 1
            else None
        )
        layout.addWidget(tab_widget, 1)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        ok_btn = QPushButton("💾 创建")
        ok_btn.setStyleSheet("padding: 6px 20px; font-size: 14px;")
        cancel_btn = QPushButton("取消")
        cancel_btn.setStyleSheet("padding: 6px 20px; font-size: 14px;")
        btn_layout.addWidget(ok_btn)
        btn_layout.addWidget(cancel_btn)
        layout.addLayout(btn_layout)

        ok_btn.clicked.connect(dialog.accept)
        cancel_btn.clicked.connect(dialog.reject)

        if dialog.exec() == QDialog.DialogCode.Accepted:
            name = name_edit.text().strip()
            url = url_edit.text().strip()
            schedule_content = schedule_edit.toPlainText().strip()

            if not name or not schedule_content:
                QMessageBox.warning(self, "提示", "项目名称和工作计划不能为空")
                return

            settings = load_settings()
            if not settings.workspace_dir:
                QMessageBox.warning(self, "提示", "请先在设置中配置工作目录")
                return

            def on_log(msg: str) -> None:
                self.ai_output_signal.emit(f"[Claude 初始化] {msg}\n")

            project = create_project(
                name, url, settings.workspace_dir, schedule_content,
                on_log=on_log,
            )
            if project:
                self._project = project
                self._ai_session_started = bool(project.session_id)
                self.work_tree.build(project.name, project.root_step)
                self.log_signal.emit(
                    f"项目 '{name}' 创建成功（仅创建目录，未执行 git clone）\n"
                )
                self._cached_projects = None
                self._cached_workspace = ""
                self._refresh_projects()
                self.project_combo.setCurrentText(name)
            else:
                QMessageBox.warning(self, "提示", "项目创建失败")

    # ============================================================
    # 步骤选择 / 保存
    # ============================================================

    def _on_step_clicked(self, step: WorkStep) -> None:
        """树节点点击"""
        schedule_path = (
            self._project.schedule_path if self._project else ""
        )
        self.editor.set_step(step, schedule_path)

    def _on_step_saved(self) -> None:
        """编辑区保存后同步树"""
        from core.schedule_parser import parse_schedule

        if not self._project:
            return
        new_root = parse_schedule(self._project.schedule_path)
        if new_root:
            self._project.root_step = new_root
            self.work_tree.sync(new_root)

    # ============================================================
    # AI 协助
    # ============================================================

    def _run_ai(self) -> None:
        """从悬浮窗口获取输入并执行 AI（供外部调用）"""
        raw = self.ai_assistant.get_input()
        self._run_ai_with_prompt(raw)

    def _run_ai_with_prompt(self, user_input: str) -> None:
        step = self.editor.current_step
        if not step:
            return
        editor_text = self.editor.editor_text

        started, _ = self.ai_assistant.run(
            user_input=user_input,
            current_step=step,
            editor_text=editor_text,
            project=self._project,
            session_id=self._project.session_id if self._project else None,
            session_started=self._ai_session_started,
            ai_output_handler=self.ai_output_signal.emit,
        )
        if started:
            self._ai_session_started = True

    # ============================================================
    # 项目更新 / 终端同步
    # ============================================================

    def _update_project_repo(self) -> None:
        if not self._project:
            QMessageBox.information(self, "提示", "请先选择一个项目")
            return
        if not self._project.url:
            QMessageBox.information(self, "提示", "该项目没有配置 Git URL，无法更新")
            return

        self.log_signal.emit(f"开始更新项目 '{self._project.name}' ...\n")
        ok = clone_project_repo(
            self._project.local_path, self._project.url
        )
        if ok:
            self.log_signal.emit(f"项目 '{self._project.name}' 更新成功\n")

            def on_log(msg: str) -> None:
                self.ai_output_signal.emit(f"[Claude 初始化] {msg}\n")

            self._project = load_project(
                self._project.local_path, on_log=on_log
            )
            if self._project:
                self._ai_session_started = bool(self._project.session_id)
                self.work_tree.build(
                    self._project.name, self._project.root_step
                )
        else:
            self.log_signal.emit(
                f"项目 '{self._project.name}' 更新失败，请查看日志\n"
            )
            QMessageBox.warning(
                self, "提示",
                "项目更新失败，请检查 Git URL 和网络连接",
            )

    def _sync_terminal_cwd(self, path: str) -> None:
        parent = self.parent()
        while parent and not hasattr(parent, "ps_widget"):
            parent = parent.parent()
        if parent:
            if hasattr(parent, "ps_widget"):
                parent.ps_widget.set_working_directory(path)
            if hasattr(parent, "wsl_widget"):
                parent.wsl_widget.set_working_directory(path)

    def _on_preview_execute_command(
        self, command: str, terminal_type: str
    ) -> None:
        parent = self.parent()
        while parent and not hasattr(parent, "ps_widget"):
            parent = parent.parent()
        if not parent:
            self.log_signal.emit("[错误] 无法找到主窗口终端\n")
            return

        term = terminal_type.lower()
        if term == "wsl":
            dock = getattr(parent, "dock_wsl", None)
            widget = getattr(parent, "wsl_widget", None)
            if dock is not None:
                dock.raise_()
            if widget is not None:
                proc = widget.process
                if proc is not None and proc.state() != QProcess.ProcessState.NotRunning:
                    proc.write((command + "\n").encode("utf-8"))
                else:
                    self.log_signal.emit("[错误] WSL 进程未运行\n")
            else:
                self.log_signal.emit("[错误] WSL 终端组件未找到\n")
        elif term in ("powershell", "ps", "pwsh"):
            dock = getattr(parent, "dock_ps", None)
            widget = getattr(parent, "ps_widget", None)
            if dock is not None:
                dock.raise_()
            if widget is not None:
                proc = widget.process
                if proc is not None and proc.state() != QProcess.ProcessState.NotRunning:
                    proc.write((command + "\n").encode("utf-8"))
                else:
                    self.log_signal.emit("[错误] PowerShell 进程未运行\n")
            else:
                self.log_signal.emit("[错误] PowerShell 终端组件未找到\n")
        else:
            self.log_signal.emit(
                f"[警告] 未知的终端类型: {terminal_type}\n"
            )
