"""Device-file context menus and dialogs; the panel supplies scoped asynchronous I/O."""
from ui.i18n import tr
from pathlib import Path
import posixpath

from PyQt6.QtCore import QObject, Qt
from ui.widgets.qt import QApplication, QFileDialog, QInputDialog, QMenu, QMessageBox

from core.devices.files import local_name, topmost_entries
from core.devices.file_navigation import APPLICATION_BASES
from core.devices.media_import import PHOTO_IMPORT_ROOT
from core.devices.media_files import is_media_path
from ui.components.device_file_preview import DeviceFilePreview, fetch_copy
from ui.widgets.file_menu import build_file_menu
from utils.system_file_open import open_local_file


class DeviceFileActions(QObject):
    def __init__(self, panel):
        super().__init__(panel)
        self.panel = panel
        self.previews = []

    def menu(self, entries, parent=None):
        panel = self.panel
        if not entries or not panel.device:
            return QMenu(parent or panel)
        context = panel.context()
        def guarded(callback, enabled=True):
            if not enabled or panel.busy:
                return None
            return lambda: callback() if context == panel.context() and not panel.busy else None

        regular = all(entry.kind != 'link' for entry in entries)
        actual = not any(entry.virtual for entry in entries)
        writable = actual and all(not entry.read_only for entry in entries)
        can_delete = writable and all(entry.path != '/' for entry in entries)
        single = entries[0] if len(entries) == 1 else None
        is_dir = all(entry.kind == 'directory' for entry in entries)
        base = panel.tree.root_path or panel.path.text() or '/'
        menu = build_file_menu(parent=parent or panel, is_dir=is_dir,
            previewable=bool(single and posixpath.splitext(single.path)[1].lower() == '.md'), callbacks={
                'reload': guarded(lambda: panel.synchronize(single) if single else panel.refresh()),
                'set_base': guarded(lambda: panel.navigate(single.path), bool(single)),
                'up': guarded(panel.up, base != '/'),
                'root': guarded(lambda: panel.navigate('/'), base != '/'),
                'new_file': guarded(lambda: self.new(single), bool(single and writable)),
                'new_directory': guarded(lambda: self.new(single, True), bool(single and writable)),
                'preview': guarded(lambda: self.preview(single), bool(single and regular)),
                'open_with': guarded(lambda: self.open(single, choose_app=True), bool(single and regular)),
                'copy_path': guarded(lambda: QApplication.clipboard().setText('\n'.join(e.path for e in entries))),
                'copy_relative_path': guarded(lambda: QApplication.clipboard().setText('\n'.join(posixpath.relpath(e.path, base) for e in entries))),
                'delete': guarded(lambda: self.delete(entries), can_delete),
            })
        menu.addSeparator()
        def action(title, callback, enabled=True):
            item = menu.addAction(title)
            operation = guarded(callback, enabled)
            item.setEnabled(operation is not None)
            if operation:
                item.triggered.connect(lambda _=False: operation())
            return item
        if len(entries) == 1:
            entry = entries[0]
            if entry.kind == 'directory':
                reason = panel.upload_block_reason(entry)
                upload = action('上传…', lambda: self.upload(entry), not reason)
                upload.setToolTip(reason or ('导入图片或视频到相册；同名文件覆盖前确认' if entry.path == PHOTO_IMPORT_ROOT
                                            else '上传本机文件到此目录；同名文件覆盖前确认'))
            else:
                opened = action('打开', lambda: self.open(entry), regular)
                opened.setToolTip(tr('下载本地副本后，使用系统按后缀名关联的应用打开'))
                if posixpath.splitext(entry.path)[1].lower() != '.md':
                    action('内部预览', lambda: self.preview(entry), regular)
        action('保存为…', lambda: self.save(entries), regular and actual)
        if len(entries) == 1:
            entry = entries[0]
            menu.addSeparator()
            favorite = entry.path in panel.locations.read(panel.device, panel.bundle)['favorites']
            action('取消收藏' if favorite else '收藏', lambda: panel.favorite(entry.path))
            if panel.device.platform == 'harmony' and not panel.bundle and is_media_path(entry.path):
                action('打开相册导入入口', lambda: panel.navigate(PHOTO_IMPORT_ROOT))
            if (panel.device.platform == 'harmony' and not panel.bundle and entry.kind == 'directory'
                    and posixpath.dirname(entry.path) in APPLICATION_BASES):
                action('浏览应用沙箱…', lambda: panel.open_sandbox(entry.name,
                    '/data/storage/' + entry.path.split('/')[3] + '/' + entry.path.split('/')[5]))
        return menu

    def _confirm(self, title, message):
        dialog = QMessageBox(QMessageBox.Icon.Question, title, message,
                             QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, self.panel)
        dialog.setTextFormat(Qt.TextFormat.PlainText)
        dialog.setDefaultButton(QMessageBox.StandardButton.No)
        try:
            return dialog.exec() == QMessageBox.StandardButton.Yes
        finally:
            dialog.deleteLater()

    def new(self, entry, directory=False):
        panel = self.panel
        if panel.busy or not panel.device or entry.kind != 'directory':
            return
        if entry.virtual or entry.read_only:
            panel.status.setText(tr('导航目录或只读目录不能新建文件，请选择可写目录'))
            return
        context, device = panel.context(), panel.device
        title = '新建设备目录' if directory else '新建设备文件'
        name, ok = QInputDialog.getText(panel, title, tr('名称（单层，不覆盖已有文件）'))
        if not ok or not name or context != panel.context():
            return
        operation = panel.files.mkdir if directory else panel.files.new_file
        panel.operate(lambda: operation(device, entry.path, name),
                      lambda path: panel.reload_directory(entry.path, select=path))

    def upload(self, entry):
        panel = self.panel
        reason = panel.upload_block_reason(entry)
        if reason:
            panel.status.setText(reason)
            return
        context, device, files = panel.context(), panel.device, panel.files
        importing = device.platform == 'harmony' and not panel.bundle and entry.path == PHOTO_IMPORT_ROOT
        source, _ = QFileDialog.getOpenFileName(panel,
            tr('导入图片或视频到设备相册') if importing else '上传文件到 ' + entry.path, panel.workspace)
        if not source or context != panel.context():
            return
        target = posixpath.join(entry.path, Path(source).name)
        def send(overwrite=False):
            if context != panel.context():
                return
            progress = panel.upload_progress.start(source)
            def transfer():
                try:
                    return dict(path=files.upload(device, source, entry.path, overwrite, progress=progress))
                except FileExistsError:
                    if overwrite:
                        raise
                    return dict(exists=True)
            def done(result):
                if result.get('exists'):
                    panel.upload_progress.reset()
                    if self._confirm('覆盖设备文件', '设备中已存在该名称，是否覆盖？\n' + target):
                        send(overwrite=True)
                    else:
                        panel.status.setText('已取消覆盖：' + target)
                    return
                panel.upload_progress.finish(True)
                panel.status.setText(('已导入相册：' if importing else '已上传：') + result['path'])
                if entry.virtual:
                    panel.status.setText(panel.status.text() + '\n父目录仅提供导航，无法列出新文件；请使用完整路径访问。')
                else:
                    panel.reload_directory(entry.path, select=result['path'], quiet=True)
            panel.operate(transfer, done, message='正在上传：' + target,
                failure=lambda _error: panel.upload_progress.finish(False))
        # Let the transfer enforce no-clobber. Listing permission (or a truncated
        # listing) must not decide whether a directory accepts uploads.
        send()

    def open(self, entry, *, choose_app=False):
        panel, device, files = self.panel, self.panel.device, self.panel.files
        if not device or panel.busy:
            return
        context = panel.context()
        def opened(copy):
            try:
                accepted = (open_local_file(copy['path'], choose_app=True) if choose_app
                            else open_local_file(copy['path']))
                if not accepted:
                    copy['temporary'].cleanup()
                    if context == panel.context():
                        panel.status.setText('已取消选择应用：' + entry.path)
                    return
            except Exception:
                copy['temporary'].cleanup()
                if context == panel.context():
                    raise
                return
            if context == panel.context():
                panel.status.setText(('已交给所选应用打开：' if choose_app else '已交给系统应用打开：')
                                    + entry.path + '\n本地副本：' + str(copy['path'])
                                    + '\n本地修改后可上传回设备。')
        message = '正在下载并选择打开应用…' if choose_app else '正在下载并使用系统应用打开…'
        panel.operate(lambda: fetch_copy(files, device, entry, external=True), opened, message=message)

    def preview(self, entry):
        panel, device = self.panel, self.panel.device
        files, scope = panel.files, panel.bundle
        if not device or panel.busy:
            return
        def opened(copy):
            try:
                dialog = DeviceFilePreview(copy, device, entry, panel, scope=scope)
            except Exception:
                copy['temporary'].cleanup()
                raise
            self.previews.append(dialog)
            dialog.destroyed.connect(lambda: self.previews.remove(dialog) if dialog in self.previews else None)
            dialog.show()
            panel.status.setText('已打开本地副本：' + entry.path)
        panel.operate(lambda: fetch_copy(files, device, entry), opened, message='正在下载并预览…')

    def save(self, entries):
        panel, device = self.panel, self.panel.device
        files = panel.files
        if not device or panel.busy or not entries:
            return
        if any(e.virtual for e in entries):
            panel.status.setText(tr('导航目录不能直接保存，请选择实际可访问的子目录'))
            return
        context, entries = panel.context(), topmost_entries(entries)
        if len(entries) == 1 and entries[0].kind == 'file':
            entry = entries[0]
            destination, _ = QFileDialog.getSaveFileName(panel, tr('保存设备文件'),
                str(Path(panel.workspace or str(Path.home())) / local_name(entry.name)))
            if destination and context == panel.context():
                panel.operate(lambda: files.download(device, entry.path, destination),
                              lambda path: panel.status.setText('已保存：' + path), message='正在保存…')
            return
        directory = QFileDialog.getExistingDirectory(panel, tr('选择保存位置（目录保留原层级）'), panel.workspace)
        if not directory or context != panel.context():
            return
        existing = [str(Path(directory) / local_name(e.name)) for e in entries if (Path(directory) / local_name(e.name)).exists()]
        if existing and not self._confirm('保存设备文件', '已有同名文件将覆盖；同名目录不会合并，将报告失败。\n' + '\n'.join(existing[:10])):
            return
        if context == panel.context():
            panel.operate(lambda: files.save_entries(device, entries, directory), self._saved, message='正在保存所选内容…')

    def _saved(self, result):
        text = f"已保存 {len(result['saved'])} 项"
        if result['errors']:
            text += f"；失败 {len(result['errors'])} 项：\n" + '\n'.join(e['path'] + '：' + e['error'] for e in result['errors'][:10])
        elif result['saved']:
            text += '\n' + '\n'.join(result['saved'])
        self.panel.status.setText(text)

    def delete(self, entries):
        panel, device = self.panel, self.panel.device
        files = panel.files
        if not device or panel.busy or not entries:
            return
        if any(e.virtual for e in entries):
            panel.status.setText(tr('导航目录不能删除'))
            return
        if any(e.read_only for e in entries):
            panel.status.setText(tr('媒体服务只读，不能删除'))
            return
        context, entries = panel.context(), topmost_entries(entries)
        if any(e.path == '/' for e in entries):
            panel.status.setText(tr('不能删除设备根目录'))
            return
        message = f'删除设备上的 {len(entries)} 项？目录包含全部子项。\n' + '\n'.join(e.path for e in entries[:12])
        if not self._confirm('删除设备文件', message) or context != panel.context():
            return
        def remove():
            deleted, errors = [], []
            for entry in entries:
                try:
                    deleted.append(files.delete(device, entry))
                except Exception as exc:
                    errors.append(dict(path=entry.path, error=str(exc)))
            return dict(deleted=deleted, errors=errors)
        def done(result):
            removed_root = next((p for p in result['deleted'] if panel.tree.root_path == p or panel.tree.root_path.startswith(p.rstrip('/') + '/')), None)
            if removed_root:
                panel.navigate(posixpath.dirname(removed_root) or '/')
            else:
                for path in dict.fromkeys(posixpath.dirname(p) or '/' for p in result['deleted']):
                    panel.reload_directory(path, quiet=True)
            panel.status.setText(f"已删除 {len(result['deleted'])} 项" + ('\n' + '\n'.join(e['path'] + '：' + e['error'] for e in result['errors'][:10]) if result['errors'] else ''))
        panel.operate(remove, done, message='正在删除…')

    def close_previews(self):
        for dialog in tuple(self.previews):
            dialog.close()
