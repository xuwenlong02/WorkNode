# -*- coding: utf-8 -*-
"""技能测试实验室 — 用例表格 + 手动/AI 增删 + 运行/停止 + 汇总 + 历史报告。

纯展示/编辑组件：AI 起跑、成本闸门、SkillTestRunner 接线全在面板
（``ui/skill_manager``）；本组件持有当前用例清单（``cases()``/``set_cases``）
与最近判定（``set_verdicts``/``update_verdict``）。

信号：
- ``run_tests()``：▶ 运行测试（面板弹成本闸门后接线执行器）。
- ``stop_requested()``：⏹ 停止。
- ``supplement()``：🎲 AI 补充用例。
- ``cases_changed()``：用例清单被增/删/改（面板持久化 skill-tests.json）。
- ``history_selected(object)``：历史报告下拉选中（Path）。
"""
from ui.i18n import tr
from pathlib import Path

from PyQt6.QtCore import pyqtSignal
from ui.widgets.buttons import set_primary
from ui.widgets.combo_box import ChoiceBox
from ui.widgets.list_style import configure_list_table
from ui.widgets.qt import (
    QDialog, QDialogButtonBox, QHBoxLayout, QHeaderView, QLabel,
    QLineEdit, QMessageBox, QPlainTextEdit, QPushButton, QAbstractItemView,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from core.skill_testing import CATEGORIES, VERDICT_BADGES, summary_counts

_BTN_MIN_H = 32
_INPUT_MIN_H = 36
_MULTILINE_MIN_H = 110

_HEADERS = ['用例', '类别', '输入', '期望', '判定']
_HISTORY_PLACEHOLDER = '— 历史报告 —'


class CaseEditDialog(QDialog):
    """单个用例的引导式编辑（标签独占一行；id 必填且不与其他用例重复）。"""

    def __init__(self, parent=None, case=None, existing_ids=(), current_id=''):
        super().__init__(parent)
        self.setWindowTitle(tr('编辑测试用例'))
        self.setMinimumWidth(520)
        self._existing_ids = set(existing_ids) - {current_id}
        self._case = dict(case or {})

        root = QVBoxLayout(self)
        root.setSpacing(8)

        root.addWidget(QLabel(tr('用例 ID（英文/数字/连字符，如 login-empty-input）')))
        self.id_edit = QLineEdit(self._case.get('id', ''))
        self.id_edit.setMinimumHeight(_INPUT_MIN_H)
        self.id_edit.setPlaceholderText('case-id')
        root.addWidget(self.id_edit)

        root.addWidget(QLabel(tr('类别')))
        self.category_combo = ChoiceBox()
        self.category_combo.setMinimumHeight(_INPUT_MIN_H)
        for cat in CATEGORIES:
            self.category_combo.addItem(cat)
        if self._case.get('category') in CATEGORIES:
            self.category_combo.setCurrentText(self._case['category'])
        root.addWidget(self.category_combo)

        root.addWidget(QLabel(tr('用户输入（喂给技能的场景描述）')))
        self.input_edit = QPlainTextEdit(self._case.get('input', ''))
        self.input_edit.setMinimumHeight(_MULTILINE_MIN_H)
        root.addWidget(self.input_edit)

        root.addWidget(QLabel(tr('期望行为（判定依据；negative 类 = 期望不触发）')))
        self.expected_edit = QPlainTextEdit(self._case.get('expected', ''))
        self.expected_edit.setMinimumHeight(_MULTILINE_MIN_H)
        root.addWidget(self.expected_edit)

        self.buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        root.addWidget(self.buttons)
        self.id_edit.textChanged.connect(self._refresh_ok)
        self._refresh_ok()

    def _refresh_ok(self) -> None:
        ok = bool(self._clean_id()) and self._clean_id() not in self._existing_ids
        self.buttons.button(QDialogButtonBox.StandardButton.Ok).setEnabled(ok)

    def _clean_id(self) -> str:
        return self.id_edit.text().strip()

    def case(self) -> dict:
        """对话框产出的用例 dict（输入/期望 strip；类别取下拉值）。"""
        return {
            'id': self._clean_id(),
            'category': self.category_combo.currentText(),
            'input': self.input_edit.toPlainText().strip(),
            'expected': self.expected_edit.toPlainText().strip(),
        }


class SkillTestLab(QWidget):
    """测试实验室：用例表格（权威清单在内存）+ 判定列 + 历史。"""

    run_tests = pyqtSignal()
    stop_requested = pyqtSignal()
    supplement = pyqtSignal()
    cases_changed = pyqtSignal()
    history_selected = pyqtSignal(object)   # Path

    def __init__(self, parent=None):
        super().__init__(parent)
        self._cases: list[dict] = []
        self._verdicts: dict[str, tuple] = {}   # {case_id: (verdict, reason)}
        self._loading_history = False

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(8)
        root.addLayout(self._build_toolbar())
        root.addWidget(self._build_table(), 1)
        self.summary_label = QLabel(tr('共 0 条用例'))
        root.addWidget(self.summary_label)
        root.addLayout(self._build_history_row())

    # ---- 构建区块 ----

    def _build_toolbar(self) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setSpacing(8)
        self.add_btn = QPushButton(tr('➕ 手动添加'))
        self.add_btn.setMinimumHeight(_BTN_MIN_H)
        self.add_btn.clicked.connect(self._on_add_clicked)
        row.addWidget(self.add_btn)
        self.delete_btn = QPushButton(tr('🗑 删除选中'))
        self.delete_btn.setMinimumHeight(_BTN_MIN_H)
        self.delete_btn.clicked.connect(self._on_delete_clicked)
        row.addWidget(self.delete_btn)
        self.supplement_btn = QPushButton(tr('🎲 AI 补充用例'))
        self.supplement_btn.setMinimumHeight(_BTN_MIN_H)
        self.supplement_btn.clicked.connect(self.supplement.emit)
        row.addWidget(self.supplement_btn)
        row.addStretch()
        self.run_btn = QPushButton(tr('▶ 运行测试'))
        self.run_btn.setMinimumHeight(_BTN_MIN_H)
        set_primary(self.run_btn)
        self.run_btn.clicked.connect(self.run_tests.emit)
        row.addWidget(self.run_btn)
        self.stop_btn = QPushButton(tr('⏹ 停止'))
        self.stop_btn.setMinimumHeight(_BTN_MIN_H)
        self.stop_btn.setVisible(False)
        self.stop_btn.clicked.connect(self.stop_requested.emit)
        row.addWidget(self.stop_btn)
        return row

    def _build_table(self) -> QTableWidget:
        self.table = QTableWidget(0, len(_HEADERS))
        self.table.setHorizontalHeaderLabels(_HEADERS)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setStretchLastSection(False)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        configure_list_table(self.table)
        self.table.itemDoubleClicked.connect(self._on_item_double_clicked)
        return self.table

    def _build_history_row(self) -> QHBoxLayout:
        row = QHBoxLayout()
        row.addWidget(QLabel(tr('历史报告：')))
        self.history_combo = ChoiceBox()
        self.history_combo.setMinimumHeight(_INPUT_MIN_H)
        self.history_combo.setMinimumWidth(280)
        self.history_combo.currentIndexChanged.connect(self._on_history_changed)
        row.addWidget(self.history_combo)
        row.addStretch()
        return row

    # ---- 公共接口 ----

    def set_cases(self, cases: list) -> None:
        """装载用例清单（清判定列；面板随后可 set_verdicts 回填报告）。"""
        self._cases = [dict(case) for case in (cases or [])]
        self._verdicts = {}
        self._rebuild_table()

    def cases(self) -> list:
        return [dict(case) for case in self._cases]

    def set_verdicts(self, report: dict) -> None:
        """批量回填判定（report = ``load_report`` 产物）。"""
        self._verdicts = {entry['id']: (entry.get('verdict', ''), entry.get('reason', ''))
                          for entry in (report or {}).get('cases') or []
                          if entry.get('id')}
        self._refresh_verdict_column()
        self._refresh_summary()

    def update_verdict(self, case_id: str, verdict: str, reason: str = '') -> None:
        """单用例判定更新（执行器 on_case_result 就地翻行）。"""
        self._verdicts[case_id] = (verdict, reason)
        self._refresh_verdict_column()
        self._refresh_summary()

    def set_history(self, run_dirs: list) -> None:
        """历史报告下拉（新→旧；index 0 为占位）。"""
        self._loading_history = True
        self.history_combo.clear()
        self.history_combo.addItem(_HISTORY_PLACEHOLDER, None)
        for run_dir in run_dirs or []:
            self.history_combo.addItem(run_dir.name, run_dir)
        self._loading_history = False

    def set_running(self, running: bool) -> None:
        self.run_btn.setVisible(not running)
        self.stop_btn.setVisible(running)

    # ---- 内部 ----

    def _rebuild_table(self) -> None:
        self.table.setRowCount(len(self._cases))
        for row, case in enumerate(self._cases):
            for col, text in enumerate((case.get('id', ''), case.get('category', ''),
                                        case.get('input', ''), case.get('expected', ''))):
                item = QTableWidgetItem(text)
                item.setToolTip(text)
                self.table.setItem(row, col, item)
            self.table.setItem(row, 4, self._verdict_item(case.get('id', '')))
        self._refresh_summary()

    def _verdict_item(self, case_id: str) -> QTableWidgetItem:
        verdict, reason = self._verdicts.get(case_id, ('', ''))
        item = QTableWidgetItem(VERDICT_BADGES.get(verdict, '') if verdict else '·')
        if reason:
            item.setToolTip(reason)
        return item

    def _refresh_verdict_column(self) -> None:
        for row in range(self.table.rowCount()):
            item = self.table.item(row, 0)
            case_id = item.text() if item else ''
            self.table.setItem(row, 4, self._verdict_item(case_id))

    def _refresh_summary(self) -> None:
        cases = [{'verdict': self._verdicts.get(c.get('id', ''), ('',))[0]} for c in self._cases]
        counts = summary_counts({'cases': cases})
        self.summary_label.setText(
            f"共 {counts['total']} 条 · ✅ {counts['pass']} · ❌ {counts['fail']} · "
            f"⚠️ {counts['error']} · ❓ {counts['inconclusive']} · 待跑 {counts['pending']}")

    def _on_add_clicked(self) -> None:
        dialog = CaseEditDialog(self, existing_ids={c.get('id') for c in self._cases})
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self._cases.append(dialog.case())
            self._rebuild_table()
            self.cases_changed.emit()

    def _on_delete_clicked(self) -> None:
        rows = sorted({index.row() for index in self.table.selectedIndexes()}, reverse=True)
        if not rows:
            return
        if QMessageBox.question(
                self, tr('删除用例'), f'确定删除选中的 {len(rows)} 条用例？',
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        ) != QMessageBox.StandardButton.Yes:
            return
        for row in rows:
            del self._cases[row]
        self._rebuild_table()
        self.cases_changed.emit()

    def _on_item_double_clicked(self, item) -> None:
        row = item.row()
        if not 0 <= row < len(self._cases):
            return
        case = self._cases[row]
        dialog = CaseEditDialog(self, case=case,
                                existing_ids={c.get('id') for c in self._cases},
                                current_id=case.get('id', ''))
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self._cases[row] = dialog.case()
            self._rebuild_table()
            self.cases_changed.emit()

    def _on_history_changed(self, index: int) -> None:
        if self._loading_history or index <= 0:
            return
        run_dir = self.history_combo.itemData(index)
        if run_dir is not None:
            self.history_selected.emit(run_dir)
