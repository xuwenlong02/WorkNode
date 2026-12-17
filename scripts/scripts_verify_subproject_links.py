"""One task links many directories, persistent menus, safe reopening and legacy recovery."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PyQt6.QtWidgets import QMenu
from core.project.subproject import create_subproject, task_snapshot
from core.project.subproject_links import linked_subprojects, register_subproject, discover_subprojects
from core.project.project_manager import ensure_project
from scripts import scripts_verify_subproject as fixtures
from ui.components.work_tree_menu import build_menu, add_subproject_menu


class LinkTests(unittest.TestCase):
    setUp = fixtures.SubprojectTests.setUp

    @classmethod
    def setUpClass(cls):
        fixtures.SubprojectTests.setUpClass()

    def test_many_children_stay_isolated_by_task_and_persist(self):
        first = create_subproject(self.parent, self.target, fixtures.DOCUMENT, (0, 0))
        second = self.parent / 'second/module'
        second.mkdir(parents=True)
        create_subproject(self.parent, second, fixtures.DOCUMENT, (0, 0))
        third = self.parent / 'third'
        third.mkdir()
        create_subproject(self.parent, third, fixtures.DOCUMENT, (0, 1))
        rows = linked_subprojects(self.parent, fixtures.DOCUMENT, (0, 0))
        self.assertEqual({row['directory'] for row in rows}, {str(self.target), str(second)})
        self.assertEqual(linked_subprojects(self.parent, fixtures.DOCUMENT, (0, 1))[0]['directory'], str(third))
        self.assertFalse(linked_subprojects(self.parent, fixtures.DOCUMENT, ()))
        data = json.loads((self.parent / '.worknode/subprojects.json').read_text(encoding='utf-8'))
        self.assertEqual(len(data), 3)
        self.assertEqual(len({row['id'] for row in data}), 3)

    def test_registration_deduplicates_same_canonical_directory(self):
        create_subproject(self.parent, self.target, fixtures.DOCUMENT, (0, 0))
        register_subproject(self.parent, self.target / '../module', fixtures.DOCUMENT, (0, 0))
        self.assertEqual(len(linked_subprojects(self.parent, fixtures.DOCUMENT, (0, 0))), 1)

    def test_status_and_body_changes_do_not_drop_links(self):
        create_subproject(self.parent, self.target, fixtures.DOCUMENT, (0, 0))
        changed = fixtures.DOCUMENT.replace('正在进行', '已完成').replace('Keep this comment.', 'New task requirements.')
        self.assertEqual(len(linked_subprojects(self.parent, changed, (0, 0))), 1)
        self.assertFalse(linked_subprojects(self.parent, changed, (0, 1)))

    def test_inserted_heading_does_not_move_link_to_a_same_named_neighbor(self):
        create_subproject(self.parent, self.target, fixtures.DOCUMENT, (0, 0))
        changed = fixtures.DOCUMENT.replace('## Duplicate [正在进行]', '## Inserted\nDifferent content.\n\n## Duplicate [正在进行]')
        self.assertEqual(len(linked_subprojects(self.parent, changed, (0, 1))), 1)
        self.assertFalse(linked_subprojects(self.parent, changed, (0, 0)))
        self.assertFalse(linked_subprojects(self.parent, changed, (0, 2)))

    def test_deleted_task_is_not_assigned_to_surviving_duplicate(self):
        create_subproject(self.parent, self.target, fixtures.DOCUMENT, (0, 0))
        deleted = '# Main plan\n\n## Duplicate [未开始]\nSecond task only.\n'
        self.assertFalse(linked_subprojects(self.parent, deleted, (0, 0)))

    def test_rename_is_retained_across_later_body_edits(self):
        create_subproject(self.parent, self.target, fixtures.DOCUMENT, (0, 0))
        changed = fixtures.DOCUMENT.replace('## Duplicate [正在进行]', '## Renamed [正在进行]')
        self.assertEqual(len(linked_subprojects(self.parent, changed, (0, 0))), 1)
        changed = changed.replace('Keep this comment.', 'Changed body after rename.')
        self.assertEqual(len(linked_subprojects(self.parent, changed, (0, 0))), 1)

    def test_legacy_subproject_is_discovered_from_immediate_directory_or_open_external_tab(self):
        from core.project.config_inheritance import inherit_parent_config
        copied = task_snapshot(fixtures.DOCUMENT, (0, 1))
        inherit_parent_config(str(self.target), parent_dir=str(self.parent))
        (self.target / '.worknode/schedule.md').write_text(copied, encoding='utf-8')
        external = self.root / 'external'
        external.mkdir()
        inherit_parent_config(str(external), parent_dir=str(self.parent))
        (external / '.worknode/schedule.md').write_text(fixtures.DOCUMENT, encoding='utf-8')
        discover_subprojects(self.parent, fixtures.DOCUMENT, [str(external)])
        self.assertEqual(linked_subprojects(self.parent, fixtures.DOCUMENT, (0, 1))[0]['directory'], str(self.target))
        self.assertEqual(linked_subprojects(self.parent, fixtures.DOCUMENT, ())[0]['directory'], str(external))
        discover_subprojects(self.parent, fixtures.DOCUMENT, [str(external)])
        self.assertEqual(len(linked_subprojects(self.parent, fixtures.DOCUMENT, (0, 1))), 1)

    def test_workflow_copy_is_recovered_if_association_record_is_missing(self):
        create_subproject(self.parent, self.target, fixtures.DOCUMENT, (0, 0))
        (self.parent / '.worknode/subprojects.json').unlink()
        discover_subprojects(self.parent, fixtures.DOCUMENT, [])
        rows = linked_subprojects(self.parent, fixtures.DOCUMENT, (0, 0))
        self.assertEqual([row['directory'] for row in rows], [str(self.target)])

    def test_legacy_two_task_template_is_recovered_if_association_record_is_missing(self):
        create_subproject(self.parent, self.target, fixtures.DOCUMENT, (0, 0))
        from core.project.subproject_links import _legacy_schedule
        for include_title in (False, True):
            with self.subTest(include_title=include_title):
                schedule = _legacy_schedule(task_snapshot(
                    fixtures.DOCUMENT, (0, 0), include_title=include_title))
                (self.target / '.worknode/schedule.md').write_text(schedule, encoding='utf-8')
                (self.parent / '.worknode/subprojects.json').unlink()
                discover_subprojects(self.parent, fixtures.DOCUMENT, [])
                rows = linked_subprojects(self.parent, fixtures.DOCUMENT, (0, 0))
                self.assertEqual(len(rows), 1)
                self.assertEqual(rows[0]['directory'], str(self.target))

    def test_menu_shows_distinct_paths_opens_correct_child_and_disables_missing(self):
        opened = []
        rows = [dict(name='module', directory=str(self.target), available=True, reason=''),
                dict(name='module', directory=str(self.root / 'missing/module'), available=False, reason='目录不存在')]
        parent_menu = build_menu(None, {'create_subproject': lambda: None})
        self.addCleanup(parent_menu.close)
        linked = Mock()
        sub = add_subproject_menu(parent_menu, rows, opened.append, linked)
        self.assertIn('2', sub.title())
        self.assertIn(str(self.target), sub.actions()[0].toolTip())
        self.assertIn(str(self.root / 'missing/module'), sub.actions()[1].toolTip())
        self.assertEqual(sub.actions()[0].data(), str(self.target))
        self.assertIn('module', sub.actions()[0].text())
        self.assertFalse(sub.actions()[1].isEnabled())
        sub.actions()[0].trigger()
        self.assertEqual(opened, [str(self.target)])
        sub.actions()[-1].trigger()
        linked.assert_called_once()
        self.assertTrue(any(action.data() == 'create_subproject' for action in parent_menu.actions()))

    def test_reopen_preserves_child_plan_config_and_session(self):
        from ui.start_work import StartWorkPanel
        child = create_subproject(self.parent, self.target, fixtures.DOCUMENT, (0, 0))
        plan = self.target / '.worknode/schedule.md'
        plan.write_text('## Child edited task\nKeep independent progress.\n', encoding='utf-8')
        config = (self.target / '.worknode/settings.yaml').read_bytes()
        opened = []
        def open_existing(path):
            opened.append(ensure_project(path))
        fake = SimpleNamespace(_main_window=SimpleNamespace(open_project_dir=open_existing))
        StartWorkPanel._open_task_subproject(fake, str(self.target))
        self.assertEqual(opened[0].session_id, child.session_id)
        self.assertIn('Child edited task', plan.read_text(encoding='utf-8'))
        self.assertEqual((self.target / '.worknode/settings.yaml').read_bytes(), config)

    def test_missing_child_is_listed_without_recreating_it(self):
        create_subproject(self.parent, self.target, fixtures.DOCUMENT, (0, 0))
        (self.target / '.worknode/schedule.md').unlink()
        row = linked_subprojects(self.parent, fixtures.DOCUMENT, (0, 0))[0]
        self.assertFalse(row['available'])
        self.assertIn('任务计划', row['reason'])
        self.assertFalse((self.target / '.worknode/schedule.md').exists())

    def test_parallel_child_creation_keeps_both_task_links(self):
        from concurrent.futures import ThreadPoolExecutor
        other = self.parent / 'parallel'
        other.mkdir()
        def create(directory):
            return create_subproject(self.parent, directory, fixtures.DOCUMENT, (0, 0))
        with ThreadPoolExecutor(max_workers=2) as pool:
            list(pool.map(create, [self.target, other]))
        self.assertEqual({row['directory'] for row in linked_subprojects(self.parent, fixtures.DOCUMENT, (0, 0))}, {str(self.target), str(other)})

    def test_corrupt_link_record_does_not_create_unlinked_child(self):
        (self.parent / '.worknode/subprojects.json').write_text('[', encoding='utf-8')
        with self.assertRaises(ValueError):
            create_subproject(self.parent, self.target, fixtures.DOCUMENT, (0, 0))
        self.assertFalse((self.target / '.worknode').exists())

    def test_manual_link_routes_to_selected_existing_child_without_copying_tasks(self):
        from ui.start_work import StartWorkPanel
        from core.project.schedule_parser import parse_schedule
        create_subproject(self.parent, self.target, fixtures.DOCUMENT, (0, 0))
        child_plan = self.target / '.worknode/schedule.md'
        child_plan.write_text('## Independent task changes\n', encoding='utf-8')
        step = parse_schedule(str(self.parent / '.worknode/schedule.md')).children[0].children[1]
        opened = []
        fake = SimpleNamespace(_project=SimpleNamespace(local_path=str(self.parent)),
                               editor=SimpleNamespace(document_text=lambda: fixtures.DOCUMENT),
                               _open_task_subproject=opened.append)
        with patch('ui.start_work.QFileDialog.getExistingDirectory', return_value=str(self.target)):
            StartWorkPanel._link_existing_subproject(fake, step)
        self.assertEqual(opened, [str(self.target)])
        self.assertEqual(child_plan.read_text(encoding='utf-8'), '## Independent task changes\n')
        self.assertEqual(len(linked_subprojects(self.parent, fixtures.DOCUMENT, (0, 1))), 1)


if __name__ == '__main__':
    unittest.main()
