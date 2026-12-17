"""Home-page child navigation: real Qt widgets, temporary projects, no WebEngine."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QMenu

from core.project.subproject_links import project_subprojects, register_subproject
import ui.project_picker as picker_module
from ui.project_picker import ProjectPickerPage


DOCUMENT = '# First\nFirst task.\n\n# Second\nSecond task.\n'


class HomeSubprojectsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication(sys.argv)

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='home child projects ')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.workspace = self.root / 'workspace'
        self.parent = self.workspace / 'parent'
        self.empty = self.workspace / 'empty'
        for project in (self.parent, self.empty):
            (project / '.worknode').mkdir(parents=True)
            (project / '.worknode/schedule.md').write_text(DOCUMENT, encoding='utf-8')

    def child(self, directory, task_path=(0,)):
        directory = directory.resolve()
        (directory / '.worknode').mkdir(parents=True)
        (directory / '.worknode/schedule.md').write_text('# Child work\nKeep child changes.\n', encoding='utf-8')
        (directory / '.worknode/.base_dir_project').touch()
        register_subproject(self.parent, directory, DOCUMENT, task_path)
        return directory

    def page(self):
        patches = (
            patch.object(picker_module, 'load_settings', return_value=SimpleNamespace(workspace_dir=str(self.workspace))),
            patch.object(picker_module, 'project_entries', return_value=['parent', 'empty']),
            patch.object(picker_module, 'is_claude_running', return_value=False),
        )
        for patched in patches:
            patched.start()
            self.addCleanup(patched.stop)
        page = ProjectPickerPage()
        self.addCleanup(page.close)
        page.refresh()
        return page

    @staticmethod
    def card(page, name='parent'):
        for index in range(page.project_list.count()):
            item = page.project_list.item(index)
            if item.data(Qt.ItemDataRole.UserRole) == name:
                return page.project_list.itemWidget(item)
        raise AssertionError('Missing card: ' + name)

    def test_home_aggregates_tasks_external_children_and_duplicate_directory_read_only(self):
        local = self.child(self.parent / 'modules/demo')
        external = self.child(self.root / 'other/demo', (1,))
        links = self.parent / '.worknode/subprojects.json'
        rows = json.loads(links.read_text(encoding='utf-8'))
        rows.append(dict(rows[0]))
        links.write_text(json.dumps(rows), encoding='utf-8')
        before = links.read_bytes()
        # Home navigation must not depend on source tasks still existing.
        (self.parent / '.worknode/schedule.md').write_text('# Renamed task\n', encoding='utf-8')
        children = project_subprojects(self.parent)
        self.assertEqual({row['directory'] for row in children}, {str(local), str(external)})
        self.assertEqual(len(children), 2)
        self.assertTrue(all(row['available'] for row in children))
        self.assertEqual(links.read_bytes(), before)

    def test_legacy_immediate_child_is_visible_without_migrating_links(self):
        child = self.parent / 'legacy'
        (child / '.worknode').mkdir(parents=True)
        (child / '.worknode/schedule.md').write_text('# Modified child task\n', encoding='utf-8')
        metadata = {'__worknode_inheritance__': {'explicit_parent': True, 'parent': str(self.parent)}}
        (child / '.worknode/settings.yaml').write_text(json.dumps(metadata), encoding='utf-8')
        unrelated = self.parent / 'unrelated'
        (unrelated / '.worknode').mkdir(parents=True)
        (unrelated / '.worknode/settings.yaml').write_text('{"__worknode_inheritance__": []}', encoding='utf-8')
        self.assertEqual([row['directory'] for row in project_subprojects(self.parent)], [str(child)])
        self.assertFalse((self.parent / '.worknode/subprojects.json').exists())

    def test_missing_children_are_listed_with_a_reason_and_never_recreated(self):
        missing = self.child(self.root / 'missing')
        no_schedule = self.child(self.root / 'no schedule', (1,))
        (missing / '.worknode/.base_dir_project').unlink()
        (missing / '.worknode/schedule.md').unlink()
        (missing / '.worknode').rmdir()
        missing.rmdir()
        (no_schedule / '.worknode/schedule.md').unlink()
        rows = {row['directory']: row for row in project_subprojects(self.parent)}
        self.assertFalse(rows[str(missing)]['available'])
        self.assertEqual(rows[str(missing)]['reason'], '目录不存在')
        self.assertEqual(rows[str(no_schedule)]['reason'], '任务计划不存在')
        self.assertFalse(missing.exists())

    def test_child_button_opens_only_the_selected_child_and_preserves_its_files(self):
        child = self.child(self.root / 'outside/child')
        snapshot = (child / '.worknode/schedule.md').read_bytes()
        page = self.page()
        card = self.card(page)
        self.assertFalse(card._subprojects_button.isHidden())
        self.assertIn('子项目（1）', card._subprojects_button.text())
        self.assertTrue(self.card(page, 'empty')._subprojects_button.isHidden())
        opened, actions = [], []
        page.open_project_requested.connect(opened.append)
        def choose(menu, point):
            actions.extend(menu.actions())
            next(action for action in menu.actions() if action.data() == str(child)).trigger()
        with patch.object(QMenu, 'exec', choose):
            QTest.mouseClick(card._subprojects_button, Qt.MouseButton.LeftButton)
        self.assertEqual(opened, [str(child)])
        self.assertEqual(actions[0].data(), str(child))
        self.assertEqual((child / '.worknode/schedule.md').read_bytes(), snapshot)
        card.clicked.emit()
        self.assertEqual(opened, [str(child), 'parent'])

    def test_menu_distinguishes_same_names_and_disables_unavailable_child(self):
        first = self.child(self.root / 'a/demo')
        second = self.child(self.root / 'b/demo', (1,))
        (second / '.worknode/schedule.md').unlink()
        page = self.page()
        opened, captured = [], {}
        page.open_project_requested.connect(opened.append)
        def inspect(menu, point):
            for action in menu.actions():
                captured[action.data()] = (action.isEnabled(), action.text(), action.toolTip())
        with patch.object(QMenu, 'exec', inspect):
            self.card(page)._subprojects_button.click()
        self.assertEqual(set(captured), {str(first), str(second)})
        self.assertTrue(captured[str(first)][0])
        self.assertFalse(captured[str(second)][0])
        self.assertIn('任务计划不存在', captured[str(second)][1])
        self.assertIn(str(first), captured[str(first)][2])
        self.assertFalse(opened)

    def test_click_reloads_children_and_rechecks_missing_schedule_before_open(self):
        first = self.child(self.root / 'first')
        page = self.page()
        second = self.child(self.root / 'second', (1,))
        captured = []
        with patch.object(QMenu, 'exec', lambda menu, point: captured.extend(a.data() for a in menu.actions())):
            self.card(page)._subprojects_button.click()
        self.assertEqual(set(captured), {str(first), str(second)})
        self.assertIn('子项目（2）', self.card(page)._subprojects_button.text())
        opened = []
        page.open_project_requested.connect(opened.append)
        (second / '.worknode/schedule.md').unlink()
        with patch.object(picker_module.QMessageBox, 'warning') as warning:
            page._open_subproject(str(second))
        warning.assert_called_once()
        self.assertFalse(opened)
        self.assertFalse((second / '.worknode/schedule.md').exists())

    def test_long_child_menu_shows_leaf_and_opens_the_absolute_directory(self):
        from ui.components.work_tree_menu import add_subproject_menu
        child = self.child(self.root / ('nested-' * 9) / '末端项目')
        opened = []
        parent = QMenu()
        menu = add_subproject_menu(parent, project_subprojects(self.parent), opened.append)
        action = menu.actions()[0]
        self.assertEqual(action.text(), child.name)
        self.assertIn(str(child), action.toolTip())
        action.trigger()
        self.assertEqual(opened, [str(child)])

    def test_corrupt_links_have_a_visible_error_without_breaking_parent_navigation(self):
        (self.parent / '.worknode/subprojects.json').write_text('[', encoding='utf-8')
        page = self.page()
        card = self.card(page)
        self.assertFalse(card._subprojects_button.isHidden())
        self.assertIn('读取失败', card._subprojects_button.text())
        with patch.object(picker_module.QMessageBox, 'warning') as warning:
            card._subprojects_button.click()
        warning.assert_called_once()
        opened = []
        page.open_project_requested.connect(opened.append)
        card.clicked.emit()
        self.assertEqual(opened, ['parent'])

    def test_home_visibility_refreshes_new_child_count(self):
        page = self.page()
        self.assertTrue(self.card(page)._subprojects_button.isHidden())
        self.child(self.root / 'new child')
        # QWidget's event handler is exercised by showing the widget; no event pump.
        page.show()
        self.assertIn('子项目（1）', self.card(page)._subprojects_button.text())


if __name__ == '__main__':
    unittest.main()
