"""项目选择页：「开始工作」Tab 页的第一个固定标签。

多项目并行（勿回退）：每项目一个 Tab（StartWorkPanel + ProjectWorkspace），
本页是第 0 个固定标签，负责列出/新建/打开项目；点击项目由 MainWindow
open_project 打开（或切换到）对应项目的 Tab。原开始工作面板顶部的项目
下拉框/刷新/新建逻辑迁移至此（项目不再随面板切换，面板构造即绑定项目）。
"""

import markdown as md_lib
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QDialog, QFormLayout, QHBoxLayout, QLabel, QLineEdit, QListWidget,
    QListWidgetItem, QMessageBox, QPushButton, QTabWidget, QTextEdit,
    QVBoxLayout, QWidget,
)

from config.settings import load_settings
from core.project_manager import create_project, list_projects


class ProjectPickerPage(QWidget):
    """项目选择页（固定第 0 个 Tab，不可关闭）。"""

    # 请求打开项目（参数为项目名，不含路径）。MainWindow 据此创建/切换 Tab
    open_project_requested = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        # ---- 顶部标题 + 工具栏（主题 QSS 统一，不硬编码颜色）----
        title = QLabel("📁 选择一个项目开始工作")
        title.setObjectName("pickerTitle")
        layout.addWidget(title)

        hint = QLabel("点开一个项目会自动创建独立标签页，可并行处理多个项目")
        hint.setObjectName("mutedText")
        layout.addWidget(hint)

        top_layout = QHBoxLayout()
        top_layout.setContentsMargins(0, 4, 0, 4)
        top_layout.addStretch()

        refresh_btn = QPushButton("🔄 刷新")
        refresh_btn.setToolTip("重新扫描工作区目录下的项目")
        refresh_btn.clicked.connect(self.refresh)
        top_layout.addWidget(refresh_btn)

        new_btn = QPushButton("➕ 新建项目")
        new_btn.setToolTip("创建一个新项目并打开其标签页")
        new_btn.clicked.connect(self._create_project)
        top_layout.addWidget(new_btn)

        layout.addLayout(top_layout)
        layout.addSpacing(4)

        # ---- 项目列表（双击 / 打开按钮；主题 QSS 的 #projectList 提供配色）----
        self.project_list = QListWidget()
        self.project_list.setObjectName("projectList")
        self.project_list.setFont(self._list_font())
        self.project_list.itemDoubleClicked.connect(self._emit_open)
        layout.addWidget(self.project_list, 1)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        open_btn = QPushButton("📂 打开所选项目")
        open_btn.setObjectName("primaryBtn")
        open_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        open_btn.clicked.connect(self._emit_open)
        btn_layout.addWidget(open_btn)
        layout.addLayout(btn_layout)

    @staticmethod
    def _list_font():
        return QFont("Microsoft YaHei", 11)

    # ------------------------------------------------------------------
    # 列表刷新 / 打开
    # ------------------------------------------------------------------
    def on_show(self) -> None:
        """进入「开始工作」页时刷新项目列表。"""
        self.refresh()

    def refresh(self) -> None:
        """重新扫描工作区目录填充项目列表。"""
        settings = load_settings()
        projects = [p for p in list_projects(settings.workspace_dir) if p != "WorkBuddy"]
        current = self._selected_name()
        self.project_list.clear()
        for name in projects:
            item = QListWidgetItem(f"📁 {name}")
            item.setData(Qt.ItemDataRole.UserRole, name)
            self.project_list.addItem(item)
        # 保持原选中（项目列表没变时）
        if current in projects:
            self._select_name(current)

    def _selected_name(self) -> str:
        item = self.project_list.currentItem()
        return item.data(Qt.ItemDataRole.UserRole) if item else ""

    def first_project(self) -> str:
        """列表中的第一个项目名（启动时自动打开用；空列表返回 ""）。"""
        if self.project_list.count() == 0:
            return ""
        return self.project_list.item(0).data(Qt.ItemDataRole.UserRole) or ""

    def _select_name(self, name: str) -> None:
        for i in range(self.project_list.count()):
            if self.project_list.item(i).data(Qt.ItemDataRole.UserRole) == name:
                self.project_list.setCurrentRow(i)
                return

    def _emit_open(self, *args) -> None:
        name = self._selected_name()
        if name:
            self.open_project_requested.emit(name)

    # ------------------------------------------------------------------
    # 新建项目（自原开始工作面板迁移；创建成功后刷新并请求打开新 Tab）
    # ------------------------------------------------------------------
    def _create_project(self) -> None:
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
        preview_browser.setStyleSheet("font-size: 13px;")  # 背景交给全局主题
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

        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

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
            self.refresh()
            self.open_project_requested.emit(name)  # 新项目直接开 Tab
        else:
            QMessageBox.warning(self, "提示", "项目创建失败")
