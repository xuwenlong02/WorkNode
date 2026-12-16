"""General file browsing; opening uses the workbench's existing document editors."""
from ui.i18n import bind, tr
from pathlib import Path
from ui.widgets.qt import (QFileDialog, QFileSystemModel, QHBoxLayout, QLabel,
                          QLineEdit, QPushButton, QTreeView, QVBoxLayout, QWidget)


class FileBrowserPage(QWidget):
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self.workspace = ''
        layout = QVBoxLayout(self)
        layout.addWidget(bind(QLabel(), '文件浏览 · 打开笔记、文档、图片、表格或代码'))
        row = QHBoxLayout()
        self.path = QLineEdit(str(Path.home()))
        self.path.returnPressed.connect(lambda: self.set_root(self.path.text()))
        row.addWidget(self.path, 1)
        choose = bind(QPushButton(), '选择目录…')
        choose.clicked.connect(self.choose)
        row.addWidget(choose)
        layout.addLayout(row)
        self.model = QFileSystemModel(self)
        self.model.setRootPath(str(Path.home()))
        self.tree = QTreeView()
        self.tree.setModel(self.model)
        self.tree.setColumnWidth(0, 440)
        self.tree.doubleClicked.connect(self.open)
        layout.addWidget(self.tree, 1)
        self.set_root(str(Path.home()))

    def set_root(self, path):
        if Path(path).is_dir():
            self.path.setText(str(Path(path).resolve()))
            self.tree.setRootIndex(self.model.index(self.path.text()))

    def choose(self):
        path = QFileDialog.getExistingDirectory(self, tr('浏览文件目录'), self.path.text())
        if path:
            self.set_root(path)

    def set_workspace(self, path):
        if path and path != self.workspace:
            self.workspace = path
            self.set_root(path)

    def open(self, index):
        path = self.model.filePath(index)
        if Path(path).is_file():
            self.main_window.open_editor_file(path)
