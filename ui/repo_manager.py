"""库管理界面"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QComboBox,
    QTableWidget, QTableWidgetItem, QLabel, QMessageBox, QHeaderView,
)
from PyQt6.QtCore import Qt, pyqtSignal

from models.data_models import Repository
from core.gitcode_api import list_repos_in_org
from config.settings import load_settings


class RepoManagerPanel(QWidget):
    """库管理界面"""

    log_signal = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._repos: list[Repository] = []
        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)

        # 顶部
        top_layout = QHBoxLayout()

        top_layout.addWidget(QLabel("组织:"))

        self.org_combo = QComboBox()
        self.org_combo.setMinimumWidth(200)
        top_layout.addWidget(self.org_combo)

        fetch_btn = QPushButton("获取仓库")
        fetch_btn.clicked.connect(self._fetch_repos)
        top_layout.addWidget(fetch_btn)

        top_layout.addStretch()
        layout.addLayout(top_layout)

        # 仓库表格
        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["ID", "名称", "路径", "描述"])
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.cellDoubleClicked.connect(self._on_cell_double_clicked)
        layout.addWidget(self.table, 1)  # stretch factor = 1

    def on_show(self) -> None:
        """界面显示时刷新组织列表"""
        settings = load_settings()
        self.org_combo.clear()
        orgs = settings.organizations
        if settings.personal_org:
            orgs = [settings.personal_org] + orgs
        self.org_combo.addItems(orgs)

    def _fetch_repos(self) -> None:
        """获取仓库列表"""
        settings = load_settings()
        if not settings.gitcode_token:
            QMessageBox.warning(self, "提示", "请先在设置中配置 GitCode Token")
            return

        org = self.org_combo.currentText()
        if not org:
            QMessageBox.warning(self, "提示", "请选择组织")
            return

        try:
            self._repos = list_repos_in_org(org, settings.gitcode_token)
            self._populate_table()
            self.log_signal.emit(f"组织 '{org}' 共有 {len(self._repos)} 个仓库\n")
        except Exception as e:
            self.log_signal.emit(f"获取仓库失败: {e}\n")

    def _populate_table(self) -> None:
        """填充表格"""
        self.table.setRowCount(len(self._repos))
        for row, repo in enumerate(self._repos):
            self.table.setItem(row, 0, QTableWidgetItem(str(repo.id)))
            self.table.setItem(row, 1, QTableWidgetItem(repo.name))
            self.table.setItem(row, 2, QTableWidgetItem(repo.path_with_namespace))
            self.table.setItem(row, 3, QTableWidgetItem(repo.description or ""))

    def _on_cell_double_clicked(self, row: int, col: int) -> None:
        """双击打开仓库链接"""
        if row < len(self._repos):
            url = self._repos[row].url
            if url:
                import webbrowser
                webbrowser.open(url)
