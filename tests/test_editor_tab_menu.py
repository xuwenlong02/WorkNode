"""Exercise native tab menus and working copies without WebEngine or real services."""
import codecs
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6 import sip
from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtWidgets import QApplication, QMenu, QMessageBox, QWidget

from core.documents.working_copy import document_uri
from tests.test_developer_ui import FakeMonaco
from tests.test_editor_markdown_editing import RenderedPreview
from ui.editor.editor_panel import EditorPanel


class EditorTabMenuTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        monaco = patch("ui.editor.editor_widget.Monaco", FakeMonaco)
        monaco.start()
        self.addCleanup(monaco.stop)
        self.panel = EditorPanel()
        self.panel._disk_timer.stop()
        self.panel._preview_factory = RenderedPreview
        self.panel.set_project_path(str(self.root))
        self.addCleanup(self.panel.deleteLater)
        self.addCleanup(self.panel._analysis_timer.stop)

    def open(self, name, text="original\n"):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        self.panel.open_file(str(path))
        self.panel._analysis_timer.stop()
        return self.panel._open_files[str(path)]

    def menu(self, widget):
        return self.panel._tab_menu.build_menu(self.panel._tab_index_of(widget))

    def action(self, menu, text):
        return next(action for action in menu.actions() if text in action.text())

    def widgets(self):
        tabs = self.panel.tab_widget
        return [tabs.widget(index) for index in range(tabs.count())]

    def test_file_operations_match_tree_and_context_signal_targets_clicked_tab(self):
        first, clicked = self.open("a.py"), self.open("文档.md")
        self.panel.tab_widget.setCurrentWidget(first)
        path = clicked.get_current_file()
        tree = self.panel.file_tree
        tree_menu = tree._build_context_menu(tree._find_item_by_path(path), path, False)
        menu = self.menu(clicked)
        texts = [action.text().replace("重新加载", "刷新") for action in menu.actions()]
        self.assertEqual(texts[:len(tree_menu.actions())], [a.text() for a in tree_menu.actions()])
        self.assertEqual(self.panel.tab_widget.currentWidget(), first)
        with patch.object(QMenu, "exec", return_value=None) as execute:
            bar = self.panel.tab_widget.tabBar()
            self.assertEqual(bar.contextMenuPolicy(), Qt.ContextMenuPolicy.CustomContextMenu)
            bar.customContextMenuRequested.emit(bar.tabRect(1).center())
            execute.assert_called_once()
        self.action(menu, "复制路径").trigger()
        self.assertEqual(QApplication.clipboard().text(), path)
        self.action(menu, "复制相对路径").trigger()
        self.assertEqual(QApplication.clipboard().text(), "文档.md")
        self.action(menu, "剪切").trigger()
        self.assertEqual(tree._clipboard, {"operation": "cut", "path": path})
        self.action(menu, "📋 复制").trigger()
        self.assertEqual(tree._clipboard, {"operation": "copy", "path": path})
        with patch.object(tree, "_open_with") as external:
            self.action(menu, "用...打开").trigger()
            external.assert_called_once_with(path)
        with patch.object(tree, "_open_in_explorer") as explorer:
            self.action(menu, "在资源管理器打开").trigger()
            explorer.assert_called_once_with(path)
        with patch.object(tree, "_delete_item") as delete:
            self.action(menu, "删除").trigger()
            delete.assert_called_once_with(path)

    def test_save_and_preview_affect_right_clicked_file_not_current_editor(self):
        first, clicked = self.open("a.py"), self.open("notes.md", "# Old\n")
        clicked._monaco.set_text("# Saved\n")
        first._monaco.set_text("unsaved current\n")
        self.panel.tab_widget.setCurrentWidget(first)
        menu = self.menu(clicked)
        self.action(menu, "保存").trigger()
        self.assertEqual(Path(clicked.get_current_file()).read_text(encoding="utf-8"), "# Saved\n")
        self.assertEqual(Path(first.get_current_file()).read_text(encoding="utf-8"), "original\n")
        self.action(menu, "打开预览").trigger()
        self.assertEqual(self.panel.tab_widget.currentWidget()._buffer, "# Saved\n")

    def test_close_current_means_clicked_tab_and_handles_shifted_indices(self):
        first, clicked, last = self.open("a.py"), self.open("b.py"), self.open("c.py")
        menu = self.menu(clicked)
        self.panel.tab_widget.setCurrentWidget(first)
        self.panel._on_tab_close(0)
        self.action(menu, "关闭当前标签").trigger()
        self.assertEqual(self.widgets(), [last])
        self.assertEqual(set(self.panel._open_files), {last.get_current_file()})

    def test_close_left_and_right_use_visual_order_after_moving_tabs(self):
        first, second, third, last = [self.open(f"{name}.py") for name in "abcd"]
        menu = self.menu(second)
        self.panel.tab_widget.tabBar().moveTab(3, 0)
        self.action(menu, "关闭左侧标签").trigger()
        self.assertEqual(self.widgets(), [second, third])
        self.assertNotIn(first.get_current_file(), self.panel._open_files)
        self.assertNotIn(last.get_current_file(), self.panel._open_files)
        self.action(self.menu(second), "关闭右侧标签").trigger()
        self.assertEqual(self.widgets(), [second])

    def test_close_boundaries_disabled_and_empty_area_has_no_menu(self):
        first = self.open("a.py")
        only = self.menu(first)
        self.assertFalse(self.action(only, "关闭左侧标签").isEnabled())
        self.assertFalse(self.action(only, "关闭右侧标签").isEnabled())
        self.assertIsNone(self.panel._tab_menu.build_menu(-1))
        self.assertIsNone(self.panel._tab_menu.build_menu(100))
        last = self.open("b.py")
        self.assertTrue(self.action(self.menu(first), "关闭右侧标签").isEnabled())
        self.assertFalse(self.action(self.menu(last), "关闭右侧标签").isEnabled())

    def test_cancel_batch_close_keeps_every_tab_and_its_content(self):
        clean, second, third = [self.open(f"{name}.py") for name in "abc"]
        second._monaco.set_text("second draft")
        third._monaco.set_text("third draft")
        before = self.widgets()
        with patch.object(QMessageBox, "question", side_effect=[
            QMessageBox.StandardButton.Discard, QMessageBox.StandardButton.Cancel,
        ]) as question:
            self.action(self.menu(clean), "关闭所有打开标签").trigger()
        self.assertEqual(question.call_count, 2)
        self.assertEqual(self.widgets(), before)
        self.assertEqual(second.get_content(), "second draft")
        self.assertEqual(third.get_content(), "third draft")

    def test_save_batch_close_persists_files_and_cleans_registrations(self):
        first, second = self.open("a.py"), self.open("b.py")
        first._monaco.set_text("saved a")
        second._monaco.set_text("saved b")
        with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Save):
            self.action(self.menu(first), "关闭所有打开标签").trigger()
        self.assertEqual(self.widgets(), [])
        self.assertEqual(self.panel.documents, {})
        self.assertEqual(self.panel._open_files, {})
        self.assertEqual(self.panel.file_label.text(), "未选择文件")
        self.assertEqual((self.root / "a.py").read_text(encoding="utf-8"), "saved a")
        self.assertEqual((self.root / "b.py").read_text(encoding="utf-8"), "saved b")

    def test_save_failure_keeps_entire_batch_open(self):
        first, second = self.open("a.py"), self.open("b.py")
        second._monaco.set_text("unsaved")
        with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Save), \
                patch("core.documents.working_copy.atomic_write", side_effect=PermissionError("denied")), \
                patch.object(QMessageBox, "warning") as warning:
            self.action(self.menu(first), "关闭所有打开标签").trigger()
        warning.assert_called_once()
        self.assertEqual(self.widgets(), [first, second])
        self.assertEqual(second.get_content(), "unsaved")

    def test_reload_target_preserves_other_edits_and_requires_discard_confirmation(self):
        first, clicked = self.open("a.py"), self.open("b.py")
        first._monaco.set_text("current draft")
        clicked._monaco.set_text("clicked draft")
        self.panel.tab_widget.setCurrentWidget(first)
        Path(clicked.get_current_file()).write_text("disk version\n", encoding="utf-8")
        menu = self.menu(clicked)
        with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.No):
            self.action(menu, "重新加载").trigger()
        self.assertEqual(clicked.get_content(), "clicked draft")
        with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Yes):
            self.action(menu, "重新加载").trigger()
        self.assertEqual(clicked.get_content(), "disk version\n")
        self.assertFalse(self.panel.documents[clicked.get_current_file()].dirty)
        self.assertEqual(first.get_content(), "current draft")
        self.assertEqual(self.panel.tab_widget.currentWidget(), first)

    def test_clean_reload_accepts_external_change_and_utf8_bom_without_prompt(self):
        editor = self.open("a.py")
        path = Path(editor.get_current_file())
        path.write_bytes(codecs.BOM_UTF8 + "外部\r\n更新\r\n".encode())
        with patch.object(QMessageBox, "question") as question:
            self.action(self.menu(editor), "重新加载").trigger()
        question.assert_not_called()
        self.assertEqual(editor.get_content(), "外部\n更新\n")
        self.assertEqual(editor._line_ending, "crlf")
        self.assertTrue(self.panel.save_file(str(path)))
        self.assertEqual(path.read_bytes(), codecs.BOM_UTF8 + "外部\r\n更新\r\n".encode())

    def test_markdown_preview_reload_refreshes_in_place_and_close_all_clears_it(self):
        editor = self.open("note.md", "# Old\n")
        path = editor.get_current_file()
        self.panel.open_preview(path)
        preview = self.panel._preview_tabs[path]
        self.panel._on_tab_close(self.panel._tab_index_of(editor))
        menu = self.menu(preview)
        self.assertFalse(self.action(menu, "保存").isEnabled())
        Path(path).write_text("# Reloaded\n", encoding="utf-8")
        with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.No):
            self.action(menu, "重新加载").trigger()
        self.assertEqual(preview._buffer, "# Old\n")
        with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Yes):
            self.action(menu, "重新加载").trigger()
        self.assertEqual(preview._buffer, "# Reloaded\n")
        self.assertIs(self.panel.tab_widget.currentWidget(), preview)
        self.action(menu, "关闭所有打开标签").trigger()
        self.assertEqual(self.panel._preview_tabs, {})
        self.assertEqual(self.widgets(), [])

    def test_link_page_reload_and_close_participate_without_saving_other_buffers(self):
        source = self.open("a.py")
        for target in (QUrl("https://example.test/doc"), QUrl.fromLocalFile(str(self.root / "a.py"))):
            page = QWidget()
            page.target, page.reload = target, Mock()
            self.panel.tab_widget.addTab(page, "linked page")
            menu = self.menu(page)
            self.action(menu, "重新加载").trigger()
            page.reload.assert_called_once()
            self.action(menu, "关闭当前标签").trigger()
            self.assertEqual(self.widgets(), [source])

    def test_stale_actions_do_not_touch_replacement_tab_even_after_qobject_deletion(self):
        editor = self.open("a.py")
        menu = self.menu(editor)
        self.panel._on_tab_close(0)
        sip.delete(editor)
        replacement = self.open("b.py")
        for label in ("关闭所有打开标签", "重新加载", "保存"):
            self.action(menu, label).trigger()
        self.assertEqual(self.widgets(), [replacement])
        self.panel._on_tab_close(-1)

    def test_rename_outside_tree_keeps_draft_and_saves_to_new_path(self):
        editor = self.open("a.py")
        editor._monaco.set_text("keep draft")
        old = editor.get_current_file()
        subtree = self.root / "other"
        subtree.mkdir()
        self.panel.file_tree.set_root_path(str(subtree))
        self.assertIsNone(self.panel.file_tree._find_item_by_path(old))
        with patch("ui.editor.file_tree_widget.QInputDialog.getText", return_value=("renamed.py", True)):
            self.action(self.menu(editor), "重命名").trigger()
        new = str(self.root / "renamed.py")
        self.assertFalse(Path(old).exists())
        self.assertTrue(Path(new).exists())
        self.assertEqual(editor.get_current_file(), new)
        self.assertEqual(editor.get_content(), "keep draft")
        self.assertEqual(self.panel.documents[new].uri, document_uri(new))
        self.assertTrue(self.panel.documents[new].dirty)
        self.assertTrue(self.panel.save_file(new))
        self.assertEqual(Path(new).read_text(encoding="utf-8"), "keep draft")

    def test_directory_rename_updates_loaded_tree_nodes_source_and_preview_commits(self):
        editor = self.open("folder/note.md", "# Heading\n\nBody\n")
        old = editor.get_current_file()
        self.panel.open_preview(old)
        preview = self.panel._preview_tabs[old]
        tree = self.panel.file_tree
        tree.refresh()
        folder = tree._find_item_by_path(str(self.root / "folder"))
        tree._refresh_subtree(folder)
        with patch("ui.editor.file_tree_widget.QInputDialog.getText", return_value=("new folder", True)):
            tree._rename_item(str(self.root / "folder"))
        new = str(self.root / "new folder" / "note.md")
        self.assertIsNotNone(tree._find_item_by_path(new))
        self.assertEqual(editor.get_current_file(), new)
        self.assertEqual(preview.document_path, new)
        index = str(next(i for i, entry in enumerate(preview.sources) if entry["raw"] == "Body"))
        preview.edit_block_committed.emit(index, "After rename", "0")
        self.assertIn("After rename", Path(new).read_text(encoding="utf-8"))
        self.assertFalse(Path(old).exists())

    def test_remote_menu_uses_provider_and_ignores_reload_response_after_close(self):
        jobs = []

        def worker(fn, result, error=None, **_):
            jobs.append((fn, result))
            return object()

        uri = "worknode-remote://host/work/main.py"
        provider = Mock()
        provider.read.return_value = (b"old\n", "revision-one")
        with patch("utils.async_worker.run_cpu", worker):
            self.panel.open_remote_file(uri, provider)
            fn, callback = jobs.pop(0)
            callback(fn())
            editor = self.panel._open_files[uri]
            menu = self.menu(editor)
            texts = [action.text() for action in menu.actions()]
            for name in ('delete', 'rename', 'explorer', 'cut', 'copy'):
                self.assertFalse(next(action for action in menu.actions() if action.objectName() == name).isEnabled())
            self.action(menu, "复制路径").trigger()
            self.assertEqual(QApplication.clipboard().text(), uri)
            editor._monaco.set_text("remote draft")
            with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.No):
                self.action(menu, "重新加载").trigger()
            self.assertEqual(jobs, [])
            with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Yes):
                self.action(menu, "重新加载").trigger()
            self.assertEqual(len(jobs), 1)
            with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Discard):
                self.action(menu, "关闭所有打开标签").trigger()
            fn, callback = jobs.pop(0)
            callback(fn())
        self.assertEqual(self.widgets(), [])
        self.assertEqual(self.panel._providers, {})
        self.assertEqual(self.panel.documents, {})

    def test_remote_tree_shares_menu_and_invalidates_actions_after_navigation(self):
        from ui.remote_development import RemoteFilesDialog
        jobs = []
        client = Mock()
        client.hello = {'root': '/srv/project'}
        client.uri.side_effect = lambda path: 'worknode-remote://host' + path
        client.call.return_value = [{'name': 'module', 'path': '/srv/project/module', 'directory': True}]
        with patch('ui.remote_development.run_cpu', side_effect=lambda fn, done, _failed: jobs.append((fn, done))):
            dialog = RemoteFilesDialog(client)
            self.addCleanup(dialog.close)
            fn, done = jobs.pop(0)
            done(fn())
            item = dialog.tree.topLevelItem(0).child(0)
            menu = dialog.build_file_menu(item)
            self.addCleanup(menu.deleteLater)
            for name in ('delete', 'rename', 'explorer', 'cut', 'copy', 'new_file'):
                self.assertFalse(next(action for action in menu.actions() if action.objectName() == name).isEnabled())
            self.action(menu, '复制相对路径').trigger()
            self.assertEqual(QApplication.clipboard().text(), 'module')
            self.action(menu, '设置基目录').trigger()
            self.assertEqual(dialog._root, '/srv/project/module')
            QApplication.clipboard().setText('unchanged')
            self.action(menu, '复制路径').trigger()
            self.assertEqual(QApplication.clipboard().text(), 'unchanged')
            current = dialog.build_file_menu(dialog.tree.topLevelItem(0))
            self.addCleanup(current.deleteLater)
            self.action(current, '回到根目录').trigger()
            self.assertEqual(dialog._root, '/srv/project')


if __name__ == "__main__":
    unittest.main()
