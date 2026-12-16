"""Device-scoped lazy file browser; its host owns all transfer workers."""
from ui.i18n import tr
import posixpath

from PyQt6.QtCore import Qt
from ui.widgets.qt import QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, QPushButton, QLabel, QMenu

from core.devices.files import DeviceFile, DeviceFiles, remote_path
from core.devices.file_navigation import APPLICATION_BASES
from core.devices.media_import import PHOTO_IMPORT_ROOT, is_photo_import_path
from ui.components.device_file_actions import DeviceFileActions
from ui.components.device_file_locations import DeviceFileLocations
from ui.components.device_file_tree import DeviceFileTree, ENTRY
from ui.components.device_sandbox_input import DeviceSandboxInput
from ui.components.device_upload_progress import DeviceUploadProgress


class DeviceFilesPanel(QWidget):
    def __init__(self, service, submit, parent=None, locations=None):
        super().__init__(parent)
        self._service = service
        self.bundle = ''
        self.files = DeviceFiles(service)
        self.submit = submit
        self.device = None
        self.workspace = ''
        self.locations = locations or DeviceFileLocations()
        self._paths = {}
        self._generation = 0
        self._closed = False
        self.busy = False
        self._select_path = None
        self._sandbox_apps = None
        self._sandbox_loading = False
        self._sandbox_generation = 0
        self._sandbox_pending = None
        self.actions = DeviceFileActions(self)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        navigation = QHBoxLayout()
        up = QPushButton(tr('上级'))
        up.clicked.connect(self.up)
        navigation.addWidget(up)
        self.path = QLineEdit()
        self.path.setPlaceholderText(tr('设备绝对路径；回车打开'))
        self.path.returnPressed.connect(self.navigate)
        navigation.addWidget(self.path, 1)
        self.locations_button = QPushButton(tr('收藏 / 历史'))
        self.locations_button.clicked.connect(self.show_locations)
        navigation.addWidget(self.locations_button)
        layout.addLayout(navigation)
        scope_row = QHBoxLayout()
        self.scope_label = QLabel(tr('应用沙箱'))
        self.scope_label.setTextFormat(Qt.TextFormat.PlainText)
        scope_row.addWidget(self.scope_label)
        self.sandbox_input = DeviceSandboxInput()
        self.sandbox_input.setMinimumWidth(220)
        self.scope_label.setBuddy(self.sandbox_input)
        self.sandbox_input.applications_requested.connect(self._load_sandbox_apps)
        self.sandbox_input.returnPressed.connect(self.open_sandbox)
        scope_row.addWidget(self.sandbox_input, 1)
        self.sandbox_open_button = QPushButton(tr('打开沙箱'))
        self.sandbox_open_button.setToolTip(tr('直接打开输入框中当前应用的沙箱文件'))
        self.sandbox_open_button.clicked.connect(lambda: self.open_sandbox())
        scope_row.addWidget(self.sandbox_open_button)
        self.sandbox_refresh_button = QPushButton(tr('刷新应用'))
        self.sandbox_refresh_button.clicked.connect(lambda: self._load_sandbox_apps(force=True))
        scope_row.addWidget(self.sandbox_refresh_button)
        self.scope_button = QPushButton(tr('返回设备文件'))
        self.scope_button.clicked.connect(self.toggle_scope)
        scope_row.addWidget(self.scope_button)
        layout.addLayout(scope_row)
        toolbar = QHBoxLayout()
        self.sync_button = QPushButton(tr('同步'))
        self.sync_button.setToolTip(tr('刷新当前目录与已加载子目录，保留展开状态'))
        self.sync_button.clicked.connect(self.refresh)
        toolbar.addWidget(self.sync_button)
        self.new_button = QPushButton(tr('新建'))
        new_menu = QMenu(self.new_button)
        for title, directory in [('文件…', False), ('目录…', True)]:
            new_menu.addAction(title).triggered.connect(lambda _=False, directory=directory: self._new(directory))
        self.new_button.setMenu(new_menu)
        toolbar.addWidget(self.new_button)
        self.upload_button = QPushButton(tr('上传…'))
        self.upload_button.clicked.connect(self.upload)
        toolbar.addWidget(self.upload_button)
        self.save_button = QPushButton(tr('保存为…'))
        self.save_button.clicked.connect(self.download)
        toolbar.addWidget(self.save_button)
        toolbar.addStretch()
        layout.addLayout(toolbar)
        self.tree = DeviceFileTree()
        self.tree.directory_requested.connect(self.reload_directory)
        self.tree.itemDoubleClicked.connect(self.open_entry)
        self.tree.customContextMenuRequested.connect(self._context_menu)
        self.tree.itemSelectionChanged.connect(self._update_file_actions)
        layout.addWidget(self.tree, 1)
        self.upload_progress = DeviceUploadProgress(self)
        layout.addWidget(self.upload_progress)
        self.status = QLabel(tr('选择设备后浏览目录；展开箭头逐层加载，右键查看文件操作。'))
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.sandbox_input.textChanged.connect(self._update_file_actions)
        self._update_file_actions()

    def _update_file_actions(self):
        usable = bool(self.device and self.device.state == 'device' and not self.busy and not self._closed)
        directory = self.directory()
        writable = usable and directory is not None and not directory.virtual and not directory.read_only
        self.new_button.setEnabled(writable)
        upload_reason = self.upload_block_reason(directory)
        self.upload_button.setEnabled(not upload_reason)
        importing = bool(self.device and self.device.platform == 'harmony' and not self.bundle
                         and directory and directory.path == PHOTO_IMPORT_ROOT)
        self.upload_button.setToolTip(upload_reason or ('导入图片或视频到相册；同名文件覆盖前确认' if importing
                                                       else '上传本机文件到所选目录；同名文件覆盖前确认'))
        selected = self.tree.selected_entries()
        self.save_button.setEnabled(usable and bool(selected) and all(not e.virtual and e.kind != 'link' for e in selected))
        self.sync_button.setEnabled(usable)
        sandbox_usable = usable and self.device.platform == 'harmony'
        self.sandbox_input.setEnabled(sandbox_usable)
        self.sandbox_open_button.setEnabled(sandbox_usable and bool(self.sandbox_input.text().strip()))
        self.sandbox_refresh_button.setEnabled(sandbox_usable and not self._sandbox_loading)
        self.scope_button.setEnabled(sandbox_usable)
        self.scope_button.setVisible(bool(self.bundle))

    def upload_block_reason(self, directory):
        if self._closed or not self.device or self.device.state != 'device':
            return '请先连接并选择在线设备'
        if self.busy:
            return '文件操作进行中，请稍后再上传'
        if directory is None or directory.kind != 'directory':
            return '请选择上传目标目录'
        if directory.read_only:
            return '媒体目录只读；导入图片或视频请打开：' + PHOTO_IMPORT_ROOT
        if (self.device.platform == 'harmony' and not self.bundle
                and is_photo_import_path(directory.path) and directory.path != PHOTO_IMPORT_ROOT):
            return '请从相册导入入口上传图片或视频：' + PHOTO_IMPORT_ROOT
        # A navigation node means enumeration was denied, not that writing was.
        return ''

    def context(self):
        return (self.device.key if self.device else '', self.workspace, self._generation)

    def set_workspace(self, path):
        path = str(path or '')
        if self.workspace != path:
            self.workspace = path
            self._invalidate_sandbox_apps()
            self._reset()
            self.actions.close_previews()

    def _reset(self):
        self._generation += 1
        self.upload_progress.reset()
        self.busy = False
        self.tree.clear()
        self._select_path = None
        self._update_file_actions()

    def set_device(self, device):
        previous_device = self.device
        previous = self.device.key if self.device else ''
        self.device = device
        if previous == (device.key if device else ''):
            if previous_device and device and previous_device.state != device.state:
                self._invalidate_sandbox_apps()
                self._reset()
                self.status.setText(tr('设备已重新连接，可继续浏览目录') if device.state == 'device' else
                                    tr('设备已断开或未授权，请重新连接'))
            self._update_file_actions()
            return
        if self.bundle:
            self.bundle = ''
            self.files = DeviceFiles(self._service)
        self._invalidate_sandbox_apps(clear_input=True)
        self._reset()
        default = '/sdcard' if device and device.platform == 'android' else '/data/local/tmp'
        history = self.locations.read(device)['history'] if device else []
        self.path.setText(self._paths.get((device.key, ''), history[0] if history else default) if device else '')
        self.status.setText(tr('展开目录逐层加载；右键查看操作') if device else tr('请先选择设备'))

    def toggle_scope(self):
        if self.bundle:
            self._set_bundle('')
        else:
            self.open_sandbox()

    def open_sandbox(self, bundle=None, path='/data/storage/el2/base'):
        if (not self.device or self.device.platform != 'harmony' or self.device.state != 'device'
                or self.busy or self._closed):
            return
        selected = bundle if isinstance(bundle, str) else self.sandbox_input.text()
        selected = selected.strip()
        self.sandbox_input.dismiss_choices()
        if not selected:
            self.status.setText(tr('请先在应用沙箱输入框中选择应用或填写完整包名。'))
            return
        self._sandbox_pending = (selected, path)
        # Revalidate the device's debug allowlist before every sandbox switch.
        self._load_sandbox_apps(force=True)

    def _sandbox_context(self):
        return (self.device.key if self.device else '', self.workspace, self._sandbox_generation)

    def _invalidate_sandbox_apps(self, clear_input=False):
        self._sandbox_generation += 1
        self._sandbox_apps = None
        self._sandbox_loading = False
        self._sandbox_pending = None
        self.sandbox_input.dismiss_choices()
        self.sandbox_input.set_applications([])
        if clear_input:
            self.sandbox_input.clear()

    def _load_sandbox_apps(self, force=False):
        device, files = self.device, self.files
        if (not device or device.platform != 'harmony' or device.state != 'device'
                or self.busy or self._closed or self._sandbox_loading):
            return
        if self._sandbox_apps is not None and not force:
            self.sandbox_input.show_choices()
            return
        self._sandbox_loading = True
        self._update_file_actions()
        self.status.setText(tr('正在查询设备可调试应用…'))

        def loaded(apps):
            self._sandbox_loading = False
            self._sandbox_apps = apps
            self.sandbox_input.set_applications(apps)
            self._update_file_actions()
            pending, self._sandbox_pending = self._sandbox_pending, None
            if not apps:
                self.status.setText(tr('设备没有可调试应用，请安装 debug 构建后再试。'))
                return
            if pending:
                selected, path = pending
                if self.busy:
                    self.status.setText(tr('文件操作进行中，请稍后再打开沙箱。'))
                    return
                if selected not in apps:
                    self.status.setText('该应用不是可调试应用，设备不允许访问其私有沙箱：' + selected)
                    return
                self._set_bundle(selected, path)
                return
            self.status.setText(f'已找到 {len(apps)} 个调试应用；输入包名过滤，回车或点击“打开沙箱”。')
            self.sandbox_input.show_choices()

        def failed(_error):
            self._sandbox_loading = False
            self._sandbox_pending = None
            self._update_file_actions()

        # App suggestions belong to the device, so directory navigation cannot
        # invalidate a lookup or leave its input stuck in a loading state.
        self._run(lambda: files.debug_apps(device), loaded, failed, scope=self._sandbox_context)

    def _set_bundle(self, bundle, path=None):
        if not self.device:
            return
        self._sandbox_pending = None
        self.actions.close_previews()
        self._reset()
        self.bundle = bundle
        self.files = DeviceFiles(self._service, bundle)
        if bundle:
            self.sandbox_input.setText(bundle)
        self._update_file_actions()
        default = '/data/storage/el2/base' if bundle else '/data/local/tmp'
        history = self.locations.read(self.device, bundle)['history']
        target = path or self._paths.get((self.device.key, bundle), history[0] if history else default)
        self.navigate(target)

    def _run(self, function, callback, failure=None, scope=None):
        current_context = scope or self.context
        context = current_context()
        def execute():
            try:
                return dict(value=function())
            except Exception as exc:
                return dict(error=str(exc))
        def apply(result):
            if self._closed or context != current_context():
                # Owned temp downloads dispose themselves even when a view changed.
                value = result.get('value')
                if isinstance(value, dict) and 'temporary' in value:
                    value['temporary'].cleanup()
                return
            if 'error' in result:
                self.status.setText(result['error'])
                if failure:
                    failure(result['error'])
            else:
                try:
                    callback(result['value'])
                except Exception as exc:
                    self.status.setText(str(exc))
        self.submit(execute, apply)

    def operate(self, function, callback, message='正在执行文件操作…', failure=None):
        if not self.device or self.busy or self._closed:
            return
        self.busy = True
        self._update_file_actions()
        self.status.setText(message)
        def done(value):
            self.busy = False
            self._update_file_actions()
            callback(value)
        def failed(_error):
            self.busy = False
            self._update_file_actions()
            if failure:
                failure(_error)
        self._run(function, done, failed)

    def ensure_loaded(self):
        if self.device and not self.tree.root_path:
            self.navigate()

    def navigate(self, path=None, select=None):
        if not self.device or self._closed:
            return
        try:
            path = remote_path(path if isinstance(path, str) else self.path.text())
        except ValueError as exc:
            self.status.setText(str(exc))
            return
        if path == self.tree.root_path:
            self.reload_directory(path, select=select, recursive=True)
            return
        self._generation += 1
        self.upload_progress.reset()
        self.busy = False
        self.path.setText(path)
        self._select_path = select
        self._paths[(self.device.key, self.bundle)] = path
        self.tree.set_root(path)

    def reload_directory(self, path, select=None, recursive=False, quiet=False):
        if not self.device or self._closed or path not in self.tree.nodes:
            return
        token = self.tree.begin_load(path)
        if token is None:
            return
        device, files, bundle = self.device, self.files, self.bundle
        descendants = [p for p, state in self.tree.states.items()
                       if state in ('loaded', 'error') and p != path and p.startswith(path.rstrip('/') + '/')]
        if not quiet:
            self.status.setText('正在读取：' + path)
        def apply(result):
            if not self.tree.apply_listing(path, token, result):
                return
            self._update_file_actions()
            if path == self.tree.root_path:
                self.locations.visit(device, path, bundle)
            selected_path = select or self._select_path
            if selected_path in self.tree.nodes:
                item = self.tree.nodes[selected_path]
                self.tree.setCurrentItem(item)
                self.tree.nodes[path].setExpanded(True)
                self.tree.scrollToItem(item)
                if selected_path == self._select_path:
                    self._select_path = None
            if not quiet:
                self.status.setText(f"{path}：{len(result['entries'])} 项" + ('；超过 500 项，已截断' if result['truncated'] else '')
                                    + ('\n' + result['notice'] if result.get('notice') else ''))
            if recursive:
                for child in descendants:
                    if child in self.tree.nodes:
                        self.reload_directory(child, quiet=True)
        def failed(error):
            self.tree.fail_load(path, token, error)
            if (not bundle and device.platform == 'harmony' and posixpath.dirname(path) in APPLICATION_BASES
                    and DeviceFiles._access_error(error)):
                self.status.setText(error + '\n应用私有目录请右键“浏览应用沙箱…”或在上方输入包名后打开沙箱；仅调试应用支持。')
        self._run(lambda: files.list(device, path), apply, failed)

    def refresh(self):
        if not self.tree.root_path:
            self.navigate()
        else:
            self.reload_directory(self.tree.root_path, recursive=True)

    def synchronize(self, entry):
        path = entry.path if entry.kind == 'directory' else posixpath.dirname(entry.path) or '/'
        self.reload_directory(path, recursive=True)

    def selected(self):
        item = self.tree.currentItem()
        return item.data(0, ENTRY) if item else None

    def directory(self):
        entry = self.selected()
        if entry and entry.kind == 'directory':
            return entry
        path = posixpath.dirname(entry.path) if entry else self.tree.root_path
        if path in self.tree.nodes:
            return self.tree.nodes[path].data(0, ENTRY)
        return DeviceFile(path, path, 'directory', None, None) if path else None

    def open_entry(self, item, _column=0):
        entry = item.data(0, ENTRY)
        if entry and entry.kind != 'directory':
            self.actions.open(entry)

    def up(self):
        if self.device:
            self.navigate(posixpath.dirname((self.tree.root_path or self.path.text()).rstrip('/')) or '/')

    def upload(self):
        entry = self.directory()
        if entry:
            self.actions.upload(entry)

    def download(self):
        self.actions.save(self.tree.selected_entries())

    def _new(self, directory=False):
        entry = self.directory()
        if entry:
            self.actions.new(entry, directory)

    def mkdir(self):
        self._new(True)

    def delete(self):
        self.actions.delete(self.tree.selected_entries())

    def _context_menu(self, point):
        item = self.tree.itemAt(point)
        if not item or not item.data(0, ENTRY):
            return
        if not item.isSelected():
            self.tree.setCurrentItem(item)
        menu = self.actions.menu(self.tree.selected_entries(), self.tree)
        menu.exec(self.tree.viewport().mapToGlobal(point))
        menu.deleteLater()

    def favorite(self, path):
        try:
            self.locations.toggle_favorite(self.device, path, self.bundle)
            self.status.setText('已更新收藏：' + path)
        except ValueError as exc:
            self.status.setText(str(exc))

    def locations_menu(self):
        menu = QMenu(self)
        if not self.device:
            return menu
        context = self.context()
        for key, label in [('favorites', '收藏'), ('history', '最近目录')]:
            menu.addSection(label)
            paths = self.locations.read(self.device, self.bundle)[key]
            if not paths:
                menu.addAction('暂无' + label).setEnabled(False)
            for path in paths:
                display = path.replace('&', '&&').replace('\n', '\\n').replace('\r', '\\r')
                item = menu.addAction(display)
                item.setProperty('menuIconKind', 'folder')
                item.setProperty('menuLiteralLabel', True)
                item.triggered.connect(lambda _=False, path=path: self._visit(path) if context == self.context() else None)
        return menu

    def _visit(self, path):
        device, files = self.device, self.files
        if not device:
            return
        def found(entry):
            if entry.kind == 'directory':
                self.navigate(entry.path)
            else:
                self.navigate(posixpath.dirname(entry.path) or '/', select=entry.path)
        self.operate(lambda: files.stat(device, path), found, message='正在打开路径…')

    def show_locations(self):
        menu = self.locations_menu()
        menu.exec(self.locations_button.mapToGlobal(self.locations_button.rect().bottomLeft()))
        menu.deleteLater()

    def shutdown(self):
        self._closed = True
        self._reset()
        self.actions.close_previews()
