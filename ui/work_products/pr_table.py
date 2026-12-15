"""PR 表格：数据模型 + 表格视图（自 ui/work_products.py 整段搬移，行为不变）。

- ``PRTableModel``：原 ``_PRTableModel``（QAbstractTableModel，列定义/状态色/
  显示文本），仅类名转公开（模块内不再需要私有前缀）。
- ``PRTableView``：原面板的左半区——「PR 列表」标签 + QTableView + 复制按钮族
  （Ctrl+C 单元格 / 复制选中行 / 复制全部 / 右键菜单 / 双击开浏览器）。
  复制与打开动作的日志经 ``log_signal`` 上抛，宿主接 Log Dock。
"""

from ui.i18n import tr
import webbrowser
from typing import Optional

from PyQt6.QtCore import Qt, pyqtSignal, QAbstractTableModel, QModelIndex
from PyQt6.QtGui import QColor, QFont, QKeySequence, QShortcut
from ui.widgets.qt import (
    QAbstractItemView,
    QApplication,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMenu,
    QMessageBox,
    QPushButton,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from core.project.schedule_parser import PRInfo


# ---------------------------------------------------------------------------
# 表格模型（高效，避免逐格 setItem）
# ---------------------------------------------------------------------------
class PRTableModel(QAbstractTableModel):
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

    # 状态颜色（功能色，不随主题）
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


class PRTableView(QWidget):
    """PR 列表视图：表格 + 复制按钮族 + 右键菜单 + 双击打开（原左半区整段搬移）"""

    log_signal = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        layout.addWidget(QLabel(tr("PR 列表")))

        self.table = QTableView()
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.table.setWordWrap(True)
        self.table.setTextElideMode(Qt.TextElideMode.ElideNone)

        # 列宽
        header = self.table.horizontalHeader()
        for i, (_title, _attr, width) in enumerate(PRTableModel.COLUMNS):
            header.setSectionResizeMode(i, QHeaderView.ResizeMode.Interactive)
            self.table.setColumnWidth(i, width)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        header.setStretchLastSection(True)
        self.table.verticalHeader().setDefaultSectionSize(34)

        # 模型
        self._model = PRTableModel(self)
        self.table.setModel(self._model)

        # 事件
        self.table.doubleClicked.connect(self._on_cell_double_clicked)
        self.table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._show_context_menu)
        self._copy_shortcut = QShortcut(QKeySequence.StandardKey.Copy, self.table)
        self._copy_shortcut.activated.connect(self._copy_selected_cell)

        layout.addWidget(self.table, 1)

        # 底部操作栏
        bottom_layout = QHBoxLayout()
        bottom_layout.setSpacing(8)
        self.copy_btn = QPushButton(tr("📋 复制选中行"))
        self.copy_btn.clicked.connect(self._copy_selected)
        bottom_layout.addWidget(self.copy_btn)
        self.copy_all_btn = QPushButton(tr("📋 复制全部"))
        self.copy_all_btn.clicked.connect(self._copy_all)
        bottom_layout.addWidget(self.copy_all_btn)
        bottom_layout.addStretch()
        layout.addLayout(bottom_layout)

    # ------------------------------------------------------------------
    # 数据
    # ------------------------------------------------------------------
    def set_prs(self, prs: list[PRInfo]) -> None:
        """批量刷新表格数据"""
        self._model.set_prs(prs)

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
        act_copy_cell = menu.addAction(tr("复制单元格")) if cell_text else None
        act_copy_row = menu.addAction(tr("复制整行"))
        menu.addSeparator()
        act_copy_url = menu.addAction(tr("复制 PR 地址")) if pr.url else None
        act_open = menu.addAction(tr("在浏览器打开")) if pr.url else None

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
            QMessageBox.information(self, tr("提示"), tr("请先选择要复制的行"))
            return

        lines = []
        for row in sorted(selected_rows):
            lines.append(self._format_pr_line(row))

        QApplication.clipboard().setText("\n".join(lines))
        self.log_signal.emit(f"已复制 {len(selected_rows)} 条 PR 信息到剪贴板\n")

    def _copy_all(self) -> None:
        """复制所有 PR 信息到剪贴板"""
        if not self._model._prs:
            QMessageBox.information(self, tr("提示"), tr("当前没有可复制的 PR 信息"))
            return

        lines = []
        for row in range(len(self._model._prs)):
            lines.append(self._format_pr_line(row))

        QApplication.clipboard().setText("\n".join(lines))
        self.log_signal.emit(f"已复制全部 {len(self._model._prs)} 条 PR 信息到剪贴板\n")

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
