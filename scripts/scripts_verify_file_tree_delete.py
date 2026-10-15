"""Deleting a tree entry preserves expanded directories and the viewport."""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ui.editor.file_tree_widget import FileTreeWidget
from PyQt6.QtTest import QSignalSpy
from PyQt6.QtWidgets import QApplication, QMessageBox


class FileTreeDeleteTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="wb_file_tree_delete_")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.parent = self.root / "parent"
        self.nested = self.parent / "nested"
        self.folder = self.nested / "delete_folder"
        self.sibling = self.root / "sibling"
        self.collapsed = self.root / "collapsed"
        for directory in (self.folder, self.sibling, self.collapsed):
            directory.mkdir(parents=True)
        self.file = self.nested / "delete_file.txt"
        self.file.write_text("delete", encoding="utf-8")
        (self.folder / "child.txt").write_text("delete", encoding="utf-8")
        self.keep = self.sibling / "keep.txt"
        self.keep.write_text("keep", encoding="utf-8")
        for index in range(60):
            (self.parent / f"file_{index:02d}.txt").touch()
        self.widget = FileTreeWidget()
        self.addCleanup(self.widget.close)
        self.widget.tree.setAnimated(False)
        self.widget.resize(320, 200)
        self.widget.set_root_path(str(self.root), reset_original=True)
        self.items = {}
        for directory in (self.root, self.parent, self.nested, self.folder, self.sibling):
            item = self.widget._find_item_by_path(str(directory))
            item.setExpanded(True)
            self.items[directory] = item
        self.widget.tree.setCurrentItem(self.widget._find_item_by_path(str(self.keep)))
        self.widget.show()
        self.app.processEvents()
        vertical = self.widget.tree.verticalScrollBar()
        self.assertGreater(vertical.maximum(), 10)
        vertical.setValue(8)
        self.scroll = vertical.value()
        self.resets = QSignalSpy(self.widget.tree.model().modelReset)

    def assert_tree_unchanged(self, deleted=None):
        self.app.processEvents()
        for path, item in self.items.items():
            if path == deleted:
                continue
            self.assertIs(self.widget._find_item_by_path(str(path)), item)
            self.assertTrue(item.isExpanded(), str(path))
        self.assertFalse(self.widget._find_item_by_path(str(self.collapsed)).isExpanded())
        self.assertEqual(self.widget.get_selected_path(), str(self.keep))
        self.assertEqual(self.widget.tree.verticalScrollBar().value(), self.scroll)
        self.assertEqual(len(self.resets), 0)

    def delete_from_menu(self, path):
        # Only entries created inside this test's temporary directory are deleted.
        self.assertTrue(path.resolve().is_relative_to(self.root.resolve()))
        item = self.widget._find_item_by_path(str(path))
        menu = self.widget._build_context_menu(item, str(path), path.is_dir())
        action = next(action for action in menu.actions() if "删除" in action.text())
        with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Yes), \
                patch.object(QMessageBox, "critical", side_effect=AssertionError("Deletion failed")):
            action.trigger()

    def test_delete_folder_preserves_tree(self):
        self.delete_from_menu(self.folder)
        self.assertFalse(self.folder.exists())
        self.assertIsNone(self.widget._find_item_by_path(str(self.folder)))
        self.assert_tree_unchanged(deleted=self.folder)

    def test_delete_file_preserves_tree(self):
        self.delete_from_menu(self.file)
        self.assertFalse(self.file.exists())
        self.assertIsNone(self.widget._find_item_by_path(str(self.file)))
        self.assert_tree_unchanged()

    def test_cancel_preserves_file_and_tree(self):
        with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.No):
            self.widget._delete_item(str(self.folder))
        self.assertTrue(self.folder.exists())
        self.assert_tree_unchanged()

    def test_failure_preserves_file_and_tree(self):
        with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Yes), \
                patch("ui.editor.file_tree_widget.shutil.rmtree", side_effect=PermissionError("denied")), \
                patch.object(QMessageBox, "critical") as error:
            self.widget._delete_item(str(self.folder))
        error.assert_called_once()
        self.assertTrue(self.folder.exists())
        self.assert_tree_unchanged()


if __name__ == "__main__":
    unittest.main()
