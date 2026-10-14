"""Home directory creation, persistence, cancellation and absolute-path routing."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch
from PyQt6.QtWidgets import QApplication, QListWidgetItem
from PyQt6.QtCore import QSize
from core.project import project_registry as registry
from core.project.project_manager import ensure_project, load_project
from ui.project_picker import ProjectPickerPage, _ProjectGrid
from ui.components.project_card import CARD_WIDTH, CARD_HEIGHT, ProjectCard
from core.project.project_stats import ProjectStats
from ui.main_window import MainWindow


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication(sys.argv)

    def test_create_persist_reopen_and_preserve_existing_files(self):
        with tempfile.TemporaryDirectory() as root:
            directory = Path(root) / 'existing folder'
            directory.mkdir()
            (directory / 'source.txt').write_text('source', encoding='utf-8')
            with patch.object(registry, '_registry_path', return_value=Path(root) / 'registry.json'), \
                    patch('core.project.project_manager._init_claude_session'):
                first = ensure_project(str(directory))
                self.assertIsNotNone(first)
                schedule = Path(first.schedule_path)
                schedule.write_text('# My plan\n', encoding='utf-8')
                second = ensure_project(str(directory))
                self.assertEqual(first.session_id, second.session_id)
                self.assertEqual(schedule.read_text(encoding='utf-8'), '# My plan\n')
                self.assertEqual((directory / 'source.txt').read_text(encoding='utf-8'), 'source')
                registry.register_project_dir(str(directory))
                registry.register_project_dir(str(directory / '..' / directory.name))
                self.assertEqual(registry.project_entries(''), [str(directory)])
                self.assertIsNotNone(load_project(registry.project_entries('')[0]))

    def test_same_names_and_workspace_deduplication(self):
        with tempfile.TemporaryDirectory() as root:
            workspace = Path(root) / 'workspace'
            first = workspace / 'same'
            second = Path(root) / 'elsewhere' / 'same'
            for directory in (first, second):
                (directory / '.worknode').mkdir(parents=True)
                (directory / '.worknode/schedule.md').write_text('# Plan\n', encoding='utf-8')
            with patch.object(registry, '_registry_path', return_value=Path(root) / 'registry.json'):
                registry.register_project_dir(str(first))
                registry.register_project_dir(str(second))
                self.assertEqual(registry.project_entries(str(workspace)), ['same', str(second)])
                (second / '.worknode/schedule.md').unlink()
                self.assertEqual(registry.project_entries(str(workspace)), ['same'])

    def test_home_directory_dialog_and_cancel(self):
        with tempfile.TemporaryDirectory() as root, \
                patch.object(registry, '_registry_path', return_value=Path(root) / 'registry.json'), \
                patch('ui.project_picker.load_settings', return_value=SimpleNamespace(workspace_dir='')), \
                patch('core.project.project_manager._init_claude_session'):
            page = ProjectPickerPage()
            opened = []
            page.open_project_requested.connect(opened.append)
            with patch('ui.project_picker.QFileDialog.getExistingDirectory', return_value=''):
                page._open_directory()
            self.assertFalse(opened)
            self.assertFalse((Path(root) / '.worknode').exists())
            with patch('ui.project_picker.QFileDialog.getExistingDirectory', return_value=root):
                page._open_directory()
            self.assertEqual(opened, [root])
            self.assertEqual(page.first_project(), root)
            page.refresh()
            self.assertEqual(page.first_project(), root)
            page._poll_timer.stop()
            page.deleteLater()

    def test_absolute_path_routes_without_workspace_configuration(self):
        host = SimpleNamespace(open_project_dir=Mock())
        directory = os.path.abspath('existing-folder')
        MainWindow.open_project(host, directory)
        host.open_project_dir.assert_called_once_with(directory)

    def test_grid_fills_width_when_resized(self):
        grid = _ProjectGrid()
        grid.setViewMode(grid.ViewMode.IconMode)
        grid.setWrapping(True)
        grid.setMovement(grid.Movement.Static)
        grid.setResizeMode(grid.ResizeMode.Adjust)
        grid.setSpacing(12)
        for i in range(6):
            item = QListWidgetItem()
            item.setSizeHint(QSize(CARD_WIDTH, CARD_HEIGHT))
            grid.addItem(item)
            grid.setItemWidget(item, ProjectCard(str(i), ProjectStats(name=str(i))))
        grid.show()
        for width in (760, 1100, 1700, 1100):
            grid.resize(width, 600)
            grid.fit_columns()
            grid.doItemsLayout()
            columns = max(1, (grid.maximumViewportSize().width()
                             - grid.verticalScrollBar().sizeHint().width()) // CARD_WIDTH)
            rect = grid.visualItemRect(grid.item(columns - 1))
            self.assertLessEqual(grid.viewport().width() - rect.right() - 1,
                                 12 + grid.verticalScrollBar().sizeHint().width() + columns)
            self.assertGreaterEqual(rect.left(), 0)
            self.assertLess(rect.right(), grid.viewport().width())
            self.assertEqual(grid.itemWidget(grid.item(0)).width(), grid.item(0).sizeHint().width())
        grid.close()


if __name__ == '__main__':
    unittest.main()
