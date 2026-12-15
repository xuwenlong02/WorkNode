"""Lazy directory rows; reconcile listings without destroying expanded children."""
from ui.i18n import tr
from datetime import datetime
from dataclasses import replace

from PyQt6.QtCore import Qt, pyqtSignal, QItemSelectionModel
from ui.widgets.qt import QAbstractItemView, QHeaderView, QStyle, QTreeWidget, QTreeWidgetItem

from core.devices.files import DeviceFile

ENTRY = Qt.ItemDataRole.UserRole


class DeviceFileTree(QTreeWidget):
    directory_requested = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setHeaderLabels([tr('名称'), tr('权限'), tr('修改时间'), tr('大小')])
        self.setRootIsDecorated(True)
        self.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.setUniformRowHeights(True)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.header().setStretchLastSection(False)
        self.header().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.setColumnWidth(1, 120)
        self.setColumnWidth(2, 165)
        self.setColumnWidth(3, 100)
        self.nodes = {}
        self.states = {}
        self.versions = {}
        self.root_path = ''
        self._serial = 0
        self.itemExpanded.connect(self._expanded)

    def clear(self):
        self.nodes.clear()
        self.states.clear()
        self.versions.clear()
        self.root_path = ''
        super().clear()

    def set_root(self, path):
        self.clear()
        self.root_path = path
        entry = DeviceFile(path, path, 'directory', None, None)
        root = self._new_item(entry)
        self.addTopLevelItem(root)
        self.setCurrentItem(root)
        root.setExpanded(True)

    def _new_item(self, entry):
        item = QTreeWidgetItem()
        self._update_item(item, entry)
        self.nodes[entry.path] = item
        if entry.kind == 'directory':
            self.states[entry.path] = 'unloaded'
            item.addChild(self._placeholder('展开加载…'))
        return item

    @staticmethod
    def _placeholder(text):
        item = QTreeWidgetItem([text])
        item.setFlags(Qt.ItemFlag.NoItemFlags)
        return item

    def _update_item(self, item, entry):
        item.setData(0, ENTRY, entry)
        item.setText(0, entry.name.replace('\n', '\\n').replace('\r', '\\r').replace('\t', '\\t'))
        item.setText(1, '导航入口' if entry.virtual else entry.permissions or '—')
        try:
            modified = datetime.fromtimestamp(entry.modified).strftime('%Y-%m-%d %H:%M') if entry.modified is not None else '—'
        except (ValueError, OSError, OverflowError):
            modified = '—'
        item.setText(2, modified)
        item.setText(3, '—' if entry.kind == 'directory' or entry.size is None else f'{entry.size:,} B')
        for column in (1, 2, 3):
            item.setToolTip(column, item.text(column))
        icon = QStyle.StandardPixmap.SP_DirIcon if entry.kind == 'directory' else QStyle.StandardPixmap.SP_FileLinkIcon if entry.kind == 'link' else QStyle.StandardPixmap.SP_FileIcon
        item.setIcon(0, self.style().standardIcon(icon))
        note = '\n导航目录；子项按实际权限读取' if entry.virtual else '\n媒体服务，只读' if entry.read_only else '\n符号链接；请在设备终端中处理' if entry.kind == 'link' else ''
        item.setToolTip(0, entry.path + note)

    def _expanded(self, item):
        entry = item.data(0, ENTRY)
        if entry and entry.kind == 'directory' and self.states.get(entry.path) in ('unloaded', 'error'):
            self.directory_requested.emit(entry.path)

    def begin_load(self, path):
        item = self.nodes.get(path)
        if not item or self.states.get(path) == 'loading':
            return None
        self._serial += 1
        version = self._serial
        self.versions[path] = version
        previous = self.states.get(path)
        self.states[path] = 'loading'
        if previous != 'loaded' and not any(item.child(i).data(0, ENTRY) for i in range(item.childCount())):
            item.takeChildren()
            item.addChild(self._placeholder('加载中…'))
        return version

    def is_current(self, path, version):
        return path in self.nodes and self.versions.get(path) == version

    def fail_load(self, path, version, error):
        if not self.is_current(path, version):
            return
        self.states[path] = 'error'
        item = self.nodes[path]
        # Previously loaded rows remain available after a transient error.
        if all(item.child(i).data(0, ENTRY) is None for i in range(item.childCount())):
            item.takeChildren()
            item.addChild(self._placeholder('加载失败；收起后重新展开'))
        item.setToolTip(0, path + '\n' + error)

    def apply_listing(self, path, version, listing):
        if not self.is_current(path, version):
            return False
        item = self.nodes[path]
        parent_entry = item.data(0, ENTRY)
        self._update_item(item, replace(parent_entry, virtual=bool(listing.get('navigation')), read_only=bool(listing.get('read_only'))))
        children = {child.data(0, ENTRY).path: child for child in
                    (item.child(i) for i in range(item.childCount())) if child.data(0, ENTRY)}
        ordered = []
        for entry in listing['entries']:
            child = children.pop(entry.path, None)
            if child is not None and child.data(0, ENTRY).kind != entry.kind:
                self._forget(child)
                child = None
            if child is None:
                child = self._new_item(entry)
            else:
                self._update_item(child, entry)
            ordered.append(child)
        for child in children.values():
            self._forget(child)
        # Reordering detached children preserves their descendants and expansion.
        selected = self.selected_paths()
        current = self.currentItem()
        current_entry = current.data(0, ENTRY) if current else None
        expanded = {p for p, node in self.nodes.items() if node.isExpanded()}
        item.takeChildren()
        item.addChildren(ordered)
        if listing['truncated']:
            item.addChild(self._placeholder('超过 500 项，当前列表已截断'))
        self.states[path] = 'loaded'
        item.setToolTip(0, path)
        for p in expanded:
            if p in self.nodes:
                self.nodes[p].setExpanded(True)
        for p in selected:
            if p in self.nodes:
                self.nodes[p].setSelected(True)
        if current_entry and current_entry.path in self.nodes:
            self.setCurrentItem(self.nodes[current_entry.path], 0, QItemSelectionModel.SelectionFlag.NoUpdate)
        return True

    def _forget(self, item):
        for i in range(item.childCount()):
            self._forget(item.child(i))
        entry = item.data(0, ENTRY)
        if entry:
            self.nodes.pop(entry.path, None)
            self.states.pop(entry.path, None)
            self.versions.pop(entry.path, None)

    def selected_paths(self):
        return [entry.path for entry in self.selected_entries()]

    def selected_entries(self):
        return [entry for item in self.selectedItems() if (entry := item.data(0, ENTRY))]
