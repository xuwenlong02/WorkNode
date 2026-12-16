"""Roomy multiline input for a task title and its optional body."""
from ui.i18n import tr
from ui.widgets.buttons import set_primary
from ui.widgets.combo_box import ChoiceBox
from ui.widgets.qt import (
    QDialog, QDialogButtonBox, QFormLayout, QLabel, QPlainTextEdit,
    QVBoxLayout, QTabWidget, QTextBrowser,
)


class TaskInputDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("新增任务"))
        self.setSizeGripEnabled(True)
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.task_type = ChoiceBox()
        self.task_type.addItem(tr("AI任务  - []"), False)
        self.task_type.addItem(tr("本地任务  - ()"), True)
        form.addRow(tr("任务类型："), self.task_type)
        layout.addLayout(form)
        layout.addWidget(QLabel(tr("任务内容（首行是标题，后续行是详细说明）：")))
        self.editor = QPlainTextEdit()
        self.editor.setPlaceholderText(tr("请输入任务内容，支持换行和长文本…"))
        self.editor.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
        layout.addWidget(self.editor, 1)
        self.buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        add = self.buttons.button(QDialogButtonBox.StandardButton.Ok)
        add.setText(tr("添加"))
        add.setEnabled(False)
        self.buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(tr("取消"))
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
    """Edit one task as a single merged text: 任务 + AI 回复（2026-11-21 用户拍板
    「不区分正文和标题，合并到一起，以后就只有任务和回复」）。

    首行仍是源码里的任务标题（定位/回执键），但它只是任务文本的一部分——
    不再单独一个输入框。生成的结论定界符仍是内部格式，回复页按纯文本编辑。
    """
    def __init__(self, title, body, save_callback, parent=None):
        super().__init__(parent)
        from core.md_plugins.tasklist_edit import split_task_conclusion
        self.original_title, self.original_body = title, body
        plain, conclusion, self.original_block = split_task_conclusion(body)
        self.original_conclusion = conclusion
        self.save_callback = save_callback
        self.setWindowTitle(tr('修改任务'))
        self.resize(780, 580)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(10)
        layout.addWidget(QLabel(tr('任务（首行是任务名，换行继续写详细内容）')))
        self.task_edit = QPlainTextEdit(
            title + ('\n' + plain.rstrip('\r\n') if plain.strip() else ''))
        self.task_edit.setPlaceholderText(tr('任务内容，支持 Markdown 多行；首行是任务名…'))
        self.tabs = QTabWidget()
        self.tabs.addTab(self.task_edit, tr('任务'))
        self.reply_edit = QPlainTextEdit(conclusion)
        self.reply_edit.setPlaceholderText(tr('AI 的回复显示在这里；修改后保存即更新任务的 AI 结论'))
        self.tabs.addTab(self.reply_edit, tr('AI 回复'))
        self.preview = QTextBrowser()
        self.tabs.addTab(self.preview, tr('预览'))
        self.tabs.currentChanged.connect(self.refresh_preview)
        layout.addWidget(self.tabs, 1)
        self.error = QLabel(tr('仅修改当前任务，保留任务状态和类型。'))
        self.error.setWordWrap(True)
        layout.addWidget(self.error)
        self.buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        self.buttons.button(QDialogButtonBox.StandardButton.Save).setText(tr('保存修改'))
        set_primary(self.buttons.button(QDialogButtonBox.StandardButton.Save))
        self.buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(tr('取消'))
        self.buttons.accepted.connect(self.save)
        self.buttons.rejected.connect(self.reject)
        layout.addWidget(self.buttons)

    def refresh_preview(self, *_):
        if self.tabs.currentWidget() is self.preview:
            self.preview.setMarkdown(self.task_edit.toPlainText()
                                     + ('\n\n---\n### AI 回复\n' + self.reply_edit.toPlainText()
                                        if self.reply_edit.toPlainText().strip() else ''))

    def task_text(self):
        # 合并后的任务文本：首行 = 任务名（定位/回执键），其余 = 正文
        lines = self.task_edit.toPlainText().replace('\r\n', '\n').split('\n')
        title = next((line.strip() for line in lines if line.strip()), '')
        if not title:
            raise ValueError('请输入任务内容（首行是任务名）')
        body = '\n'.join(lines[1:]).rstrip('\n') if len(lines) > 1 else ''
        conclusion = self.reply_edit.toPlainText().strip()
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
