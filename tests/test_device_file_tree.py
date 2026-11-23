"""Lazy file UI with queued workers, no WebEngine and no physical device changes."""
import os
import gc
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from pathlib import Path
import tempfile
import unittest
from unittest.mock import ANY, Mock, patch

from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QPlainTextEdit
from PyQt6 import sip

from core.devices import DeviceRef
from core.devices.files import DeviceFile, DeviceFiles, local_name, topmost_entries
from core.devices.media_import import PHOTO_IMPORT_ROOT
from ui.components.device_file_locations import DeviceFileLocations
from ui.components.device_file_preview import fetch_copy, DeviceFilePreview
from ui.components.device_files_panel import DeviceFilesPanel


def entry(path, kind='file', size=12):
    return DeviceFile(path.rsplit('/', 1)[-1] or '/', path, kind, size, 1700000000, 'drwxr-xr-x' if kind == 'directory' else '-rw-r--r--')


class MemorySettings:
    def __init__(self):
        self.values = {}

    def value(self, key, fallback=''):
        return self.values.get(key, fallback)

    def setValue(self, key, value):
        self.values[key] = value


class DeviceFileTreeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.jobs = []
        self.store = DeviceFileLocations(MemorySettings())
        self.panel = DeviceFilesPanel(Mock(), lambda fn, done: self.jobs.append((fn, done)), locations=self.store)
        self.addCleanup(self.panel.deleteLater)
        self.addCleanup(self.panel.shutdown)
        self.panel.files = Mock(spec=DeviceFiles)
        self.device = DeviceRef('harmony', 'tree-test')
        self.base = '/data/local/tmp'
        self.folder = self.base + '/folder'
        self.text = self.base + '/note.txt'
        self.data = {self.base: [entry(self.folder, 'directory'), entry(self.text)],
                     self.folder: [entry(self.folder + '/child.txt')]}
        self.panel.files.list.side_effect = lambda device, path, **_: dict(path=path, entries=self.data[path], truncated=False)
        self.panel.set_device(self.device)
        self.panel.path.setText(self.base)

    def complete(self, index=0):
        fn, done = self.jobs.pop(index)
        done(fn())

    def load(self):
        self.panel.ensure_loaded()
        self.complete()

    def menu_titles(self, entries):
        menu = self.panel.actions.menu(entries)
        self.addCleanup(menu.deleteLater)
        return [a.text() for a in menu.actions() if not a.isSeparator()]

    def test_expansion_fetches_one_level_once_and_never_preloads_descendants(self):
        self.panel.ensure_loaded()
        self.assertEqual(len(self.jobs), 1)
        self.panel.files.list.assert_not_called()
        self.complete()
        self.assertEqual(set(self.panel.tree.nodes), {self.base, self.folder, self.text})
        folder = self.panel.tree.nodes[self.folder]
        self.assertEqual(folder.child(0).text(0), '展开加载…')
        folder.setExpanded(True)
        folder.setExpanded(False)
        folder.setExpanded(True)
        self.assertEqual(len(self.jobs), 1)
        self.complete()
        self.assertEqual(folder.child(0).text(0), 'child.txt')
        folder.setExpanded(False)
        folder.setExpanded(True)
        self.panel.ensure_loaded()
        self.assertEqual(len(self.jobs), 0)
        self.assertEqual(self.panel.files.list.call_count, 2)

    def test_sync_preserves_expansion_selection_and_updates_only_loaded_directories(self):
        unloaded = self.base + '/unloaded'
        self.data[self.base].append(entry(unloaded, 'directory'))
        self.load()
        folder = self.panel.tree.nodes[self.folder]
        folder.setExpanded(True)
        self.complete()
        child = self.panel.tree.nodes[self.folder + '/child.txt']
        self.panel.tree.setCurrentItem(child)
        self.data[self.folder].append(entry(self.folder + '/new.txt'))
        self.panel.refresh()
        self.complete()
        self.assertEqual(len(self.jobs), 1)
        self.complete()
        self.assertIs(self.panel.tree.nodes[self.folder], folder)
        self.assertTrue(folder.isExpanded())
        self.assertTrue(child.isSelected())
        self.assertIs(self.panel.tree.currentItem(), child)
        self.assertIn(self.folder + '/new.txt', self.panel.tree.nodes)
        self.assertFalse(any(call.args[1] == unloaded for call in self.panel.files.list.call_args_list))

    def test_failed_listing_is_retryable_and_does_not_erase_loaded_children(self):
        self.load()
        self.panel.tree.nodes[self.folder].setExpanded(True)
        self.complete()
        child = self.panel.tree.nodes[self.folder + '/child.txt']
        self.panel.files.list.side_effect = PermissionError('没有权限')
        self.panel.reload_directory(self.folder)
        self.complete()
        self.assertIn('没有权限', self.panel.status.text())
        self.assertIs(self.panel.tree.nodes[self.folder + '/child.txt'], child)
        self.panel.files.list.side_effect = lambda device, path: dict(path=path, entries=self.data[path], truncated=False)
        folder = self.panel.tree.nodes[self.folder]
        folder.setExpanded(False)
        folder.setExpanded(True)
        self.complete()
        self.assertIs(self.panel.tree.nodes[self.folder + '/child.txt'], child)

    def test_late_results_for_removed_nodes_devices_and_workspaces_are_ignored(self):
        self.load()
        folder = self.panel.tree.nodes[self.folder]
        folder.setExpanded(True)
        self.data[self.base] = [entry(self.text)]
        self.panel.refresh()
        self.complete(index=1)
        self.complete()
        self.assertNotIn(self.folder, self.panel.tree.nodes)
        self.panel.refresh()
        self.panel.set_device(DeviceRef('android', 'other'))
        self.complete()
        self.assertEqual(self.panel.tree.nodes, {})
        self.panel.path.setText(self.base)
        self.panel.ensure_loaded()
        self.panel.set_workspace('project-B')
        self.complete()
        self.assertEqual(self.panel.tree.nodes, {})

    def test_context_menus_share_local_layout_and_keep_device_operations(self):
        from ui.components.local_path_menu import build_path_menu
        folder, file = entry(self.folder, 'directory'), entry(self.text)
        for item, extras in ((folder, ['上传…', '保存为…', '收藏']), (file, ['打开', '内部预览', '保存为…', '收藏'])):
            reference = build_path_menu(Mock(), item.path, parent=self.panel, is_dir=item.kind == 'directory')
            self.addCleanup(reference.deleteLater)
            expected = [a.text() for a in reference.actions() if not a.isSeparator()]
            self.assertEqual(self.menu_titles([item]), expected + extras)
        multi = self.panel.actions.menu([folder, file])
        self.addCleanup(multi.deleteLater)
        next(a for a in multi.actions() if a.objectName() == 'copy_path').trigger()
        self.assertEqual(self.app.clipboard().text(), folder.path + '\n' + file.path)
        self.assertFalse(next(a for a in multi.actions() if a.objectName() == 'rename').isEnabled())
        self.panel.favorite(self.text)
        self.assertEqual(self.menu_titles([file])[-1], '取消收藏')
        menu = self.panel.actions.menu([entry('/', 'directory')])
        self.addCleanup(menu.deleteLater)
        self.assertFalse(next(a for a in menu.actions() if a.objectName() == 'delete').isEnabled())

    def test_navigation_rows_allow_upload_without_enabling_destructive_actions(self):
        self.panel.files.list.return_value = None
        self.panel.files.list.side_effect = lambda device, path, **_: dict(path=path,
            entries=[DeviceFile('local', self.base + '/local', 'directory', None, None, virtual=True)],
            truncated=False, navigation=True, notice='该层仅提供导航，子目录按实际权限读取')
        self.load()
        root = self.panel.tree.nodes[self.base]
        self.assertTrue(root.data(0, Qt.ItemDataRole.UserRole).virtual)
        self.assertEqual(root.text(1), '导航入口')
        self.assertFalse(self.panel.new_button.isEnabled())
        self.assertTrue(self.panel.upload_button.isEnabled())
        self.assertFalse(self.panel.save_button.isEnabled())
        self.assertIn('仅提供导航', self.panel.status.text())
        menu = self.panel.actions.menu([root.data(0, Qt.ItemDataRole.UserRole)])
        self.addCleanup(menu.deleteLater)
        enabled = [a.text() for a in menu.actions() if a.isEnabled() and not a.isSeparator()]
        self.assertIn('上传…', enabled)
        for name in ('new_file', 'new_directory', 'delete', 'cut', 'paste', 'rename'):
            self.assertFalse(next(a for a in menu.actions() if a.objectName() == name).isEnabled())
        upload = next(a for a in menu.actions() if a.text() == '上传…')
        self.panel.files.list.reset_mock()
        self.panel.files.upload.return_value = self.base + '/new.txt'
        with patch('ui.components.device_file_actions.QFileDialog.getOpenFileName', return_value=('C:/source/new.txt', '')):
            upload.trigger()
        self.assertEqual(len(self.jobs), 1)
        self.complete()
        self.panel.files.upload.assert_called_once_with(self.device, 'C:/source/new.txt', self.base, False, progress=ANY)
        self.panel.files.list.assert_not_called()
        self.assertIn('已上传', self.panel.status.text())
        self.assertIn('仅提供导航', self.panel.status.text())
        with patch('ui.components.device_file_actions.QInputDialog.getText') as dialog:
            self.panel._new()
        dialog.assert_not_called()
        self.assertIn('导航目录', self.panel.status.text())

    def test_menu_operation_is_invalidated_after_device_switch(self):
        menu = self.panel.actions.menu([entry(self.folder, 'directory')])
        self.addCleanup(menu.deleteLater)
        action = next(a for a in menu.actions() if a.objectName() == 'new_file')
        self.panel.set_device(DeviceRef('android', 'other'))
        with patch('ui.components.device_file_actions.QInputDialog.getText') as dialog:
            action.trigger()
        dialog.assert_not_called()

    def test_create_targets_selected_directory_and_selects_new_file_after_reload(self):
        self.load()
        folder = self.panel.tree.nodes[self.folder]
        self.panel.tree.setCurrentItem(folder)
        new_path = self.folder + '/new.txt'
        self.panel.files.new_file.return_value = new_path
        with patch('ui.components.device_file_actions.QInputDialog.getText', return_value=('new.txt', True)):
            self.panel._new()
        self.panel.files.new_file.assert_not_called()
        self.complete()
        self.data[self.folder].append(entry(new_path))
        self.complete()
        self.panel.files.new_file.assert_called_once_with(self.device, self.folder, 'new.txt')
        self.assertEqual(self.panel.selected().path, new_path)

    def test_upload_checks_actual_destination_and_explicitly_confirms_overwrite(self):
        self.load()
        self.panel.files.list.reset_mock()
        self.panel.files.upload.side_effect = [FileExistsError(self.text), FileExistsError(self.text), self.text]
        with patch('ui.components.device_file_actions.QFileDialog.getOpenFileName', return_value=('C:/source/note.txt', '')):
            self.panel.upload()
        with patch.object(self.panel.actions, '_confirm', return_value=False):
            self.complete()
        self.panel.files.upload.assert_called_once_with(self.device, 'C:/source/note.txt', self.base, False, progress=ANY)
        self.assertIn('取消覆盖', self.panel.status.text())
        with patch('ui.components.device_file_actions.QFileDialog.getOpenFileName', return_value=('C:/source/note.txt', '')):
            self.panel.upload()
        with patch.object(self.panel.actions, '_confirm', return_value=True):
            self.complete()
        self.complete()
        self.panel.files.upload.assert_called_with(self.device, 'C:/source/note.txt', self.base, True, progress=ANY)
        self.assertEqual([call.args[-1] for call in self.panel.files.upload.call_args_list], [False, False, True])
        self.panel.files.list.assert_not_called()

    def test_upload_into_unexpanded_directory_needs_no_listing_and_selects_result(self):
        self.load()
        self.panel.tree.setCurrentItem(self.panel.tree.nodes[self.folder])
        target = self.folder + '/new.txt'
        self.panel.files.upload.return_value = target
        self.panel.files.list.reset_mock()
        menu = self.panel.actions.menu([entry(self.folder, 'directory')])
        self.addCleanup(menu.deleteLater)
        upload = next(a for a in menu.actions() if a.text() == '上传…')
        self.assertTrue(upload.isEnabled())
        with patch('ui.components.device_file_actions.QFileDialog.getOpenFileName', return_value=('C:/source/new.txt', '')):
            upload.trigger()
        self.complete()
        self.panel.files.upload.assert_called_once_with(self.device, 'C:/source/new.txt', self.folder, False, progress=ANY)
        self.panel.files.list.assert_not_called()
        self.assertIn('已上传', self.panel.status.text())
        self.data[self.folder].append(entry(target))
        self.complete()
        self.assertEqual(self.panel.selected().path, target)
        self.assertIn('已上传', self.panel.status.text())

    def test_failed_upload_restores_actions_and_reports_real_device_error(self):
        self.load()
        self.panel.files.upload.side_effect = RuntimeError('设备端命令失败（1）：Permission denied')
        with patch('ui.components.device_file_actions.QFileDialog.getOpenFileName', return_value=('C:/source/new.txt', '')):
            self.panel.upload()
        self.assertTrue(self.panel.busy)
        self.assertFalse(self.panel.upload_button.isEnabled())
        self.assertIn('进行中', self.panel.upload_button.toolTip())
        with patch.object(self.panel.actions, '_confirm') as confirm:
            self.complete()
        confirm.assert_not_called()
        self.assertFalse(self.panel.busy)
        self.assertTrue(self.panel.upload_button.isEnabled())
        self.assertIn('Permission denied', self.panel.status.text())

    def test_large_upload_shows_bytes_and_percentage_and_waits_for_save_confirmation(self):
        self.load()
        callbacks = []
        size = 5 * 1024**3  # Progress values must not overflow Qt's signed int.
        def upload(device, source, directory, overwrite, *, progress):
            callbacks.append(progress)
            progress(dict(transferred=size//2, total=size, phase='sending'))
            return self.base + '/large.bin'
        self.panel.files.upload.side_effect = upload
        with patch('ui.components.device_file_actions.QFileDialog.getOpenFileName', return_value=('C:/source/large.bin', '')):
            self.panel.upload()
        widget = self.panel.upload_progress
        self.assertFalse(widget.isHidden())
        fn, done = self.jobs.pop(0)
        result = fn()
        self.assertEqual(widget.bar.value(), 500)
        self.assertIn('2.5 GiB / 5.0 GiB', widget.detail.text())
        callbacks[0](dict(transferred=size, total=size, phase='verifying'))
        self.assertEqual(widget.bar.maximum(), 0)
        self.assertIn('正在确认保存', widget.detail.text())
        self.assertTrue(self.panel.busy)
        done(result)
        self.assertEqual(widget.bar.value(), 1000)
        self.assertIn('上传完成', widget.detail.text())
        callbacks[0](dict(transferred=1, total=size, phase='sending'))
        self.assertEqual(widget.bar.value(), 1000)

    def test_upload_failure_and_device_switch_do_not_show_false_completion_or_stale_progress(self):
        self.load()
        callbacks = []
        def upload(device, source, directory, overwrite, *, progress):
            callbacks.append(progress)
            progress(dict(transferred=75, total=100, phase='sending'))
            raise RuntimeError('设备已断开')
        self.panel.files.upload.side_effect = upload
        with patch('ui.components.device_file_actions.QFileDialog.getOpenFileName', return_value=('C:/source/file.bin', '')):
            self.panel.upload()
        self.complete()
        widget = self.panel.upload_progress
        self.assertEqual(widget.bar.value(), 750)
        self.assertIn('上传失败', widget.detail.text())
        self.assertIn('设备已断开', self.panel.status.text())
        self.panel.set_device(DeviceRef('android', 'other'))
        callbacks[0](dict(transferred=100, total=100, phase='verifying'))
        self.assertTrue(widget.isHidden())
        self.assertNotIn('确认保存', widget.detail.text())

    def test_upload_does_not_retry_overwrite_after_device_or_workspace_switch(self):
        self.load()
        self.panel.files.upload.side_effect = FileExistsError(self.text)
        with patch('ui.components.device_file_actions.QFileDialog.getOpenFileName', return_value=('C:/source/note.txt', '')):
            self.panel.upload()
        def switch(*_):
            self.panel.set_workspace('other-project')
            return True
        with patch.object(self.panel.actions, '_confirm', side_effect=switch):
            self.complete()
        self.assertEqual(self.panel.files.upload.call_count, 1)
        self.assertEqual(self.jobs, [])

    def test_offline_device_upload_explains_why_it_is_disabled(self):
        self.panel.set_device(DeviceRef('harmony', 'offline-device', state='offline'))
        directory = entry(self.base, 'directory')
        menu = self.panel.actions.menu([directory])
        self.addCleanup(menu.deleteLater)
        upload = next(a for a in menu.actions() if a.text() == '上传…')
        self.assertFalse(upload.isEnabled())
        self.assertIn('在线设备', upload.toolTip())
        with patch('ui.components.device_file_actions.QFileDialog.getOpenFileName') as dialog:
            self.panel.actions.upload(directory)
        dialog.assert_not_called()

    def test_photo_ingestion_root_upload_refreshes_buckets_and_explains_import(self):
        self.data[PHOTO_IMPORT_ROOT] = [entry(PHOTO_IMPORT_ROOT + '/9', 'directory')]
        self.panel.navigate(PHOTO_IMPORT_ROOT)
        self.complete()
        assigned = PHOTO_IMPORT_ROOT + '/9/IMG_generated.png'
        self.panel.files.upload.return_value = assigned
        menu = self.panel.actions.menu([entry(PHOTO_IMPORT_ROOT, 'directory')])
        self.addCleanup(menu.deleteLater)
        upload = next(a for a in menu.actions() if a.text() == '上传…')
        self.assertTrue(upload.isEnabled())
        self.assertIn('导入图片或视频', upload.toolTip())
        with patch('ui.components.device_file_actions.QFileDialog.getOpenFileName', return_value=('C:/source/image.png', '')) as dialog:
            upload.trigger()
        self.assertIn('导入图片或视频', dialog.call_args.args[1])
        self.complete()
        self.panel.files.upload.assert_called_once_with(self.device, 'C:/source/image.png', PHOTO_IMPORT_ROOT, False, progress=ANY)
        self.assertIn('已导入相册', self.panel.status.text())
        self.assertIn(assigned, self.panel.status.text())
        self.complete()
        self.assertIn('已导入相册', self.panel.status.text())
        child_menu = self.panel.actions.menu([entry(PHOTO_IMPORT_ROOT + '/9', 'directory')])
        self.addCleanup(child_menu.deleteLater)
        child_upload = next(a for a in child_menu.actions() if a.text() == '上传…')
        self.assertFalse(child_upload.isEnabled())
        self.assertIn('相册导入入口', child_upload.toolTip())

    def test_batch_delete_reports_partial_failure_and_prunes_selected_descendants(self):
        self.load()
        self.panel.files.delete.side_effect = lambda device, e: (_ for _ in ()).throw(PermissionError('只读')) if e.path == self.text else e.path
        with patch.object(self.panel.actions, '_confirm', return_value=True):
            self.panel.actions.delete([entry(self.folder, 'directory'), entry(self.folder + '/child.txt'), entry(self.text)])
        self.complete()
        self.assertEqual(self.panel.files.delete.call_count, 2)
        self.assertIn('只读', self.panel.status.text())
        self.complete()
        self.assertIn('只读', self.panel.status.text())

    def test_file_favorite_resolves_parent_after_restart_and_selects_file(self):
        self.store.toggle_favorite(self.device, self.text)
        self.panel.files.stat.return_value = entry(self.text)
        self.panel._visit(self.text)
        self.complete()
        self.complete()
        self.assertEqual(self.panel.tree.root_path, self.base)
        self.assertEqual(self.panel.selected().path, self.text)

    def test_deleting_browsed_directory_moves_tree_to_its_parent(self):
        self.load()
        self.panel.files.delete.return_value = self.base
        with patch.object(self.panel.actions, '_confirm', return_value=True):
            self.panel.actions.delete([entry(self.base, 'directory')])
        self.complete()
        self.assertEqual(self.panel.tree.root_path, '/data/local')

    def test_stale_open_copy_is_cleaned_without_opening_a_dialog(self):
        self.panel.files.download.side_effect = lambda device, source, destination: Path(destination).write_bytes(b'hello')
        self.panel.actions.open(entry(self.text))
        fn, callback = self.jobs.pop()
        result = fn()
        copied_path = result['value']['path']
        self.assertTrue(copied_path.exists())
        self.panel.set_workspace('project-B')
        with patch('ui.components.device_file_actions.open_local_file') as open_file:
            callback(result)
        open_file.assert_not_called()
        self.assertFalse(copied_path.exists())

    def test_context_open_uses_system_app_and_keeps_copy_after_switch_and_shutdown(self):
        self.load()
        self.panel.files.download.side_effect = lambda device, source, destination: Path(destination).write_bytes(b'PDF fixture')
        file = entry(self.base + '/报表 # 1.pdf')
        menu = self.panel.actions.menu([file])
        self.addCleanup(menu.deleteLater)
        with patch('ui.components.device_file_actions.open_local_file', return_value=True) as open_file, \
                patch('ui.components.device_file_actions.DeviceFilePreview') as preview:
            next(a for a in menu.actions() if a.text() == '打开').trigger()
            self.assertEqual(len(self.jobs), 1)
            self.complete()
        preview.assert_not_called()
        path = open_file.call_args.args[0]
        self.addCleanup(path.parent.rmdir)
        self.addCleanup(path.unlink)
        self.assertEqual(path.name, file.name)
        self.assertEqual(path.read_bytes(), b'PDF fixture')
        self.assertIn(str(path), self.panel.status.text())
        self.assertIn('上传回设备', self.panel.status.text())
        self.panel.set_workspace('other-project')
        self.panel.shutdown()
        gc.collect()
        self.assertTrue(path.is_file())

    def test_double_click_uses_system_app_and_cancel_or_failure_removes_download(self):
        self.load()
        self.panel.files.download.side_effect = lambda device, source, destination: Path(destination).write_bytes(b'fixture')
        for outcome in (False, OSError('无法打开应用')):
            with self.subTest(outcome=outcome), patch('ui.components.device_file_actions.open_local_file') as open_file:
                if isinstance(outcome, Exception):
                    open_file.side_effect = outcome
                else:
                    open_file.return_value = outcome
                self.panel.open_entry(self.panel.tree.nodes[self.text], 0)
                self.complete()
                path = open_file.call_args.args[0]
                self.assertFalse(path.parent.exists())
                self.assertFalse(self.panel.busy)
                self.assertTrue('取消' in self.panel.status.text() or '无法打开应用' in self.panel.status.text())

    def test_internal_preview_remains_available_as_a_separate_menu_action(self):
        file = entry(self.text)
        menu = self.panel.actions.menu([file])
        self.addCleanup(menu.deleteLater)
        with patch.object(self.panel.actions, 'preview') as preview, patch.object(self.panel.actions, 'open') as opened:
            next(a for a in menu.actions() if a.text() == '内部预览').trigger()
        preview.assert_called_once_with(file)
        opened.assert_not_called()

    def test_open_with_menu_chooses_app_and_keeps_only_successful_copies(self):
        self.panel.files.download.side_effect = lambda device, source, path: Path(path).write_bytes(b'fixture')
        menu = self.panel.actions.menu([entry(self.text)])
        self.addCleanup(menu.deleteLater)
        action = next(a for a in menu.actions() if a.objectName() == 'open_with')
        self.assertTrue(action.isEnabled())
        for accepted in (True, False):
            with self.subTest(accepted=accepted), patch('ui.components.device_file_actions.open_local_file', return_value=accepted) as opened:
                action.trigger()
                self.assertEqual(len(self.jobs), 1)
                self.complete()
                path = opened.call_args.args[0]
                opened.assert_called_once_with(path, choose_app=True)
                self.assertFalse(self.panel.busy)
                if accepted:
                    self.addCleanup(path.parent.rmdir)
                    self.addCleanup(path.unlink)
                    self.assertTrue(path.is_file())
                    self.assertIn('所选应用', self.panel.status.text())
                else:
                    self.assertFalse(path.parent.exists())
                    self.assertIn('取消选择应用', self.panel.status.text())

    def test_app_selection_that_outlives_project_switch_keeps_open_copy_without_stale_status(self):
        self.panel.files.download.side_effect = lambda device, source, path: Path(path).write_bytes(b'fixture')
        def choose(path):
            self.panel.set_workspace('other-project')
            return True
        self.panel.actions.open(entry(self.text))
        with patch('ui.components.device_file_actions.open_local_file', side_effect=choose) as opened:
            self.complete()
        path = opened.call_args.args[0]
        self.addCleanup(path.parent.rmdir)
        self.addCleanup(path.unlink)
        self.assertTrue(path.exists())
        self.assertNotIn('已交给系统应用打开', self.panel.status.text())

    def test_native_open_preview_preserves_multiline_unicode_and_cleans_its_copy(self):
        content = '设备上的文本\n第二行：你好\n'
        self.panel.files.download.side_effect = lambda device, source, destination: Path(destination).write_bytes(content.encode())
        copy = fetch_copy(self.panel.files, self.device, entry(self.text))
        dialog = DeviceFilePreview(copy, self.device, entry(self.text), self.panel)
        text = dialog.findChild(QPlainTextEdit)
        self.assertTrue(text.isReadOnly())
        self.assertEqual(text.toPlainText(), content)
        sip.delete(dialog)
        self.assertFalse(copy['path'].exists())

    def test_switching_sandbox_keeps_queued_workers_bound_to_the_original_backend(self):
        original = self.panel.files
        self.panel.ensure_loaded()
        sandbox = Mock(spec=DeviceFiles)
        sandbox.list.return_value = dict(path='/data/storage/el2/base', entries=[], truncated=False)
        with patch('ui.components.device_files_panel.DeviceFiles', return_value=sandbox):
            self.panel._set_bundle('com.example.debug')
        self.complete()
        original.list.assert_called_once_with(self.device, self.base)
        sandbox.list.assert_not_called()
        self.assertNotIn(self.text, self.panel.tree.nodes)
        self.complete()
        sandbox.list.assert_called_once_with(self.device, '/data/storage/el2/base')
        self.assertEqual(self.panel.scope_button.text(), '返回设备文件')

    def test_debug_application_selection_is_dynamic_and_rejects_non_debug_apps(self):
        self.panel.files.debug_apps.return_value = ['com.example.debug']
        self.panel.open_sandbox('com.example.release')
        self.complete()
        self.assertEqual(self.panel.bundle, '')
        self.assertIn('不是可调试应用', self.panel.status.text())
        self.panel.sandbox_input.setText('com.example.debug')
        self.panel.sandbox_input.returnPressed.emit()
        sandbox = Mock(spec=DeviceFiles)
        sandbox.list.return_value = dict(path='/data/storage/el2/base', entries=[], truncated=False)
        with patch('ui.components.device_files_panel.DeviceFiles', return_value=sandbox):
            self.complete()
        self.assertEqual(self.panel.bundle, 'com.example.debug')
        self.assertEqual(self.panel.sandbox_input.text(), 'com.example.debug')
        self.assertFalse(self.panel.scope_button.isHidden())
        self.complete()

    def test_sandbox_input_filters_by_substring_and_preserves_typing_during_lookup(self):
        apps = ['com.example.webrtc', 'org.demo.WEBRTC.debug', 'com.example.camera']
        self.panel.files.debug_apps.return_value = apps
        QTest.keyClicks(self.panel.sandbox_input, 'WEBRTC')
        self.assertEqual(len(self.jobs), 1)
        self.assertTrue(self.panel.sandbox_input.isEnabled())
        self.assertFalse(self.panel.busy)
        self.complete()
        self.assertEqual(self.panel.sandbox_input.text(), 'WEBRTC')
        completer = self.panel.sandbox_input.completer()
        completer.setCompletionPrefix('WEBRTC')
        model = completer.completionModel()
        self.assertEqual([model.index(i, 0).data() for i in range(model.rowCount())], apps[:2])
        self.assertEqual(self.panel.bundle, '')
        self.panel.files.list.assert_not_called()
        self.panel.sandbox_input.applications_requested.emit()
        self.assertEqual(self.jobs, [])

    def test_app_lookup_remains_valid_when_browsing_another_directory(self):
        self.load()
        self.panel.files.debug_apps.return_value = ['com.example.debug']
        self.panel.sandbox_input.applications_requested.emit()
        self.panel.navigate(self.folder)
        self.complete()
        completer = self.panel.sandbox_input.completer()
        completer.setCompletionPrefix('debug')
        self.assertEqual(completer.completionCount(), 1)
        self.assertTrue(self.panel.sandbox_refresh_button.isEnabled())
        self.complete()
        self.assertEqual(self.panel.tree.root_path, self.folder)

    def test_filtered_popup_selection_and_return_open_the_selected_sandbox(self):
        self.panel.files.debug_apps.return_value = ['com.example.camera', 'org.example.webrtc.debug']
        self.panel.resize(1000, 600)
        self.panel.show()
        self.panel.activateWindow()
        self.panel.sandbox_input.setFocus()
        QTest.qWait(1)
        QTest.keyClicks(self.panel.sandbox_input, 'webrtc')
        self.complete()
        completer = self.panel.sandbox_input.completer()
        self.assertEqual(completer.completionCount(), 1)
        popup = completer.popup()
        self.assertTrue(popup.isVisible())
        index = completer.completionModel().index(0, 0)
        QTest.mouseClick(popup.viewport(), Qt.MouseButton.LeftButton, pos=popup.visualRect(index).center())
        self.assertEqual(self.panel.sandbox_input.text(), 'org.example.webrtc.debug')
        QTest.keyClick(self.panel.sandbox_input, Qt.Key.Key_Return)
        sandbox = Mock(spec=DeviceFiles)
        sandbox.list.return_value = dict(path='/data/storage/el2/base', entries=[], truncated=False)
        with patch('ui.components.device_files_panel.DeviceFiles', return_value=sandbox):
            self.complete()
        self.assertEqual(self.panel.bundle, 'org.example.webrtc.debug')
        self.complete()
        self.panel.hide()

    def test_pending_sandbox_and_suggestions_are_discarded_after_device_or_workspace_switch(self):
        for switch in ('device', 'workspace'):
            with self.subTest(switch=switch):
                self.panel.files.debug_apps.return_value = ['com.example.debug']
                self.panel.open_sandbox('com.example.debug')
                if switch == 'device':
                    self.panel.set_device(DeviceRef('harmony', 'other'))
                else:
                    self.panel.set_workspace('project-B')
                self.complete()
                self.assertEqual(self.panel.bundle, '')
                self.assertEqual(self.panel.tree.nodes, {})
                self.assertTrue(self.panel.sandbox_refresh_button.isEnabled())
                self.assertEqual(self.panel.sandbox_input.completer().completionCount(), 0)

    def test_open_sandbox_revalidates_cached_applications(self):
        self.panel.files.debug_apps.return_value = ['com.example.debug']
        self.panel.sandbox_input.applications_requested.emit()
        self.complete()
        self.panel.sandbox_input.setText('com.example.debug')
        self.panel.files.debug_apps.return_value = []
        self.panel.sandbox_open_button.click()
        self.complete()
        self.assertEqual(self.panel.bundle, '')
        self.assertIn('没有可调试应用', self.panel.status.text())
        self.assertEqual(self.panel.files.debug_apps.call_count, 2)

    def test_open_button_uses_the_current_application_without_opening_a_selector(self):
        self.panel.files.debug_apps.return_value = ['com.example.first', 'com.example.selected']
        self.panel.sandbox_input.setText('com.example.selected')
        sandbox = Mock(spec=DeviceFiles)
        sandbox.list.return_value = dict(path='/data/storage/el2/base', entries=[], truncated=False)
        with patch.object(self.panel.sandbox_input, 'show_choices') as show_choices, \
                patch.object(self.panel.sandbox_input, 'dismiss_choices') as dismiss_choices, \
                patch('PyQt6.QtWidgets.QInputDialog.getItem') as select_dialog, \
                patch('ui.components.device_files_panel.DeviceFiles', return_value=sandbox) as files:
            self.panel.sandbox_open_button.click()
            dismiss_choices.assert_called_once()
            self.complete()
            files.assert_called_once_with(self.panel._service, 'com.example.selected')
            self.assertEqual(self.panel.bundle, 'com.example.selected')
            self.complete()
            sandbox.list.assert_called_once_with(self.device, '/data/storage/el2/base')
            show_choices.assert_not_called()
            select_dialog.assert_not_called()

    def test_open_without_an_application_only_shows_an_inline_hint(self):
        with patch.object(self.panel.sandbox_input, 'setFocus') as focus, \
                patch.object(self.panel.sandbox_input, 'show_choices') as show_choices, \
                patch('PyQt6.QtWidgets.QInputDialog.getItem') as select_dialog:
            self.panel.open_sandbox()
            self.assertEqual(self.jobs, [])
            self.assertEqual(self.panel.bundle, '')
            self.assertIn('请先', self.panel.status.text())
            focus.assert_not_called()
            show_choices.assert_not_called()
            select_dialog.assert_not_called()

    def test_returning_to_device_files_cancels_a_pending_sandbox_switch(self):
        sandbox = Mock(spec=DeviceFiles)
        sandbox.list.return_value = dict(path='/data/storage/el2/base', entries=[], truncated=False)
        sandbox.debug_apps.return_value = ['com.example.other']
        original = self.panel.files
        with patch('ui.components.device_files_panel.DeviceFiles', return_value=sandbox):
            self.panel._set_bundle('com.example.debug')
        self.complete()
        self.panel.open_sandbox('com.example.other')
        with patch('ui.components.device_files_panel.DeviceFiles', return_value=original):
            self.panel.scope_button.click()
        self.complete()
        self.assertEqual(self.panel.bundle, '')
        self.assertTrue(self.panel.scope_button.isHidden())
        self.complete()
        self.assertEqual(self.panel.tree.root_path, self.base)

    def test_failed_application_lookup_can_be_retried_without_disabling_the_input(self):
        self.panel.files.debug_apps.side_effect = RuntimeError('query failed')
        self.panel.sandbox_refresh_button.click()
        self.complete()
        self.assertIn('query failed', self.panel.status.text())
        self.assertTrue(self.panel.sandbox_input.isEnabled())
        self.assertTrue(self.panel.sandbox_refresh_button.isEnabled())
        self.panel.files.debug_apps.side_effect = None
        self.panel.files.debug_apps.return_value = ['com.example.debug']
        self.panel.sandbox_refresh_button.click()
        self.complete()
        self.assertEqual(self.panel.sandbox_input.completer().completionCount(), 1)

    def test_sandbox_controls_require_an_online_harmony_device(self):
        for device in (DeviceRef('android', 'android'), DeviceRef('harmony', 'offline', state='offline')):
            self.panel.set_device(device)
            self.panel.sandbox_input.setText('com.example.debug')
            self.assertFalse(self.panel.sandbox_input.isEnabled())
            self.assertFalse(self.panel.sandbox_open_button.isEnabled())
            self.assertFalse(self.panel.sandbox_refresh_button.isEnabled())
            self.panel.open_sandbox()
            self.assertEqual(self.jobs, [])

    def test_media_nodes_allow_open_and_save_but_disable_mutation_even_when_file_selected(self):
        media_file = DeviceFile('image.jpg', self.base + '/image.jpg', 'file', 42, None, read_only=True)
        self.panel.files.list.side_effect = lambda device, path, **_: dict(path=path, entries=[media_file], truncated=False, read_only=True)
        self.load()
        self.panel.tree.setCurrentItem(self.panel.tree.nodes[media_file.path])
        self.assertFalse(self.panel.new_button.isEnabled())
        self.assertFalse(self.panel.upload_button.isEnabled())
        self.assertIn('只读', self.panel.upload_button.toolTip())
        self.assertTrue(self.panel.save_button.isEnabled())
        menu = self.panel.actions.menu([media_file])
        self.addCleanup(menu.deleteLater)
        states = {a.text(): a.isEnabled() for a in menu.actions()}
        self.assertTrue(states['打开'])
        self.assertTrue(states['保存为…'])
        self.assertFalse(next(a for a in menu.actions() if a.objectName() == 'delete').isEnabled())

    def test_read_only_photo_menu_opens_its_separate_import_root(self):
        photo = DeviceFile('Photo', '/storage/media/100/local/files/Photo', 'directory', None, None, read_only=True)
        menu = self.panel.actions.menu([photo])
        self.addCleanup(menu.deleteLater)
        with patch.object(self.panel, 'navigate') as navigate:
            next(a for a in menu.actions() if a.text() == '打开相册导入入口').trigger()
        navigate.assert_called_once_with(PHOTO_IMPORT_ROOT)

    def test_app_directory_context_menu_enters_matching_private_area(self):
        selected = entry('/data/app/el2/100/database/com.example.debug', 'directory')
        menu = self.panel.actions.menu([selected])
        self.addCleanup(menu.deleteLater)
        with patch.object(self.panel, 'open_sandbox') as open_sandbox:
            next(a for a in menu.actions() if a.text() == '浏览应用沙箱…').trigger()
        open_sandbox.assert_called_once_with('com.example.debug', '/data/storage/el2/database')
        self.panel.files.list.side_effect = RuntimeError('设备端命令失败（1）：没有权限浏览该目录')
        self.panel.navigate(selected.path)
        self.complete()
        self.assertIn('浏览应用沙箱', self.panel.status.text())


class DirectoryTransferTests(unittest.TestCase):
    def setUp(self):
        self.service = Mock()
        self.device = DeviceRef('harmony', 'test')
        self.files = DeviceFiles(self.service)

    def listing(self, entries, truncated=False):
        return dict(entries=entries, truncated=truncated)

    def test_download_tree_keeps_empty_directories_and_file_bytes(self):
        listings = {'/remote': self.listing([entry('/remote/empty', 'directory'), entry('/remote/dir', 'directory')]),
                    '/remote/empty': self.listing([]), '/remote/dir': self.listing([entry('/remote/dir/text.txt')])}
        self.files.list = lambda device, path, limit: listings[path]
        self.service.pull.side_effect = lambda device, remote, local: Path(local).write_bytes(remote.encode())
        with tempfile.TemporaryDirectory() as temporary:
            destination = Path(temporary) / 'remote'
            self.files.download_directory(self.device, '/remote', destination)
            self.assertTrue((destination / 'empty').is_dir())
            self.assertEqual((destination / 'dir/text.txt').read_bytes(), b'/remote/dir/text.txt')
            with self.assertRaises(FileExistsError):
                self.files.download_directory(self.device, '/remote', destination)

    def test_failed_pull_and_truncated_or_symlink_tree_never_publish_partial_directory(self):
        self.files.list = Mock(return_value=self.listing([entry('/remote/text.txt')]))
        self.service.pull.side_effect = RuntimeError('断连')
        with tempfile.TemporaryDirectory() as temporary:
            destination = Path(temporary) / 'remote'
            with self.assertRaisesRegex(RuntimeError, '断连'):
                self.files.download_directory(self.device, '/remote', destination)
            self.assertEqual(list(Path(temporary).iterdir()), [])
            self.files.list.return_value = self.listing([], truncated=True)
            with self.assertRaisesRegex(RuntimeError, '1000'):
                self.files.download_directory(self.device, '/remote', destination)
            self.files.list.return_value = self.listing([entry('/remote/link', 'link')])
            with self.assertRaisesRegex(RuntimeError, '符号链接'):
                self.files.download_directory(self.device, '/remote', destination)
            self.assertFalse(destination.exists())

    def test_directory_returned_in_place_of_a_file_cleans_stage_and_preserves_local_file(self):
        self.service.pull.side_effect = lambda device, remote, local: Path(local).mkdir()
        with tempfile.TemporaryDirectory() as temporary:
            destination = Path(temporary) / 'saved.txt'
            destination.write_bytes(b'old')
            with self.assertRaisesRegex(RuntimeError, '普通文件'):
                self.files.download(self.device, '/file', destination)
            self.assertEqual(destination.read_bytes(), b'old')
            self.assertEqual(list(Path(temporary).iterdir()), [destination])

    def test_case_conflicts_are_rejected_before_downloading_any_files(self):
        self.files.list = Mock(return_value=self.listing([entry('/remote/A'), entry('/remote/a')]))
        with tempfile.TemporaryDirectory() as temporary:
            with self.assertRaisesRegex(RuntimeError, '大小写冲突'):
                self.files.download_directory(self.device, '/remote', Path(temporary) / 'remote')
            self.service.pull.assert_not_called()
            self.assertEqual(list(Path(temporary).iterdir()), [])

    def test_batch_save_returns_failures_and_never_resaves_selected_descendants(self):
        self.files.download_directory = Mock(return_value='folder')
        self.files.download = Mock(side_effect=PermissionError('只读'))
        result = self.files.save_entries(self.device, [entry('/a', 'directory'), entry('/a/file'), entry('/b')], 'C:/fake')
        self.assertEqual(result['saved'], ['folder'])
        self.assertEqual(result['errors'][0]['path'], '/b')
        self.files.download.assert_called_once()
        self.assertEqual(topmost_entries([entry('/', 'directory'), entry('/a')]), [entry('/', 'directory')])

    def test_new_file_uses_noclobber_and_keeps_name_out_of_shell_code(self):
        name = "name ; ' $().txt"
        self.files.new_file(self.device, '/tmp', name)
        args = self.service.shell.call_args.args[1]
        self.assertIn('set -C', args[2])
        self.assertEqual(args[-1], '/tmp/' + name)
        self.assertNotIn(name, args[2])
        for name in ('..', '/', 'one/two', '\0'):
            with self.assertRaises(ValueError):
                self.files.new_file(self.device, '/tmp', name)

    def test_permissions_and_hostile_local_names_are_supported(self):
        self.service.shell.return_value = 'file\t12\t1700000000\t-rw-r--r--\t' + 'x.txt'.encode().hex()
        result = self.files.list(self.device, '/')
        self.assertEqual(result['entries'][0].permissions, '-rw-r--r--')
        self.assertNotEqual(local_name('a?b'), local_name('a*b'))
        self.assertTrue(local_name('CON').startswith('_'))
        self.assertNotIn('\\', local_name('a\\b'))
        for name in ('.', '..', '../escape'):
            with self.assertRaises(ValueError):
                local_name(name)

    def test_safe_names_keep_file_association_suffixes(self):
        for name in ('report?.pdf', 'CON.png', 'x' * 240 + '.docx', 'data:test.xlsx', 'archive?.tar.gz'):
            with self.subTest(name=name):
                safe = local_name(name)
                self.assertEqual(Path(safe).suffix, Path(name).suffix)
                self.assertLessEqual(len(safe), 180)
        self.assertNotEqual(local_name('a?.pdf'), local_name('a*.pdf'))

    def test_external_open_downloads_large_files_and_survives_copy_garbage_collection(self):
        self.files.download = Mock(side_effect=lambda device, source, path: Path(path).write_bytes(b'video fixture'))
        copy = fetch_copy(self.files, self.device, entry('/movie.mp4', size=120 * 1024 * 1024), external=True)
        path = copy['path']
        self.addCleanup(path.parent.rmdir)
        self.addCleanup(path.unlink)
        del copy
        gc.collect()
        self.assertTrue(path.is_file())
        self.assertEqual(path.suffix, '.mp4')

    def test_external_open_failed_download_does_not_leave_a_persistent_copy(self):
        self.files.download = Mock(side_effect=RuntimeError('传输失败'))
        with self.assertRaisesRegex(RuntimeError, '传输失败'):
            fetch_copy(self.files, self.device, entry('/document.pdf'), external=True)
        path = self.files.download.call_args.args[2]
        self.assertFalse(path.parent.exists())

    def test_open_copies_are_bounded_and_cleaned_after_failed_download(self):
        self.files.download = Mock(side_effect=RuntimeError('断连'))
        with self.assertRaisesRegex(RuntimeError, '断连'):
            fetch_copy(self.files, self.device, entry('/file'))
        self.files.download.assert_called_once()
        local = self.files.download.call_args.args[2]
        self.assertFalse(local.parent.exists())
        with self.assertRaisesRegex(ValueError, '8 MiB'):
            fetch_copy(self.files, self.device, entry('/large', size=9 * 1024 * 1024))


class LocationTests(unittest.TestCase):
    def test_identical_paths_are_separate_for_device_files_and_each_application(self):
        store = DeviceFileLocations(MemorySettings())
        device = DeviceRef('harmony', 'one')
        store.toggle_favorite(device, '/data/storage/el2/base', 'com.example.first')
        store.visit(device, '/data/storage/el2/base', 'com.example.first')
        self.assertEqual(store.read(device)['favorites'], [])
        self.assertEqual(store.read(device, 'com.example.second')['history'], [])
        self.assertEqual(store.read(device, 'com.example.first')['favorites'], ['/data/storage/el2/base'])

    def test_favorites_are_persistent_per_device_and_limited_to_ten(self):
        settings = MemorySettings()
        store = DeviceFileLocations(settings)
        device = DeviceRef('harmony', 'one')
        for index in range(10):
            store.toggle_favorite(device, '/tmp/' + str(index))
        with self.assertRaisesRegex(ValueError, '10'):
            store.toggle_favorite(device, '/tmp/extra')
        reopened = DeviceFileLocations(settings)
        self.assertEqual(len(reopened.read(device)['favorites']), 10)
        self.assertEqual(reopened.read(DeviceRef('android', 'one'))['favorites'], [])
        reopened.toggle_favorite(device, '/tmp/0')
        self.assertNotIn('/tmp/0', reopened.read(device)['favorites'])
        for index in range(15):
            reopened.visit(device, '/tmp/' + str(index))
        self.assertEqual(reopened.read(device)['history'], ['/tmp/' + str(i) for i in range(14, 4, -1)])


if __name__ == '__main__':
    unittest.main()
