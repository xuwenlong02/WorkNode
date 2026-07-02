"""库管理 - PR 详情表格数据模型

基于 QStandardItemModel，避免 QTableWidget.setItem 逐格插入卡顿。
列：标题 | 状态 | 创建时间 | CI | 合并检查 | 可合并 | 非FF | 讨论
"""

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QStandardItemModel, QStandardItem, QColor

from models.data_models import MergeRequest


# 列定义：(标题, dataclass 属性名)
PR_COLUMNS = [
    ("标题", "title"),
    ("状态", "state"),
    ("创建者", "author"),  # 用户名/创建时间/邮箱 多行
    ("CI/合并", "ci_merge"),  # CI + 可合并 + 合并检查 合并为一列
    ("Labels", "labels"),
    ("PR 地址", "url"),
]

_STATE_COLORS = {
    "opened": QColor("#27ae60"),
    "merged": QColor("#8e44ad"),
    "closed": QColor("#e74c3c"),
}


def _check_text(passed) -> str:
    if passed is True:
        return "✅"
    if passed is False:
        return "❌"
    return "-"


def _check_color(passed) -> QColor:
    if passed is True:
        return QColor("#27ae60")
    if passed is False:
        return QColor("#e74c3c")
    return QColor("#95a5a6")


class PRTableModel(QStandardItemModel):
    """PR 详情表格模型。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setHorizontalHeaderLabels([c[0] for c in PR_COLUMNS])
        self._prs: list[MergeRequest] = []

    def set_prs(self, prs: list[MergeRequest]) -> None:
        """批量加载 PR 列表（clear 自带重置，无需手动 begin/endResetModel）"""
        self.clear()
        self.setHorizontalHeaderLabels([c[0] for c in PR_COLUMNS])
        self._prs = list(prs)
        for pr in prs:
            row_items = []
            # 标题列：允许多行换行显示
            title_item = QStandardItem(pr.title)
            title_item.setEditable(False)
            row_items.append(title_item)
            # 状态列：带颜色
            state_item = QStandardItem(pr.state)
            state_item.setForeground(_STATE_COLORS.get(pr.state, QColor("#7f8c8d")))
            state_item.setEditable(False)
            row_items.append(state_item)
            # 创建者列：紧凑单行 "用户名（邮箱）创建时间：2026-07-01"
            name = pr.author_name or "未知"
            email_part = f"（{pr.author_email}）" if pr.author_email else ""
            created = pr.created_at[:10] if pr.created_at else ""
            time_part = f" 创建时间：{created}" if created else ""
            author_text = f"{name}{email_part}{time_part}" if (email_part or time_part) else name
            author_item = QStandardItem(author_text)
            author_item.setEditable(False)
            author_item.setToolTip(author_text)
            row_items.append(author_item)
            # CI/合并列：多行显示，icon 列对齐（"CI:"补全角空格对齐"可合并:"）
            ci_text = _check_text(pr.ci_state_passed)
            merge_ok = (pr.can_merge_check is True) and (pr.mergeable is True)
            merge_text = _check_text(merge_ok)
            # "CI:" 2字 + 冒号 = 3字符，"可合并:" 3字 + 冒号 = 4字符，补1全角空格对齐
            ci_item = QStandardItem(f"CI:　{ci_text}\n可合并: {merge_text}")
            ci_item.setEditable(False)
            ci_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            ci_item.setToolTip(f"CI: {ci_text}  可合并: {merge_text}")
            row_items.append(ci_item)
            # Labels 列：一行一个标签，存 LabelInfo 列表，由 delegate 渲染颜色
            labels_item = QStandardItem()
            labels_item.setData(pr.labels, Qt.ItemDataRole.UserRole)  # 存原始 LabelInfo 列表
            labels_item.setEditable(False)
            # text 用于复制和尺寸提示
            labels_item.setText("\n".join(lb.name for lb in pr.labels) if pr.labels else "")
            row_items.append(labels_item)
            # PR 地址列：存完整 URL
            url_item = QStandardItem(pr.url or "")
            url_item.setEditable(False)
            url_item.setForeground(QColor("#3498db"))
            url_item.setToolTip("双击行打开，右键复制")
            row_items.append(url_item)
            self.appendRow(row_items)

    def _check_item(self, passed) -> QStandardItem:
        """构造检查列单元格：✅/❌/- 居中"""
        item = QStandardItem(_check_text(passed))
        item.setForeground(_check_color(passed))
        item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
        item.setEditable(False)
        return item

    def _plain(self, text: str) -> QStandardItem:
        item = QStandardItem(text)
        item.setEditable(False)
        return item

    def get_pr(self, row: int) -> MergeRequest | None:
        if 0 <= row < len(self._prs):
            return self._prs[row]
        return None
