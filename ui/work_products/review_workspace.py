"""One project review list and human acceptance UI for every work-product page."""
from ui.i18n import tr
from pathlib import Path

from PyQt6.QtCore import Qt, pyqtSignal
from ui.widgets.qt import (QDialog, QDialogButtonBox, QFileDialog, QFormLayout, QFrame, QHBoxLayout, QInputDialog,
                            QLabel, QLineEdit, QMenu, QMessageBox, QPlainTextEdit, QPushButton, QScrollArea,
                            QToolButton, QVBoxLayout, QWidget)

from core.documents.reviews import DocumentReviewStore, file_review_comments, unresolved_comments
from core.md_plugins.task_list import status_label, status_mark
from core.md_plugins.task_status import STATUS_ALL, STATUS_BLOCKED, STATUS_PENDING
from ui.widgets.menu_icons import menu_icon


class ReviewIssueDialog(QDialog):
    def __init__(self, project, document='', parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr('添加文件评审'))
        self.resize(560, 430)
        layout = QVBoxLayout(self)
        form = QFormLayout()
        row = QHBoxLayout()
        self.document = QLineEdit(document)
        self.document.setReadOnly(True)
        row.addWidget(self.document, 1)
        browse = QPushButton(tr('选择文件…'))
        def choose():
            path, _ = QFileDialog.getOpenFileName(self, tr('选择评审文件'), document or project, '所有文件 (*)')
            if path:
                self.document.setText(path)
        browse.clicked.connect(choose)
        row.addWidget(browse)
        form.addRow(tr('文件'), row)
        self.location = QLineEdit()
        self.location.setPlaceholderText(tr('例如：第 2 页、幻灯片 3、Sheet1!B2、类或模块名称；可留空'))
        form.addRow(tr('问题位置'), self.location)
        self.quote = QPlainTextEdit()
        self.quote.setPlaceholderText(tr('可选：问题对应的原文、数值或对象'))
        self.quote.setMaximumHeight(80)
        form.addRow(tr('原文摘录'), self.quote)
        self.body = QPlainTextEdit()
        self.body.setPlaceholderText(tr('填写需要解决的问题与验收要求'))
        form.addRow(tr('评审问题'), self.body)
        layout.addLayout(form)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self._accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _accept(self):
        if not Path(self.document.text()).is_file() or not self.body.toPlainText().strip():
            QMessageBox.warning(self, tr('无法添加评审'), tr('请选择存在的文件并填写评审问题。'))
            return
        self.accept()


def range_title(note, prefix=''):
    """列表「范围」一栏：当前行号；原文已变更给原行号；文件评审给人工填的位置。"""
    anchor = note['anchor']
    location = note.get('location')
    if anchor.get('kind') == 'file':
        text = '文件评审 · ' + (anchor.get('label') or '整个文件')
    elif location:
        text = f'第 {location[0]}' + (f'–{location[1]}' if location[1] != location[0] else '') + ' 行'
    elif isinstance(anchor.get('start'), int):
        end = anchor.get('end', anchor['start'])
        text = f'原文已变更 · 待复核（原第 {anchor["start"]}' + (f'–{end}' if end != anchor['start'] else '') + ' 行）'
    else:
        text = '原文已变更 · 待复核'
    return prefix + text


def jump_location(note):
    """这条评审在文档里的行区间；跳不到（文件级评审）返回 None。"""
    anchor = note['anchor']
    if anchor.get('kind') == 'file':
        return None
    location = note.get('location')
    if location:
        return (location[0], location[1])
    # 原文已变更：按保存时的行号尽力定位
    start, end = anchor.get('start'), anchor.get('end')
    return (start, end) if isinstance(start, int) and isinstance(end, int) else None


class ReviewCard(QFrame):
    """一条评审：范围、内容、状态。点卡片任意位置 = 让文档跳到那里。"""
    activated = pyqtSignal()
    status_chosen = pyqtSignal(str)
    delete_requested = pyqtSignal()

    def __init__(self, status_labels, parent=None):
        super().__init__(parent)
        self.setObjectName('reviewCard')
        self._status_labels = status_labels
        self._status_actions = {}
        self.note = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 7, 10, 7)
        layout.setSpacing(3)
        head = QHBoxLayout()
        self.range_label = QLabel()
        self.range_label.setObjectName('reviewCardRange')
        head.addWidget(self.range_label, 1)
        self.status = QToolButton()
        self.status.setObjectName('reviewCardStatus')
        self.status.setToolTip(tr('点击切换评审状态或删除'))
        self.status.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        menu = QMenu(self.status)
        for value in STATUS_ALL:
            action = menu.addAction(status_mark(value) + ' ' + status_labels.get(value, value))
            action.setCheckable(True)
            action.triggered.connect(lambda _checked=False, value=value: self.status_chosen.emit(value))
            self._status_actions[value] = action
        menu.addSeparator()
        menu.addAction(tr('删除评审问题'), lambda: self.delete_requested.emit())
        self.status.setMenu(menu)
        head.addWidget(self.status)
        layout.addLayout(head)
        self.body = QLabel()
        self.body.setWordWrap(True)
        self.body.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.body)
        self.excerpt = QLabel()
        self.excerpt.setObjectName('mutedText')
        self.excerpt.setWordWrap(True)
        self.excerpt.setTextFormat(Qt.TextFormat.PlainText)
        # 原文只给两行认位置，全文放悬浮提示；评审内容（body）完整显示
        self.excerpt.setMaximumHeight(self.excerpt.fontMetrics().lineSpacing() * 2 + 4)
        layout.addWidget(self.excerpt)
        self.conclusion = QLabel()
        self.conclusion.setObjectName('reviewCardConclusion')
        self.conclusion.setWordWrap(True)
        self.conclusion.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.conclusion)

    def set_note(self, note, prefix=''):
        self.note = note
        self.range_label.setText(range_title(note, prefix))
        self.body.setText(note['body'])
        self.body.setToolTip(note['body'])
        excerpt = ' '.join((note['anchor'].get('exact') or '').split())
        self.excerpt.setVisible(bool(excerpt))
        self.excerpt.setText('原文：' + excerpt if excerpt else '')
        self.excerpt.setToolTip(note['anchor'].get('exact') or '')
        conclusion = (note.get('conclusion') or '').strip()
        self.conclusion.setVisible(bool(conclusion))
        self.conclusion.setText('处理结论：' + conclusion if conclusion else '')
        status = note.get('status', STATUS_PENDING)
        # pending 的状态标记是空串，收掉多余的前导空格
        self.status.setText((status_mark(status) + ' ' + self._status_labels.get(status, status)).strip())
        for value, action in self._status_actions.items():
            action.setChecked(value == status)
        jumpable = jump_location(note) is not None
        self.setCursor(Qt.CursorShape.PointingHandCursor if jumpable else Qt.CursorShape.ArrowCursor)
        self.setToolTip(tr('点击跳到文档中的这一段') if jumpable else '')

    def mousePressEvent(self, event):
        # 卡片不抢键盘焦点；文档里的跳转也不依赖选中态
        if event.button() == Qt.MouseButton.LeftButton:
            self.activated.emit()
        event.accept()

    def mouseReleaseEvent(self, event):
        event.accept()


class ReviewWorkspace(QWidget):
    changed = pyqtSignal(str)
    analyze_requested = pyqtSignal()
    exit_requested = pyqtSignal()
    jump_requested = pyqtSignal(str, object)   # (document, note)：点击列表，文档跳到这条评审

    def __init__(self, parent=None):
        super().__init__(parent)
        self.project = self.current_file = ''
        self.error = ''
        self._notes = []          # [(document, note)]，与卡片顺序一致
        self._cards = {}
        self.setMinimumWidth(330)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 0, 0, 0)
        head = QHBoxLayout()
        head.addWidget(QLabel(tr('文件评审')))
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
        self.target = QLabel(tr('选择文件，或点击 + 指定评审文件'))
        self.target.setWordWrap(True)
        layout.addWidget(self.target)
        self.count = QLabel()
        self.count.setObjectName('mutedText')
        self.count.setWordWrap(True)
        layout.addWidget(self.count)
        # 评审模式开着却没法在正文上点击时的原因（各文档页自带的评审条在 hub 里是藏着的，
        # 用户只看得到这一侧）：正常时不占地方
        self.problem = QLabel()
        self.problem.setObjectName('reviewProblem')
        self.problem.setWordWrap(True)
        self.problem.hide()
        layout.addWidget(self.problem)
        # 评审列表（2026-11-29 用户要求「右侧改成列表：范围、内容、状态，点击跳转」，
        # 取代原来的「文件树 + 下方详情」）
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.list = QWidget()
        self.list_layout = QVBoxLayout(self.list)
        self.list_layout.setContentsMargins(0, 0, 4, 0)
        self.list_layout.setSpacing(6)
        self.list_layout.addStretch(1)
        self.scroll.setWidget(self.list)
        layout.addWidget(self.scroll, 1)
        self.analyze = QPushButton(tr('✨ AI 分析未解决评审'))
        self.analyze.setToolTip(tr('只提交未解决和进行中项；AI完成等待人工验收，阻塞项需人工重新开放'))
        self.analyze.clicked.connect(self.analyze_requested.emit)
        layout.addWidget(self.analyze)
        self.refresh()

    def notes(self):
        """列表里的评审，按显示顺序。"""
        return list(self._notes)

    def card(self, document, note_id):
        return self._cards.get((str(document), note_id))

    def _clear(self):
        for card in self._cards.values():
            self.list_layout.removeWidget(card)
            card.deleteLater()
        self._cards.clear()
        self._notes.clear()
        while self.list_layout.count() > 1:
            item = self.list_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

    def _add_card(self, document, note, status_labels):
        card = ReviewCard(status_labels)
        card.set_note(note, '' if document == self.current_file else Path(document).name + ' · ')
        card.activated.connect(lambda: self.jump_requested.emit(document, note))
        card.status_chosen.connect(lambda status: self.set_status(document, note['id'], status))
        card.delete_requested.connect(lambda: self._delete(document, note['id']))
        self.list_layout.insertWidget(self.list_layout.count() - 1, card)
        self._cards[(document, note['id'])] = card
        self._notes.append((document, note))

    def refresh(self):
        self._clear()
        self.error = ''
        counts = dict.fromkeys(STATUS_ALL, 0)
        unresolved = 0
        try:
            store = DocumentReviewStore(self.project)
            rows = []
            for document in store.documents() if self.project else []:
                notes = file_review_comments(store, document)
                if not notes:
                    continue
                unresolved += len(unresolved_comments(notes))
                rows.extend((document, note) for note in notes)
            # 当前文档在前（按行号），其余文档在后
            rows.sort(key=lambda row: self._sort_key(row))
            for document, note in rows:
                counts[note['status']] += 1
                self._add_card(document, note, {value: status_label(value) for value in STATUS_ALL})
            if not rows:
                hint = QLabel(tr('还没有评审意见。在正文里点击或框选即可添加；PDF、Office 文件用右上角「添加评审」。'))
                hint.setObjectName('mutedText')
                hint.setWordWrap(True)
                self.list_layout.insertWidget(0, hint)
            self.count.setText(' · '.join(status_label(status) + ' ' + str(count)
                                        for status, count in counts.items() if count) or '暂无评审')
        except (OSError, ValueError) as error:
            self.error = str(error)
            self.count.setText(self.error)
        self.analyze.setEnabled(bool(self.project and unresolved and not self.error))

    def _sort_key(self, row):
        document, note = row
        location = jump_location(note) if note.get('location') else None
        start = location[0] if location else 0
        return (document != self.current_file, location is None, start, document)

    def set_project(self, project):
        if project != self.project:
            self.project, self.current_file = project, ''
            self.set_current_file('')
        if not self.isHidden():
            self.refresh()
        else:
            self._clear()
            self.analyze.setEnabled(False)

    def set_current_file(self, document):
        self.current_file = str(document) if document and Path(document).is_file() else ''
        self.target.setText('当前文件：' + Path(self.current_file).name if self.current_file else tr('选择文件，或点击 + 指定评审文件'))
        self.target.setToolTip(self.current_file)

    def set_problem(self, text):
        """显示「评审模式开着却点不了正文」的原因；None = 一切正常。"""
        self.problem.setText('⚠ ' + text if text else '')
        self.problem.setVisible(bool(text))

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
            QMessageBox.warning(self, tr('评审未保存'), str(error))

    def set_status(self, document, note_id, status):
        conclusion = None
        if status == STATUS_BLOCKED:
            conclusion, accepted = QInputDialog.getMultiLineText(self, tr('标记阻塞'), tr('说明需要人工或外部条件解决的原因：'))
            if not accepted:
                return
        try:
            DocumentReviewStore(self.project).set_status(document, note_id, status, conclusion=conclusion)
            self.refresh()
            self.changed.emit(self.project)
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, tr('评审状态未保存'), str(error))

    def _delete(self, document, note_id):
        if QMessageBox.question(self, tr('删除评审'), tr('删除这条评审问题和处理结论？文件内容保持不变。')) != QMessageBox.StandardButton.Yes:
            return
        try:
            DocumentReviewStore(self.project).delete(document, note_id)
            self.refresh()
            self.changed.emit(self.project)
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, tr('评审未删除'), str(error))
