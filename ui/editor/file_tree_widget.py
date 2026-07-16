"""文件树控件

左侧文件浏览器，支持分级加载、文件选择。
"""

import os
from pathlib import Path

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QTreeWidget, QTreeWidgetItem,
    QAbstractItemView, QMenu, QMessageBox, QInputDialog,
    QFileDialog,
)
from PyQt6.QtCore import pyqtSignal, Qt
from PyQt6.QtGui import QAction, QFont


class FileTreeWidget(QWidget):
    """文件树控件"""

    # 信号
    file_selected = pyqtSignal(str)  # (path) 用户选择了文件
    file_opened = pyqtSignal(str)  # (path) 用户双击打开文件

    def __init__(self, parent=None):
        super().__init__(parent)
        self._root_path: str = ""
        self._expanded_items: set = set()
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # 创建树形控件
        self.tree = QTreeWidget(self)
        self.tree.setHeaderHidden(True)
        self.tree.setColumnCount(1)
        self.tree.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.tree.setAnimated(True)
        self.tree.setIndentation(20)
        self.tree.setFont(QFont("Microsoft YaHei", 10))

        # 设置样式 - 对标 VS Code Default Dark+ 配色
        self.tree.setStyleSheet("""
        /* 树整体背景 */
        QTreeWidget {
            background-color: #3c3c3c;
            color: #cccccc;
            border: none;
            outline: none;
        }
        /* 树项 */
        QTreeWidget::item {
            padding: 4px 8px;
            border-radius: 2px;
            color: #cccccc;
        }
        /* 选中（焦点态） */
        QTreeWidget::item:selected {
            background-color: #094771;
            color: #ffffff;
        }
        /* 选中（失焦态） */
        QTreeWidget::item:selected:!active {
            background-color: #37373d;
            color: #ffffff;
        }
        /* 悬浮态 */
        QTreeWidget::item:hover {
            background-color: #2a2d2e;
            color: #ffffff;
        }
        /* 分支箭头 - 闭合态（▶） */
        QTreeWidget::branch:has-children:!has-siblings:closed,
        QTreeWidget::branch:closed:has-children:has-siblings {
            border-image: none;
            image: url(data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='9' height='9' viewBox='0 0 9 9'><path d='M2 1.5L6 4.5L2 7.5' stroke='%23cccccc' stroke-width='1.5' stroke-linecap='round' stroke-linejoin='round' fill='none'/></svg>);
        }
        /* 分支箭头 - 展开态（▼） */
        QTreeWidget::branch:open:has-children:has-siblings,
        QTreeWidget::branch:open:has-children:!has-siblings {
            border-image: none;
            image: url(data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='9' height='9' viewBox='0 0 9 9'><path d='M1.5 2L4.5 6L7.5 2' stroke='%23cccccc' stroke-width='1.5' stroke-linecap='round' stroke-linejoin='round' fill='none'/></svg>);
        }
        /* 分支箭头悬浮态 */
        QTreeWidget::branch:hover {
            background-color: #2a2d2e;
            border-radius: 2px;
        }
        /* 缩进指导线 - 仿 VS Code tree.indentGuidesStroke */
        QTreeWidget::branch {
            border-left: 1px solid #585858;
        }
        """)

        # 连接信号
        self.tree.itemClicked.connect(self._on_item_clicked)
        self.tree.itemDoubleClicked.connect(self._on_item_double_clicked)
        self.tree.itemExpanded.connect(self._on_item_expanded)
        self.tree.itemCollapsed.connect(self._on_item_collapsed)

        layout.addWidget(self.tree)

    def set_root_path(self, path: str) -> None:
        """设置根目录"""
        if not path or not os.path.isdir(path):
            return

        self._root_path = path
        self._expanded_items.clear()
        self._load_tree()

    def _load_tree(self) -> None:
        """加载文件树"""
        self.tree.clear()

        if not self._root_path:
            return

        # 创建根节点
        root_name = os.path.basename(self._root_path) or self._root_path
        root_item = QTreeWidgetItem(self.tree)
        root_item.setText(0, root_name)
        root_item.setData(0, Qt.ItemDataRole.UserRole, self._root_path)
        root_item.setFlags(root_item.flags() | Qt.ItemFlag.ItemIsAutoTristate)

        # 加载根节点的子项
        self._load_children(root_item, self._root_path)

        # 展开根节点
        root_item.setExpanded(True)
        self.tree.addTopLevelItem(root_item)

    def _load_children(self, parent_item: QTreeWidgetItem, path: str) -> None:
        """加载子项（分级加载）"""
        try:
            entries = os.listdir(path)
        except (PermissionError, OSError):
            return

        # 分离目录和文件
        dirs = []
        files = []

        for entry in entries:
            # 跳过隐藏文件和目录
            if entry.startswith('.'):
                continue

            full_path = os.path.join(path, entry)
            if os.path.isdir(full_path):
                dirs.append(entry)
            else:
                files.append(entry)

        # 排序：目录在前，文件在后
        dirs.sort(key=str.lower)
        files.sort(key=str.lower)

        # 添加目录
        for dir_name in dirs:
            dir_path = os.path.join(path, dir_name)
            dir_item = QTreeWidgetItem(parent_item)
            dir_item.setText(0, dir_name)
            dir_item.setData(0, Qt.ItemDataRole.UserRole, dir_path)
            dir_item.setFlags(dir_item.flags() | Qt.ItemFlag.ItemIsAutoTristate)

            # 添加占位符子项，用于显示展开箭头
            placeholder = QTreeWidgetItem(dir_item)
            placeholder.setText(0, "Loading...")
            dir_item.addChild(placeholder)

        # 添加文件
        for file_name in files:
            file_path = os.path.join(path, file_name)
            file_item = QTreeWidgetItem(parent_item)
            file_item.setText(0, file_name)
            file_item.setData(0, Qt.ItemDataRole.UserRole, file_path)

        # 移除占位符
        if parent_item.childCount() > 0:
            first_child = parent_item.child(0)
            if first_child.text(0) == "Loading...":
                parent_item.removeChild(first_child)

    def _on_item_clicked(self, item: QTreeWidgetItem, column: int) -> None:
        """处理单击事件"""
        path = item.data(0, Qt.ItemDataRole.UserRole)
        if not path:
            return

        if os.path.isfile(path):
            self.file_selected.emit(path)

    def _on_item_double_clicked(self, item: QTreeWidgetItem, column: int) -> None:
        """处理双击事件"""
        path = item.data(0, Qt.ItemDataRole.UserRole)
        if not path:
            return

        if os.path.isfile(path):
            self.file_opened.emit(path)

    def _on_item_expanded(self, item: QTreeWidgetItem) -> None:
        """处理展开事件"""
        path = item.data(0, Qt.ItemDataRole.UserRole)
        if not path or not os.path.isdir(path):
            return

        # 如果已经加载过，不再重复加载
        if item.childCount() > 0 and item.child(0).text(0) != "Loading...":
            return

        # 清除现有子项
        item.takeChildren()

        # 加载子项
        self._load_children(item, path)

    def _on_item_collapsed(self, item: QTreeWidgetItem) -> None:
        """处理折叠事件"""
        pass

    def refresh(self) -> None:
        """刷新文件树"""
        self.set_root_path(self._root_path)

    def get_selected_path(self) -> str:
        """获取当前选中的路径"""
        items = self.tree.selectedItems()
        if items:
            return items[0].data(0, Qt.ItemDataRole.UserRole) or ""
        return ""
