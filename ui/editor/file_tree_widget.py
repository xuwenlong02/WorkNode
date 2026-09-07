import os
import shutil
import subprocess
from pathlib import Path

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QTreeWidget, QTreeWidgetItem,
    QAbstractItemView, QMenu, QMessageBox, QInputDialog,
    QFileDialog,
)
from PyQt6.QtCore import pyqtSignal, Qt
from PyQt6.QtGui import QAction, QFont, QClipboard


class FileTreeWidget(QWidget):
    """文件树控件"""

    # 信号
    file_selected = pyqtSignal(str)  # (path) 用户选择了文件
    file_opened = pyqtSignal(str)  # (path) 用户双击打开文件
    file_created = pyqtSignal(str)  # (path) 新建文件/文件夹后刷新
    base_dir_selected = pyqtSignal(str)  # (path) 用户设置某目录为基准目录

    def __init__(self, parent=None):
        super().__init__(parent)
        self._root_path: str = ""
        self._original_root_path: str = ""  # 项目根目录（「回到根目录」的目标）
        self._expanded_items: set = set()
        self._clipboard: dict | None = None  # 剪切板数据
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

        # 右键菜单
        self.tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self._show_context_menu)

        layout.addWidget(self.tree)

    def set_root_path(self, path: str, reset_original: bool = False) -> None:
        """设置根目录。

        Args:
            path: 新的根目录。
            reset_original: True 表示这是项目根目录，覆盖「回到根目录」的目标；
                False（默认）表示基目录导航，保留原项目根目录不变。
        """
        if not path or not os.path.isdir(path):
            return

        if reset_original or not self._original_root_path:
            self._original_root_path = path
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

    # ── 右键菜单 ──

    def _show_context_menu(self, position) -> None:
        """显示右键菜单"""
        item = self.tree.itemAt(position)
        if not item:
            return

        path = item.data(0, Qt.ItemDataRole.UserRole)
        if not path:
            return

        is_dir = os.path.isdir(path)

        menu = QMenu(self)
        menu.setStyleSheet("""
            QMenu {
                background-color: #3c3c3c;
                color: #cccccc;
                border: 1px solid #555555;
                padding: 4px;
            }
            QMenu::item {
                padding: 6px 20px;
                border-radius: 3px;
                color: #cccccc;
            }
            QMenu::item:selected {
                background-color: #094771;
                color: #ffffff;
            }
            QMenu::separator {
                height: 1px;
                background-color: #555555;
                margin: 4px 8px;
            }
        """)

        # 设置基目录（文件夹）：将所选目录作为基准目录，文件树重置到该目录，终端同步切换
        if is_dir:
            set_base_action = menu.addAction("🗂 设置基目录")
            set_base_action.triggered.connect(lambda: self._set_base_dir(path))
            menu.addSeparator()

        # 基目录导航：回到上一级 / 回到根目录（作用于整个文件树，与右键对象无关）
        go_up_action = menu.addAction("⬆️ 回到上一级")
        go_up_action.setEnabled(self._can_go_up())
        go_up_action.triggered.connect(self.go_up_one_level)

        go_root_action = menu.addAction("🏠 回到根目录")
        go_root_action.setEnabled(self._can_go_to_root())
        go_root_action.triggered.connect(self.go_to_root)

        menu.addSeparator()

        # 新建文件（文件夹）
        if is_dir:
            new_file_action = menu.addAction("📄 新建文件")
            new_file_action.triggered.connect(lambda: self._create_new_file(path))

            new_folder_action = menu.addAction("📁 新建文件夹")
            new_folder_action.triggered.connect(lambda: self._create_new_folder(path))

        # 打开预览（文件）
        if not is_dir:
            open_preview_action = menu.addAction("👁 打开预览")
            open_preview_action.triggered.connect(lambda: self.file_opened.emit(path))

            open_with_action = menu.addAction("🔧 用...打开")
            open_with_action.triggered.connect(lambda: self._open_with(path))

        # 在资源管理器打开（二者都有）
        open_explorer_action = menu.addAction(" 在资源管理器打开")
        open_explorer_action.triggered.connect(lambda: self._open_in_explorer(path))

        menu.addSeparator()

        # 剪切
        cut_action = menu.addAction("✂️ 剪切")
        cut_action.triggered.connect(lambda: self._cut_item(path))

        # 复制
        copy_action = menu.addAction("📋 复制")
        copy_action.triggered.connect(lambda: self._copy_item(path))

        # 粘贴（文件夹）
        if is_dir:
            paste_action = menu.addAction(" 粘贴")
            paste_action.triggered.connect(lambda: self._paste_item(path))

        menu.addSeparator()

        # 复制路径
        copy_path_action = menu.addAction(" 复制路径")
        copy_path_action.triggered.connect(lambda: self._copy_path(path))

        # 复制相对路径
        copy_rel_path_action = menu.addAction(" 复制相对路径")
        copy_rel_path_action.triggered.connect(lambda: self._copy_relative_path(path))

        menu.addSeparator()

        # 重命名
        rename_action = menu.addAction("✏️ 重命名")
        rename_action.triggered.connect(lambda: self._rename_item(item, path))

        # 删除
        delete_action = menu.addAction("🗑️ 删除")
        delete_action.triggered.connect(lambda: self._delete_item(path))

        menu.exec(self.tree.viewport().mapToGlobal(position))

    # ── 菜单动作实现 ──

    def _set_base_dir(self, dir_path: str) -> None:
        """设置基目录：把所选目录作为基准目录（重新以该目录为根），并通知上层同步终端"""
        if not dir_path or not os.path.isdir(dir_path):
            return
        # 用 set_root_path 重载树；不 reset_original，保留「回到根目录」的项目根记录
        self.set_root_path(dir_path)
        self.base_dir_selected.emit(dir_path)

    # ── 基目录导航 ──

    def _can_go_up(self) -> bool:
        """当前基准目录是否能继续向上（存在有效父目录）"""
        if not self._root_path:
            return False
        parent = os.path.dirname(self._root_path)
        return bool(parent) and parent != self._root_path and os.path.isdir(parent)

    def go_up_one_level(self) -> None:
        """回到上一级：把当前基准目录的父目录设为新的基目录"""
        if not self._can_go_up():
            return
        parent = os.path.dirname(self._root_path)
        self.set_root_path(parent)
        self.base_dir_selected.emit(parent)

    def _can_go_to_root(self) -> bool:
        """是否能回到项目根目录（已记录原始根目录且当前不在其上）"""
        return bool(self._original_root_path) and self._root_path != self._original_root_path

    def go_to_root(self) -> None:
        """回到根目录：回到项目根目录（set_project_path 时记录的原始根）"""
        if not self._can_go_to_root():
            return
        self.set_root_path(self._original_root_path)
        self.base_dir_selected.emit(self._original_root_path)

    def _create_new_file(self, dir_path: str) -> None:
        """在指定目录下新建文件"""
        name, ok = QInputDialog.getText(self, "新建文件", "请输入文件名:")
        if not ok or not name:
            return

        file_path = os.path.join(dir_path, name)
        if os.path.exists(file_path):
            QMessageBox.warning(self, "警告", f"文件 '{name}' 已存在")
            return

        try:
            # 创建空文件
            with open(file_path, "w", encoding="utf-8") as f:
                pass
            self.file_created.emit(file_path)
            self.refresh()
        except Exception as e:
            QMessageBox.critical(self, "错误", f"创建文件失败: {e}")

    def _create_new_folder(self, dir_path: str) -> None:
        """在指定目录下新建文件夹"""
        name, ok = QInputDialog.getText(self, "新建文件夹", "请输入文件夹名:")
        if not ok or not name:
            return

        folder_path = os.path.join(dir_path, name)
        if os.path.exists(folder_path):
            QMessageBox.warning(self, "警告", f"文件夹 '{name}' 已存在")
            return

        try:
            os.makedirs(folder_path, exist_ok=True)
            self.file_created.emit(folder_path)
            self.refresh()
        except Exception as e:
            QMessageBox.critical(self, "错误", f"创建文件夹失败: {e}")

    def _open_with(self, path: str) -> None:
        """用外部程序打开文件"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择程序", "", "可执行文件 (*.exe);;所有文件 (*)"
        )
        if file_path:
            try:
                subprocess.Popen([file_path, path], shell=True)
            except Exception as e:
                QMessageBox.critical(self, "错误", f"打开文件失败: {e}")

    def _open_in_explorer(self, path: str) -> None:
        """在资源管理器中打开"""
        try:
            if os.path.isfile(path):
                # 打开文件所在目录并选中文件
                subprocess.run(["explorer", "/select,", os.path.normpath(path)])
            else:
                # 打开目录
                os.startfile(os.path.normpath(path))
        except Exception as e:
            QMessageBox.critical(self, "错误", f"打开资源管理器失败: {e}")

    def _cut_item(self, path: str) -> None:
        """剪切项目"""
        self._clipboard = {
            "operation": "cut",
            "path": path,
        }

    def _copy_item(self, path: str) -> None:
        """复制项目"""
        self._clipboard = {
            "operation": "copy",
            "path": path,
        }

    def _paste_item(self, dir_path: str) -> None:
        """粘贴项目到指定目录"""
        if not self._clipboard:
            return

        src_path = self._clipboard["path"]
        operation = self._clipboard["operation"]

        if not os.path.exists(src_path):
            QMessageBox.warning(self, "警告", "源文件/文件夹不存在")
            return

        dest_path = os.path.join(dir_path, os.path.basename(src_path))

        # 如果目标已存在，添加后缀
        if os.path.exists(dest_path):
            base, ext = os.path.splitext(dest_path)
            counter = 1
            while os.path.exists(dest_path):
                dest_path = f"{base}_{counter}{ext}"
                counter += 1

        try:
            if operation == "cut":
                shutil.move(src_path, dest_path)
                self._clipboard = None  # 清空剪切板
            else:
                if os.path.isdir(src_path):
                    shutil.copytree(src_path, dest_path)
                else:
                    shutil.copy2(src_path, dest_path)

            self.file_created.emit(dest_path)
            self.refresh()
        except Exception as e:
            QMessageBox.critical(self, "错误", f"粘贴失败: {e}")

    def _copy_path(self, path: str) -> None:
        """复制绝对路径到剪切板"""
        from PyQt6.QtWidgets import QApplication
        QApplication.clipboard().setText(os.path.abspath(path))

    def _copy_relative_path(self, path: str) -> None:
        """复制相对路径到剪切板"""
        from PyQt6.QtWidgets import QApplication
        if self._root_path:
            try:
                rel_path = os.path.relpath(path, self._root_path)
                QApplication.clipboard().setText(rel_path)
            except ValueError:
                QApplication.clipboard().setText(path)
        else:
            QApplication.clipboard().setText(path)

    def _rename_item(self, item: QTreeWidgetItem, path: str) -> None:
        """重命名项目"""
        old_name = os.path.basename(path)
        new_name, ok = QInputDialog.getText(self, "重命名", "新名称:", text=old_name)
        if not ok or not new_name or new_name == old_name:
            return

        parent_dir = os.path.dirname(path)
        new_path = os.path.join(parent_dir, new_name)

        if os.path.exists(new_path):
            QMessageBox.warning(self, "警告", f"'{new_name}' 已存在")
            return

        try:
            os.rename(path, new_path)
            # 更新树节点数据
            item.setData(0, Qt.ItemDataRole.UserRole, new_path)
            item.setText(0, new_name)
            self.file_created.emit(new_path)
        except Exception as e:
            QMessageBox.critical(self, "错误", f"重命名失败: {e}")

    def _delete_item(self, path: str) -> None:
        """删除项目"""
        name = os.path.basename(path)
        reply = QMessageBox.question(
            self, "确认删除",
            f"确定要删除 '{name}' 吗？\n此操作不可撤销！",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        if reply != QMessageBox.StandardButton.Yes:
            return

        try:
            if os.path.isdir(path):
                shutil.rmtree(path)
            else:
                os.remove(path)
            self.refresh()
        except Exception as e:
            QMessageBox.critical(self, "错误", f"删除失败: {e}")