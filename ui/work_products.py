"""工作产出界面 - PR 列表"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QComboBox,
    QTableWidget, QTableWidgetItem, QLabel, QSpinBox, QMessageBox,
    QHeaderView, QSizePolicy,
)
from PyQt6.QtCore import Qt, pyqtSignal

from models.data_models import MergeRequest
from core.gitcode_api import list_merge_requests, search_projects
from config.settings import load_settings


class WorkProductsPanel(QWidget):
    """工作产出界面"""

    log_signal = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._mrs: list[MergeRequest] = []
        self._repos: list = []
        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)

        # 顶部筛选
        top_layout = QHBoxLayout()

        top_layout.addWidget(QLabel("仓库:"))

        self.repo_combo = QComboBox()
        self.repo_combo.setMinimumWidth(200)
        self.repo_combo.setEditable(True)
        self.repo_combo.setPlaceholderText("输入仓库名搜索...")
        top_layout.addWidget(self.repo_combo)

        search_repo_btn = QPushButton("搜索仓库")
        search_repo_btn.clicked.connect(self._search_repos)
        top_layout.addWidget(search_repo_btn)

        top_layout.addWidget(QLabel("状态:"))

        self.state_combo = QComboBox()
        self.state_combo.addItems(["all", "merged", "opened", "closed"])
        top_layout.addWidget(self.state_combo)

        top_layout.addWidget(QLabel("天数:"))

        self.days_spin = QSpinBox()
        self.days_spin.setRange(1, 365)
        self.days_spin.setValue(30)
        top_layout.addWidget(self.days_spin)

        fetch_btn = QPushButton("获取 PR")
        fetch_btn.clicked.connect(self._fetch_prs)
        top_layout.addWidget(fetch_btn)

        top_layout.addStretch()
        layout.addLayout(top_layout)

        # PR 表格
        self.table = QTableWidget()
        self.table.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(["IID", "标题", "作者", "状态", "创建时间", "合入时间"])
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.cellDoubleClicked.connect(self._on_cell_double_clicked)
        layout.addWidget(self.table, 1)  # stretch factor = 1

    def on_show(self) -> None:
        pass

    def _search_repos(self) -> None:
        """搜索仓库"""
        settings = load_settings()
        if not settings.gitcode_token:
            QMessageBox.warning(self, "提示", "请先在设置中配置 GitCode Token")
            return

        query = self.repo_combo.currentText().strip()
        if not query:
            return

        try:
            self._repos = search_projects(query, settings.gitcode_token)
            self.repo_combo.clear()
            for r in self._repos:
                # path_with_namespace 形如 "owner/repo"，存为 (owner, repo) 供 PR 查询使用
                parts = r.path_with_namespace.split("/", 1)
                owner_repo = parts[0] if len(parts) == 1 else (parts[0], parts[1])
                self.repo_combo.addItem(f"{r.path_with_namespace} (ID:{r.id})", owner_repo)
            self.log_signal.emit(f"找到 {len(self._repos)} 个仓库\n")
        except Exception as e:
            self.log_signal.emit(f"搜索仓库失败: {e}\n")

    def _fetch_prs(self) -> None:
        """获取 PR 列表"""
        settings = load_settings()
        if not settings.gitcode_token:
            QMessageBox.warning(self, "提示", "请先在设置中配置 GitCode Token")
            return

        owner_repo = self.repo_combo.currentData()
        if not owner_repo:
            QMessageBox.warning(self, "提示", "请先搜索并选择仓库")
            return

        # 兼容两种存储："(owner, repo)" 元组 或 单字符串 owner
        if isinstance(owner_repo, (tuple, list)) and len(owner_repo) == 2:
            owner, repo = owner_repo
        else:
            owner, repo = str(owner_repo), ""

        state = self.state_combo.currentText()
        days = self.days_spin.value()

        try:
            self._mrs = list_merge_requests(owner, repo, settings.gitcode_token, state=state, days=days)
            self._populate_table()
            self.log_signal.emit(f"获取到 {len(self._mrs)} 个 PR\n")
        except Exception as e:
            self.log_signal.emit(f"获取 PR 失败: {e}\n")

    def _populate_table(self) -> None:
        """填充表格"""
        self.table.setRowCount(len(self._mrs))
        for row, mr in enumerate(self._mrs):
            self.table.setItem(row, 0, QTableWidgetItem(str(mr.iid)))
            self.table.setItem(row, 1, QTableWidgetItem(mr.title))
            self.table.setItem(row, 2, QTableWidgetItem(mr.author_name))
            self.table.setItem(row, 3, QTableWidgetItem(mr.state))
            self.table.setItem(row, 4, QTableWidgetItem(mr.created_at[:10] if mr.created_at else ""))
            self.table.setItem(row, 5, QTableWidgetItem(mr.merged_at[:10] if mr.merged_at else "-"))

    def _on_cell_double_clicked(self, row: int, col: int) -> None:
        """双击打开 PR 链接"""
        if row < len(self._mrs):
            url = self._mrs[row].url
            if url:
                import webbrowser
                webbrowser.open(url)
