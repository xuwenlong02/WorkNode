"""Choose an existing code directory as the new child workspace root."""
from ui.i18n import tr
from PyQt6.QtCore import Qt
from ui.widgets.qt import QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QFileDialog, QStyle
from core.project.subproject import validate_directory


class CreateSubprojectDialog(QDialog):
    def __init__(self, parent_dir, task_title, whole_project=False, parent=None):
        super().__init__(parent)
        self.parent_dir = parent_dir
        self.setWindowTitle(tr('创建子项目'))
        self.resize(720, 260)
        layout = QVBoxLayout(self)
        scope = '整份任务计划' if whole_project else '当前任务及全部下级任务'
        hint = QLabel(f'来源项目：{parent_dir}\n复制范围：{scope}（{task_title}）\n'
                      '创建两个一级任务：1. 了解项目、2. 开始工作。\n'
                      '任务正文（不含当前任务标题）放入“1. 了解项目”，同时复制工作流进度、节点结论、循环记录和关联 AI 会话的完整历史。\n'
                      '会话创建独立副本，继承来源项目的 AI 配置；复制完成后独立打开。')
        hint.setTextFormat(Qt.TextFormat.PlainText)
        hint.setWordWrap(True)
        layout.addWidget(hint)
        layout.addWidget(QLabel(tr('子项目基准目录')))
        row = QHBoxLayout()
        self.directory_edit = QLineEdit()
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
