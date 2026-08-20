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
from utils.helpers import to_posix_path
from core.task_list import (
    parse_task_sections,
    render_tasks_for_ai,
    strip_task_sections,
)


class StartWorkPanel(QWidget):
    """开始工作界面 — 组合 WorkTreeWidget、ScheduleEditor、AIAssistant"""

    ai_output_signal = pyqtSignal(str)
    log_signal = pyqtSignal(str)
    project_loaded = pyqtSignal(str)  # 参数为 project_dir，项目切换时发出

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

        self.update_repo_btn = QPushButton("🔄 扫描项目")
        self.update_repo_btn.setToolTip("执行 /init 扫描项目代码并更新 CLAUDE.md")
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
        self.ai_assistant.session_manage_requested.connect(self._on_session_manage_requested)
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

        # 先发出项目切换信号（切换 AI 输出文件），再 load_project，
        # 避免 load 期间的 [Claude 初始化] 消息写进旧项目文件
        self.project_loaded.emit(project_dir)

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
            # 同步设置代码编辑器项目路径
            self._sync_editor_project_path(self._project.local_path)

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
        # 设置 MarkdownPreview 的项目路径，用于解析相对路径
        if self._project and self._project.local_path:
            self.editor.detail_preview.set_project_path(self._project.local_path)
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

    def _run_ai_with_prompt(self, user_input: str, permission_mode: str = "acceptEdits") -> None:
        """执行 AI 协助：构建提示词并调用 main_window.run_ai"""
        print(f"[DEBUG] StartWorkPanel._run_ai_with_prompt: {user_input[:50]}...")

        # 解析命令
        clean_prompt, extra_args = self._parse_ai_command(user_input)

        # 定义不需要选择步骤的命令集合
        _NO_STEP_REQUIRED_COMMANDS = {"init", "compact", "model", "clear", "help", "cost", "memory"}
        is_no_step_cmd = bool(extra_args and extra_args.keys() & _NO_STEP_REQUIRED_COMMANDS)

        # 「使用任务」选择框（悬浮窗口）：取消勾选时仅使用输入内容作为提示词
        use_task = self.ai_assistant.use_task()
        # 「包含任务列表」选择框：独立于「使用任务」，控制任务列表章节的注入
        use_task_list = self.ai_assistant.use_task_list()

        # 任务列表位于步骤内容中，任一开关打开时都需要读取步骤内容
        step = self.editor.current_step if (use_task or use_task_list) else None
        if not step and not is_no_step_cmd and use_task:
            self.ai_output_signal.emit("[提示] 请先在左侧工作树中选择一个步骤，再执行 AI\n")
            return
        editor_text = self.editor.editor_text if (use_task or use_task_list) else ""

        # 处理特殊命令
        if extra_args.get("help"):
            self.ai_output_signal.emit(self._get_ai_help_text())
            self.ai_assistant.clear_input()
            return

        if extra_args.get("clear"):
            self.ai_output_signal.emit("\n=== AI 输出已清空 ===\n\n")
            self.ai_assistant.clear_input()
            return

        if extra_args.get("model") and not clean_prompt and not editor_text:
            self.ai_output_signal.emit(f"\n=== 已切换模型: {extra_args['model']} ===\n")
            return

        # 构建提示词
        if not use_task:
            scope_title = "用户请求"
        elif step:
            scope_title = "整个项目" if step.level == 0 else step.title
        else:
            scope_title = "整个项目"
        full_prompt = self._build_ai_prompt(
            clean_prompt,
            editor_text,
            scope_title,
            extra_args,
            use_task=use_task,
            use_task_list=use_task_list,
        )

        # 构建 add_dirs
        add_dirs = self._build_ai_add_dirs()

        self.ai_assistant.clear_input()
        self.ai_output_signal.emit(f"\n{'='*60}\n")
        self.ai_output_signal.emit("【发送给 AI 的完整提示词】\n\n")
        self.ai_output_signal.emit(full_prompt)
        self.ai_output_signal.emit(f"\n{'='*60}\n\n")
        self.ai_output_signal.emit(f"=== AI 开始处理: {scope_title} ===\n")

        # 获取 MainWindow 实例（通过父级链查找，避免 activeWindow() 返回悬浮窗口）
        main_window = self._get_main_window()
        if main_window is None:
            self.ai_output_signal.emit("[错误] 无法获取 MainWindow 实例\n")
            return

        # 设置 AI 运行状态
        self.ai_assistant.set_running(True)

        def _on_result(result: str) -> None:
            """AI 完成回调"""
            self.ai_assistant.set_running(False)
            self._ai_session_started = True
            # 保存 AI 结果到文件
            self._save_ai_result(result, step.title if step else "AI结果")

        # 构建 system_prompt（项目信息、资源路径、约束等）
        system_prompt = self._build_system_prompt(
            extra_args, use_task=use_task, use_task_list=use_task_list
        )

        # 会话续接：用项目的 session_id，首次用 --session-id 指定，后续用 --resume 延续
        project_session_id = self._project.session_id if self._project else ""
        resume = self._ai_session_started and bool(project_session_id)

        def _on_session_id(new_sid: str) -> None:
            """Claude 返回的 session_id，回写到项目并持久化"""
            if new_sid and self._project and self._project.session_id != new_sid:
                self._project.session_id = new_sid
                self._persist_session_id(new_sid)

        # 使用悬浮窗口选择的权限模式
        extra = self._build_extra_args(extra_args)
        extra["permission_mode"] = permission_mode

        # 调用 main_window.run_ai
        # 注意：init 参数需要显式传入，因为 _build_extra_args 不再返回 init 键
        # （init 键会导致 ClaudeAgentOptions 抛出 TypeError）
        main_window.run_ai(
            user_prompt=full_prompt,
            system_prompt=system_prompt,
            cwd=self._project.local_path if self._project else None,
            add_dirs=add_dirs,
            on_result=_on_result,
            session_id=project_session_id or None,
            resume=resume,
            on_session_id=_on_session_id,
            init=extra_args.get("init", False),
            **extra,
        )

    def _get_main_window(self):
        """通过父级链查找 MainWindow 实例"""
        parent = self.parent()
        while parent is not None:
            if hasattr(parent, 'run_ai'):
                return parent
            parent = parent.parent()
        return None

    def _persist_session_id(self, session_id: str) -> None:
        """将 session_id 写回项目的 .workbuddy/session_id.txt（跨进程重启续接）"""
        if not self._project or not self._project.local_path or not session_id:
            return
        try:
            session_file = os.path.join(
                self._project.local_path, ".workbuddy", "session_id.txt"
            )
            with open(session_file, "w", encoding="utf-8") as f:
                f.write(session_id)
        except Exception as e:
            print(f"[DEBUG] 持久化 session_id 失败: {e}")

    def _on_session_manage_requested(self) -> None:
        """打开会话管理对话框"""
        if not self._project or not self._project.local_path:
            from PyQt6.QtWidgets import QMessageBox
            QMessageBox.warning(self, "提示", "请先选择一个项目")
            return

        from ui.components.session_manager_dialog import SessionManagerDialog

        dialog = SessionManagerDialog(
            project_path=self._project.local_path,
            current_session_id=self._project.session_id if self._project else "",
            parent=self,
        )

        def on_session_selected(sid: str) -> None:
            """用户选择并保存了新的会话"""
            if self._project:
                self._project.session_id = sid
                self._ai_session_started = True
                self.ai_output_signal.emit(f"\n✅ 已切换会话: {sid[:8]}...\n")

        dialog.session_selected.connect(on_session_selected)
        dialog.exec()

    def _parse_ai_command(self, text: str) -> tuple[str, dict]:
        """解析 AI / 命令，返回 (clean_prompt, extra_args)"""
        _SLASH_COMMANDS = {
            "/init": "init",
            "/compact": "compact",
            "/clear": "clear",
            "/cost": "cost",
            "/memory": "memory",
            "/help": "help",
            "/model": "model",
        }
        lines = text.splitlines()
        extra_args: dict = {}
        clean_lines: list[str] = []

        for line in lines:
            stripped = line.strip()
            if stripped.startswith("/"):
                parts = stripped.split(None, 1)
                cmd = parts[0].lower()
                arg = parts[1] if len(parts) > 1 else ""

                if cmd == "/model":
                    extra_args["model"] = arg or "sonnet"
                elif cmd in _SLASH_COMMANDS:
                    extra_args[_SLASH_COMMANDS[cmd]] = True
                else:
                    clean_lines.append(line)
            else:
                clean_lines.append(line)

        return "\n".join(clean_lines), extra_args

    def _get_ai_help_text(self) -> str:
        """获取 AI 帮助文本"""
        return (
            "\n=== AI 命令帮助 ===\n"
            "/init       - 重新扫描项目，生成 CLAUDE.md\n"
            "/model <名>  - 切换模型 (sonnet/opus/haiku)\n"
            "/compact    - 压缩对话历史以节省上下文\n"
            "/clear      - 清空当前 AI 输出\n"
            "/cost       - 查看当前会话 token 用量\n"
            "/memory     - 编辑项目 CLAUDE.md\n"
            "/help       - 显示此帮助\n"
            "Shift+Enter 换行，Enter 执行\n"
            "========================\n\n"
        )

    def _build_ai_prompt(
        self,
        clean_prompt: str,
        editor_text: str,
        scope_title: str,
        extra_args: dict,
        use_task: bool = True,
        use_task_list: bool = True,
    ) -> str:
        """构建 AI 用户提示词。

        use_task=True：工作步骤内容为核心任务，用户输入为辅助要求；
        use_task=False：仅使用用户输入内容作为提示词。
        use_task_list=True：注入任务列表章节（未解决=本次目标，已解决=仅背景参考），
        且步骤内容中剥离任务章节避免重复。
        """
        settings = load_settings()

        # 任务列表章节（独立于步骤内容注入）
        tasks_section = ""
        if use_task_list and editor_text:
            tasks = parse_task_sections(editor_text)
            if tasks:
                tasks_section = render_tasks_for_ai(tasks)

        prompt_parts = []

        if not use_task:
            # 不使用任务：仅以用户输入作为完整请求（任务列表仍可独立注入）
            prompt_parts.append("## 用户请求")
            if clean_prompt:
                prompt_parts.append(clean_prompt)
            else:
                prompt_parts.append("（无输入内容）")
            if tasks_section:
                prompt_parts.append("\n" + tasks_section)
            prompt_parts.append(
                "\n请基于上述请求直接开展工作，不要编造，不知道的或觉得无法实现的，"
                "请如实告知原因和缺少什么。修改代码要符合目标代码规范。"
            )
            return "\n".join(prompt_parts)

        # 1. 当前工作步骤内容作为核心任务（放在最前，明确是要执行的工作）
        prompt_parts.append(f"## 当前任务步骤：{scope_title}")
        if editor_text:
            processed = self._process_step_content(
                editor_text, settings, skip_task_sections=use_task_list
            )
            prompt_parts.append("以下是当前步骤的具体工作内容，请按此内容执行：")
            prompt_parts.append("```")
            prompt_parts.append(processed)
            prompt_parts.append("```")
        else:
            prompt_parts.append("（当前步骤无详细工作内容）")

        # 2. 任务列表（未解决=本次重点分析/解决目标，已解决=仅背景参考）
        if tasks_section:
            prompt_parts.append("\n" + tasks_section)

        # 3. 用户输入作为针对该任务的补充要求
        prompt_parts.append(f"\n## 针对上述任务的补充要求")
        if clean_prompt:
            prompt_parts.append(clean_prompt)
        else:
            prompt_parts.append(
                "请分析上述工作内容，提供详细的实现方案、代码或文档。"
                "如果有代码需要修改，请给出完整的修改说明和代码片段。"
            )

        prompt_parts.append(
            "\n请严格基于上方【当前任务步骤】的内容开展工作，结合补充要求执行，"
            "不要编造，不知道的或觉得无法实现的，请如实告知原因和缺少什么。修改代码要符合目标代码规范。"
        )
        return "\n".join(prompt_parts)

    def _build_system_prompt(
        self, extra_args: dict, use_task: bool = True, use_task_list: bool = True
    ) -> str:
        """构建 AI 系统提示词（项目信息、资源路径、约束等）"""
        settings = load_settings()

        prompt_parts = []
        # 1. 项目信息
        if self._project:
            prompt_parts.append("--- 项目信息 ---")
            prompt_parts.append(f"项目名称: {self._project.name}")
            prompt_parts.append(f"项目路径: {self._project.local_path}")
            if self._project.url:
                prompt_parts.append(f"Git URL: {self._project.url}")

        # 2. 知识库（鸿蒙文档等）：明确告诉 AI 遇到不懂的去这里查
        prompt_parts.append("\n--- 知识库（优先查询） ---")
        kp = getattr(settings, "knowledge_path", "")
        if kp and os.path.isdir(kp):
            prompt_parts.append(f"知识库路径: {to_posix_path(kp)}")
            prompt_parts.append(
                "当遇到鸿蒙接口、API、组件用法等不确定的内容时，"
                "请优先用 Grep/Glob 在上述知识库路径下检索查询，再作答。"
            )
            prompt_parts.append(
                "技能库路径: " + (to_posix_path(getattr(settings, "skill_path", "")) or "（未配置）")
                + "  经验库路径: " + (to_posix_path(getattr(settings, "lesson_path", "")) or "（未配置）")
            )
        else:
            prompt_parts.append("（未配置知识库）")

        # 3. 约束：禁止漫游项目代码，但知识库/技能库/经验库可查
        if not extra_args.get("init"):
            prompt_parts.append("\n--- 行为约束 ---")
            if use_task:
                prompt_parts.append("⚠️ 当前工作步骤内容已在用户提示词中提供，直接基于该内容分析。")
            prompt_parts.append("⚠️ 禁止读取 .workbuddy/schedule.md 文件。")
            prompt_parts.append("⚠️ 不要漫游、扫描、遍历【项目源码目录】（不要 ls/find 项目代码、不要 glob 项目文件结构）。")
            prompt_parts.append("⚠️ 仅当用户明确要求修改某文件、或步骤内容指明具体文件路径时，才读取该源码文件。")
            prompt_parts.append("✅ 上述知识库/技能库/经验库目录可以用 Grep/Glob 检索查询（这是允许的）。")
            if use_task:
                prompt_parts.append("⚠️ 不要分析整个项目计划，只关注当前工作步骤的内容。")
            if use_task_list:
                prompt_parts.append(
                    "⚠️ 任务列表中的**已解决任务仅作背景参考，不要重复解决**；"
                    "**未解决任务**是本次需要重点分析/解决的目标。"
                )
            prompt_parts.append(
                "\n--- 用户交互 ---\n"
                "当遇到需要用户确认、在多个方案间做选择、或缺少关键信息时，"
                "调用 `mcp__workbuddy__AskUserQuestion` 工具向用户提问（提供 2-4 个互斥选项）。"
                "调用后会暂停等待，用户在界面作答后结果会返回给你，再继续执行。"
                "不要因为信息不足就停止，优先通过提问消除歧义。"
            )

        return "\n".join(prompt_parts)

    def _build_ai_add_dirs(self) -> list[str]:
        """构建 AI add_dirs（知识库、技能库、经验库）"""
        settings = load_settings()
        add_dirs: list[str] = []
        for path_attr in ("knowledge_path", "skill_path", "lesson_path"):
            p = getattr(settings, path_attr, "")
            if p and os.path.isdir(p):
                add_dirs.append(p)
        return add_dirs

    def _build_extra_args(self, extra_args: dict) -> dict:
        """构建额外参数（支持 init, compact, model, strict 等）"""
        result: dict = {}
        if extra_args.get("model"):
            result["model"] = extra_args["model"]
        if extra_args.get("init"):
            # init 模式：允许探索类工具（扫描项目生成 CLAUDE.md）
            result["strict"] = False
        else:
            # 非 init：任务内容已在 prompt 提供，禁用探索类工具，避免到处乱翻
            result["strict"] = True
        if extra_args.get("compact"):
            result["compact"] = True
        return result

    def _save_ai_result(self, result: str, step_title: str) -> None:
        """保存 AI 执行结果到 .workbuddy/results/ 目录"""
        import datetime
        import random

        if not self._project or not self._project.local_path:
            return

        # 创建 results 目录
        results_dir = os.path.join(self._project.local_path, ".workbuddy", "results")
        os.makedirs(results_dir, exist_ok=True)

        # 生成文件名：时间_随机数.md
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        random_num = random.randint(1000, 9999)
        filename = f"{timestamp}_{random_num}.md"
        filepath = os.path.join(results_dir, filename)

        # 写入结果
        try:
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(f"# AI 执行结果\n\n")
                f.write(f"**步骤**: {step_title}\n\n")
                f.write(f"**时间**: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
                f.write("---\n\n")
                f.write(result)

            # 在当前步骤下添加 @OUTPUT（使用相对路径）
            # rel_path = os.path.relpath(filepath, self._project.local_path)
            # self._add_output_to_step(rel_path)

            self.ai_output_signal.emit(f"\n[结果已保存] {filepath}\n")
        except Exception as e:
            self.ai_output_signal.emit(f"\n[错误] 保存结果失败: {e}\n")

    def _add_output_to_step(self, filepath: str) -> None:
        """在当前步骤的编辑器中添加 @OUTPUT 标记"""
        if not self.editor.current_step or self.editor.current_step.level == 0:
            return

        # 获取当前编辑器内容
        current_text = self.editor.editor_text
        if not current_text:
            return

        # 检查是否已经存在该 @OUTPUT
        if f"@OUTPUT {filepath}" in current_text:
            return

        # 在文件末尾添加 @OUTPUT（放在元数据区域，工作内容之后）
        new_text = current_text.rstrip() + f"\n@OUTPUT {filepath}\n"
        self.editor.detail_edit.setPlainText(new_text)
        # 自动保存
        self.editor.save()

    def _process_step_content(
        self, text: str, settings, skip_task_sections: bool = False
    ) -> str:
        """处理 @SKILLS / @OUTPUT 等标记，为 AI 构建上下文

        skip_task_sections=True：先剥离 `#### 📋 任务列表` 章节
        （任务列表由 _build_ai_prompt 单独结构化注入，避免重复）。
        """
        if skip_task_sections:
            text = strip_task_sections(text)
        lines = text.splitlines()
        result: list[str] = []
        output_files: list[str] = []

        for line in lines:
            stripped = line.strip()

            if stripped.upper().startswith("@SKILLS"):
                skills_str = stripped[7:].strip()
                skill_path = getattr(settings, "skill_path", "")
                if skills_str and skill_path:
                    entries = []
                    for s in skills_str.split(","):
                        s = s.strip()
                        if s:
                            entries.append(f"{s}: {to_posix_path(os.path.join(skill_path, s, 'SKILL.md'))}")
                    if entries:
                        result.append("相关技能：")
                        result.extend(f"  {e}" for e in entries)
                continue

            if stripped.upper().startswith("@OUTPUT"):
                name = stripped[7:].strip()
                if name:
                    output_files.append(name)
                continue

            if stripped.startswith("@"):
                continue

            result.append(line)

        # if output_files and self._project and self._project.local_path:
        #     result.append("\n请将输出结果保存到以下文件：")
        #     for name in output_files:
        #         result.append(f"  {os.path.join(self._project.local_path, '.workbuddy', f'results/{name}')}")

        return "\n".join(result)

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

        self.log_signal.emit(f"开始扫描项目 '{self._project.name}' ...\n")
        ok = clone_project_repo(
            self._project.local_path, self._project.url
        )
        if ok:
            self.log_signal.emit(f"项目 '{self._project.name}' 扫描完成\n")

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
                f"项目 '{self._project.name}' 扫描失败，请查看日志\n"
            )
            QMessageBox.warning(
                self, "提示",
                "项目更新失败，请检查 Git URL 和网络连接",
            )

    def _sync_terminal_cwd(self, path: str) -> None:
        """同步所有终端的工作目录（通过 MainWindow 统一路由）。"""
        mw = self._find_main_window()
        if mw and hasattr(mw, "sync_all_terminals_cwd"):
            mw.sync_all_terminals_cwd(path)

    def _sync_editor_project_path(self, path: str) -> None:
        """同步代码编辑器项目路径"""
        parent = self.parent()
        while parent and not hasattr(parent, "editor_panel"):
            parent = parent.parent()
        if parent and hasattr(parent, "editor_panel"):
            parent.set_editor_project_path(path)

    def _find_main_window(self):
        """查找 MainWindow 父窗口。"""
        parent = self.parent()
        while parent and not hasattr(parent, "route_command_to_terminal"):
            parent = parent.parent()
        return parent

    def _on_preview_execute_command(
        self, command: str, terminal_type: str
    ) -> None:
        """处理 Markdown 预览中代码块的执行请求（通过 MainWindow 统一路由）。"""
        mw = self._find_main_window()
        if mw is None:
            self.log_signal.emit("[错误] 无法找到主窗口\n")
            return

        project_path = self._project.local_path if self._project else ""
        step_title = self.editor.current_step.title if self.editor.current_step else ""

        if not mw.route_command_to_terminal(command, terminal_type, project_path, step_title):
            self.log_signal.emit(f"[警告] 未知的终端类型: {terminal_type}\n")

    def _on_command_finished(self, command: str, filepath: str) -> None:
        """处理命令执行完成事件。

        保存路径已在执行命令的终端窗口显示（由 TerminalWidget 负责），
        这里无需再重复输出。
        """
        if not filepath:
            return
