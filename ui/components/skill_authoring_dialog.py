"""Skill authoring request dialog and usage help dialog."""
from ui.i18n import tr
from pathlib import Path

from ui.widgets.qt import (QDialog, QVBoxLayout, QLabel, QLineEdit,
    QPlainTextEdit, QTextBrowser, QMessageBox, QDialogButtonBox)
from core.skill_authoring import validate_name


class SkillRequestDialog(QDialog):
    def __init__(self, mode, name='', parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr('生成技能') if mode == 'generate' else tr('优化技能'))
        self.resize(680, 490)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(tr('技能目录名')))
        self.name_edit = QLineEdit(name)
        self.name_edit.setMinimumHeight(36)
        self.name_edit.setReadOnly(mode != 'generate')
        self.name_edit.setPlaceholderText(tr('例如 review-python 或 代码审查'))
        layout.addWidget(self.name_edit)
        layout.addWidget(QLabel(tr('用途、触发/不触发示例、输入输出、约束与验收要求')))
        self.goal_edit = QPlainTextEdit()
        self.goal_edit.setPlaceholderText(tr('生成：描述技能要解决的问题。\n优化：说明现有问题、需要保持的行为与希望改进的结果。'))
        layout.addWidget(self.goal_edit, 1)
        layout.addWidget(QLabel(tr('AI 将生成可编辑草稿和测试用例，查看后再应用到技能目录。')))
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText(tr('生成草稿'))
        for button in buttons.buttons():
            button.setMinimumHeight(32)
        buttons.accepted.connect(self._accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _accept(self):
        try:
            validate_name(self.name_edit.text().strip())
            if not self.goal_edit.toPlainText().strip():
                raise ValueError('请填写需求或优化目标')
        except ValueError as exc:
            QMessageBox.information(self, tr('请完善需求'), str(exc))
            return
        self.accept()


class SkillHelpDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr('技能管理使用说明'))
        self.resize(900, 700)
        layout = QVBoxLayout(self)
        browser = QTextBrowser()
        browser.setOpenExternalLinks(True)
        path = Path(__file__).resolve().parents[2] / 'docs' / '技能管理.md'
        try:
            browser.setMarkdown(path.read_text(encoding='utf-8'))
        except OSError as exc:
            browser.setPlainText('无法读取使用说明：' + str(exc))
        layout.addWidget(browser)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.close)
        layout.addWidget(buttons)
