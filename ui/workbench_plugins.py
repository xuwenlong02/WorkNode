"""Qt hosts for manifest plugins; the shell knows slots, never plugin vendors."""
from ui.i18n import language, tr
from PyQt6.QtCore import QFileSystemWatcher, QObject, Qt, QTimer, pyqtSignal
from ui.widgets.qt import (QLabel, QPushButton, QScrollArea, QSizePolicy,
                          QHBoxLayout, QVBoxLayout, QWidget)
from core.workbench_plugins import PluginContext, PluginRegistry


def release_plugin(widget):
    """Never discard an editor or an operation that has not finished shutting down."""
    for name in ('confirm_close', 'shutdown'):
        method = getattr(widget, name, None)
        if callable(method) and method() is False:
            return False
    return True


class PluginRuntime(QObject):
    changed = pyqtSignal()

    def __init__(self, parent=None, registry=None):
        super().__init__(parent)
        self.registry = registry or PluginRegistry()
        from core.ai_module.extensions import set_host_tool_servers_resolver
        from core.workbench_plugins.registry import configured_tool_servers
        set_host_tool_servers_resolver(configured_tool_servers)
        self._custom_registry = registry is not None
        self.items = []
        self._signature = None
        self.watcher = QFileSystemWatcher(self)
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.setInterval(220)
        self.timer.timeout.connect(self.reload)
        self.watcher.directoryChanged.connect(lambda _path: self.timer.start())
        self.watcher.fileChanged.connect(lambda _path: self.timer.start())
        # Detect initially absent roots and changes to custom extension paths too.
        self.poll = QTimer(self)
        self.poll.setInterval(3000)
        self.poll.timeout.connect(self.reload)
        self.poll.start()
        self.reload()

    def reload(self, force=False):
        if not self._custom_registry:
            self.registry = PluginRegistry()
        items = self.registry.discover()
        signature = []
        for item in items:
            signature.append((item.id, item.enabled, str(item.directory), item.fingerprint()))
        signature = (str(self.registry.root), str(self.registry.mcp_root), str(self.registry.lesson_root),
                     tuple(signature), tuple(self.registry.errors))
        if not force and signature == self._signature:
            return
        self._signature, self.items = signature, items
        watched = self.watcher.directories() + self.watcher.files()
        if watched:
            self.watcher.removePaths(watched)
        paths = self.registry.watch_paths()
        if paths:
            self.watcher.addPaths(paths)
        self.changed.emit()

    def specs(self, kind):
        return [item for item in self.items if item.kind == kind and item.enabled]


class PluginPage(QWidget):
    """Lazy page shared by navigation and project view hosts."""
    def __init__(self, runtime, spec, main_window, *, project_panel=None):
        super().__init__()
        self.runtime, self.spec, self.main_window = runtime, spec, main_window
        self.project_panel = project_panel
        self.page = None
        self.workspace = ''
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)

    def on_show(self):
        if self.page is None:
            try:
                self.page = self.runtime.registry.create(self.spec, PluginContext(
                    main_window=self.main_window, parent=self, workspace=self.workspace,
                    project_panel=self.project_panel))
                if not isinstance(self.page, QWidget):
                    raise ValueError('插件 create(context) 必须返回 QWidget')
                self.layout.addWidget(self.page)
                self.set_workspace(self.workspace)
            except Exception as error:
                self.page = None
                if not hasattr(self, 'error'):
                    self.error = QLabel()
                    self.error.setWordWrap(True)
                    self.layout.addWidget(self.error)
                    retry = QPushButton(tr('重新加载插件'))
                    retry.clicked.connect(self.on_show)
                    self.layout.addWidget(retry)
                self.error.setText(self.spec.name + ' 加载失败：' + str(error))
                return
        self.call('on_show')

    def call(self, name, *args):
        method = getattr(self.page, name, None)
        try:
            return method(*args) if callable(method) else None
        except Exception as error:
            self.main_window.statusBar().showMessage(self.spec.name + ' · ' + name + ' 失败：' + str(error), 10000)
            return False

    def set_workspace(self, path):
        self.workspace = path
        self.call('set_workspace', path)

    def close_workspace(self, path):
        self.call('close_workspace', path)

    def on_leave(self):
        self.call('on_leave')

    def confirm_close(self):
        return self.call('confirm_close') is not False

    def shutdown(self):
        return self.call('shutdown') is not False


class ProjectPluginBar(QScrollArea):
    """Horizontal overflow keeps project actions usable as more plugins arrive."""
    def __init__(self, panel):
        super().__init__(panel)
        self.panel, self.widgets = panel, []
        self.view_host = None
        self._ready = getattr(panel, '_project', None) is not None
        self.setObjectName('projectPluginBar')
        self.setWidgetResizable(True)
        self.setFrameShape(QScrollArea.Shape.NoFrame)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setMinimumWidth(100)
        self.setMaximumHeight(56)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
        self.content = QWidget()
        self.row = QHBoxLayout(self.content)
        self.row.setContentsMargins(0, 0, 0, 0)
        self.setWidget(self.content)
        self.viewport().setAutoFillBackground(False)
        self.content.setAutoFillBackground(False)
        owner = panel._main_window
        self.runtime = getattr(owner, 'plugin_runtime', None)
        if self.runtime is None:
            self.runtime = PluginRuntime(self)
        self.runtime.changed.connect(self.refresh)
        language.changed.connect(self._labels_changed)
        self.refresh()

    def _labels_changed(self):
        # A Python receiver disconnects when the project closes. A direct connection
        # to the inherited C++ method would outlive its deleted Qt widget.
        self.updateGeometry()

    def sizeHint(self):
        # QScrollArea caches the width of the initially empty action row.
        hint = super().sizeHint()
        hint.setWidth(self.row.sizeHint().width())
        return hint

    def attach_views(self, host):
        self.view_host = host
        self.refresh()

    def refresh(self):
        if not self._ready:
            self.hide()
            return
        specs = self.runtime.specs('project_action')
        if self.view_host is None:
            specs = [spec for spec in specs if spec.metadata.get('presentation') != 'page']
        wanted = {spec.id: spec.fingerprint() for spec in specs}
        existing = {widget.property('worknodePluginId'): widget for widget in self.widgets}
        obsolete = [widget for key, widget in existing.items()
                    if key not in wanted or widget._plugin_stamp != wanted[key]]
        if any(not release_plugin(widget) for widget in obsolete):
            return
        for widget in obsolete:
            if not isinstance(widget, PluginPage):
                self.row.removeWidget(widget)
            widget.deleteLater()
            existing.pop(widget.property('worknodePluginId'), None)
        self.widgets = []
        pages = []
        project = getattr(self.panel, '_project', None)
        for spec in specs:
            widget = existing.get(spec.id)
            if spec.metadata.get('presentation') == 'page':
                if widget is None:
                    widget = PluginPage(self.runtime, spec, self.panel._main_window, project_panel=self.panel)
                    widget.set_workspace(getattr(project, 'local_path', ''))
                pages.append(widget)
            elif widget is None:
                try:
                    context = PluginContext(
                        main_window=self.panel._main_window, parent=self.content, project_panel=self.panel,
                        workspace=getattr(project, 'local_path', ''))
                    widget = self.runtime.registry.create(spec, context)
                    if not isinstance(widget, QWidget):
                        raise ValueError('create(context) 必须返回 QWidget')
                except Exception as error:
                    widget = QPushButton(spec.name + ' ⚠')
                    widget.setToolTip(str(error))
                    widget.setEnabled(False)
                else:
                    widget._plugin_context = context
            else:
                self.row.removeWidget(widget)
            if not isinstance(widget, PluginPage):
                self.row.addWidget(widget)
            widget.setProperty('worknodePluginId', spec.id)
            widget._plugin_stamp = wanted[spec.id]
            self.widgets.append(widget)
        self.setVisible(self.row.count() > 0)
        self.updateGeometry()
        if self.view_host is not None:
            self.view_host.set_plugin_pages(pages)

    def call_pages(self, method, *args):
        return all(page.call(method, *args) is not False for page in self.widgets if isinstance(page, PluginPage))

    def set_workspace(self, path):
        self._ready = True
        self.refresh()
        for widget in self.widgets:
            context = getattr(widget, '_plugin_context', None)
            if context is not None:
                context.workspace = path
            method = getattr(widget, 'set_workspace', None)
            if callable(method):
                method(path)

    def shutdown(self):
        return all([release_plugin(widget) for widget in self.widgets])

    def release(self, plugin_id):
        return all(release_plugin(widget) for widget in self.widgets if widget.property('worknodePluginId') == plugin_id)
