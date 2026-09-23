"""工作产出界面 - 按项目显示 PR 信息和产出概览

功能：
1. 顶部项目选择下拉框，列出工作目录下所有项目
2. 选择项目后，左侧显示 PR 列表，右侧显示项目产出概览（MarkdownPreview）
3. 产出概览从 schedule.md 提取：只保留一级标题、二级标题和 @OUTPUT 行
4. PR 信息支持复制（单元格 / 整行 / PR 地址）
"""

import os
import webbrowser
from typing import Optional

from PyQt6.QtCore import Qt, pyqtSignal, QAbstractTableModel, QModelIndex
from PyQt6.QtGui import QColor, QFont, QKeySequence, QShortcut
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QComboBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMenu,
    QMessageBox,
    QPushButton,
    QSplitter,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from config.settings import load_settings
from core.integrations.gitcode_api import list_merge_requests
from core.project.project_manager import list_projects
from core.project.schedule_parser import PRInfo, extract_prs_from_schedule, extract_outputs_from_schedule
from ui.markdown_preview import MarkdownPreview
from ui.pr_review_panel import PRReviewPanel
from utils.async_worker import AsyncWorker


# ---------------------------------------------------------------------------
# 表格模型（高效，避免逐格 setItem）
# ---------------------------------------------------------------------------
class _PRTableModel(QAbstractTableModel):
    """PR 表格数据模型"""

    # 列定义: (标题, 属性名, 宽度提示)
    COLUMNS = [
        ("PR 编号", "number", 80),
        ("标题", "title", 350),
        ("作者", "author", 100),
        ("状态", "state", 80),
        ("创建时间", "created_at", 100),
        ("合入时间", "merged_at", 100),
        ("PR 链接", "url", 250),
    ]

    # 状态颜色
    _STATE_COLORS = {
        "opened": QColor("#27ae60"),
        "merged": QColor("#8e44ad"),
        "closed": QColor("#e74c3c"),
    }

    def __init__(self, parent=None):
        super().__init__(parent)
        self._prs: list[PRInfo] = []

    def set_prs(self, prs: list[PRInfo]) -> None:
        """批量设置 PR 数据"""
        self.beginResetModel()
        self._prs = list(prs)
        self.endResetModel()

    def get_pr(self, row: int) -> Optional[PRInfo]:
        """获取指定行的 PR 数据"""
        if 0 <= row < len(self._prs):
            return self._prs[row]
        return None

    # ---- QAbstractTableModel 接口 ----

    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:
        return len(self._prs)

    def columnCount(self, parent: QModelIndex = QModelIndex()) -> int:
        return len(self.COLUMNS)

    def headerData(self, section: int, orientation: Qt.Orientation, role: int = Qt.ItemDataRole.DisplayRole):
        if orientation == Qt.Orientation.Horizontal and role == Qt.ItemDataRole.DisplayRole:
            return self.COLUMNS[section][0]
        return None

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None

        row, col = index.row(), index.column()
        if row >= len(self._prs):
            return None

        pr = self._prs[row]

        if role == Qt.ItemDataRole.DisplayRole:
            return self._display_data(pr, col)

        if role == Qt.ItemDataRole.ForegroundRole:
            if col == 3 and pr.state:
                return self._STATE_COLORS.get(pr.state, QColor("#7f8c8d"))
            return None

        if role == Qt.ItemDataRole.FontRole:
            if col == 6:
                return QFont("Consolas", 9)
            return None

        if role == Qt.ItemDataRole.ToolTipRole:
            if col == 1 and pr.title:
                return pr.title
            if col == 6 and pr.url:
                return pr.url
            return None

        return None

    def _display_data(self, pr: PRInfo, col: int) -> str:
        """获取指定列的显示文本"""
        if not pr.is_gitcode:
            if col == 1:
                return pr.raw_line
            return "-"

        if col == 0:
            return f"#{pr.number}" if pr.number else "-"
        elif col == 1:
            return pr.title or "加载中..."
        elif col == 2:
            return pr.author or "-"
        elif col == 3:
            if pr.error:
                return "错误"
            return pr.state or "-"
        elif col == 4:
            return pr.created_at[:10] if pr.created_at else "-"
        elif col == 5:
            return pr.merged_at[:10] if pr.merged_at else "-"
        elif col == 6:
            return pr.url or "-"
        return "-"


class WorkProductsPanel(QWidget):
    """工作产出界面"""

    log_signal = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._prs: list[PRInfo] = []
        self._current_project: str = ""
        self._setup_ui()

    # ------------------------------------------------------------------
    # UI 构建
    # ------------------------------------------------------------------
    def _setup_ui(self) -> None:
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setSpacing(12)
        layout.setContentsMargins(12, 12, 12, 12)

        # ---- 顶部项目选择栏 ----
        top_layout = QHBoxLayout()
        top_layout.setSpacing(8)

        top_layout.addWidget(QLabel("项目:"))

        self.project_combo = QComboBox()
        self.project_combo.setMinimumWidth(250)
        self.project_combo.setPlaceholderText("选择项目...")
        self.project_combo.currentTextChanged.connect(self._on_project_selected)
        top_layout.addWidget(self.project_combo)

        refresh_btn = QPushButton("🔄 刷新")
        refresh_btn.setToolTip("重新加载项目列表")
        refresh_btn.clicked.connect(self._load_projects)
        top_layout.addWidget(refresh_btn)

        self.status_label = QLabel("请选择项目")
        self.status_label.setStyleSheet("color: #7f8c8d;")
        top_layout.addWidget(self.status_label)

        top_layout.addStretch()
        layout.addLayout(top_layout)

        # ---- 中间：标签页切换 ----
        from PyQt6.QtWidgets import QTabWidget
        self.tab_widget = QTabWidget()

        # Tab 1: PR 列表 + 产出概览
        tab_overview = QWidget()
        tab_layout = QVBoxLayout(tab_overview)
        tab_layout.setContentsMargins(0, 0, 0, 0)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        # 左侧：PR 表格
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(4)
        left_layout.addWidget(QLabel("PR 列表"))

        self.table = QTableView()
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.table.setWordWrap(True)
        self.table.setTextElideMode(Qt.TextElideMode.ElideNone)

        # 列宽
        header = self.table.horizontalHeader()
        for i, (_title, _attr, width) in enumerate(_PRTableModel.COLUMNS):
            header.setSectionResizeMode(i, QHeaderView.ResizeMode.Interactive)
            self.table.setColumnWidth(i, width)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        header.setStretchLastSection(True)
        self.table.verticalHeader().setDefaultSectionSize(34)

        # 模型
        self._model = _PRTableModel(self)
        self.table.setModel(self._model)

        # 事件
        self.table.doubleClicked.connect(self._on_cell_double_clicked)
        self.table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._show_context_menu)
        self._copy_shortcut = QShortcut(QKeySequence.StandardKey.Copy, self.table)
        self._copy_shortcut.activated.connect(self._copy_selected_cell)

        left_layout.addWidget(self.table, 1)

        # 左侧底部操作栏
        bottom_layout = QHBoxLayout()
        bottom_layout.setSpacing(8)
        self.copy_btn = QPushButton("📋 复制选中行")
        self.copy_btn.clicked.connect(self._copy_selected)
        bottom_layout.addWidget(self.copy_btn)
        self.copy_all_btn = QPushButton("📋 复制全部")
        self.copy_all_btn.clicked.connect(self._copy_all)
        bottom_layout.addWidget(self.copy_all_btn)
        bottom_layout.addStretch()
        left_layout.addLayout(bottom_layout)

        splitter.addWidget(left_widget)

        # 右侧：产出概览（MarkdownPreview）
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(4)
        right_layout.addWidget(QLabel("项目产出概览"))

        self.output_preview = MarkdownPreview()
        self.output_preview.set_project_path("")
        right_layout.addWidget(self.output_preview, 1)

        splitter.addWidget(right_widget)

        # 初始比例：左侧 60%，右侧 40%
        splitter.setSizes([600, 400])
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 1)

        tab_layout.addWidget(splitter, 1)
        self.tab_widget.addTab(tab_overview, "📋 产出概览")

        # Tab 2: PR 检视
        self.pr_review_panel = PRReviewPanel()
        self.pr_review_panel.log_signal.connect(self.log_signal.emit)
        self.tab_widget.addTab(self.pr_review_panel, "🔍 PR 检视")

        layout.addWidget(self.tab_widget, 1)

        # 窗口过小/过宽时包进垂直滚动区：控件高度不被动拉伸/压扁，过小出垂直滚动条
        from ui.components.scroll_wrap import wrap_scroll
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(wrap_scroll(content), 1)

    # ------------------------------------------------------------------
    # 事件
    # ------------------------------------------------------------------
    def on_show(self) -> None:
        """切换到本页面时触发"""
        self._load_projects()

    def _load_projects(self) -> None:
        """加载工作目录下的所有项目"""
        settings = load_settings()
        if not settings.workspace_dir:
            self.status_label.setText("请先设置工作目录")
            return

        current = self.project_combo.currentText()
        self.project_combo.clear()

        try:
            projects = list_projects(settings.workspace_dir)
            if not projects:
                self.status_label.setText("工作目录下没有项目")
                return

            for name in projects:
                self.project_combo.addItem(name)

            # 恢复之前的选择
            if current and current in projects:
                self.project_combo.setCurrentText(current)
            else:
                self.status_label.setText(f"共 {len(projects)} 个项目")
        except Exception as e:
            self.status_label.setText(f"加载项目失败: {e}")
            self.log_signal.emit(f"加载项目失败: {e}\n")

    def _on_project_selected(self, project_name: str) -> None:
        """选择项目后，读取 schedule.md 并提取 PR 和产出"""
        if not project_name:
            return

        self._current_project = project_name
        settings = load_settings()
        schedule_path = f"{settings.workspace_dir}/{project_name}/.worknode/schedule.md"

        try:
            # 提取 PR
            self._prs = extract_prs_from_schedule(schedule_path)
            if not self._prs:
                self.status_label.setText(f"项目 '{project_name}' 的 schedule.md 中未找到 PR")
                self._model.set_prs([])
                # 清空 PR 检视面板
                self.pr_review_panel.clear()
            else:
                self.status_label.setText(
                    f"项目 '{project_name}' 共找到 {len(self._prs)} 个 PR，正在获取详细信息..."
                )
                self._fetch_pr_details_async()

            # 提取产出概览并显示
            self._load_outputs(project_name, schedule_path)

        except Exception as e:
            self.status_label.setText(f"读取 schedule.md 失败: {e}")
            self.log_signal.emit(f"读取 schedule.md 失败: {e}\n")

    def _load_outputs(self, project_name: str, schedule_path: str) -> None:
        """加载项目产出概览到 MarkdownPreview"""
        try:
            # 设置项目路径为项目根目录（.worknode 的父目录），
            # 让 @OUTPUT 中的相对路径能正确解析
            project_dir = os.path.dirname(os.path.dirname(schedule_path))
            self.output_preview.set_project_path(project_dir)

            outputs_md = extract_outputs_from_schedule(schedule_path)
            if outputs_md:
                self.output_preview.set_markdown(outputs_md)
            else:
                self.output_preview.set_markdown(f"*项目 '{project_name}' 暂无产出记录*")
        except Exception as e:
            self.log_signal.emit(f"加载产出概览失败: {e}\n")
            self.output_preview.set_markdown(f"*加载产出概览失败: {e}*")

    def _fetch_pr_details_async(self) -> None:
        """异步获取 PR 详细信息（避免阻塞 UI）"""
        settings = load_settings()
        token = settings.gitcode_token

        # 分离 gitcode 和非 gitcode PR
        gitcode_prs = [pr for pr in self._prs if pr.is_gitcode]
        non_gitcode_prs = [pr for pr in self._prs if not pr.is_gitcode]

        # 非 gitcode PR 直接显示原始信息
        for pr in non_gitcode_prs:
            pr.title = pr.raw_line

        # 如果有 gitcode PR 且配置了 token，异步获取详情
        if gitcode_prs and token:
            self._model.set_prs(self._prs)  # 先显示基本数据
            # 先更新 PR 检视面板（显示基本信息）
            self._update_pr_review_panel()
            self._fetch_gitcode_prs_async(gitcode_prs, token)
        elif gitcode_prs and not token:
            for pr in gitcode_prs:
                pr.error = "未配置 GitCode Token，无法获取详情"
            self._model.set_prs(self._prs)
            self._update_status()
            # 更新 PR 检视面板
            self._update_pr_review_panel()
        else:
            self._model.set_prs(self._prs)
            self._update_status()
            # 更新 PR 检视面板
            self._update_pr_review_panel()

    def _update_pr_review_panel(self) -> None:
        """更新 PR 检视面板"""
        pr_list = [
            {
                "number": pr.number,
                "title": pr.title or pr.raw_line,
                "url": pr.url,
                "owner": pr.owner,
                "repo": pr.repo,
            }
            for pr in self._prs
        ]
        self.pr_review_panel.set_project(self._current_project, pr_list)

    def _fetch_gitcode_prs_async(self, prs: list[PRInfo], token: str) -> None:
        """使用 AsyncWorker 异步获取 GitCode PR 详情"""
        def _fetch():
            """在后台线程执行 API 查询"""
            # 按仓库分组
            repo_groups: dict[tuple[str, str], list[PRInfo]] = {}
            for pr in prs:
                key = (pr.owner, pr.repo)
                if key not in repo_groups:
                    repo_groups[key] = []
                repo_groups[key].append(pr)

            results = []
            for (owner, repo), pr_list in repo_groups.items():
                try:
                    # 获取该仓库所有 PR（近 365 天）
                    mrs = list_merge_requests(owner, repo, token, state="all", days=365)
                    mr_map = {mr.iid: mr for mr in mrs}

                    for pr in pr_list:
                        mr = mr_map.get(pr.number)
                        if mr:
                            pr.title = mr.title
                            pr.author = mr.author_name
                            pr.state = mr.state
                            pr.created_at = mr.created_at
                            pr.merged_at = mr.merged_at
                            pr.mergeable = mr.mergeable
                        else:
                            pr.error = "在 GitCode 上未找到该 PR"
                        results.append(pr)
                except Exception as e:
                    for pr in pr_list:
                        pr.error = f"API 查询失败: {e}"
                        results.append(pr)
            return results

        worker = AsyncWorker(_fetch, self)
        worker.finished.connect(self._on_gitcode_prs_fetched)
        worker.failed.connect(self._on_fetch_failed)
        worker.start()

    def _on_gitcode_prs_fetched(self, _result: list) -> None:
        """GitCode PR 详情获取完成"""
        self._model.set_prs(self._prs)
        self._update_status()
        # 更新 PR 检视面板
        self._update_pr_review_panel()

    def _on_fetch_failed(self, msg: str) -> None:
        """获取失败"""
        self.log_signal.emit(f"获取 PR 详情失败: {msg}\n")
        self.status_label.setText(f"获取 PR 详情失败: {msg}")

    def _update_status(self) -> None:
        """更新状态栏"""
        gitcode_count = sum(1 for pr in self._prs if pr.is_gitcode)
        non_gitcode_count = len(self._prs) - gitcode_count
        self.status_label.setText(
            f"项目 '{self._current_project}' 共 {len(self._prs)} 个 PR "
            f"(GitCode: {gitcode_count}, 其他: {non_gitcode_count})"
        )

    def _on_cell_double_clicked(self, index: QModelIndex) -> None:
        """双击打开 PR 链接"""
        if not index.isValid():
            return
        pr = self._model.get_pr(index.row())
        if pr and pr.url:
            webbrowser.open(pr.url)

    # ------------------------------------------------------------------
    # 复制功能
    # ------------------------------------------------------------------
    def _copy_selected_cell(self) -> None:
        """Ctrl+C 复制当前选中单元格"""
        index = self.table.currentIndex()
        if not index.isValid():
            return
        text = self._model.data(index, Qt.ItemDataRole.DisplayRole)
        if text:
            QApplication.clipboard().setText(str(text))
            self.log_signal.emit(f"已复制: {str(text)[:80]}{'...' if len(str(text)) > 80 else ''}\n")

    def _show_context_menu(self, pos) -> None:
        """右键菜单：复制单元格 / 复制整行 / 复制PR地址 / 打开链接"""
        index = self.table.indexAt(pos)
        if not index.isValid():
            return

        row = index.row()
        col = index.column()
        pr = self._model.get_pr(row)
        if not pr:
            return

        # 单元格文本
        cell_text = self._model.data(index, Qt.ItemDataRole.DisplayRole) or ""

        menu = QMenu(self.table)
        act_copy_cell = menu.addAction(f"复制单元格") if cell_text else None
        act_copy_row = menu.addAction("复制整行")
        menu.addSeparator()
        act_copy_url = menu.addAction("复制 PR 地址") if pr.url else None
        act_open = menu.addAction("在浏览器打开") if pr.url else None

        action = menu.exec(self.table.viewport().mapToGlobal(pos))

        def _copy(text: str, label: str) -> None:
            QApplication.clipboard().setText(text)
            self.log_signal.emit(f"已复制{label}: {text[:80]}{'...' if len(text) > 80 else ''}\n")

        if action is act_copy_cell:
            _copy(str(cell_text), "单元格")
        elif action is act_copy_row:
            # 整行：各列文本用制表符分隔，方便粘贴到 Excel
            row_text = "\t".join(
                str(self._model.data(self._model.index(row, c), Qt.ItemDataRole.DisplayRole) or "")
                for c in range(self._model.columnCount())
            )
            _copy(row_text, "整行")
        elif action is act_copy_url:
            _copy(pr.url, "PR 地址")
        elif action is act_open:
            webbrowser.open(pr.url)

    def _copy_selected(self) -> None:
        """复制选中的 PR 信息到剪贴板"""
        selected_rows = set()
        for index in self.table.selectionModel().selectedRows():
            selected_rows.add(index.row())

        if not selected_rows:
            QMessageBox.information(self, "提示", "请先选择要复制的行")
            return

        lines = []
        for row in sorted(selected_rows):
            lines.append(self._format_pr_line(row))

        QApplication.clipboard().setText("\n".join(lines))
        self.log_signal.emit(f"已复制 {len(selected_rows)} 条 PR 信息到剪贴板\n")

    def _copy_all(self) -> None:
        """复制所有 PR 信息到剪贴板"""
        if not self._prs:
            QMessageBox.information(self, "提示", "当前没有可复制的 PR 信息")
            return

        lines = []
        for row in range(len(self._prs)):
            lines.append(self._format_pr_line(row))

        QApplication.clipboard().setText("\n".join(lines))
        self.log_signal.emit(f"已复制全部 {len(self._prs)} 条 PR 信息到剪贴板\n")

    def _format_pr_line(self, row: int) -> str:
        """格式化单行 PR 信息用于复制"""
        pr = self._model.get_pr(row)
        if not pr:
            return ""
        if pr.is_gitcode:
            return (
                f"PR #{pr.number}: {pr.title}\n"
                f"  作者: {pr.author or '-'}\n"
                f"  状态: {pr.state or '-'}\n"
                f"  创建时间: {pr.created_at[:10] if pr.created_at else '-'}\n"
                f"  合入时间: {pr.merged_at[:10] if pr.merged_at else '-'}\n"
                f"  链接: {pr.url}\n"
            )
        else:
            return pr.raw_line
