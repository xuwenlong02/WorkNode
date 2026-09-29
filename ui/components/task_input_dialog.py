"""Roomy multiline input for a task title and its optional body."""
from PyQt6.QtWidgets import (
    QComboBox, QDialog, QDialogButtonBox, QFormLayout, QLabel, QPlainTextEdit,
    QVBoxLayout, QLineEdit, QTabWidget, QTextBrowser,
)


class TaskInputDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("新增任务")
        self.setSizeGripEnabled(True)
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.task_type = QComboBox()
        self.task_type.addItem("AI任务  - []", False)
        self.task_type.addItem("本地任务  - ()", True)
        form.addRow("任务类型：", self.task_type)
        layout.addLayout(form)
        layout.addWidget(QLabel("任务内容（首行是标题，后续行是详细说明）："))
        self.editor = QPlainTextEdit()
        self.editor.setPlaceholderText("请输入任务内容，支持换行和长文本…")
        self.editor.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
        layout.addWidget(self.editor, 1)
        self.buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        add = self.buttons.button(QDialogButtonBox.StandardButton.Ok)
        add.setText("添加")
        add.setEnabled(False)
        self.buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("取消")
        self.editor.textChanged.connect(lambda: add.setEnabled(bool(self.editor.toPlainText().strip())))
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        layout.addWidget(self.buttons)
        width = max(640, self.editor.fontMetrics().horizontalAdvance("任务" * 10) + 80)
        self.setMinimumSize(width, 340)
        self.resize(max(760, width), 440)
        self.editor.setFocus()


def ask_task_text(parent=None) -> tuple[str, bool, bool]:
    """Return task content, whether it is local, and whether it was accepted."""
    dialog = TaskInputDialog(parent)
    saved = getattr(parent, '_pending_task_input', None) if parent is not None else None
    if saved:
        dialog.editor.setPlainText(saved[0])
        dialog.task_type.setCurrentIndex(1 if saved[1] else 0)
    accepted = dialog.exec() == QDialog.DialogCode.Accepted
    return dialog.editor.toPlainText(), bool(dialog.task_type.currentData()), accepted


class TaskEditDialog(QDialog):
    """Edit one task; generated conclusion delimiters remain an internal format."""
    def __init__(self, title, body, save_callback, parent=None):
        super().__init__(parent)
        from core.md_plugins.tasklist_edit import split_task_conclusion
        self.original_title, self.original_body = title, body
        plain, conclusion, self.original_block = split_task_conclusion(body)
        self.original_conclusion = conclusion
        self.save_callback = save_callback
        self.setWindowTitle('修改任务')
        self.resize(780, 580)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(10)
        layout.addWidget(QLabel('任务标题'))
        self.title_edit = QLineEdit(title)
        self.title_edit.setMinimumHeight(36)
        layout.addWidget(self.title_edit)
        self.tabs = QTabWidget()
        self.body_edit = QPlainTextEdit(plain.rstrip('\r\n'))
        self.body_edit.setPlaceholderText('任务说明，支持 Markdown 多行正文')
        self.conclusion_edit = QPlainTextEdit(conclusion)
        self.conclusion_edit.setPlaceholderText('AI 回填的结论会单独显示在这里；无需填写内部格式标记')
        self.preview = QTextBrowser()
        self.tabs.addTab(self.body_edit, '正文')
        self.tabs.addTab(self.conclusion_edit, 'AI 结论')
        self.tabs.addTab(self.preview, '预览')
        self.tabs.currentChanged.connect(self.refresh_preview)
        layout.addWidget(self.tabs, 1)
        self.error = QLabel('仅修改当前任务，保留任务状态和类型。')
        self.error.setWordWrap(True)
        layout.addWidget(self.error)
        self.buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        self.buttons.button(QDialogButtonBox.StandardButton.Save).setText('保存修改')
        self.buttons.button(QDialogButtonBox.StandardButton.Save).setObjectName('primaryBtn')
        self.buttons.button(QDialogButtonBox.StandardButton.Cancel).setText('取消')
        self.buttons.accepted.connect(self.save)
        self.buttons.rejected.connect(self.reject)
        layout.addWidget(self.buttons)

    def refresh_preview(self, *_):
        if self.tabs.currentWidget() is self.preview:
            self.preview.setMarkdown('# ' + self.title_edit.text() + '\n\n' + self.body_edit.toPlainText()
                                     + ('\n\n---\n### AI 结论\n' + self.conclusion_edit.toPlainText()
                                        if self.conclusion_edit.toPlainText().strip() else ''))

    def task_text(self):
        title = self.title_edit.text().strip()
        if not title:
            raise ValueError('请输入任务标题')
        body = self.body_edit.toPlainText().rstrip('\n')
        conclusion = self.conclusion_edit.toPlainText().strip()
        if conclusion == self.original_conclusion:
            block = self.original_block.rstrip('\r\n')
        elif conclusion:
            quoted = '\n'.join('> ' + line if line else '>' for line in conclusion.splitlines())
            block = '<!-- wb-ai-conclusion:start -->\n> **🤖 AI 结论**\n>\n' + quoted + '\n<!-- wb-ai-conclusion:end -->'
        else:
            block = ''
        return title + ('\n' + body if body else '') + ('\n\n' + block if block else '')

    def save(self):
        try:
            self.save_callback(self.task_text())
        except (ValueError, OSError) as exc:
            self.error.setText(str(exc) + '\n输入仍保留在此窗口，可继续编辑或复制。')
            return
        self.accept()
