"""步骤编辑器组件 — 编辑/预览双模式，保存/加载 schedule.md 片段"""

import os
import re

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QComboBox,
    QTextEdit, QLabel, QTabWidget, QDialog, QListWidget,
    QListWidgetItem, QLineEdit, QMessageBox, QMenu, QFrame,
    QGridLayout, QScrollArea,
)
from PyQt6.QtCore import Qt, pyqtSignal, QSize
from PyQt6.QtGui import QTextCursor, QFont

from models.data_models import WorkStep, WorkStatus
from core.schedule_parser import (
    parse_schedule, normalize_title, find_step_by_title,
)
from config.settings import load_settings
from core.task_list import parse_task_sections, toggle_task_status_in_text

# 状态映射
_STATUS_TO_LABEL = {
    WorkStatus.NOT_STARTED: "未开始",
    WorkStatus.IN_PROGRESS: "正在进行",
    WorkStatus.COMPLETED: "已完成",
    WorkStatus.BLOCKED: "阻塞",
}
_LABEL_TO_STATUS = {v: k for k, v in _STATUS_TO_LABEL.items()}

_HEADING_RE = re.compile(r"^(#{1,3})\s+(.+)")


class ScheduleEditor(QWidget):
    """步骤详情编辑器：编辑/预览标签页、保存、状态切换、SKILL/LESSON 插入"""

    saved = pyqtSignal()  # 保存后触发，通知外部同步树
    log_message = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_step: WorkStep | None = None
        self._schedule_path: str = ""

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)

        # 步骤标题
        self.step_title_label = QLabel("步骤详情")
        self.step_title_label.setStyleSheet(
            "font-size: 16px; font-weight: bold; color: #2c3e50;"
        )
        layout.addWidget(self.step_title_label)

        # 编辑/预览标签页
        self.detail_tabs = QTabWidget()

        # 编辑页
        edit_widget = QWidget()
        edit_layout = QVBoxLayout(edit_widget)
        edit_layout.setContentsMargins(0, 0, 0, 0)
        self.detail_edit = QTextEdit()
        self.detail_edit.setStyleSheet(
            "font-family: Consolas, monospace; font-size: 13px;"
        )
        edit_layout.addWidget(self.detail_edit)
        self.detail_tabs.addTab(edit_widget, "📝 编辑")

        # 预览页
        from ui.markdown_preview import MarkdownPreview
        preview_widget = QWidget()
        preview_layout = QVBoxLayout(preview_widget)
        preview_layout.setContentsMargins(0, 0, 0, 0)
        self.detail_preview = MarkdownPreview()
        preview_layout.addWidget(self.detail_preview)
        self.detail_tabs.addTab(preview_widget, "👁 预览")

        self.detail_tabs.currentChanged.connect(
            lambda idx: self._refresh_preview() if idx == 1 else None
        )
        self.detail_edit.textChanged.connect(
            lambda: self._refresh_preview()
            if self.detail_tabs.currentIndex() == 1
            else None
        )

        # 连接预览区的保存信号
        self.detail_preview.save_requested.connect(self.save)
        # 连接预览区任务列表勾选切换 → 写回 schedule.md
        self.detail_preview.task_toggle_requested.connect(self._on_task_toggle)

        layout.addWidget(self.detail_tabs, 1)

        # 按钮栏（紧凑图标按钮 + 弹出菜单）
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(4)

        # 状态按钮（带颜色指示）
        self.status_btn = QPushButton("🚦 状态")
        self.status_btn.setToolTip("切换步骤状态")
        self.status_btn.setStyleSheet("padding: 4px 8px;")
        self.status_btn.clicked.connect(self._show_status_menu)
        btn_layout.addWidget(self.status_btn)

        # SKILL 按钮
        skills_btn = QPushButton("🛠️ SKILL")
        skills_btn.setToolTip("添加技能")
        skills_btn.setStyleSheet("padding: 4px 8px;")
        skills_btn.clicked.connect(self._show_skills_menu)
        btn_layout.addWidget(skills_btn)

        # LESSON 按钮
        lesson_btn = QPushButton("📚 LESSON")
        lesson_btn.setToolTip("添加经验")
        lesson_btn.setStyleSheet("padding: 4px 8px;")
        lesson_btn.clicked.connect(self._show_lessons_menu)
        btn_layout.addWidget(lesson_btn)

        btn_layout.addStretch()

        save_btn = QPushButton("💾 保存")
        save_btn.setStyleSheet(
            "background-color: #3498db; color: white; padding: 4px 12px; font-size: 13px;"
        )
        save_btn.clicked.connect(self.save)
        btn_layout.addWidget(save_btn)

        layout.addLayout(btn_layout)

    # ---- 公共接口 ----

    def add_ai_button(self, ai_widget: QWidget) -> None:
        """将 AI 协助按钮插入到保存按钮左侧"""
        # 找到 btn_layout 并插入到最后一个 stretch 之前
        btn_layout = self.layout().itemAt(2).layout()
        if btn_layout:
            # 在倒数第二个位置插入（save_btn 是最后一个，stretch 是倒数第二个）
            count = btn_layout.count()
            btn_layout.insertWidget(count - 1, ai_widget)

    def set_step(self, step: WorkStep, schedule_path: str) -> None:
        """加载步骤并显示其内容"""
        self._current_step = step
        self._schedule_path = schedule_path
        status_label = _STATUS_TO_LABEL.get(step.status, "未开始")
        self.step_title_label.setText(f"{'#' * step.level} {step.title} [{status_label}]")

        self.detail_edit.setPlainText("")
        self.detail_preview.clear()

        if step.level == 0:
            # 根节点：加载整个文件
            if os.path.exists(schedule_path):
                with open(schedule_path, "r", encoding="utf-8") as f:
                    self.detail_edit.setPlainText(f.read())
        else:
            text = self._extract_text_from_file(step)
            self.detail_edit.setPlainText(text)
        self._refresh_preview()

    def save(self) -> None:
        """保存编辑框内容到 schedule.md，返回新的 root_step 通过 saved 信号。

        注意：状态写在标题末尾 [未开始]，编辑器内容和文件内容一致。
        """
        if not self._current_step or not self._schedule_path:
            return

        raw = self.detail_edit.toPlainText()
        if not raw.strip():
            return

        # 根节点（level=0）：直接替换整个文件内容
        if self._current_step.level == 0:
            # 规范化内容：确保文件以换行符结尾
            content = raw.rstrip('\n') + '\n'
            with open(self._schedule_path, "w", encoding="utf-8") as f:
                f.write(content)
            new_root = parse_schedule(self._schedule_path)
            if new_root:
                self._current_step = new_root
            self.log_message.emit("整个文件已保存\n")
            self.saved.emit()
            return

        # 非根节点：定位并替换文件中对应步骤的范围
        # 读取文件
        try:
            with open(self._schedule_path, "r", encoding="utf-8") as f:
                file_lines = f.readlines()
        except Exception:
            file_lines = []

        # 定位当前步骤范围（先用旧标题查找；若失败则用编辑内容中的新标题重试）
        start_idx, end_idx = self._find_heading_range(
            file_lines, self._current_step
        )
        if start_idx == -1:
            # 用户可能修改了标题：从编辑内容提取新标题后再试
            new_title = self._extract_heading_from_raw(raw)
            if new_title:
                temp_step = WorkStep(
                    title=new_title,
                    level=self._current_step.level,
                )
                start_idx, end_idx = self._find_heading_range(
                    file_lines, temp_step
                )

        # 构建新内容：标题末尾追加 [状态]
        new_lines = file_lines.copy()
        if start_idx >= 0:
            if end_idx == -1:
                end_idx = len(file_lines)
            # 按行拆分替换，避免多行内容被压成一行
            new_content_lines = raw.splitlines(keepends=True)
            if not raw.endswith("\n"):
                new_content_lines[-1] += "\n"
            # 标题行末尾追加 [状态]
            status_text = _STATUS_TO_LABEL.get(self._current_step.status, "未开始")
            # 找到标题行（第一行），在末尾追加 [状态]
            if new_content_lines:
                first_line = new_content_lines[0].rstrip('\n')
                # 如果标题末尾已有 [状态]，先移除（使用非捕获组 (?:...)）
                first_line = re.sub(r'\s*\[(?:未开始|正在进行|已完成|阻塞)\]\s*$', '', first_line)
                new_content_lines[0] = f"{first_line} [{status_text}]\n"
            new_lines[start_idx:end_idx] = new_content_lines
        else:
            # 找不到标题行 → 报错，不追加（避免文件内容重复）
            self.log_message.emit(
                f"错误: 在文件中未找到步骤 '{self._current_step.title}'，保存失败\n"
            )
            return

        # 写回文件
        with open(self._schedule_path, "w", encoding="utf-8") as f:
            f.writelines(new_lines)

        # 重新解析，通过 saved 信号传递新 root（避免外部再读文件）
        new_root = parse_schedule(self._schedule_path)
        if new_root:
            # 从编辑内容中提取可能已修改的标题
            new_title = self._extract_heading_from_raw(raw)
            search_title = new_title if new_title else self._current_step.title
            found = find_step_by_title(new_root, search_title)
            if found and found.level == self._current_step.level:
                self._current_step = found

        self.log_message.emit(f"步骤 '{self._current_step.title}' 已保存\n")
        self.saved.emit()

    @property
    def current_step(self) -> WorkStep | None:
        return self._current_step

    @property
    def editor_text(self) -> str:
        return self.detail_edit.toPlainText()

    # ---- 内部 ----

    def _on_status_changed(self, text: str) -> None:
        """状态下拉框变化时的回调（保留用于兼容）"""
        self._set_status(text)

    def _extract_heading_from_raw(self, raw: str) -> str | None:
        """从编辑内容中提取第一条标题的文本，用于检测用户是否修改了标题"""
        for line in raw.splitlines():
            m = _HEADING_RE.match(line.strip())
            if m:
                return m.group(2).strip()
        return None

    def _find_heading_range(
        self, lines: list[str], step: WorkStep
    ) -> tuple[int, int]:
        """在文件行列表中定位步骤的起止行号（支持标题末尾 [状态]）"""
        normalized_target = normalize_title(step.title)
        start_idx = -1
        for i, line in enumerate(lines):
            m = _HEADING_RE.match(line.strip())
            if m:
                # 去除标题末尾的 [状态] 再比较
                raw_title = m.group(2)
                title_without_status = re.sub(r'\s*\[(未开始|正在进行|已完成|阻塞)\]\s*$', '', raw_title)
                if normalize_title(title_without_status) == normalized_target:
                    start_idx = i
                    break

        if start_idx == -1:
            return -1, -1

        end_idx = len(lines)
        for j in range(start_idx + 1, len(lines)):
            m = _HEADING_RE.match(lines[j].strip())
            if m and 1 <= len(m.group(1)) <= step.level:
                end_idx = j
                break

        return start_idx, end_idx

    def _extract_text_from_file(self, step: WorkStep) -> str:
        if not self._schedule_path or not os.path.exists(self._schedule_path):
            return ""

        with open(self._schedule_path, "r", encoding="utf-8") as f:
            lines = f.readlines()

        start, end = self._find_heading_range(lines, step)
        if start == -1:
            return ""
        return "".join(lines[start:end]).rstrip("\n")

    def _refresh_preview(self) -> None:
        raw = self.detail_edit.toPlainText()
        if raw.strip():
            self.detail_preview.set_markdown(raw)
        else:
            self.detail_preview.clear()

    def _on_task_toggle(self, title: str, status: str) -> None:
        """预览区任务状态下拉框选择：把新状态写回任务列表项并持久化。

        status 为下拉框直选的目标状态（pending/in_progress/ai_done/done/
        blocked，见 core.task_list.STATUS_ALL）。预览**不整页重渲**——
        set_markdown 会重建文档把滚动位置打回顶部，用户每次切换都得重新
        翻回该任务；这里阻断 textChanged 触发的 _refresh_preview，改为
        update_task_item_status 就地修补 DOM。
        """
        if not title:
            return
        raw = self.detail_edit.toPlainText()
        updated = toggle_task_status_in_text(raw, title, status)
        if updated == raw:
            # 状态本就一致，或 DOM 与编辑文本不一致（未命中同名任务）：
            # 把下拉框复位回该任务在文本中的实际状态，避免显示失真
            current = self._find_task_status(raw, title)
            if current and current != status:
                self.detail_preview.update_task_item_status(title, current)
            return
        # 更新编辑器文本但不触发 textChanged（其处理链会整页重渲预览）
        self.detail_edit.blockSignals(True)
        self.detail_edit.setPlainText(updated)
        self.detail_edit.blockSignals(False)
        # 预览就地更新（保持滚动位置），并同步 buffer 供后续全量重渲
        self.detail_preview.update_task_item_status(
            title, status, updated_markdown=updated
        )
        self.save()

    def _find_task_status(self, raw: str, title: str) -> str | None:
        """查找编辑文本中同名任务的当前状态（找不到返回 None）。"""
        norm = title.strip()
        for task in parse_task_sections(raw):
            if task.title == norm:
                return task.status
        return None

    def _show_status_menu(self) -> None:
        """弹出状态选择菜单"""
        menu = QMenu(self)
        menu.setStyleSheet("""
            QMenu {
                border: 1px solid #ddd;
                border-radius: 4px;
                padding: 4px;
                background: white;
            }
            QMenu::item {
                padding: 6px 20px;
                border-radius: 3px;
            }
            QMenu::item:selected {
                background-color: #e3f2fd;
                color: #1565c0;
            }
        """)
        statuses = [
            ("未开始", "⚪"),
            ("正在进行", "🔵"),
            ("已完成", "🟢"),
            ("阻塞", "🔴"),
        ]
        for label, icon in statuses:
            action = menu.addAction(f"{icon} {label}")
            action.triggered.connect(lambda checked, l=label: self._set_status(l))
        menu.exec(self.status_btn.mapToGlobal(self.status_btn.rect().bottomLeft()))

    def _set_status(self, status_text: str) -> None:
        """设置步骤状态：更新标题、更新编辑器中的标题行、触发保存同步树"""
        if not self._current_step:
            return
        new_status = _LABEL_TO_STATUS.get(status_text)
        if new_status is None:
            return
        self._current_step.status = new_status

        # 更新标题标签显示 [状态]
        title = self._current_step.title
        level = self._current_step.level
        self.step_title_label.setText(f"{'#' * level} {title} [{status_text}]")

        # 更新编辑器中的标题行（第一行），追加 [状态]
        raw = self.detail_edit.toPlainText()
        lines = raw.splitlines()
        if lines:
            first_line = lines[0]
            # 如果标题末尾已有 [状态]，先移除（使用非捕获组 (?:...) 包裹所有状态选项）
            first_line = re.sub(r'\s*\[(?:未开始|正在进行|已完成|阻塞)\]\s*$', '', first_line)
            lines[0] = f"{first_line} [{status_text}]"
            self.detail_edit.setPlainText("\n".join(lines))

        # 触发保存以更新 schedule.md 和树图标
        self.save()

    def _show_skills_menu(self) -> None:
        """弹出 SKILL 选择菜单"""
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
        dialog.setFixedSize(320, 280)
        dialog.setStyleSheet("""
            QDialog {
                background: #f8f9fa;
            }
            QListWidget {
                border: 1px solid #e0e0e0;
                border-radius: 4px;
                background: white;
                outline: none;
            }
            QListWidget::item {
                padding: 6px 10px;
                border-bottom: 1px solid #f0f0f0;
            }
            QListWidget::item:selected {
                background-color: #e3f2fd;
                color: #1565c0;
            }
            QPushButton {
                padding: 5px 16px;
                border-radius: 4px;
                border: 1px solid #ddd;
                background: white;
            }
            QPushButton:hover {
                background: #f0f0f0;
            }
            QPushButton#primary {
                background: #3498db;
                color: white;
                border: none;
            }
            QPushButton#primary:hover {
                background: #2980b9;
            }
        """)
        dlg_layout = QVBoxLayout(dialog)
        dlg_layout.setContentsMargins(12, 12, 12, 12)
        dlg_layout.setSpacing(8)

        lw = QListWidget()
        lw.setSelectionMode(QListWidget.SelectionMode.MultiSelection)
        for s in skills:
            item = QListWidgetItem(s.name)
            item.setData(Qt.ItemDataRole.UserRole, s.name)
            lw.addItem(item)
        dlg_layout.addWidget(lw)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        ok_btn = QPushButton("确定")
        ok_btn.setObjectName("primary")
        cancel_btn = QPushButton("取消")
        btn_row.addWidget(ok_btn)
        btn_row.addWidget(cancel_btn)
        dlg_layout.addLayout(btn_row)

        ok_btn.clicked.connect(dialog.accept)
        cancel_btn.clicked.connect(dialog.reject)

        if dialog.exec() == QDialog.DialogCode.Accepted:
            selected = [
                item.data(Qt.ItemDataRole.UserRole)
                for item in lw.selectedItems()
            ]
            for name in selected:
                self._insert_at_cursor(f"@SKILLS {name}\n")

    def _show_lessons_menu(self) -> None:
        """弹出 LESSON 选择菜单"""
        settings = load_settings()
        lesson_dir = settings.lesson_path
        if not lesson_dir:
            QMessageBox.information(self, "提示", "请先在设置中配置经验路径")
            return

        lessons: list[tuple[str, str]] = []
        if os.path.isdir(lesson_dir):
            for f in sorted(os.listdir(lesson_dir)):
                if f.endswith(".md"):
                    lessons.append((f[:-3], f))

        if not lessons:
            QMessageBox.information(self, "提示", "经验路径下未找到 .md 文件")
            return

        dialog = QDialog(self)
        dialog.setWindowTitle("选择 LESSON")
        dialog.setFixedSize(320, 340)
        dialog.setStyleSheet("""
            QDialog {
                background: #f8f9fa;
            }
            QListWidget {
                border: 1px solid #e0e0e0;
                border-radius: 4px;
                background: white;
                outline: none;
            }
            QListWidget::item {
                padding: 6px 10px;
                border-bottom: 1px solid #f0f0f0;
            }
            QListWidget::item:selected {
                background-color: #e3f2fd;
                color: #1565c0;
            }
            QLineEdit {
                padding: 6px 10px;
                border: 1px solid #ddd;
                border-radius: 4px;
                background: white;
            }
            QPushButton {
                padding: 5px 16px;
                border-radius: 4px;
                border: 1px solid #ddd;
                background: white;
            }
            QPushButton:hover {
                background: #f0f0f0;
            }
            QPushButton#primary {
                background: #3498db;
                color: white;
                border: none;
            }
            QPushButton#primary:hover {
                background: #2980b9;
            }
        """)
        dlg_layout = QVBoxLayout(dialog)
        dlg_layout.setContentsMargins(12, 12, 12, 12)
        dlg_layout.setSpacing(8)

        lw = QListWidget()
        lw.setSelectionMode(QListWidget.SelectionMode.SingleSelection)
        for name, _ in lessons:
            lw.addItem(name)
        lw.setCurrentRow(0)
        dlg_layout.addWidget(lw)

        dlg_layout.addWidget(
            QLabel("变量替换 (可选):")
        )
        params_edit = QLineEdit()
        params_edit.setPlaceholderText("key1=value1,key2=value2")
        dlg_layout.addWidget(params_edit)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        ok_btn = QPushButton("确定")
        ok_btn.setObjectName("primary")
        cancel_btn = QPushButton("取消")
        btn_row.addWidget(ok_btn)
        btn_row.addWidget(cancel_btn)
        dlg_layout.addLayout(btn_row)

        ok_btn.clicked.connect(dialog.accept)
        cancel_btn.clicked.connect(dialog.reject)

        if dialog.exec() == QDialog.DialogCode.Accepted:
            row = lw.currentRow()
            if row >= 0:
                name = lessons[row][0]
                params = params_edit.text().strip()
                if params:
                    text = f"@LESSON {name}({params})\n"
                else:
                    text = f"@LESSON {name}\n"
                self._insert_at_cursor(text)

    def _insert_at_cursor(self, text: str) -> None:
        cursor = self.detail_edit.textCursor()
        cursor.select(QTextCursor.SelectionType.LineUnderCursor)
        current_line = cursor.selectedText()

        if current_line.strip():
            cursor.movePosition(QTextCursor.MoveOperation.EndOfLine)
            cursor.insertText("\n" + text)
        else:
            cursor.insertText(text)
        self.detail_edit.setTextCursor(cursor)
