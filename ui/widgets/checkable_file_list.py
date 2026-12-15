"""File preview selection and persistent batch-edit checkboxes are independent."""
from ui.i18n import tr
from pathlib import Path
from PyQt6.QtCore import QItemSelectionModel, QSignalBlocker, Qt, pyqtSignal
from ui.widgets.qt import QAbstractItemView, QListWidget, QListWidgetItem

_CHECKMARK = (Path(__file__).resolve().parents[1] / 'assets/icons/file-checked.svg').as_posix()
_CHECK_STYLE = f'''
QListWidget::indicator {{ width: 18px; height: 18px; border: none; background: transparent; }}
QListWidget::indicator:unchecked {{ image: none; }}
QListWidget::indicator:checked {{ image: url("{_CHECKMARK}"); }}
'''


class CheckableFileList(QListWidget):
    checked_paths_changed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._scope = ''
        self._remembered = set()
        self._pressed = None
        self.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.setStyleSheet('')
        self.itemClicked.connect(self._clicked)
        self.itemChanged.connect(self._item_changed)
        self.setToolTip(tr('单击选中并勾选一个文件；Ctrl+点击追加或取消多个文件，随后交给 AI 一起修改。'))

    def setStyleSheet(self, style):
        # Preserve the borderless marker when the two-line delegate adds its style.
        super().setStyleSheet(style + _CHECK_STYLE)

    def checked_paths(self):
        return [self.item(row).data(Qt.ItemDataRole.UserRole) for row in range(self.count())
                if self._is_checkable(self.item(row))
                and self.item(row).checkState() == Qt.CheckState.Checked
                and self.item(row).data(Qt.ItemDataRole.UserRole)]

    def set_checked_paths(self, paths):
        """程序化设定勾选（对话框里的「添加文件」用）：与用户手点走同一条路，信号照发。"""
        self._set_checked(paths)

    def _is_checkable(self, item):
        # 办公/PDF 文档行可选中预览，但不进 AI 勾选批（AI 无法按文本协议改二进制文档）。
        return bool(item.flags() & Qt.ItemFlag.ItemIsUserCheckable)

    def _set_checked(self, paths):
        paths = set(paths)
        with QSignalBlocker(self):
            for row in range(self.count()):
                item = self.item(row)
                if self._is_checkable(item):
                    checked = item.data(Qt.ItemDataRole.UserRole) in paths
                    item.setCheckState(Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked)
                    item.setSelected(checked)
                else:
                    item.setSelected(item is self.currentItem())
        self._remembered = paths
        self.checked_paths_changed.emit()

    def _item_changed(self, _item):
        self._set_checked(self.checked_paths())

    def set_preview_item(self, item):
        self.setCurrentItem(item, QItemSelectionModel.SelectionFlag.NoUpdate)

    def set_scope(self, scope):
        if scope != self._scope:
            self._scope = scope
            self._set_checked(())

    def clear(self):
        if self.count():
            self._remembered = set(self.checked_paths())
        self._pressed = None
        super().clear()

    def addItem(self, item, *, checkable=True):
        if isinstance(item, str):
            item = QListWidgetItem(item)
        if checkable:
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked if item.data(Qt.ItemDataRole.UserRole) in self._remembered
                               else Qt.CheckState.Unchecked)
            super().addItem(item)
            item.setSelected(item.checkState() == Qt.CheckState.Checked)
        else:
            item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsUserCheckable)
            super().addItem(item)

    def finish_reload(self):
        self._set_checked(self.checked_paths())

    def retarget(self, old, new):
        for row in range(self.count()):
            item = self.item(row)
            path = Path(item.data(Qt.ItemDataRole.UserRole))
            if path == Path(old) or path.is_relative_to(old):
                item.setData(Qt.ItemDataRole.UserRole, str(Path(new) / path.relative_to(old)))

    def mousePressEvent(self, event):
        item = self.itemAt(event.position().toPoint())
        self._pressed = (item, set(self.checked_paths()), bool(event.modifiers() & Qt.KeyboardModifier.ControlModifier)) \
            if item is not None and event.button() == Qt.MouseButton.LeftButton else None
        super().mousePressEvent(event)

    def _clicked(self, item):
        # Use the pre-click batch for both indicators and row text: Qt may have
        # already toggled the indicator by the time itemClicked is delivered.
        if self._pressed is not None and self._pressed[0] is item:
            _, before, multiple = self._pressed
            self._pressed = None
            path = item.data(Qt.ItemDataRole.UserRole)
            self._set_checked(before ^ {path} if multiple else {path})

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_A and event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            self._set_checked(self.item(row).data(Qt.ItemDataRole.UserRole) for row in range(self.count()))
            return
        super().keyPressEvent(event)
