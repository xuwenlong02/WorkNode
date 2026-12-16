# -*- coding: utf-8 -*-
"""技能检测中心 — 工具状态条 + 检测选项 + 问题卡片看板 + 应用已接受修改。

纯编排/展示组件：静态检测、外部工具运行、AI 审查、补丁落盘全部由面板
（``ui/skill_manager``）执行；本组件只收集选项（``detection_options``）、
展示 Issue 卡片（``SkillIssueCard``）、汇总决策（``decisions``）。

信号：
- ``run_detection(object)``：payload = {static, external, ai, requirement}。
- ``apply_requested()``：底部「应用 N 项已接受的修改」。
- ``install_requested(str)``：外部工具一键安装（tool key；面板经 run_cpu 跑
  ``pip_install``，shellcheck 弹安装指引）。
"""
from ui.i18n import tr
from PyQt6.QtCore import pyqtSignal
from ui.widgets.buttons import set_primary
from ui.widgets.qt import (
    QCheckBox, QHBoxLayout, QLabel, QLineEdit, QPushButton, QScrollArea,
    QVBoxLayout, QWidget, QPlainTextEdit,
)

from core.skill_external_tools import TOOLS
from core.skill_issues import SEVERITY_BADGES, Issue
from ui.components.skill_issue_card import SkillIssueCard

_BTN_MIN_H = 32
_INPUT_MIN_H = 32


class SkillIssueBoard(QWidget):
    """检测中心：选项 → 运行检测（面板）→ set_issues 展示 → 决策 → 应用。"""

    run_detection = pyqtSignal(object)
    apply_requested = pyqtSignal()
    install_requested = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._issues: list[Issue] = []
        self._cards: dict[str, SkillIssueCard] = {}
        self._tool_rows: dict[str, dict] = {}

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(8)
        root.addLayout(self._build_tool_bar())
        root.addLayout(self._build_options_row())
        root.addWidget(self._build_summary_bar())
        self._source_text = None
        self._source_path = 'SKILL.md'
        self.source_toggle = QPushButton(tr('显示检测原文'))
        self.source_toggle.setCheckable(True)
        self.source_preview = QPlainTextEdit()
        self.source_preview.setReadOnly(True)
        self.source_preview.setMinimumHeight(180)
        self.source_preview.setMaximumHeight(300)
        self.source_preview.setVisible(False)
        self.source_preview.setStyleSheet('font-family: Consolas, monospace;')
        self.source_toggle.toggled.connect(self._toggle_source)
        root.addWidget(self.source_toggle)
        root.addWidget(self.source_preview)
        root.addWidget(self._build_cards_area(), 1)
        root.addLayout(self._build_apply_row())

    # ---- 构建区块 ----

    def _build_tool_bar(self) -> QHBoxLayout:
        """外部工具状态条：每工具一行「名称 + 状态 + [安装/安装指引]」。"""
        row = QHBoxLayout()
        row.setSpacing(10)
        row.addWidget(QLabel(tr('外部工具：')))
        for key, spec in TOOLS.items():
            cells = {
                'status': QLabel(tr('⬜ 未检测')),
                'install': QPushButton(tr('安装')),
            }
            cells['install'].setToolTip(spec.install_hint)
            cells['install'].setMinimumHeight(_BTN_MIN_H)
            cells['install'].setVisible(False)
            cells['install'].clicked.connect(
                lambda _=False, k=key: self.install_requested.emit(k))
            self._tool_rows[key] = cells
            row.addWidget(QLabel(spec.display))
            row.addWidget(cells['status'])
            row.addWidget(cells['install'])
        row.addStretch()
        return row

    def _build_options_row(self) -> QHBoxLayout:
        """检测选项：☑静态 ☑外部 ☑AI + 自定义要求 + ▶ 运行检测。"""
        row = QHBoxLayout()
        row.setSpacing(8)
        self.static_chk = QCheckBox(tr('本地静态'))
        self.static_chk.setChecked(True)
        self.external_chk = QCheckBox(tr('外部工具'))
        self.external_chk.setChecked(True)
        self.ai_chk = QCheckBox(tr('AI 审查'))
        self.ai_chk.setChecked(True)
        row.addWidget(self.static_chk)
        row.addWidget(self.external_chk)
        row.addWidget(self.ai_chk)
        self.requirement_edit = QLineEdit()
        self.requirement_edit.setPlaceholderText(tr('自定义要求（可选，仅 AI 审查使用）'))
        self.requirement_edit.setMinimumHeight(_INPUT_MIN_H)
        self.requirement_edit.setClearButtonEnabled(True)
        row.addWidget(self.requirement_edit, 1)
        self.run_btn = QPushButton(tr('▶ 运行检测'))
        self.run_btn.setMinimumHeight(_BTN_MIN_H)
        set_primary(self.run_btn)
        self.run_btn.clicked.connect(self._on_run_clicked)
        row.addWidget(self.run_btn)
        return row

    def _build_summary_bar(self) -> QWidget:
        """汇总条：按严重度计数 + 已决定比例；AI note（模型备注）另起一行。"""
        block = QWidget()
        box = QVBoxLayout(block)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(2)
        self.summary_label = QLabel(tr('尚无检测结果'))
        self.note_label = QLabel('')
        self.note_label.setWordWrap(True)
        self.note_label.setStyleSheet('color: #6b7280; font-size: 12px;')
        self.note_label.setVisible(False)
        box.addWidget(self.summary_label)
        box.addWidget(self.note_label)
        return block

    def _build_cards_area(self) -> QScrollArea:
        """按 ## 小节分组的问题卡滚动区（空态占位）。"""
        self.empty_label = QLabel(tr('尚无检测结果——配置上方选项后点击「▶ 运行检测」。'))
        self.empty_label.setStyleSheet('color: #6b7280; padding: 16px;')
        self.cards_host = QWidget()
        self.cards_box = QVBoxLayout(self.cards_host)
        self.cards_box.setContentsMargins(0, 0, 0, 0)
        self.cards_box.setSpacing(8)
        self.cards_box.addWidget(self.empty_label)
        self.cards_box.addStretch()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(self.cards_host)
        return scroll

    def _build_apply_row(self) -> QHBoxLayout:
        row = QHBoxLayout()
        row.addStretch()
        self.apply_btn = QPushButton(tr('✅ 应用 0 项已接受的修改'))
        self.apply_btn.setMinimumHeight(_BTN_MIN_H)
        set_primary(self.apply_btn)
        self.apply_btn.setEnabled(False)
        self.apply_btn.clicked.connect(self.apply_requested.emit)
        row.addWidget(self.apply_btn)
        return row

    # ---- 公共接口 ----

    def set_tool_status(self, versions: dict) -> None:
        """填充工具状态条（versions = ``detect_tools()`` 的 {key: version|None}）。"""
        for key, cells in self._tool_rows.items():
            version = versions.get(key)
            if version:
                cells['status'].setText(f'✅ {version}')
                cells['install'].setVisible(False)
            else:
                cells['status'].setText(tr('⬜ 未安装'))
                cells['install'].setText(tr('安装指引') if not TOOLS[key].pip_package else tr('安装'))
                cells['install'].setVisible(True)

    def set_install_enabled(self, key: str, enabled: bool) -> None:
        """安装中置灰按钮（面板 _installing 门；完成后恢复）。"""
        cells = self._tool_rows.get(key)
        if cells:
            cells['install'].setEnabled(enabled)

    def detection_options(self) -> dict:
        """当前检测配置（▶ 运行检测 的 payload）。"""
        return {
            'static': self.static_chk.isChecked(),
            'external': self.external_chk.isChecked(),
            'ai': self.ai_chk.isChecked(),
            'requirement': self.requirement_edit.text().strip(),
        }

    def issues(self) -> list:
        return list(self._issues)

    def set_issues(self, issues: list, note: str = '', *, stale=False) -> None:
        """重建卡片看板（新检测结果 → 决策态从头开始）。"""
        self._clear_cards()
        self._issues = list(issues)
        self.cards_box.addWidget(self.empty_label)
        groups: dict[str, list[Issue]] = {}
        for issue in self._issues:
            groups.setdefault(issue.section or '', []).append(issue)
        for section, members in groups.items():
            if len(groups) > 1:
                self.cards_box.addWidget(self._group_header(section))
            for issue in members:
                card = SkillIssueCard(issue, source_text=self._source_text, source_path=self._source_path,
                                      allow_patch=not stale)
                card.source_requested.connect(self._show_source_position)
                card.decision_changed.connect(self._on_decision_changed)
                self._cards[issue.issue_id] = card
                self.cards_box.addWidget(card)
        self.cards_box.addStretch()
        self.empty_label.setVisible(not self._issues)
        self.note_label.setText(note or '')
        self.note_label.setVisible(bool(note))
        self._refresh_summary()

    def set_source(self, text, path='SKILL.md'):
        self._source_text, self._source_path = text, path
        self.source_preview.setPlainText(text)
        self.source_preview.setToolTip(path)
        self.source_toggle.setChecked(False)

    def _toggle_source(self, visible):
        self.source_preview.setVisible(visible)
        self.source_toggle.setText(tr('隐藏检测原文') if visible else tr('显示检测原文'))

    def _show_source_position(self, start, end):
        from PyQt6.QtGui import QTextCursor
        self.source_toggle.setChecked(True)
        cursor = self.source_preview.textCursor()
        # Qt positions count UTF-16 code units, Python spans count code points.
        text = self._source_text or ''
        cursor.setPosition(len(text[:start].encode('utf-16-le')) // 2)
        cursor.setPosition(len(text[:end].encode('utf-16-le')) // 2, QTextCursor.MoveMode.KeepAnchor)
        self.source_preview.setTextCursor(cursor)
        self.source_preview.centerCursor()
        self.source_preview.setFocus()

    def decisions(self) -> dict:
        """全部已决条目（含 ignore；``apply_patches`` 对未知 action 自然跳过）。"""
        return {iid: card.decision() for iid, card in self._cards.items()
                if card.decision() is not None}

    def restore_decisions(self, decisions: dict) -> None:
        """重开审查 run 时回填已保存的决策。"""
        for issue_id, decision in (decisions or {}).items():
            card = self._cards.get(issue_id)
            if card is not None:
                card.set_decision(decision)
        self._refresh_summary()

    def applyable_count(self) -> int:
        """可应用补丁的决策数（accept/modify）。"""
        return sum(1 for card in self._cards.values()
                   if (card.decision() or {}).get('action') in ('accept', 'modify'))

    def set_running(self, running: bool) -> None:
        self.run_btn.setEnabled(not running)
        self.run_btn.setText(tr('⏳ 检测运行中…') if running else tr('▶ 运行检测'))

    def card(self, issue_id: str) -> SkillIssueCard | None:
        """按 issue_id 取卡（面板/测试断言用）。"""
        return self._cards.get(issue_id)

    # ---- 内部 ----

    @staticmethod
    def _group_header(section: str) -> QLabel:
        text = f'## {section}' if section else '（未分小节）'
        head = QLabel(text)
        head.setStyleSheet('color: #57606a; font-weight: bold; margin-top: 4px;')
        return head

    def _clear_cards(self) -> None:
        """清空看板（empty_label 保留实例、由 set_issues 重新入列）。"""
        while self.cards_box.count():
            item = self.cards_box.takeAt(0)
            widget = item.widget()
            if widget is not None and widget is not self.empty_label:
                widget.deleteLater()
        self._cards = {}
        self._issues = []

    def _on_run_clicked(self) -> None:
        self.run_detection.emit(self.detection_options())

    def _on_decision_changed(self, issue_id: str, action: str) -> None:
        self._refresh_summary()

    def _refresh_summary(self) -> None:
        if not self._issues:
            self.summary_label.setText(tr('尚无检测结果'))
        else:
            counts = {sev: sum(1 for i in self._issues if i.severity == sev)
                      for sev in ('high', 'medium', 'low')}
            decided = sum(1 for card in self._cards.values()
                          if card.decision() is not None)
            self.summary_label.setText(
                f"{SEVERITY_BADGES['high']} {counts['high']} · "
                f"{SEVERITY_BADGES['medium']} {counts['medium']} · "
                f"{SEVERITY_BADGES['low']} {counts['low']} · "
                f"已决定 {decided}/{len(self._issues)}")
        count = self.applyable_count()
        self.apply_btn.setText(f'✅ 应用 {count} 项已接受的修改')
        self.apply_btn.setEnabled(count > 0)
