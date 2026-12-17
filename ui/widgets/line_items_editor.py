"""Edit a line-based field as a list or paste multiple entries at once."""
from ui.i18n import tr
from PyQt6.QtCore import QSignalBlocker, Qt, pyqtSignal
from PyQt6.QtGui import QKeySequence, QShortcut
from ui.widgets.qt import (QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMenu, QPlainTextEdit,
                           QPushButton, QStackedWidget, QVBoxLayout, QWidget)


class LineItemsEditor(QWidget):
    textChanged = pyqtSignal()

    def __init__(self, parent=None, *, placeholder='每行一项，可一次粘贴多行'):
        super().__init__(parent)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)
        self.stack = QStackedWidget()
        # Keep the list area usable even when the form squeezes its other fields.
        self.stack.setMinimumHeight(160)
        self.items = QListWidget()
        self.items.setProperty('widgetRole', 'lineItems')
        self.items.setProperty('listFocus', 'perimeter')
        self.items.setSpacing(3)
        self.items.setAccessibleName(tr('条目列表'))
        self.items.setEditTriggers(QListWidget.EditTrigger.DoubleClicked | QListWidget.EditTrigger.EditKeyPressed)
        self.items.setToolTip(tr('双击修改单项，右键可调整顺序；需要粘贴多项时点「批量编辑」。'))
        self.items.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.items.customContextMenuRequested.connect(self._item_menu)
        self.empty = QLabel(tr('暂无条目，可在下方添加或批量粘贴。'), self.items.viewport())
        self.empty.setObjectName('mutedText')
        self.empty.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.empty.move(12, 10)
        self.empty.adjustSize()
        self.text = QPlainTextEdit()
        self.text.setPlaceholderText(placeholder)
        self.text.setAccessibleName(tr('批量编辑条目'))
        self.stack.addWidget(self.items)
        self.stack.addWidget(self.text)
        layout.addWidget(self.stack, 1)

        row = QHBoxLayout()
        row.setSpacing(4)
        self.entry = QLineEdit()
        self.entry.setPlaceholderText(tr('新增一项'))
        self.entry.setAccessibleName(tr('新增条目'))
        self.add = QPushButton(tr('添加'))
        self.remove = QPushButton(tr('移除'))
        self.bulk = QPushButton(tr('批量编辑'))
        for button in (self.add, self.remove, self.bulk):
            button.setAutoDefault(False)
        self.bulk.setCheckable(True)
        row.addWidget(self.entry, 1)
        row.addWidget(self.add)
        layout.addLayout(row)
        tools = QHBoxLayout()
        tools.addStretch()
        tools.addWidget(self.remove)
        tools.addWidget(self.bulk)
        layout.addLayout(tools)
        self.text.textChanged.connect(self.textChanged)
        self.items.itemChanged.connect(self._store_rows)
        self.items.currentItemChanged.connect(self._enable_buttons)
        self.entry.textChanged.connect(self._enable_buttons)
        # Consume Enter locally, including for an empty field: it isn't dialog Save.
        for key in ('Return', 'Enter'):
            shortcut = QShortcut(QKeySequence(key), self.entry)
            shortcut.setContext(Qt.ShortcutContext.WidgetShortcut)
            shortcut.activated.connect(self._add)
        self.add.clicked.connect(self._add)
        self.remove.clicked.connect(self._remove)
        self.bulk.toggled.connect(self._change_mode)
        self.bulk.setChecked(True)
        self._enable_buttons()

    def toPlainText(self):
        return self.text.toPlainText()

    def setPlainText(self, value):
        with QSignalBlocker(self.text):
            self.text.setPlainText(value)
        if not self.bulk.isChecked():
            self._load_rows()
        self.textChanged.emit()

    def clear(self):
        self.setPlainText('')

    def _load_rows(self):
        row = self.items.currentRow()
        with QSignalBlocker(self.items):
            self.items.clear()
            for line in self.toPlainText().splitlines():
                if line.strip():
                    self._insert(line)
            self.items.setCurrentRow(min(row, self.items.count() - 1))
        self._enable_buttons()

    def _insert(self, text):
        item = QListWidgetItem(text)
        item.setFlags(item.flags() | Qt.ItemFlag.ItemIsEditable)
        self.items.addItem(item)
        return item

    def _store_rows(self, *_):
        value = '\n'.join(self.items.item(i).text() for i in range(self.items.count()))
        if value != self.toPlainText():
            self.text.setPlainText(value)

    def _change_mode(self, editing_text):
        self.stack.setCurrentIndex(int(editing_text))
        for control in (self.entry, self.add, self.remove):
            control.setVisible(not editing_text)
        self.bulk.setText(tr('列表编辑') if editing_text else tr('批量编辑'))
        if not editing_text:
            self._load_rows()
        active = self.text if editing_text else self.items
        self.setFocusProxy(active)
        if self.isVisible():
            active.setFocus()

    def _enable_buttons(self, *_):
        self.add.setEnabled(bool(self.entry.text().strip()))
        self.remove.setEnabled(self.items.currentRow() >= 0)
        self.empty.setVisible(self.items.count() == 0)

    def _add(self):
        value = self.entry.text().strip()
        if value:
            self.items.setCurrentItem(self._insert(value))
            self.entry.clear()
            self._store_rows()

    def _item_menu(self, position):
        item = self.items.itemAt(position)
        if item is None:
            return
        row = self.items.row(item)
        self.items.setCurrentItem(item)
        menu = QMenu(self.items)
        up = menu.addAction(tr('上移'), lambda: self._move(row, row - 1))
        up.setEnabled(row > 0)
        down = menu.addAction(tr('下移'), lambda: self._move(row, row + 1))
        down.setEnabled(row + 1 < self.items.count())
        menu.addSeparator()
        menu.addAction(tr('移除'), self._remove)
        try:
            menu.exec(self.items.viewport().mapToGlobal(position))
        finally:
            menu.deleteLater()

    def _move(self, row, target):
        if not (0 <= row < self.items.count() and 0 <= target < self.items.count()):
            return
        item = self.items.takeItem(row)
        self.items.insertItem(target, item)
        self.items.setCurrentItem(item)
        self._store_rows()

    def _remove(self):
        row = self.items.currentRow()
        if row >= 0:
            self.items.takeItem(row)
            self._enable_buttons()
            self._store_rows()
