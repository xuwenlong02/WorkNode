"""Directory-only tree with genuine Ctrl/Shift multiple selection."""
from ui.i18n import tr
from pathlib import Path
from PyQt6.QtCore import QDir, QTimer
try:
    from PyQt6.QtGui import QFileSystemModel
except ImportError:
    from ui.widgets.qt import QFileSystemModel
from ui.widgets.qt import QDialog, QVBoxLayout, QHBoxLayout, QLabel, QTreeView, QAbstractItemView, QPushButton, QStyle


class DirectoryMultiSelectDialog(QDialog):
    def __init__(self, directory, parent=None, within_project=True, *, show_hidden=False):
        super().__init__(parent)
        self.setWindowTitle(tr('一次选择多个目录'))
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
        filters = QDir.Filter.AllDirs | QDir.Filter.NoDotAndDotDot
        if show_hidden:
            filters |= QDir.Filter.Hidden
        self.model.setFilter(filters)
        self.model.setRootPath(str(self._root))
        self.tree = QTreeView()
        self.tree.setModel(self.model)
        self.tree.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.tree.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        from .local_path_menu import bind_path_menu
        self.file_actions = bind_path_menu(self.tree,
            lambda point: self.model.filePath(self.tree.indexAt(point)), root_path=lambda: str(self._root))
        if within_project:
            self.tree.setRootIndex(self.model.index(str(self._root)))
        self._initial_location_pending = not within_project
        self._initial_directory_loaded = False
        self._location_timer = QTimer(self)
        self._location_timer.setSingleShot(True)
        self._location_timer.timeout.connect(self._locate_initial_directory)
        self.model.directoryLoaded.connect(self._on_directory_loaded)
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

    def showEvent(self, event):
        super().showEvent(event)
        if self._initial_location_pending:
            self._location_timer.start(0)

    def _on_directory_loaded(self, directory):
        if Path(directory) == self._root:
            self._initial_directory_loaded = True
        if self._initial_location_pending:
            self._location_timer.start(0)

    def _locate_initial_directory(self, *_):
        """Locate after async model loading/layout, without snapping back during use."""
        if not self._initial_location_pending:
            return
        index = self.model.index(str(self._root))
        if not index.isValid():
            return
        ancestors = []
        ancestor = index.parent()
        while ancestor.isValid():
            ancestors.append(ancestor)
            ancestor = ancestor.parent()
        for ancestor in reversed(ancestors):
            self.tree.expand(ancestor)
        self.tree.expand(index)
        self.tree.setCurrentIndex(index)
        self.tree.scrollTo(index, QAbstractItemView.ScrollHint.PositionAtTop)
        self.tree.setFocus()
        rect = self.tree.visualRect(index)
        if self._initial_directory_loaded and self.isVisible() and rect.isValid() and 0 <= rect.top() < self.tree.viewport().height():
            self._initial_location_pending = False

    def _choose(self):
        paths = [Path(self.model.filePath(index)).resolve() for index in self.tree.selectionModel().selectedRows(0)]
        paths = [path for path in paths if path.is_dir()]
        if not paths:
            self.error.setText(tr('请选择一个或多个目录。'))
            return
        if self._within_project and any(not path.is_relative_to(self._root) for path in paths):
            self.error.setText(tr('重点目录必须位于当前项目内。'))
            return
        self._paths = [str(path) for path in sorted(set(paths))]
        self.accept()

    def paths(self):
        return list(self._paths)
