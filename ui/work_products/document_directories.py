"""Manage explicit Markdown sources, reusing the existing multiple-folder picker."""
from ui.i18n import tr
import os

from PyQt6.QtCore import Qt, pyqtSignal
from ui.widgets.qt import (
    QAbstractItemView, QDialog, QDialogButtonBox, QHBoxLayout, QLabel, QListWidget,
    QListWidgetItem, QPushButton, QStyle, QVBoxLayout, QWidget,
)
from core.documents.working_copy import read_revision
from core.project.product_document_sources import (
    DirectorySelection, default_document_directories, normalise_directories, read_directory_selection,
    save_directory_selection, selection_path,
)
from ui.components.directory_multi_select import DirectoryMultiSelectDialog


class DocumentDirectoriesDialog(QDialog):
    def __init__(self, project_dir, parent=None, *, scope='documents'):
        super().__init__(parent)
        self.project_dir = project_dir
        self.scope = scope
        load_error = ''
        try:
            self.selection = read_directory_selection(project_dir, scope=scope)
        except ValueError as exc:
            # Keep revision checks while allowing users to replace a damaged config.
            self.selection = DirectorySelection(default_document_directories(project_dir, scope=scope),
                                                revision=read_revision(str(selection_path(project_dir, scope=scope)))[1])
            load_error = str(exc) + '。可重新选择目录并应用。'
        self.setWindowTitle('工作产出 · ' + ('模板文件目录' if scope == 'templates' else '文档目录'))
        self.resize(740, 480)
        layout = QVBoxLayout(self)
        hint = QLabel(tr('默认加入 .worknode/files/generate，只加载所选目录当前层的文件。\n支持多个目录，不自动遍历子目录；可选择 .worknode 下的目录。') if scope == 'templates' else
                      tr('默认加入当前项目根目录，只加载所选目录当前层的 .md 与 Office/PDF 文档。\n支持多个目录，不自动遍历子目录；.worknode 和 .claude 下的目录不加载。\n产出目录（及其下本类文档的子目录）始终加载，不用在这里添加。'))
        hint.setWordWrap(True)
        layout.addWidget(hint)
        self.list = QListWidget()
        self.list.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        layout.addWidget(self.list, 1)
        for path in self.selection.directories:
            self._append(path)
        from ui.components.local_path_menu import bind_path_menu
        self.file_actions = bind_path_menu(self.list,
            lambda point: item.data(Qt.ItemDataRole.UserRole) if (item := self.list.itemAt(point)) else '',
            root_path=lambda: self.project_dir, renamed=self._renamed_directory,
            changed=lambda _: self._refresh_paths(), deleted=lambda _: self._refresh_paths())
        row = QHBoxLayout()
        self.add_button = QPushButton(tr('添加目录…'))
        self.add_button.clicked.connect(self.add)
        row.addWidget(self.add_button)
        self.remove_button = QPushButton(tr('移除选中'))
        self.remove_button.clicked.connect(self.remove)
        row.addWidget(self.remove_button)
        self.clear_button = QPushButton(tr('清空'))
        self.clear_button.clicked.connect(self.list.clear)
        row.addWidget(self.clear_button)
        row.addStretch()
        layout.addLayout(row)
        self.error = QLabel(load_error or '添加目录时从当前项目根目录开始，可按 Ctrl / Shift 多选。')
        self.error.setWordWrap(True)
        self.error.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.error)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Save).setText(tr('应用目录'))
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(tr('取消'))
        buttons.accepted.connect(self.save)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _append(self, path):
        text = path if os.path.isdir(path) else path + '（目录不存在）'
        item = QListWidgetItem(self.style().standardIcon(QStyle.StandardPixmap.SP_DirIcon), text)
        item.setData(Qt.ItemDataRole.UserRole, path)
        item.setToolTip(path)
        self.list.addItem(item)

    def directories(self):
        return [self.list.item(row).data(Qt.ItemDataRole.UserRole) for row in range(self.list.count())]

    def _refresh_paths(self):
        paths = self.directories()
        self.list.clear()
        for path in paths:
            self._append(path)

    def _renamed_directory(self, old, new):
        from pathlib import Path
        paths = [str(Path(new) / Path(path).relative_to(old)) if Path(path).is_relative_to(old) else path
                 for path in self.directories()]
        self.list.clear()
        for path in paths:
            self._append(path)

    def add_directories(self, directories):
        paths = normalise_directories(self.project_dir, self.directories() + list(directories), scope=self.scope)
        self.list.clear()
        for path in paths:
            self._append(path)

    def add(self):
        options = {'show_hidden': True} if self.scope == 'templates' else {}
        dialog = DirectoryMultiSelectDialog(self.project_dir, self, within_project=False, **options)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            try:
                self.add_directories(dialog.paths())
                self.error.setText(tr('目录已加入列表，点击“应用目录”后生效。'))
            except (OSError, ValueError) as exc:
                self.error.setText(str(exc))

    def remove(self):
        for row in sorted((self.list.row(item) for item in self.list.selectedItems()), reverse=True):
            self.list.takeItem(row)

    def save(self):
        try:
            self.selection = save_directory_selection(self.project_dir, self.directories(), expected=self.selection.revision, scope=self.scope)
        except (OSError, ValueError) as exc:
            self.error.setText('目录未保存：' + str(exc) + '。当前选择仍保留。')
            return
        self.accept()


class DocumentDirectoriesPicker(QWidget):
    changed = pyqtSignal(str)

    def __init__(self, parent=None, *, scope='documents'):
        super().__init__(parent)
        self.project_dir = ''
        self.scope = scope
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        self.button = QPushButton(tr('选择目录…'))
        self.button.setToolTip(tr('添加或移除目录，支持多选；仅加载所选目录当前层的文件') if scope == 'templates' else
                               tr('添加或移除文档目录，支持多选；仅加载所选目录当前层的 Markdown'))
        self.button.clicked.connect(self.choose)
        layout.addWidget(self.button)
        self.summary = QLabel(tr('未选择目录'))
        self.summary.setObjectName('mutedText')
        layout.addWidget(self.summary)

    def set_project(self, project_dir):
        self.project_dir = project_dir
        self.button.setEnabled(bool(project_dir))
        self.refresh()

    def refresh(self):
        try:
            directories = read_directory_selection(self.project_dir, scope=self.scope).directories
        except (OSError, ValueError) as exc:
            self.summary.setText(tr('目录配置有误'))
            self.summary.setToolTip(str(exc))
            return None
        missing = sum(not os.path.isdir(path) for path in directories)
        self.summary.setText((f'已选择 {len(directories)} 个目录' + (f' · {missing} 个不存在' if missing else '')) if directories else tr('未选择目录'))
        self.summary.setToolTip('\n'.join(directories) or '请选择文档所在目录，不会自动搜索项目子目录。')
        return directories

    def choose(self):
        if not self.project_dir:
            return
        try:
            dialog = DocumentDirectoriesDialog(self.project_dir, self, scope=self.scope)
        except (OSError, ValueError) as exc:
            self.summary.setText(tr('目录配置无法读取'))
            self.summary.setToolTip(str(exc))
            return
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.refresh()
            self.changed.emit(self.project_dir)
