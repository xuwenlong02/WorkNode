"""「占用与清理」对话框 — 各项目 ``.worknode`` 的磁盘占用展示 + AI 辅助文件 / 临时目录的一键清理。

统计和删除都比较重（大项目有几十万个文件），一律放后台线程（``run_cpu``），界面只管
表格、进度和确认。纯 QtWidgets，零 WebEngine（可在离屏 / 沙箱构造；验证时把 ``run``
换成同步执行）。数据与清理规则都在 ``core.project.worknode_storage``，本文件不含业务判断。
"""
from __future__ import annotations

from ui.i18n import tr
import os

from PyQt6.QtCore import QObject, Qt, pyqtSignal
from ui.widgets.qt import (
    QAbstractItemView,
    QDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from core.ai_module import is_claude_running
from core.project import worknode_storage
from utils.async_worker import run_cpu

# 表格列（顺序即列序；验证脚本按它断言表头）
STORAGE_COLUMNS = ["清理", "项目", "AI 辅助文件", "临时目录残留", "其它（运行数据）", "合计"]
CHECK_COL, PROJECT_COL, AI_WORK_COL, TMP_COL, OTHER_COL, TOTAL_COL = range(len(STORAGE_COLUMNS))
ACTIVE_TOOLTIP = "该项目 AI 正在运行，结束后再清理"
NOTHING_TOOLTIP = "没有可清理的内容"
#: 明细里最多列出几项
DETAIL_ITEMS = 10


class _Progress(QObject):
    """后台线程里的进度回调：``step.emit(done)`` 跨线程回到界面。"""

    step = pyqtSignal(object)


def project_is_active(project_dir) -> bool:
    """该项目（含其任意 run）当前有没有 AI 在跑。key 规则见 core.ai_module 的多项目并行。"""
    return is_claude_running(os.path.normcase(os.path.abspath(project_dir)))


class StorageDialog(QDialog):
    """先看占用，再勾选清理；打开时现算（每次打开都是最新）。"""

    def __init__(self, workspace_dir, entries, parent=None, *, run=run_cpu, is_active=project_is_active):
        super().__init__(parent)
        self._workspace_dir = workspace_dir or ""
        self._entries = list(entries)
        self._run = run
        self._is_active = is_active
        self._usages: list[worknode_storage.ProjectUsage] = []
        self._active: dict[str, bool] = {}
        self._busy = False
        self._job = None   # 持有后台任务的信号对象，别让 GC 提前回收
        self._notice = ""  # 清理结果，等重新统计完成后显示
        self.setWindowTitle(tr("占用与清理 — .worknode"))
        self.resize(1000, 560)
        self.setMinimumSize(760, 420)
        self._build_ui()
        self.refresh()

    # ---- 公共接口 ----

    def refresh(self) -> None:
        """后台统计所有项目（含子项目）的 ``.worknode``。"""
        if self._busy:
            return
        self._busy = True
        self._sync_buttons()
        self.status_label.setText(tr("正在统计各项目 .worknode 的占用…"))
        self._progress = _Progress()
        self._progress.step.connect(self._on_scan_progress)
        self._job = self._run(worknode_storage.scan, self._on_scanned, self._on_failed,
                              args=(self._workspace_dir, self._entries),
                              kwargs={"on_progress": self._progress.step.emit})

    def clean(self) -> None:
        """清理勾选的项目：确认 → 后台删除 → 重新统计。"""
        if self._busy:
            return
        projects = self.selected_projects()
        if not projects:
            self.status_label.setText(tr("请先勾选要清理的项目。"))
            return
        keep_days = self.keep_days.value()
        text = f"将永久删除 {len(projects)} 个项目的 AI 辅助文件和临时目录残留"
        if keep_days == 0:
            expected = sum(usage.cleanable_total for usage in self._usages
                           if usage.project_dir in projects)
            if expected:
                text += f"，约 {worknode_storage.format_size(expected)}"
        text += "。\n\n不进回收站，删除后无法恢复。"
        if keep_days:
            text += f"\n保留最近 {keep_days} 天内修改的内容。"
        answer = QMessageBox.question(
            self, tr("确认清理"), text,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        self._busy = True
        self._sync_buttons()
        self._clean_total = len(projects)
        self.status_label.setText(f"正在清理 {len(projects)} 个项目…")
        self._progress = _Progress()
        self._progress.step.connect(self._on_clean_progress)
        # 哪些项目 AI 正在运行：在界面线程判定，后台线程里只查表
        active = [path for path in projects if self._is_active(path)]
        self._job = self._run(worknode_storage.cleanup_many, self._on_cleaned, self._on_failed,
                              args=(projects,),
                              kwargs={"active": active, "keep_days": keep_days,
                                      "on_progress": self._progress.step.emit})

    def selected_projects(self) -> list[str]:
        """勾选了且允许清理的项目目录（表格顺序）。"""
        projects = []
        for row in range(self.table.rowCount()):
            check = self.table.item(row, CHECK_COL)
            if (check is not None and check.checkState() == Qt.CheckState.Checked
                    and check.flags() & Qt.ItemFlag.ItemIsEnabled):
                projects.append(self.table.item(row, PROJECT_COL).data(Qt.ItemDataRole.UserRole))
        return projects

    def status_text(self) -> str:
        """状态行纯文本（供验证断言）。"""
        return self.status_label.text()

    def summary_text(self) -> str:
        return self.summary_label.text()

    def is_busy(self) -> bool:
        return self._busy

    # ---- 信号槽 ----

    def _on_scan_progress(self, done) -> None:
        if self._busy:
            self.status_label.setText(f"正在统计各项目 .worknode 的占用… 已统计 {done} 个")

    def _on_scanned(self, usages) -> None:
        self._busy = False
        self._usages = list(usages)
        self._fill_table()
        self.status_label.setText(self._notice or f"统计完成：{len(self._usages)} 个 .worknode")
        self._notice = ""
        self._sync_buttons()

    def _on_clean_progress(self, done) -> None:
        if self._busy:
            self.status_label.setText(f"正在清理… 已完成 {done}/{self._clean_total} 个项目")

    def _on_cleaned(self, results) -> None:
        self._busy = False
        freed = sum(result.freed_bytes for result in results)
        kept = sum(result.kept_recent for result in results)
        problems = [text for result in results for text in (*result.skipped, *result.failed)]
        text = f"已释放 {worknode_storage.format_size(freed)}"
        if kept:
            text += f"，按保留期留下了 {kept} 项"
        text += "。"
        if problems:
            text += " " + "；".join(problems[:DETAIL_ITEMS]) + ("…" if len(problems) > DETAIL_ITEMS else "")
        self._notice = text
        self.refresh()

    def _on_failed(self, message: str) -> None:
        self._busy = False
        self.status_label.setText("操作失败：" + message)
        self._sync_buttons()

    def _on_selection(self) -> None:
        row = self.table.currentRow()
        if row < 0 or row >= len(self._usages):
            self.detail_label.setText("")
            return
        usage = self._usages[row]
        name = worknode_storage.display_name(usage.project_dir, self._workspace_dir)
        if usage.ai_work_top:
            items = " · ".join(f"{item} {worknode_storage.format_size(size)}" for item, size in usage.ai_work_top)
            self.detail_label.setText(f"「{name}」的 AI 辅助目录里最大：{items}")
        else:
            self.detail_label.setText(f"「{name}」的 AI 辅助目录是空的。")

    # ---- 内部 ----

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)

        intro = QLabel(tr("统计每个项目 .worknode 的占用。可清理的是 AI 辅助文件（草稿、命令输出、日志、"
                       "修改前备份）和续接会话留下的临时目录；会话、输出等运行数据不在这里删除。"))
        intro.setObjectName("mutedText")
        intro.setWordWrap(True)
        root.addWidget(intro)

        self.summary_label = QLabel("")
        self.summary_label.setWordWrap(True)
        root.addWidget(self.summary_label)

        self.table = QTableWidget(0, len(STORAGE_COLUMNS))
        self.table.setObjectName("storageTable")
        self.table.setHorizontalHeaderLabels(STORAGE_COLUMNS)
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.verticalHeader().setVisible(False)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(PROJECT_COL, QHeaderView.ResizeMode.Stretch)
        header.setStretchLastSection(False)
        self.table.itemSelectionChanged.connect(self._on_selection)
        root.addWidget(self.table, 1)

        self.detail_label = QLabel("")
        self.detail_label.setObjectName("mutedText")
        self.detail_label.setWordWrap(True)
        root.addWidget(self.detail_label)

        options = QHBoxLayout()
        options.addWidget(QLabel(tr("保留最近")))
        self.keep_days = QSpinBox()
        self.keep_days.setRange(0, 365)
        self.keep_days.setValue(0)
        self.keep_days.setSuffix(" 天")
        self.keep_days.setToolTip(tr("0 = 全部删除；大于 0 时保留这段时间内修改过的内容"
                                  "（AI 可能还在用的草稿、最近的日志）"))
        options.addWidget(self.keep_days)
        options.addWidget(QLabel(tr("天内修改的内容")))
        options.addStretch()
        root.addLayout(options)

        self.status_label = QLabel("")
        self.status_label.setObjectName("storageStatus")
        self.status_label.setWordWrap(True)
        root.addWidget(self.status_label)

        buttons = QHBoxLayout()
        self.refresh_btn = QPushButton(tr("🔄 重新统计"))
        self.refresh_btn.clicked.connect(self.refresh)
        self.clean_btn = QPushButton(tr("🧹 清理所选"))
        self.clean_btn.setToolTip(tr("删除勾选项目的 AI 辅助文件和临时目录残留（不进回收站）"))
        self.clean_btn.clicked.connect(self.clean)
        close_btn = QPushButton(tr("关闭"))
        close_btn.clicked.connect(self.accept)
        buttons.addWidget(self.refresh_btn)
        buttons.addWidget(self.clean_btn)
        buttons.addStretch()
        buttons.addWidget(close_btn)
        root.addLayout(buttons)

    def _fill_table(self) -> None:
        self.table.setUpdatesEnabled(False)
        try:
            self.table.setRowCount(0)
            self._active = {}
            for usage in self._usages:
                active = bool(self._is_active(usage.project_dir))
                self._active[usage.project_dir] = active
                cleanable = usage.cleanable_total > 0
                row = self.table.rowCount()
                self.table.insertRow(row)

                check = QTableWidgetItem()
                flags = Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsUserCheckable
                if cleanable and not active:
                    flags |= Qt.ItemFlag.ItemIsEnabled  # 没有可清理的内容、或 AI 正在运行：不可勾选
                check.setFlags(flags)
                check.setCheckState(Qt.CheckState.Checked if cleanable and not active else Qt.CheckState.Unchecked)
                check.setToolTip(ACTIVE_TOOLTIP if active else NOTHING_TOOLTIP if not cleanable
                                 else "删除该项目的 AI 辅助文件和临时目录残留")
                self.table.setItem(row, CHECK_COL, check)

                name = QTableWidgetItem(worknode_storage.display_name(usage.project_dir, self._workspace_dir))
                name.setData(Qt.ItemDataRole.UserRole, usage.project_dir)
                name.setToolTip(self._row_tooltip(usage))
                self.table.setItem(row, PROJECT_COL, name)
                for column, size in ((AI_WORK_COL, usage.sizes.get(worknode_storage.AI_WORK, 0)),
                                     (TMP_COL, usage.cleanable.get(worknode_storage.TMP, 0)),
                                     (OTHER_COL, usage.other), (TOTAL_COL, usage.total)):
                    cell = QTableWidgetItem(worknode_storage.format_size(size) if size else "—")
                    cell.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                    self.table.setItem(row, column, cell)
        finally:
            self.table.setUpdatesEnabled(True)
        self.summary_label.setText(self._summary())

    def _summary(self) -> str:
        if not self._usages:
            return "没有找到带 .worknode 的项目。"
        total = sum(usage.total for usage in self._usages)
        ai_work = sum(usage.cleanable.get(worknode_storage.AI_WORK, 0) for usage in self._usages)
        tmp = sum(usage.cleanable.get(worknode_storage.TMP, 0) for usage in self._usages)
        text = (f"共 {len(self._usages)} 个 .worknode，合计 {worknode_storage.format_size(total)}。"
                f"可清理约 {worknode_storage.format_size(ai_work + tmp)}"
                f"（AI 辅助文件 {worknode_storage.format_size(ai_work)}"
                f" + 临时目录残留 {worknode_storage.format_size(tmp)}）。")
        if any(self._active.values()):
            text += "AI 正在运行的项目已跳过。"
        return text

    def _row_tooltip(self, usage) -> str:
        lines = [usage.project_dir]
        for name, size in sorted(usage.sizes.items(), key=lambda item: -item[1])[:DETAIL_ITEMS]:
            lines.append(f"{worknode_storage.category_label(name)}：{worknode_storage.format_size(size)}")
        return "\n".join(lines)

    def _sync_buttons(self) -> None:
        self.refresh_btn.setEnabled(not self._busy)
        self.clean_btn.setEnabled(not self._busy)
