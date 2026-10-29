"""Cancellable filename/path search, independent of expanded tree nodes."""

import heapq
import os
import re
from threading import Event

from PyQt6.QtCore import QEvent, Qt, QTimer, QSize, QRectF, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QIcon, QPainter, QPixmap
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QToolButton, QLineEdit, QListWidget, QListWidgetItem, QLabel, QSizePolicy

from utils.async_worker import run_cpu

_GENERATED_DIRS = {".venv", "venv", "node_modules", "__pycache__", ".worknode",
                   ".workbuddy", "build", "dist", "target"}


def _match_icon(symbol: str) -> QIcon:
    """Conventional editor search glyphs with explicit off/on colors."""
    icon = QIcon()
    for state, color in ((QIcon.State.Off, "#888888"), (QIcon.State.On, "#2196ff")):
        pixmap = QPixmap(40, 40)
        pixmap.setDevicePixelRatio(2)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QColor(color))
        font = QFont("Consolas")
        font.setPixelSize(14)
        font.setBold(True)
        painter.setFont(font)
        painter.drawText(QRectF(0, 0, 20, 17), Qt.AlignmentFlag.AlignCenter, symbol)
        if symbol == "ab":
            painter.drawLine(2, 15, 2, 18)
            painter.drawLine(2, 18, 18, 18)
            painter.drawLine(18, 18, 18, 15)
        painter.end()
        for mode in (QIcon.Mode.Normal, QIcon.Mode.Active, QIcon.Mode.Selected):
            icon.addPixmap(pixmap, mode, state)
    return icon

def _build_matcher(query, case_sensitive=False, whole_word=False, regex=False):
    """Compile once per search; plain filename queries never match directories."""
    query = query.strip()
    flags = 0 if case_sensitive else re.IGNORECASE

    def compile_part(part):
        pattern = part if regex else re.escape(part)
        if whole_word and part:
            pattern = r'(?<!\w)(?:' + pattern + r')(?!\w)'
        return re.compile(pattern, flags)

    # Backslashes in regex are escapes (e.g. \. or \d), not path separators.
    normalized = query if regex else query.replace('\\', '/')
    path_query = '/' in normalized
    parts = ([compile_part(p) for p in normalized.split('/')]
             if path_query and not regex else [compile_part(normalized)])

    def score(path):
        if not query:
            return None
        path = path.replace('\\', '/')
        name = path.rsplit('/', 1)[-1]
        if path_query and not regex:
            directories = path.split('/')[:-1]
            cursor = 0
            for pattern in parts[:-1]:
                if not pattern.pattern:
                    continue
                while cursor < len(directories) and not pattern.search(directories[cursor]):
                    cursor += 1
                if cursor == len(directories):
                    return None
                cursor += 1
            return (2, len(path)) if parts[-1].search(name) else None
        candidate = path if path_query else name
        match = parts[0].search(candidate)
        if match is None:
            return None
        return (0 if match.span() == (0, len(candidate)) else 1, len(candidate), len(path))

    return score


def match_score(path: str, query: str, *, case_sensitive=False, whole_word=False, regex=False):
    return _build_matcher(query, case_sensitive, whole_word, regex)(path)


def search_files(root: str, query: str, cancelled: Event, limit: int = 200, *,
                 case_sensitive=False, whole_word=False, regex=False):
    """Search names only; never follow symlink/junction directories."""
    if not os.path.isdir(root):
        raise FileNotFoundError(root)
    total = 0
    matcher = _build_matcher(query, case_sensitive, whole_word, regex)

    def matches():
        nonlocal total
        for directory, dirs, files in os.walk(root, followlinks=False):
            if cancelled.is_set():
                return
            dirs[:] = [d for d in dirs if d not in {'.git', '.hg', '.svn'}
                       and not os.path.islink(os.path.join(directory, d))
                       and not getattr(os.path, 'isjunction', lambda p: False)(os.path.join(directory, d))]
            for name in files:
                if cancelled.is_set():
                    return
                relative = os.path.relpath(os.path.join(directory, name), root)
                score = matcher(relative)
                if score is not None:
                    total += 1
                    # Keep dependencies/generated files searchable, but put the
                    # project's own files first for short, ambiguous queries.
                    generated = any(part.casefold() in _GENERATED_DIRS
                                    for part in relative.split(os.sep)[:-1])
                    priority = 0 if score[0] == 0 else int(generated)
                    yield (priority, *score), relative.casefold(), relative

    best = heapq.nsmallest(limit, matches())
    return [entry[2] for entry in best], total


def _search_job(generation, root, query, cancelled, case_sensitive=False, whole_word=False, regex=False):
    try:
        rows, total = search_files(root, query, cancelled, case_sensitive=case_sensitive,
                                   whole_word=whole_word, regex=regex)
        return generation, root, rows, total, ""
    except OSError as exc:
        return generation, root, [], 0, str(exc)
    except re.error as exc:
        return generation, root, [], 0, f"正则表达式无效：{exc}"


class FileSearch(QWidget):
    file_selected = pyqtSignal(str)
    active_changed = pyqtSignal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        self._root = ""
        self._generation = 0
        self._workers = {}
        self._cancel = Event()
        # This holder can cancel the current worker on QObject destruction
        # without keeping a bound callback to a deleted widget.
        self._cancel_holder = [self._cancel]
        holder = self._cancel_holder
        self.destroyed.connect(lambda: holder[0].set())
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 2, 4, 2)
        layout.setSpacing(3)
        self.input = QLineEdit()
        self.input.setPlaceholderText("搜索文件…")
        self.input.setToolTip("默认按文件名连续文字匹配；带 / 或 \\ 时按路径匹配。正则中的路径分隔符使用 /。")
        self.input.setClearButtonEnabled(True)
        self.input.setMinimumHeight(32)
        self.input.installEventFilter(self)
        search_row = QHBoxLayout()
        search_row.setSpacing(2)
        search_row.addWidget(self.input, 1)
        self.case_sensitive = QToolButton(self)
        self.whole_word = QToolButton(self)
        self.regex = QToolButton(self)
        for button, label, tip in (
            (self.case_sensitive, "Aa", "大小写敏感"),
            (self.whole_word, "ab", "全词匹配：README2 可匹配 README2.md，不匹配 README20 或 myREADME2"),
            (self.regex, ".*", "正则表达式；使用 / 匹配路径，例如 README[0-9]+\\.md$"),
        ):
            button.setIcon(_match_icon(label))
            button.setIconSize(QSize(20, 20))
            button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
            button.setAutoRaise(True)
            button.setStyleSheet(
                "QToolButton { border: 1px solid transparent; border-radius: 4px; padding: 0; background: transparent; }"
                "QToolButton:hover { background: rgba(128,128,128,25); }"
                "QToolButton:checked { border-color: #2196ff; background: rgba(33,150,255,28); }"
            )
            button.setToolTip(tip)
            button.setAccessibleName(tip)
            button.setCheckable(True)
            button.setFixedSize(28, 28)
            button.toggled.connect(self._query_changed)
            search_row.addWidget(button)
        layout.addLayout(search_row)
        self.status = QLabel()
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.results = QListWidget()
        self.results.setSpacing(3)
        self.results.setTextElideMode(Qt.TextElideMode.ElideMiddle)
        self.results.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.results.setStyleSheet("QListWidget::item { padding: 7px 4px; }")
        layout.addWidget(self.results, 1)
        self.status.hide()
        self.results.hide()
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(140)
        self._timer.timeout.connect(self._start_search)
        self.input.textChanged.connect(self._query_changed)
        self.input.returnPressed.connect(self._open_current)
        self.results.itemClicked.connect(self._open_item)
        self.results.itemActivated.connect(self._open_item)
        from ui.components.local_path_menu import bind_path_menu
        self.file_actions = bind_path_menu(self.results,
            lambda point: item.data(Qt.ItemDataRole.UserRole) if (item := self.results.itemAt(point)) else '',
            root_path=lambda: self._root, reload=self._query_changed,
            preview=lambda path: parent.preview_requested.emit(path) if hasattr(parent, 'preview_requested') else self.file_selected.emit(path),
            changed=lambda _: self._query_changed(), renamed=lambda *_: self._query_changed(),
            deleted=lambda _: self._query_changed())

    def eventFilter(self, obj, event):
        if obj is self.input and event.type() == QEvent.Type.KeyPress:
            if event.key() == Qt.Key.Key_Down and self.results.count():
                self.results.setFocus()
                return True
            if event.key() == Qt.Key.Key_Escape:
                self.input.clear()
                return True
        return super().eventFilter(obj, event)

    def set_root(self, root):
        self._root = os.path.abspath(root) if root else ""
        self._query_changed()

    def _query_changed(self, _text=None):
        self._generation += 1
        self._cancel.set()
        self._timer.stop()
        self.results.clear()
        active = bool(self.input.text().strip())
        self.setSizePolicy(QSizePolicy.Policy.Preferred,
                           QSizePolicy.Policy.Expanding if active else QSizePolicy.Policy.Fixed)
        self.status.setVisible(active)
        self.results.setVisible(active)
        self.active_changed.emit(active)
        if active:
            self.status.setText("正在搜索…")
            self._timer.start()

    def _start_search(self):
        self._cancel = Event()
        self._cancel_holder[0] = self._cancel
        generation = self._generation
        self._workers[generation] = run_cpu(
            _search_job, self._receive,
            args=(generation, self._root, self.input.text().strip(), self._cancel,
                  self.case_sensitive.isChecked(), self.whole_word.isChecked(), self.regex.isChecked()),
        )

    def _receive(self, result):
        generation, root, rows, total, error = result
        self._workers.pop(generation, None)
        if generation != self._generation:
            return
        self.results.clear()
        for relative in rows:
            item = QListWidgetItem(relative.replace('\\', '/'))
            path = os.path.join(root, relative)
            item.setData(Qt.ItemDataRole.UserRole, path)
            item.setToolTip(path)
            self.results.addItem(item)
        if rows:
            self.results.setCurrentRow(0)
        if error:
            self.status.setText(error if error.startswith("正则表达式无效") else "无法搜索该目录")
        elif total:
            self.status.setText(f"找到 {total} 个文件" +
                                ("，显示前 200 个，请继续输入缩小范围" if total > 200 else ""))
        else:
            self.status.setText("没有匹配的文件")
        self.status.setToolTip(error)

    def _open_current(self):
        self._open_item(self.results.currentItem())

    def _open_item(self, item):
        if item is None:
            return
        path = item.data(Qt.ItemDataRole.UserRole)
        if path and os.path.isfile(path):
            self.file_selected.emit(path)
        else:
            self.status.setText("文件已移动或删除，请重新搜索")
