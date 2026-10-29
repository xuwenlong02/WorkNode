"""A deep project root is visible and selected after QFileSystemModel loads."""
import os
from pathlib import Path
import tempfile
import unittest

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PyQt6.QtCore import QItemSelectionModel
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication
from ui.components.directory_multi_select import DirectoryMultiSelectDialog


class DirectoryPickerLocationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.project = Path(folder.name) / 'workspace' / 'nested' / 'current-project'
        (self.project / 'docs').mkdir(parents=True)
        (self.project / 'notes').mkdir()

    def open_picker(self, project, within_project=False):
        dialog = DirectoryMultiSelectDialog(str(project), within_project=within_project)
        self.addCleanup(dialog.close)
        dialog.show()
        for _ in range(100):
            QTest.qWait(10)
            if not dialog._initial_location_pending and dialog.model.rowCount(dialog.model.index(str(project))) >= 2:
                break
        return dialog

    def test_open_locates_expands_and_selects_current_project_root(self):
        dialog = self.open_picker(self.project)
        index = dialog.tree.currentIndex()
        self.assertEqual(dialog.model.filePath(index), str(self.project).replace('\\', '/'))
        self.assertTrue(dialog.tree.isExpanded(index))
        self.assertTrue(dialog.tree.visualRect(index).intersects(dialog.tree.viewport().rect()))
        self.assertTrue(dialog.tree.visualRect(dialog.model.index(str(self.project / 'docs'))).intersects(dialog.tree.viewport().rect()))
        self.assertEqual(dialog.tree.selectionModel().selectedRows(), [index])
        self.assertFalse(dialog._initial_location_pending)

    def test_later_directory_load_does_not_move_user_selection_and_multi_select_still_works(self):
        dialog = self.open_picker(self.project)
        docs = dialog.model.index(str(self.project / 'docs'))
        notes = dialog.model.index(str(self.project / 'notes'))
        dialog.tree.setCurrentIndex(docs)
        (self.project / 'docs' / 'new-subdirectory').mkdir()
        dialog.tree.expand(docs)
        QTest.qWait(50)
        self.assertEqual(dialog.tree.currentIndex(), docs)
        dialog.tree.selectionModel().select(notes, QItemSelectionModel.SelectionFlag.Select | QItemSelectionModel.SelectionFlag.Rows)
        dialog._choose()
        self.assertEqual(set(dialog.paths()), {str(self.project / 'docs'), str(self.project / 'notes')})

    def test_new_picker_uses_new_project_without_reusing_previous_location(self):
        self.open_picker(self.project)
        second = self.project.parent / 'second-project'
        (second / 'docs').mkdir(parents=True)
        (second / 'notes').mkdir()
        dialog = self.open_picker(second)
        self.assertEqual(Path(dialog.model.filePath(dialog.tree.currentIndex())), second)

    def test_project_restricted_picker_keeps_project_boundary(self):
        dialog = self.open_picker(self.project, within_project=True)
        self.assertEqual(Path(dialog.model.filePath(dialog.tree.rootIndex())), self.project)


if __name__ == '__main__':
    unittest.main()
