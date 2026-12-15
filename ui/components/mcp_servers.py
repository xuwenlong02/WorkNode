"""Global MCP connection drafts with independent project enablement."""
from ui.i18n import tr
from copy import deepcopy
import json
import re
from urllib.parse import urlsplit, urlunsplit

from PyQt6.QtCore import Qt, pyqtSignal
from ui.widgets.buttons import set_primary
from ui.widgets.qt import (QApplication, QDialog, QHBoxLayout, QLabel, QLineEdit,
    QListWidget, QListWidgetItem, QMessageBox, QPushButton, QStackedWidget, QVBoxLayout, QWidget)

from core.mcp_setup.sources import merge_entries
from ui.widgets.described_item_delegate import configure_described_list


def server_description(entry):
    if entry.get('type','stdio') == 'stdio':
        command = str(entry.get('command') or '未填写启动程序')
        arguments = entry.get('args',[])
        if re.split(r'[/\\]',command)[-1] in ('npx','npx.cmd','uvx') and isinstance(arguments,list):
            package = next((arg for arg in arguments if isinstance(arg,str) and not arg.startswith('-')), '')
            if re.fullmatch(r'(?:@[A-Za-z0-9_.-]+/)?[A-Za-z0-9_.-]+(?:@[A-Za-z0-9_.^~-]+)?',package):
                command += ' ' + package
        return '本地启动 · ' + command
    parsed = urlsplit(str(entry.get('url') or ''))
    # Query strings and credentials may contain API keys; list summaries omit them.
    host = parsed.hostname or ''
    host = '['+host+']' if ':' in host else host
    if parsed.port:
        host += ':'+str(parsed.port)
    url = urlunsplit((parsed.scheme,host,parsed.path,'',''))
    return ('远程 SSE' if entry.get('type')=='sse' else '远程 HTTP') + ' · ' + url


class McpServersPanel(QWidget):
    changed = pyqtSignal()
    test_requested = pyqtSignal(int)

    def __init__(self, parent=None, *, dialog_factory=None):
        super().__init__(parent)
        self._dialog_factory = dialog_factory
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0,0,0,0)
        heading = QHBoxLayout()
        title = QLabel(tr('全局 MCP 服务'))
        font = title.font();font.setBold(True);font.setPointSize(12);title.setFont(font)
        heading.addWidget(title)
        self.count = QLabel(tr('0 个'))
        self.count.setObjectName('mutedText')
        heading.addWidget(self.count)
        heading.addStretch()
        self.add_button = QPushButton(tr('添加 MCP'))
        set_primary(self.add_button)
        self.add_button.setAutoDefault(False)
        self.add_button.clicked.connect(lambda:self.add())
        heading.addWidget(self.add_button)
        layout.addLayout(heading)
        hint = QLabel(tr('添加一次，所有项目可见。勾选表示在当前项目启用；其他项目默认不勾选。\n'
                      'AI 调用时自动读取服务能力和说明，无需逐个编写使用手册。'))
        hint.setWordWrap(True)
        layout.addWidget(hint)
        self.search = QLineEdit()
        self.search.setPlaceholderText(tr('搜索已添加的 MCP'))
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self._filter)
        layout.addWidget(self.search)
        self.views = QStackedWidget()
        self.list = QListWidget()
        self.list.setObjectName('mcpServerList')
        configure_described_list(self.list,description_role=Qt.ItemDataRole.UserRole+1)
        self.list.setMinimumHeight(150)
        self.list.setMaximumHeight(350)
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.list.currentRowChanged.connect(self._selection_changed)
        self.list.itemChanged.connect(lambda _:self._checks_changed())
        self.list.itemDoubleClicked.connect(lambda _:self.edit())
        self.views.addWidget(self.list)
        self.empty = QLabel(tr('还没有添加 MCP\n点击“添加 MCP”，粘贴项目提供的连接信息。'))
        self.empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty.setMinimumHeight(150)
        self.empty.setWordWrap(True)
        self.views.addWidget(self.empty)
        layout.addWidget(self.views)
        actions = QHBoxLayout()
        self.buttons = {}
        for label,callback in (('编辑',self.edit),('MCP测试',self.test),('复制配置',self.copy),('删除',self.remove)):
            button = QPushButton(label)
            button.setAutoDefault(False)
            button.clicked.connect(callback)
            actions.addWidget(button)
            self.buttons[label] = button
        actions.addStretch()
        layout.addLayout(actions)
        self.notice = QLabel(tr('连接信息全局共享，勾选状态仅用于当前项目。点击“应用更改”保存。'))
        self.notice.setWordWrap(True)
        self.notice.setTextFormat(Qt.TextFormat.PlainText)
        self.notice.setObjectName('mutedText')
        layout.addWidget(self.notice)
        self.set_servers([])

    def servers(self, rows=None, *, enabled_only=False):
        return [deepcopy(self.list.item(row).data(Qt.ItemDataRole.UserRole))
                for row in (range(self.list.count()) if rows is None else rows)
                if not enabled_only or self.list.item(row).checkState()==Qt.CheckState.Checked]

    def enabled_names(self):
        return [entry['name'] for entry in self.servers(enabled_only=True)]

    def _checks_changed(self):
        self.count.setText(f'{self.list.count()} 个 · 本项目启用 {len(self.enabled_names())} 个')
        self.changed.emit()

    def set_servers(self, entries, *, selected='', notify=False, enabled=None):
        self.list.blockSignals(True)
        self.list.clear()
        for entry in deepcopy(entries):
            item = QListWidgetItem(str(entry.get('name') or '未命名 MCP'))
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked if enabled is None or entry.get('name') in enabled else Qt.CheckState.Unchecked)
            item.setData(Qt.ItemDataRole.UserRole,entry)
            try:
                description = server_description(entry)
            except ValueError:
                description = '连接信息待修正'
            item.setData(Qt.ItemDataRole.UserRole+1,description)
            item.setToolTip(item.text()+'\n'+description)
            self.list.addItem(item)
            if entry.get('name') == selected:
                self.list.setCurrentItem(item)
        self.list.blockSignals(False)
        self.count.setText(f'{self.list.count()} 个 · 本项目启用 {len(self.enabled_names())} 个')
        self._filter()
        if notify:
            self.changed.emit()

    def _filter(self):
        query = self.search.text().strip().casefold()
        visible = []
        for index in range(self.list.count()):
            item = self.list.item(index)
            item.setHidden(query not in item.text().casefold())
            if not item.isHidden():
                visible.append(item)
        if self.list.currentItem() not in visible:
            self.list.setCurrentItem(visible[0] if visible else None)
        self.empty.setText(tr('没有匹配的 MCP') if self.list.count() else tr('还没有添加 MCP\n点击“添加 MCP”，粘贴项目提供的连接信息。'))
        self.views.setCurrentWidget(self.list if visible else self.empty)
        self._selection_changed()

    def _selection_changed(self, *_):
        selected = self.list.currentItem()
        for button in self.buttons.values():
            button.setEnabled(selected is not None and not selected.isHidden())

    def _open(self, *, entry=None, source=''):
        from .mcp_setup_dialog import McpSetupDialog
        row = self.list.currentRow() if entry is not None else -1
        current = self.servers()
        enabled = set(self.enabled_names())
        existing = [value for index,value in enumerate(current) if index != row]
        dialog = (self._dialog_factory or McpSetupDialog)(self,existing=existing,entry=entry)
        if source:
            dialog.source.setPlainText(source)
        try:
            if dialog.exec() != QDialog.DialogCode.Accepted:
                return
            additions = dialog.entries
            merged = merge_entries(existing,additions)
            if row >= 0:
                merged = current[:row] + additions + current[row+1:]
            self.search.clear()
            if row >= 0:
                was_enabled = current[row]['name'] in enabled
                enabled.discard(current[row]['name'])
            else:
                was_enabled = True
            if was_enabled:
                enabled.update(entry['name'] for entry in additions)
            self.set_servers(merged,selected=additions[0]['name'],notify=True,enabled=enabled)
            self.notice.setText(tr('已更新配置草稿，点击“应用更改”保存。'))
        except (ValueError,TypeError) as exc:
            self.notice.setText(str(exc))
        finally:
            dialog.deleteLater()

    def add(self, source=''):
        self._open(source=source)

    def edit(self):
        if self.list.currentRow() >= 0:
            self._open(entry=self.servers([self.list.currentRow()])[0])

    def test(self):
        if self.list.currentRow() >= 0:
            self.test_requested.emit(self.list.currentRow())

    def remove(self):
        row = self.list.currentRow()
        if row >= 0:
            current = self.servers()
            name = current[row]['name']
            if QMessageBox.question(self,tr('删除全局 MCP'),f'从全局目录删除「{name}」？所有项目将不再使用它。\n仅在本项目停用，请取消勾选。',
                    QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:
                return
            self.set_servers(current[:row]+current[row+1:],notify=True,enabled=self.enabled_names())

    def copy(self):
        if self.list.currentRow() >= 0:
            entry = self.servers([self.list.currentRow()])[0]
            name = entry.pop('name')
            QApplication.clipboard().setText(json.dumps({'mcpServers':{name:entry}},ensure_ascii=False,indent=2))
            self.notice.setText(tr('已复制选中服务的 MCP JSON 配置。'))
