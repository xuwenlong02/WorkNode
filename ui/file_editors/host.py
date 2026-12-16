"""Multi-tab file editors sharing the code editor's path and tab menus."""
from ui.i18n import tr
from pathlib import Path

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QKeySequence, QShortcut
from ui.widgets.qt import QApplication, QLabel, QMessageBox, QStackedWidget, QTabWidget, QVBoxLayout, QWidget

from core.documents.editable_documents import is_pdf_document
from core.file_editors.registry import EditorRegistry
from ui.components.local_path_actions import LocalPathActions
from ui.components.local_path_menu import build_path_menu
from .api import FileEditor
from .pdf import PdfFileEditor
from .preview import MarkdownFilePreview, UnavailableFileEditor
from .text import TEXT_EXTENSIONS, TextFileEditor


class FileEditorHost(QWidget):
    message = pyqtSignal(str)
    saved = pyqtSignal(str)
    active_file_changed = pyqtSignal(str)

    def __init__(self, parent=None, *, registry=None, text_factory=TextFileEditor, preview_factory=None,
                 pdf_view_factory=None):
        super().__init__(parent)
        self.registry = registry or EditorRegistry()
        self.text_factory, self.preview_factory = text_factory, preview_factory
        self.pdf_view_factory = pdf_view_factory  # 测试注入点：离屏 Fake 防真 WebEngine
        self._editors, self._provider_ids = {}, {}
        self._root_path = ''
        self._active_path = ''
        self._pending_close = []
        self._saving_close = False
        self.navigation = {}
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.stack = QStackedWidget()
        self.empty = QLabel(tr('选择左侧文件查看或编辑；编辑器按文件后缀自动匹配。'))
        self.empty.setWordWrap(True)
        self.empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.stack.addWidget(self.empty)
        self.tab_widget = QTabWidget()
        self.tab_widget.setTabsClosable(True)
        self.tab_widget.setMovable(True)
        self.tab_widget.currentChanged.connect(lambda _index: self._sync())
        self.tab_widget.tabCloseRequested.connect(lambda index: self._close_tabs([self.tab_widget.widget(index)]))
        self.stack.addWidget(self.tab_widget)
        layout.addWidget(self.stack)
        # 惰性 import：ui.editor 包的 __init__ 会引入 editor_panel，而 editor_panel
        # 顶层 import 本模块——模块级 import 会与 ui.editor.__init__ 成环
        # （ui.work_products 先 import 时必炸），故在构造点内取
        from ui.editor.tab_menu import EditorTabMenu
        self._tab_menu = EditorTabMenu(self)
        self.file_actions = LocalPathActions(self, root_path=lambda: self._root_path)
        self.file_actions.renamed.connect(self.path_renamed)
        self.file_actions.deleted.connect(self.path_deleted)
        for sequence, callback in (('Ctrl+S', self.save), ('Ctrl+W', lambda: self._close_tabs([self.tab_widget.currentWidget()]))):
            shortcut = QShortcut(QKeySequence(sequence), self)
            shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
            shortcut.activated.connect(callback)
        if QApplication.instance():
            QApplication.instance().aboutToQuit.connect(self.dispose)

    @staticmethod
    def _tab_path(widget):
        return widget.path if widget is not None else ''

    def _tab_index_of(self, widget):
        return self.tab_widget.indexOf(widget)

    def _key(self, widget):
        return next((key for key, value in self._editors.items() if value is widget), None)

    @property
    def current_path(self):
        return self._tab_path(self.tab_widget.currentWidget())

    @property
    def current_editor(self):
        widget = self.tab_widget.currentWidget()
        return widget if widget is not None and getattr(widget, 'available', True) else None

    @property
    def modified_editors(self):
        return [view for view in self._editors.values() if view.modified]

    def set_root_path(self, path):
        self._root_path = str(Path(path).resolve()) if path else ''

    def set_navigation(self, **navigation):
        self.navigation = navigation

    def _sync(self):
        for (path, mode), view in self._editors.items():
            index = self.tab_widget.indexOf(view)
            if index >= 0:
                label = ('👁 ' if mode == 'preview' else '') + Path(path).name
                if view.read_only and mode != 'preview':
                    label += ' · 只读'
                self.tab_widget.setTabText(index, ('● ' if view.modified else '') + label)
                self.tab_widget.setTabToolTip(index, path)
        self.stack.setCurrentWidget(self.tab_widget if self.tab_widget.count() else self.empty)
        if self.current_path != self._active_path:
            self._active_path = self.current_path
            self.active_file_changed.emit(self._active_path)

    def open_file(self, path, *, read_only=False):
        return self._open(path, read_only=read_only)

    def preview_file(self, path):
        existing = self._editors.get((str(Path(path).resolve()), 'preview'))
        if existing is not None:
            source = self._editors.get((existing.path, 'edit'))
            existing.open_file(existing.path, text=source.text_content() if source is not None else None)
        return self._open(path, read_only=True, mode='preview')

    def _open_local_link(self, target):
        path = str(Path(target.toLocalFile()).resolve())
        existing = self._editors.get((path, 'edit'))
        self.open_file(path, read_only=existing.read_only if existing is not None else False)

    def _open(self, path, *, read_only=False, mode='edit', index=None, activate=True):
        path = str(Path(path).resolve())
        key = (path, mode)
        view = self._editors.get(key)
        if view is not None and view.read_only != read_only:
            if view.modified:
                self.message.emit('该文件有未保存内容，请先保存后再切换编辑模式。')
                return view
            self._dispose(key)
            view = None
        if view is None:
            provider = self.registry.provider(path) if mode == 'edit' else None
            view = None
            try:
                if mode == 'preview':
                    view = MarkdownFilePreview(self.tab_widget, factory=self.preview_factory,
                                               project=self._root_path, open_link=self._open_local_link)
                    source = self._editors.get((path, 'edit'))
                    view.open_file(path, text=source.text_content() if source is not None else None)
                else:
                    if provider:
                        view = self.registry.load(provider).create_editor(self.tab_widget, provider['directory'])
                    elif is_pdf_document(path):
                        # 内置 PDF 查看器：所有编辑界面都能打开 PDF，无需插件
                        view = PdfFileEditor(self.tab_widget, view_factory=self.pdf_view_factory)
                    elif Path(path).suffix.lower() in TEXT_EXTENSIONS:
                        view = self.text_factory(self.tab_widget)
                    else:
                        view = UnavailableFileEditor(self.tab_widget, path, read_only, '此文件类型尚无已启用的编辑器插件。')
                    if not isinstance(view, FileEditor):
                        raise TypeError('插件返回的控件不符合 FileEditor 接口')
                    if getattr(view, 'available', True):
                        view.open_file(path, read_only)
            except Exception as error:
                if view is not None:
                    if hasattr(view, 'dispose'):
                        view.dispose()
                    view.deleteLater()
                view = UnavailableFileEditor(self.tab_widget, path, read_only, '编辑器未就绪：' + str(error))
                self.message.emit(str(error))
            self._editors[key] = view
            self._provider_ids[key] = provider['id'] if provider else ('preview' if mode == 'preview' else 'monaco')
            view.message.connect(lambda text, view=view: self._editor_message(view, text))
            view.saved.connect(self._saved)
            view.modified_changed.connect(lambda _modified: self._sync())
        if self.tab_widget.indexOf(view) < 0:
            if index is None:
                self.tab_widget.addTab(view, Path(path).name)
            else:
                self.tab_widget.insertTab(index, view, Path(path).name)
        if activate:
            self.tab_widget.setCurrentWidget(view)
        self._sync()
        return view

    def _editor_message(self, view, text):
        if view in self._pending_close:
            self._pending_close = []
        self.message.emit(text)

    def _saved(self, path):
        self._sync()
        self.saved.emit(path)
        self.message.emit('已保存：' + path)
        if not self._saving_close:
            self._finish_close()

    def can_save(self, path):
        view = self._editors.get((str(Path(path).resolve()), 'edit'))
        return bool(view and getattr(view, 'available', True) and not view.read_only)

    def save_file(self, path):
        view = self._editors.get((str(Path(path).resolve()), 'edit'))
        return bool(view and not view.read_only and view.save())

    def save(self):
        return self.save_file(self.current_path) if self.current_path else False

    def reload(self):
        self._reload_tab(self.tab_widget.currentWidget())

    def reload_file(self, path):
        path = str(Path(path).resolve())
        for key, view in list(self._editors.items()):
            if key[0] == path:
                self._reload_tab(view)

    def reload_unmodified(self):
        """Refresh files changed by AI without discarding open drafts."""
        for view in list(self._editors.values()):
            if not view.modified:
                self._reload_tab(view)

    def _reload_tab(self, view):
        key = self._key(view)
        if key is None:
            return
        if view.modified and QMessageBox.question(self, tr('重新加载'), tr('放弃当前未保存修改并重新读取文件？')) != QMessageBox.StandardButton.Yes:
            return
        index, active, read_only = self.tab_widget.indexOf(view), self.tab_widget.currentWidget() is view, view.read_only
        self._dispose(key)
        self._open(key[0], read_only=read_only, mode=key[1], index=max(0, index), activate=active)

    def build_file_menu(self, path, *, parent=None, widget=None):
        menu = build_path_menu(self.file_actions, path, parent=parent or self,
            save=lambda: self.save_file(path), reload=(lambda: self._reload_tab(widget)) if widget else lambda: self.reload_file(path),
            preview=self.preview_file, delete=lambda target: self.delete_path(target, self.file_actions), **self.navigation)
        for action in menu.actions():
            if action.objectName() == 'save_file':
                action.setEnabled(self.can_save(path))
        return menu

    def _build_tab_context_menu(self, widget):
        menu = self.build_file_menu(widget.path, widget=widget)
        for action in menu.actions():
            if action.objectName() == 'reload_file':
                action.setText(tr('🔄 重新加载'))
        return menu

    def _close_tabs(self, widgets):
        widgets = list(dict.fromkeys(view for view in widgets if view is not None and self._key(view) is not None))
        dirty = [view for view in widgets if view.modified]
        if dirty:
            answer = QMessageBox.question(self, tr('未保存的修改'), '保存以下文件的修改？\n' + '\n'.join(view.path for view in dirty),
                QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel,
                QMessageBox.StandardButton.Save)
            if answer == QMessageBox.StandardButton.Cancel:
                return False
            if answer == QMessageBox.StandardButton.Save:
                self._pending_close = widgets
                self._saving_close = True
                try:
                    for view in dirty:
                        view.save()
                finally:
                    self._saving_close = False
                return self._finish_close()
        for view in widgets:
            key = self._key(view)
            if key is not None:
                self._dispose(key)
        self._sync()
        return True

    def _finish_close(self):
        targets = self._pending_close
        if not targets or any(view.modified for view in targets if self._key(view) is not None):
            return False
        self._pending_close = []
        for view in targets:
            key = self._key(view)
            if key is not None:
                self._dispose(key)
        self._sync()
        return True

    def delete_path(self, path, actions):
        dirty = [view for view in self._editors.values() if view.modified and
                 (Path(view.path) == Path(path) or Path(view.path).is_relative_to(Path(path)))]
        if dirty:
            answer = QMessageBox.question(self, tr('删除未保存的文件'), '这些文件有未保存修改。保存后再删除？\n' + '\n'.join(view.path for view in dirty),
                QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel,
                QMessageBox.StandardButton.Cancel)
            if answer == QMessageBox.StandardButton.Cancel:
                return
            if answer == QMessageBox.StandardButton.Save and not all(view.save() for view in dirty):
                self.message.emit('请等待保存完成后再删除。')
                return
        actions._delete_item(path)

    def path_renamed(self, old, new):
        for key, view in list(self._editors.items()):
            path, mode = key
            if Path(path) == Path(old) or Path(path).is_relative_to(Path(old)):
                target = str((Path(new) / Path(path).relative_to(old)).resolve())
                view.rename_file(target)
                del self._editors[key]
                self._editors[(target, mode)] = view
                self._provider_ids[(target, mode)] = self._provider_ids.pop(key)
        self._sync()

    def path_deleted(self, path):
        for key in list(self._editors):
            if Path(key[0]) == Path(path) or Path(key[0]).is_relative_to(Path(path)):
                self._dispose(key)
        self._sync()

    def clear(self):
        for key, view in list(self._editors.items()):
            if view.modified:
                self.tab_widget.removeTab(self.tab_widget.indexOf(view))
            else:
                self._dispose(key)
        self._sync()

    def _dispose(self, key):
        view = self._editors.pop(key, None)
        self._provider_ids.pop(key, None)
        if view is not None:
            self.tab_widget.removeTab(self.tab_widget.indexOf(view))
            view.dispose()
            view.deleteLater()

    def before_plugin_change(self, plugin_id):
        owned = self.plugin_editors(plugin_id)
        if any(view.modified for view in owned):
            self.message.emit('该插件有未保存的文件，请先保存后再配置、停用或卸载。')
            return False
        return True

    def plugin_editors(self, plugin_id):
        return [view for key, view in self._editors.items() if self._provider_ids.get(key) == plugin_id]

    def _plugins_changed(self, plugin_id=''):
        rebuild = []
        current = self._key(self.tab_widget.currentWidget())
        for key, view in list(self._editors.items()):
            provider = self.registry.provider(key[0]) if key[1] == 'edit' else None
            if key[1] == 'edit' and (not plugin_id or self._provider_ids.get(key) == plugin_id or
                                    (provider and provider['id'] == plugin_id)) and not view.modified:
                rebuild.append((self.tab_widget.indexOf(view), key, view.read_only))
        for _index, key, _read_only in rebuild:
            self._dispose(key)
        if plugin_id:
            self.registry.invalidate(plugin_id)
        for index, key, read_only in sorted(rebuild, key=lambda item: item[0]):
            self._open(key[0], read_only=read_only, mode=key[1], index=max(0, index), activate=key == current)
        if current in self._editors:
            self.tab_widget.setCurrentWidget(self._editors[current])
        self._sync()

    def dispose(self):
        self._pending_close = []
        for key in list(self._editors):
            self._dispose(key)

    def confirm_close(self):
        dirty = self.modified_editors
        if not dirty:
            return True
        answer = QMessageBox.question(self, tr('未保存的修改'), '保存以下文件的修改？\n' + '\n'.join(view.path for view in dirty),
            QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Save)
        if answer == QMessageBox.StandardButton.Cancel:
            return False
        if answer == QMessageBox.StandardButton.Save:
            completed = [view.save() for view in dirty]
            return all(completed)
        return True


def release_plugin_editors(hosts, plugin_id):
    """After every host passes its draft guard, release resources before mutation."""
    views = [view for host in hosts for view in host.plugin_editors(plugin_id)]
    if any(view.modified for view in views):
        raise ValueError('插件仍有未保存文件，未释放编辑器或修改插件。')
    for view in views:
        view.dispose()
    for view in views:
        if wait := getattr(view, 'wait_for_release', None):
            wait()
