# -*- coding: utf-8 -*-
"""单条技能问题卡 — 严重度 + 锚点引用 + 建议选项 + 采用/修改/忽略。

git 冲突式决策（用户拍板）：每条问题一张卡，用户选 ✅采用 / ✏️采用并修改
（内联编辑）/ ❌忽略；``decision()`` 产出 ``core.skill_issues.apply_patches``
要求的 decisions 条目（``{action, suggestion, text}``）。

- **锚点未命中**（``span is None`` 的 AI 问题）：显示「⚠ 锚点未在原文命中」，
  采用/修改置灰、仅可忽略——绝不静默写错位置。
- **静态/外部工具问题**（source != 'ai'）：只读信息卡（file:line），无补丁动作。
"""
from ui.i18n import tr
import difflib

from PyQt6.QtCore import pyqtSignal, Qt
from ui.widgets.qt import (
    QButtonGroup, QFrame, QHBoxLayout, QLabel, QPlainTextEdit, QPushButton,
    QRadioButton, QVBoxLayout,
)

from core.skill_issues import SEVERITY_BADGES, SEVERITY_LABELS, Issue
from ui.components.skill_diff_view import SkillDiffView

_BTN_MIN_H = 30
_MULTILINE_MIN_H = 110
_DIFF_MAX_LINES = 12
_ANCHOR_DISPLAY_MAX = 400

_SEVERITY_COLORS = {'high': '#dc2626', 'medium': '#d97706', 'low': '#2563eb'}
_SOURCE_CHIP_LABELS = {'ai': '🤖 AI 审查', 'static': '🧩 本地静态'}
_DECISION_LABELS = {
    'accept': '已决定：✅ 采用建议',
    'modify': '已决定：✏️ 采用并修改',
    'ignore': '已忽略',
}


def mini_diff(old: str, new: str) -> str:
    """锚点 → 建议文本的紧凑 unified diff（去 ---/+++ 头、限行数，纯函数）。"""
    lines = list(difflib.unified_diff((old or '').splitlines(), (new or '').splitlines(),
                                      lineterm='', n=0))
    body = [ln for ln in lines if not ln.startswith(('---', '+++'))]
    if len(body) > _DIFF_MAX_LINES:
        body = body[:_DIFF_MAX_LINES] + [f'…（共 {len(body)} 行差异）']
    return '\n'.join(body)


def _elided(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[:limit] + '…'


def source_chip_label(source: str) -> str:
    """来源徽标文案：ai / static / external:<tool>。"""
    if source in _SOURCE_CHIP_LABELS:
        return _SOURCE_CHIP_LABELS[source]
    if source.startswith('external:'):
        return f'🔧 {source.split(":", 1)[1]}'
    return source


class SkillIssueCard(QFrame):
    """一条 Issue 的决策卡（纯展示 + 本卡决策状态，落盘归面板/看板）。"""

    decision_changed = pyqtSignal(str, str)   # (issue_id, action)
    source_requested = pyqtSignal(int, int)

    def __init__(self, issue: Issue, parent=None, *, source_text=None, source_path='SKILL.md', allow_patch=True):
        super().__init__(parent)
        self.issue = issue
        self._source_text = source_text
        self._source_path = source_path
        self._allow_patch = allow_patch
        self._decision = None          # {'action': ..., 'suggestion': idx, 'text': str}
        self._loading_modify = False
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setStyleSheet(
            'SkillIssueCard { background: palette(base); border: 1px solid #d0d7de;'
            ' border-radius: 8px; }')

        root = QVBoxLayout(self)
        root.setContentsMargins(12, 10, 12, 10)
        root.setSpacing(6)

        root.addLayout(self._build_header())
        root.addWidget(self._build_problem())
        if issue.evidence:
            self.evidence_label = QLabel(_elided(issue.evidence, 600))
            self.evidence_label.setWordWrap(True)
            self.evidence_label.setStyleSheet('color: #6b7280; font-size: 12px;')
            root.addWidget(self.evidence_label)
        root.addWidget(self._build_anchor_block())
        root.addLayout(self._build_suggestions())
        root.addWidget(self._build_modify_editor())
        self.live_diff = SkillDiffView()
        self.live_diff.setVisible(False)
        root.addWidget(self.live_diff)
        root.addLayout(self._build_actions())

    # ---- 构建区块 ----

    def _build_header(self) -> QHBoxLayout:
        head = QHBoxLayout()
        head.setSpacing(8)
        issue = self.issue
        badge = QLabel(f"{SEVERITY_BADGES.get(issue.severity, '⚪')} "
                       f"{SEVERITY_LABELS.get(issue.severity, issue.severity)}")
        badge.setStyleSheet(f'color: {_SEVERITY_COLORS.get(issue.severity, "#374151")};'
                            ' font-weight: bold;')
        head.addWidget(badge)
        id_label = QLabel(issue.issue_id)
        id_label.setStyleSheet('color: #9ca3af; font-family: Consolas, monospace;')
        head.addWidget(id_label)
        head.addWidget(self._chip(source_chip_label(issue.source)))
        if issue.section:
            head.addWidget(self._chip(f'## {issue.section}'))
        head.addStretch()
        return head

    @staticmethod
    def _chip(text: str) -> QLabel:
        chip = QLabel(text)
        chip.setStyleSheet('color: #57606a; background: #f3f4f6;'
                           'border-radius: 8px; padding: 1px 8px;')
        return chip

    def _build_problem(self) -> QLabel:
        self.problem_label = QLabel(self.issue.problem)
        self.problem_label.setWordWrap(True)
        self.problem_label.setStyleSheet('font-weight: bold;')
        return self.problem_label

    def _build_anchor_block(self) -> QWidget:
        """锚点等宽引用块（静态/外部问题 → file:line；AI 问题 → 原文片段）。"""
        issue = self.issue
        block = QFrame()
        block.setStyleSheet('QFrame { background: #f6f8fa; border-radius: 6px; }')
        box = QVBoxLayout(block)
        box.setContentsMargins(8, 6, 8, 6)
        box.setSpacing(2)
        if issue.file and (issue.source != 'ai' or self._source_text is None):
            loc = QLabel(f'📄 {issue.file}' + (f':{issue.line}' if issue.line else ''))
            loc.setStyleSheet('color: #57606a; font-family: Consolas, monospace;')
            box.addWidget(loc)
        if issue.anchor:
            if self._source_text is not None:
                from core.skill_diff import location
                loc = QLabel(self._source_path + '\n' + location(self._source_text, issue.span))
                loc.setTextFormat(Qt.TextFormat.PlainText)
                loc.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
                loc.setWordWrap(True)
                box.addWidget(loc)
                if issue.span is not None:
                    show = QPushButton(tr('查看原文位置'))
                    show.clicked.connect(lambda: self.source_requested.emit(*issue.span))
                    box.addWidget(show)
            anchor = QLabel(_elided(issue.anchor, _ANCHOR_DISPLAY_MAX))
            anchor.setTextFormat(Qt.TextFormat.PlainText)
            anchor.setWordWrap(True)
            anchor.setStyleSheet('font-family: Consolas, monospace; color: #24292f;')
            box.addWidget(anchor)
        if issue.source == 'ai' and issue.span is None:
            warn = QLabel(tr('⚠ 锚点未在原文命中（原文可能已变化），不能自动应用'))
            warn.setStyleSheet('color: #b45309;')
            warn.setWordWrap(True)
            box.addWidget(warn)
        return block

    def _build_suggestions(self) -> QHBoxLayout:
        """每个建议一行，下面展示可折叠的左右差异。"""
        row = QHBoxLayout()
        row.setSpacing(8)
        self._suggest_column = QVBoxLayout()
        self._suggest_column.setSpacing(4)
        self._radios = []
        self._radio_group = QButtonGroup(self)
        for idx, sug in enumerate(self.issue.suggestions):
            radio = QRadioButton(sug.label)
            radio.setChecked(idx == 0)
            radio.toggled.connect(self._on_radio_toggled)
            self._radio_group.addButton(radio, idx)
            self._radios.append(radio)
            line = QHBoxLayout()
            line.setSpacing(8)
            line.addWidget(radio)
            text = QLabel(sug.note) if sug.note else QLabel(sug.new_text)
            text.setStyleSheet('color: #6b7280; font-size: 12px;')
            text.setWordWrap(True)
            line.addWidget(text, 1)
            self._suggest_column.addLayout(line)
            diff = SkillDiffView()
            self._update_comparison(diff, sug.new_text)
            self._suggest_column.addWidget(diff)
        row.addLayout(self._suggest_column, 1)
        return row

    def _build_modify_editor(self) -> QWidget:
        """✏️ 采用并修改的内联编辑器（初始隐藏；文本变化实时更新决策）。"""
        self.modify_edit = QPlainTextEdit()
        self.modify_edit.setMinimumHeight(_MULTILINE_MIN_H)
        self.modify_edit.setStyleSheet('font-family: Consolas, monospace;')
        self.modify_edit.setVisible(False)
        self.modify_edit.textChanged.connect(self._on_modify_text_changed)
        return self.modify_edit

    def _build_actions(self) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setSpacing(8)
        self.accept_btn = QPushButton(tr('✅ 采用'))
        self.accept_btn.setMinimumHeight(_BTN_MIN_H)
        self.accept_btn.clicked.connect(self._on_accept_clicked)
        self.modify_btn = QPushButton(tr('✏️ 采用并修改'))
        self.modify_btn.setMinimumHeight(_BTN_MIN_H)
        self.modify_btn.clicked.connect(self._on_modify_clicked)
        self.ignore_btn = QPushButton(tr('❌ 忽略'))
        self.ignore_btn.setMinimumHeight(_BTN_MIN_H)
        self.ignore_btn.clicked.connect(self._on_ignore_clicked)
        self.status_label = QLabel('')
        self.status_label.setStyleSheet('color: #059669;')
        row.addWidget(self.accept_btn)
        row.addWidget(self.modify_btn)
        row.addWidget(self.ignore_btn)
        row.addStretch()
        row.addWidget(self.status_label)
        self._refresh_actions()
        return row

    # ---- 决策 ----

    def decision(self) -> dict | None:
        """当前决策（apply_patches 兼容条目；None = 未决）。"""
        return dict(self._decision) if self._decision else None

    def is_patchable(self) -> bool:
        """可应用补丁 = AI 审查问题且锚点在原文命中。"""
        return self._allow_patch and self.issue.source == 'ai' and self.issue.span is not None

    def set_decision(self, decision: dict) -> None:
        """恢复已保存的决策（审查 run 重开时回填卡片）。"""
        action = decision.get('action')
        if action == 'accept':
            idx = decision.get('suggestion', 0)
            if isinstance(idx, int) and 0 <= idx < len(self._radios):
                self._radios[idx].setChecked(True)
            self._set_decision({'action': 'accept', 'suggestion': idx})
        elif action == 'modify':
            text = str(decision.get('text', ''))
            self._loading_modify = True
            self.modify_edit.setPlainText(text)
            self.modify_edit.setVisible(True)
            self._loading_modify = False
            self._set_decision({'action': 'modify', 'text': text})
        elif action == 'ignore':
            self._set_decision({'action': 'ignore'})

    # ---- 内部 ----

    def _on_radio_toggled(self) -> None:
        """换了建议单选：已决的 accept/modify 决策随之更新到新选项。"""
        if self._decision and self._decision.get('action') == 'accept':
            self._set_decision({'action': 'accept', 'suggestion': self._selected_index()})

    def _selected_index(self) -> int:
        for idx, radio in enumerate(self._radios):
            if radio.isChecked():
                return idx
        return 0

    def _on_accept_clicked(self) -> None:
        self._set_decision({'action': 'accept', 'suggestion': self._selected_index()})

    def _on_modify_clicked(self) -> None:
        """✏️ 一次点击即决：打开内联编辑器、以选中建议文本（或锚点）预填。"""
        idx = self._selected_index()
        prefill = (self.issue.suggestions[idx].new_text
                   if idx < len(self.issue.suggestions) else self.issue.anchor)
        self._loading_modify = True
        self.modify_edit.setPlainText(prefill)
        self.modify_edit.setVisible(True)
        self._loading_modify = False
        self._set_decision({'action': 'modify', 'text': prefill})
        self.modify_edit.setFocus()

    def _on_modify_text_changed(self) -> None:
        if self._loading_modify or not self._decision:
            return
        if self._decision.get('action') == 'modify':
            self._set_decision({'action': 'modify', 'text': self.modify_edit.toPlainText()})

    def _on_ignore_clicked(self) -> None:
        self._set_decision({'action': 'ignore'})

    def _set_decision(self, decision: dict) -> None:
        self._decision = decision
        self._refresh_actions()
        self.decision_changed.emit(self.issue.issue_id, decision.get('action', ''))

    def _refresh_actions(self) -> None:
        """按可补丁性 + 当前决策刷新按钮态与状态行。"""
        patchable = self.is_patchable()
        has_suggestions = bool(self.issue.suggestions)
        self.accept_btn.setEnabled(patchable and has_suggestions)
        self.modify_btn.setEnabled(patchable)
        action = (self._decision or {}).get('action', '')
        self.status_label.setText(_DECISION_LABELS.get(action, ''))
        self.modify_edit.setVisible(action == 'modify')
        self.live_diff.setVisible(action == 'modify')
        if action == 'modify':
            self._update_comparison(self.live_diff, self._decision.get('text', ''))

    def _update_comparison(self, view, replacement):
        source = self._source_text
        span = self.issue.span
        if source is None:
            source = self.issue.anchor
            span = (0, len(source)) if span is not None else None
        view.set_comparison(source, span, replacement, self._source_path)

    def _diff(self, replacement):
        from core.skill_diff import diff_html
        source = self._source_text
        span = self.issue.span
        if source is None:
            source = self.issue.anchor
            span = (0, len(source)) if span is not None else None
        return diff_html(source, span, replacement, self._source_path)
