"""Choose an existing code directory as the new child workspace root."""
from ui.i18n import tr
from PyQt6.QtCore import Qt
from ui.widgets.elided_label import directory_label
from ui.widgets.qt import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QFileDialog,
                           QStyle, QStyleOptionFrame, QStylePainter)
from core.project.subproject import validate_directory


def _workflow_hint(parent_dir, whole_project):
    from core.ai_module.ai_config import load_config
    from core.project.workflow_policy import current_workflow, workflow_stages
    try:
        stages = workflow_stages(current_workflow(load_config(str(parent_dir)).project_context))
    except ValueError as error:
        return str(error)
    if not stages:
        return tr('父项目使用自由笔记，子项目保留复制的内容，不添加流程阶段。')
    order = ' → '.join(stages.values())
    placement = (tr('各阶段的正文保留在对应阶段，其他内容放入第一阶段。') if whole_project else
                 tr('任务正文和下级任务放入「{stage}」，不复制当前任务标题和状态。').format(stage=next(iter(stages.values()))))
    return tr('父项目流程：{stages}').format(stages=order) + '\n' + placement


class _DirectoryEdit(QLineEdit):
    """Only shorten the unfocused preview. Editing and validation always use the real path."""

    def paintEvent(self, event):
        if self.hasFocus() or not self.text():
            return super().paintEvent(event)
        option = QStyleOptionFrame()
        self.initStyleOption(option)
        rect = self.style().subElementRect(QStyle.SubElement.SE_LineEditContents, option, self).adjusted(2, 0, -2, 0)
        label = directory_label(self.text(), self.fontMetrics(), rect.width())
        if label == self.text():
            return super().paintEvent(event)
        painter = QStylePainter(self)
        painter.drawPrimitive(QStyle.PrimitiveElement.PE_PanelLineEdit, option)
        painter.setPen(self.palette().text().color())
        painter.drawText(rect, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, label)


class CreateSubprojectDialog(QDialog):
    def __init__(self, parent_dir, task_title, whole_project=False, parent=None):
        super().__init__(parent)
        self.parent_dir = parent_dir
        self.setWindowTitle(tr('创建子项目'))
        self.resize(720, 260)
        layout = QVBoxLayout(self)
        source = directory_label(str(parent_dir), self.fontMetrics(), 440)
        hint = QLabel(tr('来源：{project} · {task}').format(project=source, task=task_title) + '\n'
                      + _workflow_hint(parent_dir, whole_project) + '\n'
                      + tr('继承父项目的 AI 配置，独立复制工作流进度、节点结论、循环记录和关联 AI 会话。'))
        hint.setToolTip(str(parent_dir))
        hint.setTextFormat(Qt.TextFormat.PlainText)
        hint.setWordWrap(True)
        layout.addWidget(hint)
        layout.addWidget(QLabel(tr('子项目基准目录')))
        row = QHBoxLayout()
        self.directory_edit = _DirectoryEdit()
        self.directory_edit.textChanged.connect(self.directory_edit.setToolTip)
        self.directory_edit.setPlaceholderText(tr('选择存放子项目代码的目录'))
        row.addWidget(self.directory_edit, 1)
        browse = QPushButton(tr('选择目录'))
        browse.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_DirOpenIcon))
        browse.setAutoDefault(False)
        browse.clicked.connect(self._browse)
        row.addWidget(browse)
        layout.addLayout(row)
        self.error = QLabel()
        self.error.setTextFormat(Qt.TextFormat.PlainText)
        self.error.setWordWrap(True)
        layout.addWidget(self.error)
        layout.addStretch()
        row = QHBoxLayout()
        row.addStretch()
        for title, icon, slot in [('取消', QStyle.StandardPixmap.SP_DialogCancelButton, self.reject),
                                 ('确定', QStyle.StandardPixmap.SP_DialogApplyButton, self._accept)]:
            button = QPushButton(title)
            button.setIcon(self.style().standardIcon(icon))
            button.setAutoDefault(False)
            button.clicked.connect(slot)
            row.addWidget(button)
        layout.addLayout(row)

    def _browse(self):
        directory = QFileDialog.getExistingDirectory(self, tr('选择子项目基准目录'), self.directory_edit.text() or self.parent_dir)
        if directory:
            self.directory_edit.setText(directory)

    def directory(self):
        return str(validate_directory(self.parent_dir, self.directory_edit.text()))

    def _accept(self):
        try:
            self.directory()
        except (OSError, ValueError) as error:
            self.error.setText(str(error))
            return
        self.accept()
