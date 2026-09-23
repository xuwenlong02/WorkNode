"""Roomy multiline input for a task title and its optional body."""
from PyQt6.QtWidgets import (
    QComboBox, QDialog, QDialogButtonBox, QFormLayout, QLabel, QPlainTextEdit,
    QVBoxLayout,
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
    accepted = dialog.exec() == QDialog.DialogCode.Accepted
    return dialog.editor.toPlainText(), bool(dialog.task_type.currentData()), accepted
