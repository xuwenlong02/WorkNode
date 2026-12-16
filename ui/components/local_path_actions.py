"""Filesystem operations shared across local-file surfaces; no view ownership."""
from ui.i18n import tr
import os
from pathlib import Path
import shutil
import subprocess

from PyQt6.QtCore import QObject, QMimeData, QUrl, pyqtSignal
from ui.widgets.qt import QApplication, QInputDialog, QMessageBox

_MIME = 'application/x-worknode-file-operation'


class LocalPathActions(QObject):
    changed = pyqtSignal(str)
    renamed = pyqtSignal(str, str)
    deleted = pyqtSignal(str)

    def __init__(self, parent, *, root_path=lambda: ''):
        super().__init__(parent)
        self.root_path = root_path

    @property
    def clipboard(self):
        mime = QApplication.clipboard().mimeData()
        if mime and mime.hasUrls():
            local = [url.toLocalFile() for url in mime.urls() if url.isLocalFile()]
            if local:
                operation = bytes(mime.data(_MIME)).decode('ascii', errors='ignore')
                return dict(path=os.path.normpath(local[0]), operation='cut' if operation == 'cut' else 'copy')
        return None

    @clipboard.setter
    def clipboard(self, value):
        if not value:
            QApplication.clipboard().clear()
            return
        mime = QMimeData()
        mime.setUrls([QUrl.fromLocalFile(os.path.abspath(value['path']))])
        mime.setData(_MIME, value['operation'].encode('ascii'))
        QApplication.clipboard().setMimeData(mime)

    def _error(self, title, error):
        QMessageBox.critical(self.parent(), title, str(error))

    @staticmethod
    def _child(directory, name):
        forbidden = '/\\\x00' + (':*?"<>|' if os.name == 'nt' else '')
        if name in ('.', '..') or not name or any(char in name for char in forbidden) or Path(name).is_absolute():
            raise ValueError('请输入名称，不能包含路径或上级目录')
        parent = Path(directory).resolve()
        target = parent / name
        if target.parent != parent:
            raise ValueError('目标必须位于选中的目录中')
        return target

    def _create(self, directory, folder=False):
        title = '新建文件夹' if folder else '新建文件'
        name, ok = QInputDialog.getText(self.parent(), title, tr('请输入名称：'))
        if not ok or not name:
            return
        try:
            target = self._child(directory, name)
            if folder:
                target.mkdir()
            else:
                target.touch(exist_ok=False)
            self.changed.emit(str(target))
        except (OSError, ValueError) as error:
            self._error(title + '失败', error)

    def _create_new_file(self, directory):
        self._create(directory)

    def _create_new_folder(self, directory):
        self._create(directory, True)

    def _open_with(self, path):
        from utils.system_file_open import open_local_file
        try:
            open_local_file(path, choose_app=True)
        except OSError as error:
            self._error('打开文件失败', error)

    def _open_in_explorer(self, path):
        try:
            if os.name == 'nt':
                if os.path.isfile(path):
                    subprocess.Popen(['explorer', '/select,', os.path.normpath(path)])
                else:
                    os.startfile(os.path.normpath(path))
            else:
                from PyQt6.QtGui import QDesktopServices
                QDesktopServices.openUrl(QUrl.fromLocalFile(str(Path(path) if Path(path).is_dir() else Path(path).parent)))
        except OSError as error:
            self._error('打开资源管理器失败', error)

    def _cut_item(self, path):
        self.clipboard = dict(operation='cut', path=path)

    def _copy_item(self, path):
        self.clipboard = dict(operation='copy', path=path)

    def _paste_item(self, directory):
        item = self.clipboard
        if not item:
            return
        try:
            source = Path(item['path']).absolute()
            resolved_source = source.resolve(strict=True)
            parent = Path(directory).resolve(strict=True)
            if not parent.is_dir() or (source.is_dir() and parent.is_relative_to(resolved_source)):
                raise ValueError('不能将目录粘贴到自身或其子目录中')
            target = self._child(parent, source.name)
            counter = 1
            while target.exists() or target.is_symlink():
                target = self._child(parent, f'{source.stem}_{counter}{source.suffix}')
                counter += 1
            if item['operation'] == 'cut':
                shutil.move(str(source), str(target))
                self.clipboard = None
                self.renamed.emit(str(source), str(target))
            elif source.is_dir():
                shutil.copytree(source, target)
            else:
                shutil.copy2(source, target)
            self.changed.emit(str(target))
        except (OSError, ValueError, shutil.Error) as error:
            self._error('粘贴失败', error)

    def _copy_path(self, path):
        QApplication.clipboard().setText(os.path.abspath(path))

    def _copy_relative_path(self, path):
        try:
            value = os.path.relpath(path, self.root_path()) if self.root_path() else path
        except ValueError:
            value = path
        QApplication.clipboard().setText(value)

    def _rename_item(self, path):
        name, ok = QInputDialog.getText(self.parent(), tr('重命名'), tr('新名称:'), text=os.path.basename(path))
        if not ok or not name or name == os.path.basename(path):
            return
        try:
            target = self._child(Path(path).parent, name)
            if target.exists() or target.is_symlink():
                raise FileExistsError('目标已存在：' + str(target))
            os.rename(path, target)
            self.renamed.emit(str(path), str(target))
        except (OSError, ValueError) as error:
            self._error('重命名失败', error)

    def _delete_item(self, path):
        reply = QMessageBox.question(self.parent(), tr('确认删除'),
            f'确定要删除 {os.path.basename(path)} 吗？\n此操作不可撤销！',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No)
        if reply != QMessageBox.StandardButton.Yes:
            return
        try:
            target = Path(path).absolute()
            junction = getattr(os.path, 'isjunction', lambda _: False)(target)
            if target.is_symlink() or not target.is_dir() or junction:
                target.rmdir() if junction else target.unlink()
            else:
                shutil.rmtree(target)
            self.deleted.emit(str(path))
        except OSError as error:
            self._error('删除失败', error)
