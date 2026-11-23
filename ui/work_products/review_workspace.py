"""One project review list and human acceptance UI for every work-product page."""
from pathlib import Path

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (QDialog, QDialogButtonBox, QFileDialog, QFormLayout, QHBoxLayout,
                            QHeaderView, QInputDialog, QLabel, QLineEdit, QMenu, QMessageBox, QPlainTextEdit,
                            QPushButton, QSplitter, QToolButton, QTreeWidget, QTreeWidgetItem,
                            QVBoxLayout, QWidget)

from core.documents.reviews import DocumentReviewStore, file_review_comments, unresolved_comments
from core.md_plugins.task_list import status_label, status_mark
from core.md_plugins.task_status import STATUS_ALL, STATUS_BLOCKED
from ui.components.menu_icons import menu_icon


class ReviewIssueDialog(QDialog):
    def __init__(self, project, document='', parent=None):
        super().__init__(parent)
        self.setWindowTitle('添加文件评审')
        self.resize(560, 430)
        layout = QVBoxLayout(self)
        form = QFormLayout()
        row = QHBoxLayout()
        self.document = QLineEdit(document)
        self.document.setReadOnly(True)
        row.addWidget(self.document, 1)
        browse = QPushButton('选择文件…')
        def choose():
            path, _ = QFileDialog.getOpenFileName(self, '选择评审文件', document or project, '所有文件 (*)')
            if path:
                self.document.setText(path)
        browse.clicked.connect(choose)
        row.addWidget(browse)
        form.addRow('文件', row)
        self.location = QLineEdit()
        self.location.setPlaceholderText('例如：第 2 页、幻灯片 3、Sheet1!B2、类或模块名称；可留空')
        form.addRow('问题位置', self.location)
        self.quote = QPlainTextEdit()
        self.quote.setPlaceholderText('可选：问题对应的原文、数值或对象')
        self.quote.setMaximumHeight(80)
        form.addRow('原文摘录', self.quote)
        self.body = QPlainTextEdit()
        self.body.setPlaceholderText('填写需要解决的问题与验收要求')
        form.addRow('评审问题', self.body)
        layout.addLayout(form)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self._accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _accept(self):
        if not Path(self.document.text()).is_file() or not self.body.toPlainText().strip():
            QMessageBox.warning(self, '无法添加评审', '请选择存在的文件并填写评审问题。')
            return
        self.accept()


class ReviewWorkspace(QWidget):
    changed = pyqtSignal(str)
    analyze_requested = pyqtSignal()
    exit_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.project = self.current_file = ''
        self.error = ''
        self.setMinimumWidth(330)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 0, 0, 0)
        head = QHBoxLayout()
        head.addWidget(QLabel('文件评审'))
        head.addStretch()
        for title, icon, callback in (('添加评审', 'add', self.add_issue), ('刷新评审', 'refresh', self.refresh),
                                      ('退出评审', 'close', self.exit_requested.emit)):
            button = QToolButton()
            button.setIcon(menu_icon(icon))
            button.setToolTip(title)
            button.setAccessibleName(title)
            button.clicked.connect(callback)
            head.addWidget(button)
        layout.addLayout(head)
        self.target = QLabel('选择文件，或点击 + 指定评审文件')
        self.target.setWordWrap(True)
        layout.addWidget(self.target)
        self.count = QLabel()
        self.count.setWordWrap(True)
        layout.addWidget(self.count)
        splitter = QSplitter(Qt.Orientation.Vertical)
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(['状态', '评审问题'])
        self.tree.setTreePosition(1)
        self.tree.header().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.tree.header().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self._menu)
        self.tree.currentItemChanged.connect(lambda *_: self._details())
        self.tree.itemClicked.connect(lambda item, column: self._menu(self.tree.visualItemRect(item).center()) if column == 0 and item.parent() else None)
        splitter.addWidget(self.tree)
        self.details = QPlainTextEdit()
        self.details.setReadOnly(True)
        self.details.setPlaceholderText('选择评审问题查看位置与处理结论。点击状态或右键可人工确认完成、改回未解决或标记阻塞。')
        splitter.addWidget(self.details)
        splitter.setSizes([300, 180])
        layout.addWidget(splitter, 1)
        self.analyze = QPushButton('✨ AI 分析未解决评审')
        self.analyze.setToolTip('只提交未解决和进行中项；AI完成等待人工验收，阻塞项需人工重新开放')
        self.analyze.clicked.connect(self.analyze_requested.emit)
        layout.addWidget(self.analyze)
        self.refresh()

    def set_project(self, project):
        if project != self.project:
            self.project, self.current_file = project, ''
            self.set_current_file('')
        if not self.isHidden():
            self.refresh()
        else:
            self.tree.clear()
            self.details.clear()
            self.analyze.setEnabled(False)

    def set_current_file(self, document):
        self.current_file = str(document) if document and Path(document).is_file() else ''
        self.target.setText('当前文件：' + Path(self.current_file).name if self.current_file else '选择文件，或点击 + 指定评审文件')
        self.target.setToolTip(self.current_file)

    def refresh(self):
        selected = self._selected()
        self.tree.clear()
        self.error = ''
        counts = dict.fromkeys(STATUS_ALL, 0)
        unresolved = 0
        try:
            store = DocumentReviewStore(self.project)
            for document in store.documents() if self.project else []:
                notes = file_review_comments(store, document)
                if not notes:
                    continue
                path = Path(document)
                label = str(path.relative_to(self.project)) if path.is_relative_to(self.project) else str(path)
                parent = QTreeWidgetItem(self.tree, ['', label])
                parent.setToolTip(1, document)
                for note in notes:
                    status = note['status']
                    counts[status] += 1
                    item = QTreeWidgetItem(parent, [status_mark(status) + ' ' + status_label(status), note['body'].splitlines()[0]])
                    item.setData(0, Qt.ItemDataRole.UserRole, (document, note))
                    item.setToolTip(1, note['body'])
                    if selected and (document, note['id']) == (selected[0], selected[1]['id']):
                        self.tree.setCurrentItem(item)
                unresolved += len(unresolved_comments(notes))
                parent.setExpanded(True)
            self.count.setText(' · '.join(status_label(status) + ' ' + str(count) for status, count in counts.items()))
        except (OSError, ValueError) as error:
            self.error = str(error)
            self.count.setText(self.error)
        self.analyze.setEnabled(bool(self.project and unresolved and not self.error))
        self._details()

    def _selected(self):
        item = self.tree.currentItem()
        return item.data(0, Qt.ItemDataRole.UserRole) if item else None

    def _details(self):
        selected = self._selected()
        if not selected:
            self.details.clear()
            return
        document, note = selected
        anchor = note['anchor']
        location = anchor.get('label') or (f"原第 {anchor['start']}–{anchor['end']} 行" if note.get('location') is None else f"第 {note['location'][0]}–{note['location'][1]} 行")
        self.details.setPlainText(f"文件：{document}\n位置：{location}\n状态：{status_label(note['status'])}\n\n评审问题：\n{note['body']}"
                                 + ('\n\n原文摘录：\n' + anchor['exact'] if anchor.get('exact') else '')
                                 + '\n\n处理结论：\n' + (note.get('conclusion') or '尚未回填')
                                 + '\n\nAI完成不等于验收通过，请人工确认。')

    def add_issue(self):
        if not self.project:
            return
        dialog = ReviewIssueDialog(self.project, self.current_file, self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        try:
            DocumentReviewStore(self.project).add_file(dialog.document.text(), dialog.body.toPlainText(),
                                                      dialog.location.text(), dialog.quote.toPlainText())
            self.refresh()
            self.changed.emit(self.project)
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, '评审未保存', str(error))

    def set_status(self, document, note_id, status):
        conclusion = None
        if status == STATUS_BLOCKED:
            conclusion, accepted = QInputDialog.getMultiLineText(self, '标记阻塞', '说明需要人工或外部条件解决的原因：')
            if not accepted:
                return
        try:
            DocumentReviewStore(self.project).set_status(document, note_id, status, conclusion=conclusion)
            self.refresh()
            self.changed.emit(self.project)
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, '评审状态未保存', str(error))

    def _menu(self, point):
        item = self.tree.itemAt(point)
        if item is None or not item.parent():
            return
        self.tree.setCurrentItem(item)
        document, note = self._selected()
        menu = QMenu(self)
        for status in STATUS_ALL:
            action = menu.addAction(status_mark(status) + ' ' + status_label(status))
            action.setCheckable(True)
            action.setChecked(status == note['status'])
            action.triggered.connect(lambda _checked=False, value=status: self.set_status(document, note['id'], value))
        menu.addSeparator()
        menu.addAction('删除评审问题', lambda: self._delete(document, note['id']))
        menu.exec(self.tree.viewport().mapToGlobal(point))

    def _delete(self, document, note_id):
        if QMessageBox.question(self, '删除评审', '删除这条评审问题和处理结论？文件内容保持不变。') != QMessageBox.StandardButton.Yes:
            return
        try:
            DocumentReviewStore(self.project).delete(document, note_id)
            self.refresh()
            self.changed.emit(self.project)
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, '评审未删除', str(error))
