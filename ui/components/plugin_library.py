"""Compact installed-plugin browser; selection never replaces the author's draft."""
from ui.i18n import bind, language, tr
from PyQt6.QtCore import Qt, pyqtSignal
from ui.widgets.combo_box import ChoiceBox
from ui.widgets.qt import (QHBoxLayout, QLabel, QLineEdit, QListWidget,
    QListWidgetItem, QMenu, QPushButton, QSizePolicy, QVBoxLayout, QWidget)
from ui.widgets.described_item_delegate import configure_described_list
from core.workbench_plugins import KINDS

DESCRIPTION_ROLE = int(Qt.ItemDataRole.UserRole) + 1


class PluginLibrary(QWidget):
    import_requested = pyqtSignal()
    refresh_requested = pyqtSignal()
    edit_requested = pyqtSignal()
    toggle_requested = pyqtSignal()
    remove_requested = pyqtSignal()
    folder_requested = pyqtSignal()
    insert_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName('pluginLibrary')
        self.setMinimumWidth(228)
        self._plugins = []
        self._editing_available = True
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        header = QHBoxLayout()
        title = bind(QLabel(), '插件库')
        title.setObjectName('pluginSectionTitle')
        header.addWidget(title)
        self.count = QLabel('0')
        self.count.setProperty('designerRole', 'muted')
        header.addWidget(self.count)
        header.addStretch()
        self.manage_button = bind(QPushButton(), '管理')
        manage = QMenu(self.manage_button)
        bind(manage.addAction('', self.import_requested.emit), '从目录导入…')
        bind(manage.addAction('', self.refresh_requested.emit), '刷新插件库')
        self.manage_button.setMenu(manage)
        header.addWidget(self.manage_button)
        layout.addLayout(header)
        self.search = QLineEdit()
        bind(self.search, '搜索插件…', 'placeholderText')
        bind(self.search, '搜索已安装插件', 'accessibleName')
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self.filter_items)
        layout.addWidget(self.search)
        self.kind_filter = ChoiceBox()
        bind(self.kind_filter, '按插件位置筛选', 'accessibleName')
        self.kind_filter.addItem(tr('所有位置'), '')
        for key, name in KINDS.items():
            self.kind_filter.addItem(tr(name), key)
        self.kind_filter.currentIndexChanged.connect(self.filter_items)
        layout.addWidget(self.kind_filter)
        self.items = QListWidget()
        self.items.setObjectName('pluginLibraryList')
        bind(self.items, '已安装插件', 'accessibleName')
        configure_described_list(self.items, description_role=DESCRIPTION_ROLE)
        self.items.currentItemChanged.connect(self.describe)
        layout.addWidget(self.items, 1)
        self.empty = bind(QLabel(), '还没有插件。\n从目录导入，或在右侧创建一个。')
        self.empty.setProperty('designerRole', 'muted')
        self.empty.setWordWrap(True)
        self.empty.setAlignment(Qt.AlignmentFlag.AlignTop)
        layout.addWidget(self.empty, 1)
        self.description = QLabel()
        self.description.setProperty('designerRole', 'muted')
        self.description.setWordWrap(True)
        self.description.setMaximumHeight(52)
        self.description.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        layout.addWidget(self.description)
        actions = QHBoxLayout()
        actions.setSpacing(6)
        self.edit_button = bind(QPushButton(), '编辑副本')
        self.edit_button.clicked.connect(self.edit_requested)
        actions.addWidget(self.edit_button, 1)
        self.more_button = bind(QPushButton(), '插件操作')
        menu = QMenu(self.more_button)
        self.toggle_action = bind(menu.addAction('', self.toggle_requested.emit), '停用')
        self.folder_action = bind(menu.addAction('', self.folder_requested.emit), '打开源码目录')
        menu.addSeparator()
        self.remove_action = bind(menu.addAction('', self.remove_requested.emit), '卸载插件…')
        self.more_button.setMenu(menu)
        actions.addWidget(self.more_button)
        layout.addLayout(actions)
        self.insert_button = bind(QPushButton(), '将此 Lesson 插入当前笔记')
        self.insert_button.clicked.connect(self.insert_requested)
        layout.addWidget(self.insert_button)
        self.describe()
        language.changed.connect(self._retranslate)

    def _retranslate(self):
        self.kind_filter.setItemText(0, tr('所有位置'))
        for i, name in enumerate(KINDS.values(), 1):
            self.kind_filter.setItemText(i, tr(name))
        self.set_plugins(self._plugins)

    def set_editing_available(self, value):
        if self._editing_available != value:
            self._editing_available = value
            self.describe()

    def selected(self):
        item = self.items.currentItem()
        return item.data(Qt.ItemDataRole.UserRole) if item and not item.isHidden() else None

    def set_plugins(self, plugins):
        previous = self.selected()
        keep = previous.id if previous else ''
        scroll = self.items.verticalScrollBar().value()
        self._plugins = list(plugins)
        blocked = self.items.blockSignals(True)
        self.items.clear()
        active = None
        for spec in self._plugins:
            item = QListWidgetItem(tr(spec.name))
            item.setData(Qt.ItemDataRole.UserRole, spec)
            item.setData(DESCRIPTION_ROLE, tr(KINDS[spec.kind]) + ' · ' + tr('已启用' if spec.enabled else '已停用'))
            item.setToolTip(item.text() + '\n' + tr(spec.description) + '\n' + str(spec.directory))
            self.items.addItem(item)
            if spec.id == keep:
                active = item
        self.items.setCurrentItem(active)
        self.items.blockSignals(blocked)
        self.filter_items()
        self.items.verticalScrollBar().setValue(scroll)

    def filter_items(self, *_):
        query, kind = self.search.text().strip().casefold(), self.kind_filter.currentData()
        visible = []
        for row in range(self.items.count()):
            item = self.items.item(row)
            spec = item.data(Qt.ItemDataRole.UserRole)
            match = (not kind or spec.kind == kind) and (not query or query in
                (item.text() + ' ' + spec.id + ' ' + tr(spec.description)).casefold())
            item.setHidden(not match)
            if match:
                visible.append(item)
        if self.selected() is None:
            self.items.setCurrentItem(visible[0] if visible else None)
        self.count.setText(str(len(visible)) if len(visible) == len(self._plugins) else f'{len(visible)} / {len(self._plugins)}')
        self.items.setVisible(bool(visible))
        self.empty.setVisible(not visible)
        self.empty.setText(tr('没有找到匹配的插件。\n试试其他名称或位置。') if self._plugins else
                           tr('还没有插件。\n从目录导入，或在右侧创建一个。'))
        self.describe()

    def describe(self, *_):
        spec = self.selected()
        self.description.setText(tr(spec.description) if spec else '')
        self.description.setToolTip(self.description.text())
        editable = spec is not None and spec.metadata.get('adapter') != 'mcp'
        self.edit_button.setEnabled(editable and self._editing_available)
        self.edit_button.setToolTip(tr('创建可编辑草稿，保留已安装版本') if editable else
                                    tr('请先选择一个插件；独立 MCP 工具包通过源码目录查看'))
        self.more_button.setEnabled(spec is not None)
        self.toggle_action.setText(tr('停用插件') if spec and spec.enabled else tr('启用插件'))
        self.insert_button.setVisible(spec is not None and spec.kind == 'lesson')
        self.insert_button.setEnabled(spec is not None and spec.enabled)
