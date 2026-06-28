"""步骤编辑器组件 — 编辑/预览双模式，保存/加载 schedule.md 片段"""

import os
import re

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QComboBox,
    QTextEdit, QLabel, QTabWidget, QDialog, QListWidget,
    QListWidgetItem, QLineEdit, QMessageBox,
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QTextCursor

from models.data_models import WorkStep, WorkStatus
from core.schedule_parser import (
    parse_schedule, normalize_title, find_step_by_title,
)
from config.settings import load_settings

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

        layout.addWidget(self.detail_tabs, 1)

        # 按钮栏
        btn_layout = QHBoxLayout()

        skills_btn = QPushButton("➕ @SKILLS")
        skills_btn.clicked.connect(self._insert_skills)
        btn_layout.addWidget(skills_btn)

        lesson_btn = QPushButton("➕ @LESSON")
        lesson_btn.clicked.connect(self._insert_lessons)
        btn_layout.addWidget(lesson_btn)

        self.status_combo = QComboBox()
        self.status_combo.addItems(["未开始", "正在进行", "已完成", "阻塞"])
        self.status_combo.setToolTip("切换步骤状态")
        self.status_combo.currentTextChanged.connect(self._on_status_changed)
        btn_layout.addWidget(QLabel("@STATUS:"))
        btn_layout.addWidget(self.status_combo)

        btn_layout.addStretch()

        save_btn = QPushButton("💾 保存步骤")
        save_btn.setStyleSheet(
            "background-color: #3498db; color: white; padding: 6px; font-size: 14px;"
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
        self.step_title_label.setText(f"{'#' * step.level} {step.title}")
        self.status_combo.setCurrentText(
            _STATUS_TO_LABEL.get(step.status, "未开始")
        )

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
        """保存编辑框内容到 schedule.md，返回新的 root_step 通过 saved 信号"""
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

        # 构建新内容
        new_lines = file_lines.copy()
        if start_idx >= 0:
            if end_idx == -1:
                end_idx = len(file_lines)
            # 按行拆分替换，避免多行内容被压成一行
            new_content_lines = raw.splitlines(keepends=True)
            if not raw.endswith("\n"):
                new_content_lines[-1] += "\n"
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
        if not self._current_step:
            return
        new_status = _LABEL_TO_STATUS.get(text)
        if new_status is None:
            return
        self._current_step.status = new_status

        raw = self.detail_edit.toPlainText()
        lines = raw.splitlines()
        new_lines = []
        updated = False
        for line in lines:
            if line.strip().upper().startswith("@STATUS"):
                new_lines.append(f"@STATUS {text}")
                updated = True
            else:
                new_lines.append(line)
        if not updated:
            new_lines.append(f"@STATUS {text}")
        self.detail_edit.setPlainText("\n".join(new_lines))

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
        """在文件行列表中定位步骤的起止行号"""
        normalized_target = normalize_title(step.title)
        start_idx = -1
        for i, line in enumerate(lines):
            m = _HEADING_RE.match(line.strip())
            if m and normalize_title(m.group(2)) == normalized_target:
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

    def _insert_skills(self) -> None:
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
        dlg_layout = QVBoxLayout(dialog)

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

    def _insert_lessons(self) -> None:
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
        dialog.resize(400, 350)
        dlg_layout = QVBoxLayout(dialog)

        lw = QListWidget()
        lw.setSelectionMode(QListWidget.SelectionMode.SingleSelection)
        for name, _ in lessons:
            lw.addItem(name)
        lw.setCurrentRow(0)
        dlg_layout.addWidget(lw)

        dlg_layout.addWidget(
            QLabel("变量替换 (可选，格式: key1=value1,key2=value2):")
        )
        params_edit = QLineEdit()
        params_edit.setPlaceholderText("package_name=react-native-ble")
        dlg_layout.addWidget(params_edit)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        ok_btn = QPushButton("确定")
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
