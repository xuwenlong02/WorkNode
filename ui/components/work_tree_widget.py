"""工作树组件 — QTreeView + QStandardItemModel 实现"""

from ui.widgets.qt import QTreeView, QAbstractItemView
from PyQt6.QtCore import Qt, QModelIndex, pyqtSignal
from PyQt6.QtGui import QStandardItemModel, QStandardItem

from models.data_models import WorkStep, WorkStatus

# 状态图标映射
_STATUS_ICONS = {
    WorkStatus.NOT_STARTED: "⚪",
    WorkStatus.IN_PROGRESS: "🔵",
    WorkStatus.COMPLETED: "✅",
    WorkStatus.BLOCKED: "❌",
}


class WorkTreeWidget(QTreeView):
    """工作步骤树形控件，使用 MVC 模式管理 WorkStep 结构"""

    step_clicked = pyqtSignal(WorkStep)
    status_changed = pyqtSignal(WorkStep, WorkStatus)  # step, new_status
    # 右键某一行：携带该行的 WorkStep 与**全局**坐标（菜单在 start_work 里弹，
    # 这里只报告事件，不持有业务逻辑）。空白处右键不发（step_at 返回 None）。
    step_context_requested = pyqtSignal(object, object)  # WorkStep, QPoint(global)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setProperty('widgetRole', 'hierarchy')
        self.setHeaderHidden(True)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._model = QStandardItemModel()
        self.setModel(self._model)
        self.clicked.connect(self._on_clicked)
        # 右键菜单：交给宿主自己弹（本控件不 import 业务模块）
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self._on_context_menu)
        self._root_step: WorkStep | None = None

    @property
    def item_model(self) -> QStandardItemModel:
        """获取内部 QStandardItemModel（避免与父类 model() 方法冲突）"""
        return self._model

    def step_at(self, pos) -> WorkStep | None:
        """返回 ``pos``（viewport 坐标）命中行的 WorkStep；空白处返回 None。"""
        index = self.indexAt(pos)
        if not index.isValid():
            return None
        item = self._model.itemFromIndex(index)
        if item is None:
            return None
        step = item.data(Qt.ItemDataRole.UserRole)
        return step if isinstance(step, WorkStep) else None

    def build(self, project_name: str, root_step: WorkStep) -> None:
        """首次构建整个树"""
        self._model.clear()
        self._root_step = root_step

        root_item = QStandardItem(project_name)
        root_item.setData(root_step, Qt.ItemDataRole.UserRole)
        root_item.setEditable(False)
        self._model.appendRow(root_item)
        self._add_children(root_item, root_step)
        self.expandAll()

    def sync(self, new_root: WorkStep) -> None:
        """增量同步树：对比新旧结构，只更新变化的部分。若模型为空则回退到 build。

        同步后保持所有节点展开状态。
        """
        self._root_step = new_root
        root_item = self._model.invisibleRootItem().child(0)
        if root_item:
            # 更新根节点的数据
            root_item.setData(new_root, Qt.ItemDataRole.UserRole)
            self._sync_children(root_item, new_root)
            # 同步后保持所有节点展开
            self.expandAll()
        else:
            # 模型为空（如从未调用 build 或被意外清空），回退到全量构建
            self.build("", new_root)

    def update_step_status(self, title: str, new_status: WorkStatus) -> bool:
        """根据标题递归更新步骤状态图标，返回是否找到并更新"""
        for i in range(self._model.rowCount()):
            if self._update_status_recursive(self._model.item(i), title, new_status):
                return True
        return False

    # ---- 内部实现 ----

    def _sync_children(self, parent_item: QStandardItem, step: WorkStep) -> None:
        """递归同步子节点：清空重建，保证顺序与数据模型完全一致"""
        # 使用 removeRows 一次性清空所有子节点（比循环 removeRow 高效）
        parent_item.removeRows(0, parent_item.rowCount())

        # 按新顺序重新添加所有子节点
        for child in step.children:
            item = QStandardItem()
            item.setData(child, Qt.ItemDataRole.UserRole)
            item.setEditable(False)
            self._set_icon(item, child.status)
            parent_item.appendRow(item)
            # 递归同步孙子节点
            self._sync_children(item, child)

    def _add_children(self, parent_item: QStandardItem, step: WorkStep) -> None:
        """递归添加新节点（用于 build 首次构建）"""
        for child in step.children:
            item = QStandardItem()
            item.setData(child, Qt.ItemDataRole.UserRole)
            item.setEditable(False)
            self._set_icon(item, child.status)
            parent_item.appendRow(item)
            self._add_children(item, child)

    def _set_icon(self, item: QStandardItem, status: WorkStatus) -> None:
        icon = _STATUS_ICONS.get(status, "⚪")
        step = item.data(Qt.ItemDataRole.UserRole)
        if step:
            item.setText(f"{icon} {step.title}")

    def _on_context_menu(self, pos) -> None:
        """右键：命中行则先选中（视觉反馈），再报告全局坐标给宿主弹菜单。

        PyQt6 里右键**不会**触发 ``clicked``（实测），故这里不会与 ``step_clicked``
        重复；空白处右键直接忽略。
        """
        step = self.step_at(pos)
        if step is None:
            return
        index = self.indexAt(pos)
        if index.isValid():
            self.setCurrentIndex(index)
        self.step_context_requested.emit(step, self.viewport().mapToGlobal(pos))

    def _on_clicked(self, index: QModelIndex) -> None:
        item = self._model.itemFromIndex(index)
        if not item:
            return
        step = item.data(Qt.ItemDataRole.UserRole)
        if step:
            self.step_clicked.emit(step)

    def _update_status_recursive(
        self, item: QStandardItem, title: str, new_status: WorkStatus
    ) -> bool:
        """迭代遍历子树查找并更新状态（避免深层嵌套导致栈溢出）"""
        stack: list[QStandardItem] = [item]
        while stack:
            current = stack.pop()
            step = current.data(Qt.ItemDataRole.UserRole)
            if step and step.title == title:
                step.status = new_status
                self._set_icon(current, new_status)
                self.status_changed.emit(step, new_status)
                return True
            # 子节点入栈（反向以保证遍历顺序与递归一致）
            for i in range(current.rowCount() - 1, -1, -1):
                stack.append(current.child(i))
        return False
