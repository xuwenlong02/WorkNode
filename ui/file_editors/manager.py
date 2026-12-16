"""Global file-editor plugin management with descriptions, usage and effects."""
from ui.i18n import tr
from pathlib import Path
from PyQt6.QtCore import Qt, QUrl, pyqtSignal
from ui.widgets.qt import (QDialog, QFileDialog, QHBoxLayout, QLabel, QListWidget,
                            QListWidgetItem, QPushButton, QVBoxLayout, QSplitter,
                            QTabWidget, QTextBrowser, QWidget)
from .text import BUILTIN_TEXT_EDITOR


class EditorPluginManager(QDialog):
    changed = pyqtSignal(str)

    def __init__(self, registry, parent=None, before_change=lambda _plugin: True, release=lambda _plugin: None):
        super().__init__(parent)
        self.registry, self.before_change = registry, before_change
        self.release = release
        self._changing = False
        self._workers = []
        self._closed = False
        self.finished.connect(lambda _result: setattr(self, '_closed', True))
        self.setWindowTitle(tr('文件编辑器插件管理'))
        self.resize(1040, 680)
        layout = QVBoxLayout(self)
        hint = QLabel(tr('打开文件时按后缀自动匹配已启用插件。这里可查看功能、用法、效果与依赖，并安装、配置或卸载插件。'))
        hint.setWordWrap(True)
        layout.addWidget(hint)
        self.items = QListWidget()
        self.items.setMinimumWidth(240)
        self.items.currentItemChanged.connect(lambda *_: self.show_details())
        splitter = QSplitter()
        splitter.addWidget(self.items)
        details = QWidget()
        detail_layout = QVBoxLayout(details)
        self.heading = QLabel(tr('选择插件'))
        self.heading.setWordWrap(True)
        detail_layout.addWidget(self.heading)
        self.connection = QLabel()
        self.connection.setWordWrap(True)
        detail_layout.addWidget(self.connection)
        self.detail_tabs = QTabWidget()
        self.descriptions = {}
        for key, title in (('description', '功能介绍'), ('usage', '使用方法'), ('effects', '效果与限制')):
            browser = QTextBrowser()
            browser.setOpenExternalLinks(True)
            self.descriptions[key] = browser
            self.detail_tabs.addTab(browser, title)
        detail_layout.addWidget(self.detail_tabs, 1)
        splitter.addWidget(details)
        splitter.setSizes([290, 700])
        layout.addWidget(splitter, 1)
        self.buttons = {}
        row = QHBoxLayout()
        for title, action in (('安装所选插件', self.install_selected), ('从目录安装…', self.install_folder),
                              ('连接设置', self.configure), ('启用 / 停用', self.toggle), ('卸载', self.remove)):
            button = QPushButton(title)
            button.clicked.connect(action)
            self.buttons[title] = button
            row.addWidget(button)
        self.probe_button = QPushButton(tr('检测状态'))
        self.probe_button.clicked.connect(self.probe)
        row.addWidget(self.probe_button)
        layout.addLayout(row)
        self.status = QLabel()
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        layout.addWidget(QLabel('插件安装位置：' + str(registry.root)))
        self.refresh()

    def selected(self):
        row = self.items.currentItem()
        return row.data(Qt.ItemDataRole.UserRole) if row else (None, False)

    def refresh(self, keep=''):
        current, _installed = self.selected()
        keep = keep or (current['id'] if current else '')
        self.items.clear()
        installed = self.registry.discover()
        errors = list(self.registry.errors)
        sources = [item for item in self.registry.discover(bundled=True) if item['id'] not in {row['id'] for row in installed}]
        errors.extend(self.registry.errors)
        active = None
        for item in [*installed, *sources, dict(BUILTIN_TEXT_EDITOR)]:
            present = item in installed or item.get('builtin', False)
            label = '内置' if item.get('builtin') else '已启用' if present and item['enabled'] else '已停用' if present else '可安装'
            row = QListWidgetItem(f'{item["name"]}  {item.get("version", "")} · {label}')
            row.setData(Qt.ItemDataRole.UserRole, (item, present))
            row.setToolTip(str(item.get('description', '')) + '\n' + str(item.get('directory', '主程序内置')))
            self.items.addItem(row)
            if item['id'] == keep:
                active = row
        self.items.setCurrentItem(active or self.items.item(0))
        self.status.setText('\n'.join(errors))

    @staticmethod
    def _markdown(value):
        return '\n'.join('- ' + str(item) for item in value) if isinstance(value, list) else str(value or '')

    def show_details(self):
        item, installed = self.selected()
        if item is None:
            return
        builtin = item.get('builtin', False)
        self.heading.setText(item['name'] + ' · ' + str(item.get('version', '')) + '\n支持：' + '、'.join(item['extensions']))
        self.connection.setText(tr('随主程序提供，无需配置。') if builtin else '已安装；运行状态尚未检测。' if installed else '尚未安装。')
        description = self._markdown(item.get('description'))
        if item.get('features'):
            description += '\n\n' + self._markdown(item['features'])
        if item.get('license'):
            description += '\n\n许可：' + self._markdown(item['license'])
        if item.get('homepage'):
            description += '\n\n[上游项目](' + str(item['homepage']) + ')'
        values = dict(description=description, usage=self._markdown(item.get('usage')), effects=self._markdown(item.get('effects')))
        directory = item.get('directory')
        if directory:
            readme = Path(directory) / 'README.md'
            if not values['usage'] and readme.is_file():
                try:
                    values['usage'] = readme.read_text(encoding='utf-8')[:128000]
                except (OSError, UnicodeError) as error:
                    values['usage'] = '无法读取插件说明：' + str(error)
            for browser in self.descriptions.values():
                browser.document().setBaseUrl(QUrl.fromLocalFile(str(Path(directory).resolve()) + '/'))
            screenshots = item.get('screenshots', [])
            for screenshot in screenshots if isinstance(screenshots, list) else []:
                if not isinstance(screenshot, str):
                    continue
                picture = (Path(directory) / screenshot).resolve()
                if picture.is_relative_to(Path(directory).resolve()) and picture.is_file():
                    values['effects'] += '\n\n![效果示例](' + picture.as_uri() + ')'
        for key, browser in self.descriptions.items():
            browser.setMarkdown(values[key] or '该插件尚未提供此项说明。')
        for title in ('连接设置', '启用 / 停用', '卸载'):
            self.buttons[title].setEnabled(installed and not builtin)
        self.buttons['连接设置'].setText(item.get('settings_label', '连接设置'))
        self.buttons['安装所选插件'].setEnabled(not installed and not builtin)
        self.probe_button.setEnabled(installed and not builtin)

    def _act(self, action, plugin_id=''):
        if self._changing:
            return
        self._changing = True
        completed = False
        try:
            if plugin_id:
                self.release(plugin_id)
            result = action()
            if isinstance(result, dict):
                plugin_id = result.get('id', plugin_id)
            completed = True
        except Exception as error:
            problem = '操作未完成：' + str(error)
        else:
            problem = ''
        finally:
            self._changing = False
        self.refresh(plugin_id)
        if completed or plugin_id:
            self.changed.emit(plugin_id)  # Restore views if resources were released before a cancelled/failed change.
        if problem:
            self.status.setText(problem)

    def install_selected(self):
        item, installed = self.selected()
        if item and not installed:
            self._act(lambda: self.registry.install(item['directory']), item['id'])

    def install_folder(self):
        folder = QFileDialog.getExistingDirectory(self, tr('选择可信的文件编辑器插件目录'), str(self.registry.bundled))
        if folder:
            self._act(lambda: self.registry.install(Path(folder)))

    def _mutable_item(self):
        item, installed = self.selected()
        if not item or not installed or item.get('builtin'):
            return None
        if not self.before_change(item['id']):
            self.status.setText(tr('插件仍有未保存的文件，请先保存后再配置、停用或卸载。'))
            return None
        return item

    def configure(self):
        item = self._mutable_item()
        if item:
            def apply():
                module = self.registry.load(item)
                if hasattr(module, 'configure'):
                    return module.configure(self, item['directory'])
            self._act(apply, item['id'])

    def toggle(self):
        item = self._mutable_item()
        if item:
            self._act(lambda: self.registry.enable(item['id'], not item['enabled']), item['id'])

    def remove(self):
        item = self._mutable_item()
        if item:
            self._act(lambda: self.registry.remove(item['id']), item['id'])

    def probe(self):
        item, installed = self.selected()
        if not item or not installed or item.get('builtin'):
            return
        from utils.async_worker import run_cpu
        plugin_id = item['id']
        self.connection.setText(tr('正在检测插件状态…'))
        self.probe_button.setEnabled(False)
        def work():
            module = self.registry.load(item)
            if not hasattr(module, 'probe'):
                return '插件没有提供独立状态检测，可通过打开支持的文件验证。'
            return module.probe(item['directory'])
        def finish(text):
            selected, _installed = self.selected() if not self._closed else (None, False)
            if selected and selected['id'] == plugin_id:
                self.connection.setText(str(text))
                self.probe_button.setEnabled(True)
        self._workers.append(run_cpu(work, finish, finish))
