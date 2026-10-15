"""Directory-only tree with genuine Ctrl/Shift multiple selection."""
from pathlib import Path
from PyQt6.QtCore import QDir
try:
    from PyQt6.QtGui import QFileSystemModel
except ImportError:
    from PyQt6.QtWidgets import QFileSystemModel
from PyQt6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QLabel, QTreeView, QAbstractItemView, QPushButton, QStyle


class DirectoryMultiSelectDialog(QDialog):
    def __init__(self, directory, parent=None, within_project=True):
        super().__init__(parent)
        self.setWindowTitle('一次选择多个目录')
        self.resize(720, 560)
        self._paths = []
        self._root = Path(directory).resolve()
        self._within_project = within_project
        layout = QVBoxLayout(self)
        hint = QLabel('按 Ctrl / Shift 选择多个目录，也可展开目录后跨层级选择。\n' + str(self._root))
        hint.setWordWrap(True)
        layout.addWidget(hint)
        self.model = QFileSystemModel(self)
        self.model.setReadOnly(True)
        self.model.setFilter(QDir.Filter.AllDirs | QDir.Filter.NoDotAndDotDot)
        self.model.setRootPath(str(self._root))
        self.tree = QTreeView()
        self.tree.setModel(self.model)
        self.tree.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.tree.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        if within_project:
            self.tree.setRootIndex(self.model.index(str(self._root)))
        else:
            index = self.model.index(str(self._root))
            ancestor = index.parent()
            while ancestor.isValid():
                self.tree.expand(ancestor)
                ancestor = ancestor.parent()
            self.tree.scrollTo(index)
        for column in (1, 2, 3):
            self.tree.hideColumn(column)
        layout.addWidget(self.tree, 1)
        self.error = QLabel()
        self.error.setWordWrap(True)
        layout.addWidget(self.error)
        row = QHBoxLayout()
        for text, icon, slot in [('取消', QStyle.StandardPixmap.SP_DialogCancelButton, self.reject),
                                 ('添加选中目录', QStyle.StandardPixmap.SP_DialogApplyButton, self._choose)]:
            button = QPushButton(text)
            button.setIcon(self.style().standardIcon(icon))
            button.setAutoDefault(False)
            button.clicked.connect(slot)
            row.addWidget(button)
        layout.addLayout(row)

    def _choose(self):
        paths = [Path(self.model.filePath(index)).resolve() for index in self.tree.selectionModel().selectedRows(0)]
        paths = [path for path in paths if path.is_dir()]
        if not paths:
            self.error.setText('请选择一个或多个目录。')
            return
        if self._within_project and any(not path.is_relative_to(self._root) for path in paths):
            self.error.setText('重点目录必须位于当前项目内。')
            return
        self._paths = [str(path) for path in sorted(set(paths))]
        self.accept()

    def paths(self):
        return list(self._paths)
