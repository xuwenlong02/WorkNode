import os
import shutil
import subprocess
from pathlib import Path

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QTreeWidget, QTreeWidgetItem,
    QAbstractItemView, QMenu, QMessageBox, QInputDialog,
    QFileDialog, QHBoxLayout,
)
from PyQt6.QtCore import QPointF, Qt, pyqtSignal
from PyQt6.QtGui import QAction, QClipboard, QColor, QFont, QPainter, QPen

from ui.editor.directory_actions_delegate import DirectoryActionDelegate

# 「打开预览」支持的后缀注册表（统一小写）。先支持 markdown；后续要预览
# 更多格式（html/图片…）往这张表加后缀即可，右键菜单与预览标签页自动生效。
from ui.components.local_path_actions import LocalPathActions
from ui.components.local_path_menu import PREVIEW_SUFFIXES, is_previewable, build_path_menu


def _dir_tooltip(path: str) -> str:
    """根目录节点 tooltip：说明右缘常驻双图标的用途（可发现性；仅根节点用）。"""
    return f"{path}\n右侧图标：💾 保存 / 🔄 刷新"


class _BranchArrowTree(QTreeWidget):
    """文件树本体：自绘分支箭头（▶/▼ 简约线性 chevron）。

    原 QSS 用内联 SVG 的 data URI 当分支箭头的写法 Qt 样式表解析器不吃
    （每次启动刷 "Could not parse stylesheet of object QTreeWidget"
    警告，且 QSS 的 image 本就不支持 data URI → 箭头从未画出来过）。改为在
    drawBranches 里用 QPainter 画线性 chevron——与 DirectoryActionDelegate
    的自绘图标同一套语言（1.4px RoundCap）。缩进指导线仍由 QSS 的
    ``::branch { border-left }`` 提供（先调 super 再补画；::branch 规则命中
    而无 image 时 Qt 不画默认箭头，不会出现双箭头）。
    """

    _ARROW_COLOR = QColor("#cccccc")  # 与树的固定 VS Code Dark 文字色一致（功能性配色不随主题）
    _PEN_W = 1.4                       # 线性图标统一线宽（px），对齐 DirectoryActionDelegate

    def drawBranches(self, painter: QPainter, rect, index) -> None:
        super().drawBranches(painter, rect, index)
        if not self.model().hasChildren(index):
            return
        indent = self.indentation()
        slot_left = rect.right() - indent + 1  # 本节点自己的箭头槽 = 累计分支区的最后一段
        if slot_left < rect.left():
            return
        cx = slot_left + indent / 2
        cy = rect.top() + rect.height() / 2
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        pen = QPen(self._ARROW_COLOR)
        pen.setWidthF(self._PEN_W)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        if self.isExpanded(index):
            painter.drawLine(QPointF(cx - 3.0, cy - 2.4), QPointF(cx, cy + 3.0))   # ▼
            painter.drawLine(QPointF(cx, cy + 3.0), QPointF(cx + 3.0, cy - 2.4))
        else:
            painter.drawLine(QPointF(cx - 2.4, cy - 3.0), QPointF(cx + 3.0, cy))   # ▶
            painter.drawLine(QPointF(cx + 3.0, cy), QPointF(cx - 2.4, cy + 3.0))
        painter.restore()


class FileTreeWidget(QWidget):
    """文件树控件"""

    # 信号
    file_selected = pyqtSignal(str)  # (path) 用户选择了文件
    file_opened = pyqtSignal(str)  # (path) 用户双击打开文件
    file_created = pyqtSignal(str)  # (path) 新建文件/文件夹后刷新
    base_dir_selected = pyqtSignal(str)  # (path) 用户设置某目录为基准目录（轻量重挂根/终端同步）
    base_dir_as_project_selected = pyqtSignal(str)  # (path) 用户把某目录作为独立项目空间打开
    preview_requested = pyqtSignal(str)  # (path) 用户请求内置预览（.md 等，见 PREVIEW_SUFFIXES）
    save_requested = pyqtSignal()  # 用户请求保存当前文件（目录右键菜单 / 💾 图标）
    save_file_requested = pyqtSignal(str)  # (path) 文件右键「保存」：该文件已打开则保存它
    reload_file_requested = pyqtSignal(str)  # (path) 文件右键「刷新」：从盘重载该文件（宿主侧）
    file_renamed = pyqtSignal(str, str)  # old path, new path

    def __init__(self, parent=None):
        super().__init__(parent)
        self._root_path: str = ""
        self._original_root_path: str = ""  # 项目根目录（「回到根目录」的目标）
        self._expanded_items: set = set()
        self._file_actions = LocalPathActions(self, root_path=lambda: self._root_path)
        self._file_actions.changed.connect(self._on_files_changed)
        self._file_actions.renamed.connect(self._on_file_renamed)
        self._file_actions.deleted.connect(self._on_file_deleted)
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        from ui.editor.file_search import FileSearch
        self.file_search = FileSearch(self)
        self.file_search.file_selected.connect(self.file_opened)
        layout.addWidget(self.file_search)

        # 创建树形控件（分支箭头自绘，见 _BranchArrowTree）
        self.tree = _BranchArrowTree(self)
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
        /* 分支箭头（▶/▼）由 _BranchArrowTree.drawBranches 自绘——QSS 的
           image 不支持 data URI（曾用 data:image/svg+xml 写法：Qt 样式表
           解析器不吃，启动即刷 "Could not parse stylesheet" 警告，箭头也
           从未渲染出来），勿改回 QSS data URI 写法 */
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

        # 目录行内操作图标（💾 保存 / 🔄 刷新，常驻右缘，原编辑器工具栏按钮迁此）：
        # 保存转发 save_requested 给面板；刷新只刷被点的那个目录子树
        self._action_delegate = DirectoryActionDelegate(self.tree)
        self._action_delegate.save_clicked.connect(lambda _path: self.save_requested.emit())
        self._action_delegate.refresh_clicked.connect(self._refresh_dir_by_path)
        self.tree.setItemDelegate(self._action_delegate)

        layout.addWidget(self.tree, 1)
        self.file_search.active_changed.connect(self.tree.setHidden)
        self.file_search.active_changed.connect(
            lambda active: layout.setStretch(0, 1 if active else 0))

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
        self.file_search.set_root(path)
        # delegate 只在根目录节点画 💾/🔄 双图标（用户拍板：子目录不加图标）
        self._action_delegate.root_path = path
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
        root_item.setToolTip(0, _dir_tooltip(self._root_path))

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
            # 子目录不提图标（双图标只在根目录节点，见 set_root_path 的 delegate 同步）
            dir_item.setToolTip(0, dir_path)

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

    def _refresh_subtree(self, item: QTreeWidgetItem) -> None:
        """只刷新该目录子树：摘掉全部子节点重载，其它目录与展开状态不动。

        「🔄 刷新」图标 / 目录右键菜单的刷新语义（原工具栏刷新按钮是整棵树重载）。
        """
        path = item.data(0, Qt.ItemDataRole.UserRole)
        if not path or not os.path.isdir(path):
            return
        item.takeChildren()
        self._load_children(item, path)

    def _refresh_dir_by_path(self, path: str) -> None:
        """delegate 图标点击（带路径）→ 定位节点后刷新该目录子树。"""
        item = self._find_item_by_path(path)
        if item is not None:
            self._refresh_subtree(item)

    def _find_item_by_path(self, path: str) -> QTreeWidgetItem | None:
        """按 UserRole 路径查找节点（树规模有限，递归小扫描即可）。"""
        def scan(item: QTreeWidgetItem) -> QTreeWidgetItem | None:
            if item.data(0, Qt.ItemDataRole.UserRole) == path:
                return item
            for i in range(item.childCount()):
                found = scan(item.child(i))
                if found is not None:
                    return found
            return None

        for i in range(self.tree.topLevelItemCount()):
            found = scan(self.tree.topLevelItem(i))
            if found is not None:
                return found
        return None

    def get_selected_path(self) -> str:
        """获取当前选中的路径"""
        items = self.tree.selectedItems()
        if items:
            return items[0].data(0, Qt.ItemDataRole.UserRole) or ""
        return ""

    # ── 右键菜单 ──

    def _show_context_menu(self, position) -> None:
        """显示右键菜单（构建在 _build_context_menu，便于离屏断言菜单内容）"""
        item = self.tree.itemAt(position)
        if not item:
            return

        path = item.data(0, Qt.ItemDataRole.UserRole)
        if not path:
            return

        menu = self._build_context_menu(item, path, os.path.isdir(path))
        menu.exec(self.tree.viewport().mapToGlobal(position))

    def build_file_menu(self, path: str, *, parent=None, save=None, reload=None) -> QMenu:
        """按路径构建文件菜单，供文件树和编辑器标签共同使用，无需树节点。"""
        return self._build_context_menu(None, path, False, parent=parent,
                                        save=save, reload=reload)

    def _build_context_menu(self, item: QTreeWidgetItem | None, path: str,
                            is_dir: bool, *, parent=None, save=None, reload=None) -> QMenu:
        """构建右键菜单（纯构建不弹窗）。"""
        return build_path_menu(self, path, parent=parent or self, is_dir=is_dir,
            save=save or (self.save_requested.emit if is_dir else lambda: self.save_file_requested.emit(path)),
            reload=reload or ((lambda: self._refresh_subtree(item)) if is_dir else lambda: self.reload_file_requested.emit(path)),
            preview=self.preview_requested.emit, up=(self._can_go_up, self.go_up_one_level),
            root=(self._can_go_to_root, self.go_to_root), set_base=self._set_base_dir)

    def _set_base_dir(self, dir_path: str) -> None:
        """设置基目录 → 把所选目录作为一个独立项目空间打开。

        与「回到上一级/回到根目录」的轻量导航不同：这里不再重挂当前文件树，
        而是发出 base_dir_as_project_selected，由 MainWindow 把它当作独立项目
        （独立工作界面/控制台/AI/环境变量）打开在「开始工作」里，且不进项目列表。
        """
        if not dir_path or not os.path.isdir(dir_path):
            return
        # 不 set_root_path（新项目自己的编辑器激活时以该目录为根，原树保持不动）
        self.base_dir_as_project_selected.emit(dir_path)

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

    @property
    def _clipboard(self):
        return self._file_actions.clipboard

    @_clipboard.setter
    def _clipboard(self, value):
        self._file_actions.clipboard = value

    def _on_files_changed(self, path):
        self.file_created.emit(path)
        self.refresh()

    def _on_file_renamed(self, path, new_path):
        item = self._find_item_by_path(path)
        if item is not None:
            self._retarget_item(item, path, new_path)
            item.setText(0, os.path.basename(new_path))
        self.file_renamed.emit(path, new_path)
        self.file_created.emit(new_path)

    def _create_new_file(self, path):
        return self._file_actions._create_new_file(path)

    def _create_new_folder(self, path):
        return self._file_actions._create_new_folder(path)

    def _open_with(self, path):
        return self._file_actions._open_with(path)

    def _open_in_explorer(self, path):
        return self._file_actions._open_in_explorer(path)

    def _cut_item(self, path):
        return self._file_actions._cut_item(path)

    def _copy_item(self, path):
        return self._file_actions._copy_item(path)

    def _paste_item(self, path):
        return self._file_actions._paste_item(path)

    def _copy_path(self, path):
        return self._file_actions._copy_path(path)

    def _copy_relative_path(self, path):
        return self._file_actions._copy_relative_path(path)

    def _rename_item(self, path):
        return self._file_actions._rename_item(path)

    def _delete_item(self, path):
        return self._file_actions._delete_item(path)

    def _retarget_item(self, item: QTreeWidgetItem, old_path: str, new_path: str) -> None:
        """目录改名时同步已加载的后代路径。"""
        path = item.data(0, Qt.ItemDataRole.UserRole)
        if path:
            relative = os.path.relpath(path, old_path)
            target = new_path if relative == "." else os.path.join(new_path, relative)
            item.setData(0, Qt.ItemDataRole.UserRole, target)
            item.setToolTip(0, target)
        for index in range(item.childCount()):
            self._retarget_item(item.child(index), old_path, new_path)

    def _on_file_deleted(self, path):
        item = self._find_item_by_path(path)
        if item is None:
            return
        vertical, horizontal = self.tree.verticalScrollBar(), self.tree.horizontalScrollBar()
        scroll_y, scroll_x = vertical.value(), horizontal.value()
        parent = item.parent()
        if parent is not None:
            parent.takeChild(parent.indexOfChild(item))
        else:
            self.tree.takeTopLevelItem(self.tree.indexOfTopLevelItem(item))
        vertical.setValue(scroll_y)
        horizontal.setValue(scroll_x)
