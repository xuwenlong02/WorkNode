"""库管理 - 仓库列表数据模型

基于 QStandardItemModel，避免逐项插入 QComboBox/QListWidget 导致的卡顿。
仓库数据存在 item 的 UserRole，显示文本为仓库名。
"""

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QStandardItemModel, QStandardItem
from PyQt6.QtWidgets import QWidget

from models.data_models import Repository


class RepoListModel(QStandardItemModel):
    """仓库列表模型：每行一个仓库，显示名称，UserRole 存 Repository 对象。"""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setHorizontalHeaderLabels(["仓库名称"])

    def set_repos(self, repos: list[Repository]) -> None:
        """批量加载仓库列表。

        不手动调用 beginResetModel/endResetModel——QStandardItemModel.clear()
        内部已触发模型重置，手动包裹会导致嵌套重置警告。
        """
        self.clear()
        self.setHorizontalHeaderLabels(["仓库名称"])
        for r in repos:
            item = QStandardItem(r.name)
            item.setData(r, Qt.ItemDataRole.UserRole)
            item.setEditable(False)
            self.appendRow(item)

    def get_repo(self, row: int) -> Repository | None:
        """按行号取仓库对象"""
        item = self.item(row)
        return item.data(Qt.ItemDataRole.UserRole) if item else None
