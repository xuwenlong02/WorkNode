"""开始工作界面"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QComboBox,
    QTreeWidget, QTreeWidgetItem, QTextEdit, QLabel, QSplitter,
    QGroupBox, QInputDialog, QFileDialog, QMessageBox, QDialog,
    QFormLayout, QLineEdit, QTabWidget, QStackedWidget, QListWidget,
    QListWidgetItem,
)
from PyQt6.QtCore import Qt, pyqtSignal

from models.data_models import Project, WorkStep, WorkStatus
from core.project_manager import create_project, load_project, list_projects, clone_project_repo
from core.schedule_parser import (
    update_step_status, add_comment, add_output_file,
    get_step_content_text, save_schedule, find_step_by_title,
)
from core.ai_module import run_claude
from core.skill_manager import scan_skills_from_path, scan_lessons
from config.settings import load_settings


class StartWorkPanel(QWidget):
    """开始工作界面"""

    ai_output_signal = pyqtSignal(str)
    log_signal = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._project: Project | None = None
        self._current_step: WorkStep | None = None
        self._cached_projects: list[str] | None = None
        self._cached_workspace: str = ""
        self._ai_session_started: bool = False  # 标记当前项目是否已在本界面启动过 AI 会话
        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)

        # 顶部：项目选择
        top_layout = QHBoxLayout()
        top_layout.addWidget(QLabel("项目:"))

        self.project_combo = QComboBox()
        self.project_combo.setMinimumWidth(200)
        self.project_combo.currentTextChanged.connect(self._on_project_selected)
        top_layout.addWidget(self.project_combo)

        refresh_btn = QPushButton("刷新")
        refresh_btn.clicked.connect(self._refresh_projects)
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

        # 中间：分割器（左侧工作树 + 右侧详情）
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # 左侧：工作树
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.addWidget(QLabel("工作流程"))

        self.tree = QTreeWidget()
        self.tree.setHeaderLabel("步骤")
        self.tree.itemClicked.connect(self._on_step_clicked)
        left_layout.addWidget(self.tree)
        splitter.addWidget(left_widget)

        # 右侧：步骤详情（编辑/预览双模式）
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(4, 4, 4, 4)

        # 步骤标题 + 状态
        self.step_title_label = QLabel("步骤详情")
        self.step_title_label.setStyleSheet("font-size: 16px; font-weight: bold; color: #2c3e50;")
        right_layout.addWidget(self.step_title_label)

        # 编辑/预览 标签页
        self.detail_tabs = QTabWidget()

        # 编辑页
        edit_widget = QWidget()
        edit_layout = QVBoxLayout(edit_widget)
        edit_layout.setContentsMargins(0, 0, 0, 0)
        self.detail_edit = QTextEdit()
        self.detail_edit.setStyleSheet("font-family: Consolas, monospace; font-size: 13px;")
        edit_layout.addWidget(self.detail_edit)
        self.detail_tabs.addTab(edit_widget, "📝 编辑")

        # 预览页
        preview_widget = QWidget()
        preview_layout = QVBoxLayout(preview_widget)
        preview_layout.setContentsMargins(0, 0, 0, 0)
        self.detail_preview = QTextEdit()
        self.detail_preview.setReadOnly(True)
        self.detail_preview.setStyleSheet("background-color: #fafafa; font-size: 14px;")
        preview_layout.addWidget(self.detail_preview)
        self.detail_tabs.addTab(preview_widget, "👁 预览")

        # 切换标签页时更新预览
        self.detail_tabs.currentChanged.connect(lambda idx: self._update_detail_preview() if idx == 1 else None)
        self.detail_edit.textChanged.connect(lambda: self._update_detail_preview() if self.detail_tabs.currentIndex() == 1 else None)

        right_layout.addWidget(self.detail_tabs, 1)

        # 快捷插入按钮 + 保存按钮 + STATUS 切换（同一行，靠右对齐）
        bottom_btn_layout = QHBoxLayout()
        skills_btn = QPushButton("➕ @SKILLS")
        skills_btn.clicked.connect(self._insert_skills)
        bottom_btn_layout.addWidget(skills_btn)
        lesson_btn = QPushButton("➕ @LESSON")
        lesson_btn.clicked.connect(self._insert_lessons)
        bottom_btn_layout.addWidget(lesson_btn)

        # @STATUS 状态切换下拉框
        self.status_combo = QComboBox()
        self.status_combo.addItems(["未开始", "正在进行", "已完成", "阻塞"])
        self.status_combo.setToolTip("切换步骤状态")
        self.status_combo.currentTextChanged.connect(self._on_status_changed)
        bottom_btn_layout.addWidget(QLabel("@STATUS:"))
        bottom_btn_layout.addWidget(self.status_combo)

        bottom_btn_layout.addStretch()

        save_btn = QPushButton("💾 保存步骤")
        save_btn.setStyleSheet("background-color: #3498db; color: white; padding: 6px; font-size: 14px;")
        save_btn.clicked.connect(self._save_step_detail)
        bottom_btn_layout.addWidget(save_btn)
        right_layout.addLayout(bottom_btn_layout)

        # AI 协助（精简版）
        ai_group = QGroupBox("AI 协助")
        ai_layout = QVBoxLayout(ai_group)
        ai_layout.setContentsMargins(8, 8, 8, 8)
        ai_layout.setSpacing(4)
        self.ai_prompt = QTextEdit()
        self.ai_prompt.setMaximumHeight(60)
        self.ai_prompt.setPlaceholderText("输入 AI 提示...")
        ai_layout.addWidget(self.ai_prompt)
        ai_btn_layout = QHBoxLayout()
        ai_exec_btn = QPushButton("AI 协助完成")
        ai_exec_btn.clicked.connect(self._run_ai)
        ai_btn_layout.addWidget(ai_exec_btn)
        ai_btn_layout.addStretch()
        ai_layout.addLayout(ai_btn_layout)
        right_layout.addWidget(ai_group)

        splitter.addWidget(right_widget)

        splitter.setSizes([300, 500])
        layout.addWidget(splitter)

    def on_show(self) -> None:
        """界面显示时调用"""
        self._refresh_projects()
        # 加载上次项目（延迟执行，避免阻塞UI首次渲染）
        if self.project_combo.count() > 0:
            from PyQt6.QtCore import QTimer
            QTimer.singleShot(0, lambda: self.project_combo.setCurrentIndex(0))

    def _refresh_projects(self) -> None:
        """刷新项目列表（带缓存，避免重复扫描）"""
        settings = load_settings()
        # 如果工作目录没变且已有缓存，直接返回
        if self._cached_workspace == settings.workspace_dir and self._cached_projects is not None:
            return
        self._cached_workspace = settings.workspace_dir
        self._cached_projects = list_projects(settings.workspace_dir)
        self.project_combo.clear()
        self.project_combo.addItems(self._cached_projects)

    def _on_project_selected(self, name: str) -> None:
        """选择项目"""
        if not name:
            return
        settings = load_settings()
        import os
        project_dir = os.path.join(settings.workspace_dir, name)
        self._project = load_project(project_dir)
        self._ai_session_started = False  # 切换项目时重置 AI 会话标记
        if self._project:
            self._build_tree()
            self.log_signal.emit(f"已加载项目: {name}\n")

    def _build_tree(self) -> None:
        """构建工作树"""
        self.tree.clear()
        if not self._project or not self._project.root_step:
            return

        root_item = QTreeWidgetItem(self.tree, [self._project.name])
        root_item.setData(0, Qt.ItemDataRole.UserRole, self._project.root_step)
        self._add_tree_children(root_item, self._project.root_step)
        self.tree.expandAll()

    def _add_tree_children(self, parent_item: QTreeWidgetItem, step: WorkStep) -> None:
        """递归添加树节点"""
        for child in step.children:
            item = QTreeWidgetItem(parent_item, [child.title])
            item.setData(0, Qt.ItemDataRole.UserRole, child)
            # 设置状态图标
            self._set_item_status(item, child.status)
            self._add_tree_children(item, child)

    def _set_item_status(self, item: QTreeWidgetItem, status: WorkStatus) -> None:
        """设置树节点的状态图标"""
        icons = {
            WorkStatus.NOT_STARTED: "⚪",
            WorkStatus.IN_PROGRESS: "🔵",
            WorkStatus.COMPLETED: "✅",
            WorkStatus.BLOCKED: "❌",
        }
        item.setText(0, f"{icons[status]} {item.data(0, Qt.ItemDataRole.UserRole).title}")

    def _on_step_clicked(self, item: QTreeWidgetItem, column: int) -> None:
        """点击工作流节点：显示对应层级的内容"""
        step = item.data(0, Qt.ItemDataRole.UserRole)
        if not step:
            return
        self._current_step = step
        self.step_title_label.setText(f"{'#' * step.level} {step.title}")
        # 同步更新状态下拉框
        status_map = {
            WorkStatus.NOT_STARTED: "未开始",
            WorkStatus.IN_PROGRESS: "正在进行",
            WorkStatus.COMPLETED: "已完成",
            WorkStatus.BLOCKED: "阻塞",
        }
        self.status_combo.setCurrentText(status_map.get(step.status, "未开始"))
        self._load_step_detail()

    def _on_status_changed(self, text: str) -> None:
        """当状态下拉框切换时，在编辑框末尾更新或插入 @STATUS 行"""
        if not self._current_step:
            return
        status_map = {
            "未开始": WorkStatus.NOT_STARTED,
            "正在进行": WorkStatus.IN_PROGRESS,
            "已完成": WorkStatus.COMPLETED,
            "阻塞": WorkStatus.BLOCKED,
        }
        new_status = status_map.get(text)
        if new_status is None:
            return
        self._current_step.status = new_status
        # 更新树节点显示
        for i in range(self.tree.topLevelItemCount()):
            item = self.tree.topLevelItem(i)
            if self._update_item_status_recursive(item, self._current_step.title, new_status):
                break
        # 在编辑框中更新 @STATUS 行（保持元数据在末尾）
        raw = self.detail_edit.toPlainText()
        lines = raw.splitlines()
        new_lines = []
        status_updated = False
        for line in lines:
            stripped = line.strip()
            if stripped.upper().startswith("@STATUS"):
                new_lines.append(f"@STATUS {text}")
                status_updated = True
            else:
                new_lines.append(line)
        if not status_updated:
            # @STATUS 不存在时，在末尾追加
            new_lines.append(f"@STATUS {text}")
        self.detail_edit.setPlainText("\n".join(new_lines))

    def _update_item_status_recursive(self, item: QTreeWidgetItem, title: str, status: WorkStatus) -> bool:
        """递归更新树节点状态"""
        step = item.data(0, Qt.ItemDataRole.UserRole)
        if step and step.title == title:
            step.status = status
            self._set_item_status(item, status)
            return True
        for i in range(item.childCount()):
            if self._update_item_status_recursive(item.child(i), title, status):
                return True
        return False

    def _load_step_detail(self) -> None:
        """加载当前步骤的详情到编辑框"""
        if not self._current_step:
            return

        # 如果是根节点（level == 0，项目根），显示整个文件内容
        if self._current_step.level == 0:
            text = self._build_whole_project_text(self._current_step)
            self.detail_edit.setPlainText(text)
            self._update_detail_preview()
            return

        # 构建单个步骤的文本：标题 + 评论 + 内容 + 末尾元数据
        lines: list[str] = []
        lines.append(f"{'#' * self._current_step.level} {self._current_step.title}")
        if self._current_step.comments:
            lines.append("")
            for c in self._current_step.comments:
                lines.append(f"> {c}")
        if self._current_step.content:
            lines.append("")
            for content_line in self._current_step.content:
                lines.append(content_line)
        # 元数据统一放在末尾
        lines.append(f"@STATUS {self._current_step.status.value}")
        if self._current_step.skills:
            for s in self._current_step.skills:
                lines.append(f"@SKILLS {s}")
        if self._current_step.lessons:
            for lesson in self._current_step.lessons:
                lines.append(f"@LESSON {lesson}")
        if self._current_step.output_files:
            for f in self._current_step.output_files:
                lines.append(f"@OUTPUT {f}")

        text = "\n".join(lines)
        self.detail_edit.setPlainText(text)

        # 同步更新预览
        self._update_detail_preview()

    def _build_whole_project_text(self, root_step: WorkStep) -> str:
        """构建整个项目的文本（用于根节点显示）"""
        lines: list[str] = []

        def _build_step_text(step: WorkStep) -> None:
            if step.level > 0:
                lines.append(f"{'#' * step.level} {step.title}")
            if step.comments:
                for c in step.comments:
                    lines.append(f"> {c}")
            if step.content:
                for content_line in step.content:
                    lines.append(content_line)
            lines.append(f"@STATUS {step.status.value}")
            if step.skills:
                for s in step.skills:
                    lines.append(f"@SKILLS {s}")
            if step.lessons:
                for lesson in step.lessons:
                    lines.append(f"@LESSON {lesson}")
            if step.output_files:
                for f in step.output_files:
                    lines.append(f"@OUTPUT {f}")
            lines.append("")  # 空行分隔
            for child in step.children:
                _build_step_text(child)

        for child in root_step.children:
            _build_step_text(child)
        return "\n".join(lines)

    def _update_detail_preview(self) -> None:
        """更新步骤详情的预览页"""
        import markdown as md_lib
        raw = self.detail_edit.toPlainText()
        if raw.strip():
            html = md_lib.markdown(raw, extensions=["nl2br", "tables", "fenced_code"])
            styled_html = f"""
            <style>
                body {{ font-family: "Microsoft YaHei", sans-serif; font-size: 14px; line-height: 1.6; color: #333; }}
                h1 {{ color: #2c3e50; border-bottom: 2px solid #3498db; padding-bottom: 4px; }}
                h2 {{ color: #34495e; border-bottom: 1px solid #bdc3c7; padding-bottom: 2px; }}
                h3 {{ color: #7f8c8d; }}
                code {{ background: #f0f0f0; padding: 2px 6px; border-radius: 3px; font-family: Consolas, monospace; }}
                pre {{ background: #f8f9fa; padding: 10px; border-radius: 4px; overflow-x: auto; }}
                blockquote {{ border-left: 4px solid #3498db; margin: 0; padding-left: 12px; color: #555; }}
                table {{ border-collapse: collapse; width: 100%; }}
                th, td {{ border: 1px solid #ddd; padding: 6px; }}
                th {{ background: #f2f2f2; }}
            </style>
            <body>{html}</body>
            """
            self.detail_preview.setHtml(styled_html)
        else:
            self.detail_preview.setPlainText("（空内容）")

    def _save_step_detail(self) -> None:
        """保存编辑框内容到 schedule.md，解析 @STATUS 和 @comment 指令"""
        if not self._current_step or not self._project:
            return

        raw = self.detail_edit.toPlainText().strip()
        if not raw:
            return

        lines = raw.splitlines()
        new_comments: list[str] = []
        new_content: list[str] = []
        new_outputs: list[str] = []
        new_skills: list[str] = []
        new_lessons: list[str] = []
        new_status: WorkStatus | None = None

        for line in lines:
            stripped = line.strip()
            # 跳过标题行和旧 STATUS: 行（这些由结构控制）
            if stripped.startswith("#") or stripped.startswith("STATUS:"):
                continue
            # 解析 @STATUS 指令
            if stripped.upper().startswith("@STATUS"):
                parts = stripped.split(None, 1)
                if len(parts) >= 2:
                    status_str = parts[1].strip()
                    status_map = {
                        "未开始": WorkStatus.NOT_STARTED,
                        "正在进行": WorkStatus.IN_PROGRESS,
                        "已完成": WorkStatus.COMPLETED,
                        "阻塞": WorkStatus.BLOCKED,
                    }
                    # 支持英文缩写
                    en_map = {
                        "not_started": WorkStatus.NOT_STARTED,
                        "in_progress": WorkStatus.IN_PROGRESS,
                        "completed": WorkStatus.COMPLETED,
                        "blocked": WorkStatus.BLOCKED,
                        "done": WorkStatus.COMPLETED,
                        "complete": WorkStatus.COMPLETED,
                    }
                    if status_str in status_map:
                        new_status = status_map[status_str]
                    elif status_str.lower() in en_map:
                        new_status = en_map[status_str.lower()]
                continue
            # 解析 @SKILLS 指令
            if stripped.upper().startswith("@SKILLS"):
                skills_str = stripped[7:].strip()
                if skills_str:
                    for s in skills_str.split(","):
                        s = s.strip()
                        if s and s not in new_skills:
                            new_skills.append(s)
                continue
            # 解析 @LESSON 指令
            if stripped.upper().startswith("@LESSON"):
                lesson_str = stripped[7:].strip()
                if lesson_str:
                    new_lessons.append(lesson_str)
                continue
            # 解析 @OUTPUT 指令
            if stripped.upper().startswith("@OUTPUT"):
                output_str = stripped[7:].strip()
                if output_str:
                    new_outputs.append(output_str)
                continue
            # 解析 > 评论（传统格式）
            if stripped.startswith("> "):
                new_comments.append(stripped[2:])
                continue
            # 普通内容行
            new_content.append(line)

        # 更新步骤数据
        self._current_step.content = new_content
        self._current_step.comments = new_comments
        self._current_step.output_files = new_outputs
        self._current_step.skills = new_skills
        self._current_step.lessons = new_lessons
        if new_status is not None:
            self._current_step.status = new_status
            update_step_status(self._project.root_step, self._current_step.title, new_status)

        # 保存到文件
        save_schedule(self._project.schedule_path, self._project.root_step)
        self._build_tree()
        self._load_step_detail()
        self.log_signal.emit(f"步骤 '{self._current_step.title}' 已保存\n")

    def _insert_skills(self) -> None:
        """弹出技能选择对话框，在末尾插入 @SKILLS"""
        settings = load_settings()
        skill_dir = settings.skill_path
        if not skill_dir:
            QMessageBox.information(self, "提示", "请先在设置中配置 SKILL 路径")
            return

        from core.skill_manager import scan_skills_from_path
        skills = scan_skills_from_path(skill_dir)
        if not skills:
            QMessageBox.information(self, "提示", "SKILL 路径下未找到技能子目录")
            return

        dialog = QDialog(self)
        dialog.setWindowTitle("选择 SKILL")
        dialog.resize(400, 300)
        layout = QVBoxLayout(dialog)

        list_widget = QListWidget()
        list_widget.setSelectionMode(QListWidget.SelectionMode.MultiSelection)
        for s in skills:
            item = QListWidgetItem(s.name)
            item.setData(Qt.ItemDataRole.UserRole, s.name)
            list_widget.addItem(item)
        layout.addWidget(list_widget)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        ok_btn = QPushButton("确定")
        cancel_btn = QPushButton("取消")
        btn_layout.addWidget(ok_btn)
        btn_layout.addWidget(cancel_btn)
        layout.addLayout(btn_layout)

        ok_btn.clicked.connect(dialog.accept)
        cancel_btn.clicked.connect(dialog.reject)

        if dialog.exec() == QDialog.DialogCode.Accepted:
            selected = [item.data(Qt.ItemDataRole.UserRole) for item in list_widget.selectedItems()]
            if selected:
                cursor = self.detail_edit.textCursor()
                cursor.movePosition(cursor.MoveOperation.End)
                for name in selected:
                    cursor.insertText(f"@SKILLS {name}\n")
                self.detail_edit.setTextCursor(cursor)

    def _insert_lessons(self) -> None:
        """弹出经验选择对话框，在末尾插入 @LESSON"""
        settings = load_settings()
        lesson_dir = settings.lesson_path
        if not lesson_dir:
            QMessageBox.information(self, "提示", "请先在设置中配置经验路径")
            return

        from core.skill_manager import scan_lessons
        lessons = scan_lessons(lesson_dir)
        if not lessons:
            QMessageBox.information(self, "提示", "经验路径下未找到 .md 文件")
            return

        dialog = QDialog(self)
        dialog.setWindowTitle("选择经验教训")
        dialog.resize(400, 300)
        layout = QVBoxLayout(dialog)

        list_widget = QListWidget()
        list_widget.setSelectionMode(QListWidget.SelectionMode.SingleSelection)
        for lesson in lessons:
            list_widget.addItem(lesson)
        layout.addWidget(list_widget)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        ok_btn = QPushButton("确定")
        cancel_btn = QPushButton("取消")
        btn_layout.addWidget(ok_btn)
        btn_layout.addWidget(cancel_btn)
        layout.addLayout(btn_layout)

        ok_btn.clicked.connect(dialog.accept)
        cancel_btn.clicked.connect(dialog.reject)

        if dialog.exec() == QDialog.DialogCode.Accepted:
            selected = list_widget.currentItem()
            if selected:
                cursor = self.detail_edit.textCursor()
                cursor.movePosition(cursor.MoveOperation.End)
                cursor.insertText(f"@LESSON {selected.text()}\n")
                self.detail_edit.setTextCursor(cursor)

    def _run_ai(self) -> None:
        """运行 AI 协助，根据选择的层级构建不同的提示"""
        if not self._current_step:
            return

        # 根据层级构建提示
        step = self._current_step
        if step.level == 0:
            # 项目根节点：处理整个项目
            scope_text = self._build_whole_project_text(step)
            scope_title = "整个项目"
        else:
            # 单个步骤：仅处理当前步骤
            scope_text = get_step_content_text(step)
            scope_title = step.title

        prompt = self.ai_prompt.toPlainText().strip()
        if not prompt:
            if step.level == 0:
                prompt = f"请协助完成以下项目:\n{scope_text}"
            else:
                prompt = f"请协助完成以下工作步骤:\n{scope_title}\n{scope_text}"
        else:
            # 用户自定义 prompt，追加当前范围上下文
            if step.level == 0:
                prompt += f"\n\n【项目上下文】\n{scope_text}"
            else:
                prompt += f"\n\n【步骤上下文】\n{scope_title}\n{scope_text}"

        # 追加知识库上下文
        settings = load_settings()
        if settings.knowledge_path and os.path.isdir(settings.knowledge_path):
            knowledge_files = []
            for root, _, files in os.walk(settings.knowledge_path):
                for fname in files:
                    if fname.endswith(".md"):
                        knowledge_files.append(os.path.join(root, fname))
            if knowledge_files:
                prompt += (
                    "\n\n【知识库参考】以下是你可优先参考的知识库文件路径，"
                    "如果不确定答案，请优先从这些文档中查找，尤其是鸿蒙相关接口文档:\n"
                )
                for kf in knowledge_files[:20]:  # 最多列 20 个
                    prompt += f"- {kf}\n"

        self.ai_output_signal.emit(f"\n=== AI 开始处理: {scope_title} ===\n")
        self.log_signal.emit(f"启动 AI 协助: {scope_title}\n")

        def on_output(text: str) -> None:
            self.ai_output_signal.emit(text)

        def on_error(text: str) -> None:
            self.ai_output_signal.emit(f"[错误] {text}")

        def on_finished(code: int) -> None:
            self.ai_output_signal.emit(f"\n=== AI 完成 (退出码: {code}) ===\n")

        # 使用项目的 session_id 保持 AI 会话上下文
        session_id = self._project.session_id if self._project else None
        # 首次调用使用 --session-id 建立会话，后续使用 --resume 恢复会话
        resume = self._ai_session_started and bool(session_id)
        run_claude(
            prompt,
            session_id=session_id,
            resume=resume,
            on_output=on_output,
            on_error=on_error,
            on_finished=on_finished,
        )
        self._ai_session_started = True  # 标记该项目的 AI 会话已启动

    def _update_project_repo(self) -> None:
        """为当前项目执行 git clone / git pull"""
        if not self._project:
            QMessageBox.information(self, "提示", "请先选择一个项目")
            return

        if not self._project.url:
            QMessageBox.information(self, "提示", "该项目没有配置 Git URL，无法更新")
            return

        self.log_signal.emit(f"开始更新项目 '{self._project.name}' ...\n")
        ok = clone_project_repo(self._project.local_path, self._project.url)
        if ok:
            self.log_signal.emit(f"项目 '{self._project.name}' 更新成功\n")
            # 重新加载项目以刷新工作树
            self._project = load_project(self._project.local_path)
            if self._project:
                self._build_tree()
        else:
            self.log_signal.emit(f"项目 '{self._project.name}' 更新失败，请查看日志\n")
            QMessageBox.warning(self, "提示", "项目更新失败，请检查 Git URL 和网络连接")

    def _create_project(self) -> None:
        """创建新项目 - 支持编辑/预览 Markdown"""
        import markdown as md_lib

        dialog = QDialog(self)
        dialog.setWindowTitle("创建新项目")
        dialog.resize(800, 600)
        dialog.setMinimumWidth(700)
        dialog.setMinimumHeight(450)

        main_layout = QVBoxLayout(dialog)
        main_layout.setSpacing(12)
        main_layout.setContentsMargins(16, 16, 16, 16)

        # ---- 基本信息 ----
        form_layout = QFormLayout()
        form_layout.setSpacing(10)

        name_edit = QLineEdit()
        name_edit.setPlaceholderText("项目英文名称")
        form_layout.addRow("项目名称:", name_edit)

        url_edit = QLineEdit()
        url_edit.setPlaceholderText("Git clone URL (可选)")
        form_layout.addRow("Git URL:", url_edit)

        main_layout.addLayout(form_layout)

        # ---- 工作计划标签页（编辑 / 预览） ----
        main_layout.addWidget(QLabel("工作计划 (schedule.md):"))

        tab_widget = QTabWidget()

        # 编辑页
        edit_tab = QWidget()
        edit_layout = QVBoxLayout(edit_tab)
        edit_layout.setContentsMargins(4, 4, 4, 4)
        schedule_edit = QTextEdit()
        schedule_edit.setPlaceholderText(
            "# 第一步\nSTATUS: 未开始\n## 子步骤1\nSTATUS: 未开始\n> 注意事项\n工作内容描述\n"
        )
        schedule_edit.setStyleSheet("font-family: Consolas, monospace; font-size: 13px;")
        edit_layout.addWidget(schedule_edit)
        tab_widget.addTab(edit_tab, "📝 编辑")

        # 预览页
        preview_tab = QWidget()
        preview_layout = QVBoxLayout(preview_tab)
        preview_layout.setContentsMargins(4, 4, 4, 4)
        preview_browser = QTextEdit()
        preview_browser.setReadOnly(True)
        preview_browser.setStyleSheet("background-color: #fafafa; font-size: 13px;")
        preview_layout.addWidget(preview_browser)
        tab_widget.addTab(preview_tab, "👁 预览")

        # 切换标签页时更新预览
        def _update_preview():
            raw = schedule_edit.toPlainText()
            if raw.strip():
                html = md_lib.markdown(raw, extensions=["nl2br", "tables", "fenced_code"])
                styled_html = f"""
                <style>
                    body {{ font-family: "Microsoft YaHei", sans-serif; font-size: 14px; line-height: 1.6; color: #333; }}
                    h1 {{ color: #2c3e50; border-bottom: 2px solid #3498db; padding-bottom: 4px; }}
                    h2 {{ color: #34495e; border-bottom: 1px solid #bdc3c7; padding-bottom: 2px; }}
                    h3 {{ color: #7f8c8d; }}
                    code {{ background: #f0f0f0; padding: 2px 6px; border-radius: 3px; font-family: Consolas, monospace; }}
                    pre {{ background: #f8f9fa; padding: 10px; border-radius: 4px; overflow-x: auto; }}
                    blockquote {{ border-left: 4px solid #3498db; margin: 0; padding-left: 12px; color: #555; }}
                    table {{ border-collapse: collapse; width: 100%; }}
                    th, td {{ border: 1px solid #ddd; padding: 6px; }}
                    th {{ background: #f2f2f2; }}
                </style>
                <body>{html}</body>
                """
                preview_browser.setHtml(styled_html)
            else:
                preview_browser.setPlainText("（空内容，请输入 Markdown 文本）")

        tab_widget.currentChanged.connect(lambda idx: _update_preview() if idx == 1 else None)
        # 编辑时实时更新预览（可选：如果性能允许）
        schedule_edit.textChanged.connect(lambda: _update_preview() if tab_widget.currentIndex() == 1 else None)

        main_layout.addWidget(tab_widget, 1)

        # ---- 按钮 ----
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        ok_btn = QPushButton("💾 创建")
        ok_btn.setStyleSheet("padding: 6px 20px; font-size: 14px;")
        cancel_btn = QPushButton("取消")
        cancel_btn.setStyleSheet("padding: 6px 20px; font-size: 14px;")
        btn_layout.addWidget(ok_btn)
        btn_layout.addWidget(cancel_btn)
        main_layout.addLayout(btn_layout)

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

            project = create_project(name, url, settings.workspace_dir, schedule_content)
            if project:
                self._project = project
                self._build_tree()
                self.log_signal.emit(f"项目 '{name}' 创建成功（仅创建目录，未执行 git clone）\n")
                # 新建项目后清空缓存，强制重新扫描
                self._cached_projects = None
                self._cached_workspace = ""
                self._refresh_projects()
                self.project_combo.setCurrentText(name)
            else:
                QMessageBox.warning(self, "提示", "项目创建失败")
