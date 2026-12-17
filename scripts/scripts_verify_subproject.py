"""Inherited workflows, copied content, independent workspaces and menu/dialog routing."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
import yaml
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PyQt6.QtWidgets import QApplication, QDialog, QLabel, QPushButton
from core.ai_module.ai_config import AIProjectConfig, load_config, save_config
from core.project.config_inheritance import find_parent_project, inherit_parent_config
from core.project.ai_config_sync import read_parent_section
from core.project.project_manager import ensure_project, BASE_DIR_PROJECT_SENTINEL
from core.project.schedule_parser import parse_schedule
from core.project.subproject import create_subproject, task_snapshot, validate_directory
from core.project.workflow_policy import INITIAL_WORKFLOW
from ui.components.create_subproject_dialog import CreateSubprojectDialog
from ui.components.work_tree_menu import build_menu
from ui.widgets.menu_icons import menu_entry


DOCUMENT = '''Preamble stays verbatim.
# Main plan
Intro paragraph.

## Duplicate [正在进行]
> Keep this comment.
@SKILLS example-skill
```gitbash
# Shell comment is not a task heading.
git status
```
### Nested
```flowref name="release"
Private prompt.
```

## Duplicate [未开始]
Second task only.
'''


class SubprojectTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='wb_subproject_')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.parent = self.root / 'parent'
        self.parent.mkdir()
        save_config(str(self.parent), AIProjectConfig(model='parent-model', project_spec='parent spec',
                    skills=['release'], project_context={'workflow': INITIAL_WORKFLOW}))
        (self.parent / '.worknode/schedule.md').write_text(DOCUMENT, encoding='utf-8')
        (self.parent / '.worknode/session_id.txt').write_text('parent-session', encoding='utf-8')
        (self.parent / '.worknode/results').mkdir()
        (self.parent / '.worknode/results/previous.md').write_text('parent history', encoding='utf-8')
        self.target = self.parent / 'module'
        self.target.mkdir()
        initializer = patch('core.project.project_manager._init_claude_session')
        initializer.start()
        self.addCleanup(initializer.stop)
        def immediate(fn, ready, failed):
            try:
                value = fn()
            except Exception as error:
                failed(str(error))
            else:
                ready(value)
        worker = patch('ui.start_work.run_cpu', side_effect=immediate)
        worker.start()
        self.addCleanup(worker.stop)

    def test_root_copies_all_task_text_and_creates_independent_workspace(self):
        original = (self.parent / '.worknode/schedule.md').read_bytes()
        source_settings = (self.parent / '.worknode/settings.yaml').read_bytes()
        project = create_subproject(self.parent, self.target, DOCUMENT)
        self.assertEqual([step.title for step in project.root_step.children], ['需求分析', '开发设计', '测试验证', '交付'])
        self.assertTrue(all(step.level == 1 for step in project.root_step.children))
        self.assertTrue(all(step.status.value == '未开始' for step in project.root_step.children))
        initial = Path(project.schedule_path).read_text(encoding='utf-8')
        self.assertIn('Preamble stays verbatim.', initial)
        self.assertIn('## Main plan', initial)
        self.assertIn('### Duplicate [正在进行]', initial)
        self.assertIn('#### Nested', initial)
        self.assertIn('# Shell comment is not a task heading.', initial)
        self.assertNotEqual(project.session_id, 'parent-session')
        self.assertEqual(load_config(str(self.target)).model, 'parent-model')
        self.assertTrue((self.target / '.worknode' / BASE_DIR_PROJECT_SENTINEL).is_file())
        self.assertFalse((self.target / '.worknode/results/previous.md').exists())
        self.assertEqual((self.parent / '.worknode/schedule.md').read_bytes(), original)
        self.assertEqual((self.parent / '.worknode/settings.yaml').read_bytes(), source_settings)
        self.assertEqual(ensure_project(str(self.target)).session_id, project.session_id)
        self.assertEqual(Path(project.schedule_path).read_text(encoding='utf-8'), initial)

    def test_task_subtree_preserves_fences_children_metadata_and_duplicate_identity(self):
        copied = task_snapshot(DOCUMENT, (0, 0))
        self.assertTrue(copied.startswith('## Duplicate [正在进行]'))
        self.assertIn('# Shell comment is not a task heading.', copied)
        self.assertIn('### Nested', copied)
        self.assertIn('@SKILLS example-skill', copied)
        self.assertIn('Private prompt.', copied)
        self.assertNotIn('Second task only.', copied)
        self.assertEqual(task_snapshot(DOCUMENT, (0, 1)), '## Duplicate [未开始]\nSecond task only.\n')
        project = create_subproject(self.parent, self.target, DOCUMENT, (0, 0))
        initial = Path(project.schedule_path).read_text(encoding='utf-8')
        self.assertIn('> Keep this comment.\n@SKILLS example-skill\n```gitbash\n# Shell comment is not a task heading.\ngit status\n```', initial)
        self.assertIn('```flowref name="release"\nPrivate prompt.\n```', initial)
        self.assertNotIn('Duplicate', initial)
        self.assertNotIn('Second task only.', initial)
        self.assertEqual([step.title for step in project.root_step.children], ['需求分析', '开发设计', '测试验证', '交付'])
        self.assertEqual(project.root_step.children[0].children[0].title, 'Nested')
        self.assertEqual(project.root_step.children[0].children[0].level, 2)

    def test_level_three_task_is_nested_and_code_fence_headings_are_unchanged(self):
        document = '### Source task [已完成]\nDescription.\n````markdown\n# Sample\n```gitbash\n# Shell\n```\n````\n'
        project = create_subproject(self.parent, self.target, document, (0,))
        self.assertEqual(len(project.root_step.children), 4)
        intro, work = project.root_step.children[:2]
        self.assertEqual(intro.children, [])
        self.assertEqual(work.level, 1)
        raw = Path(project.schedule_path).read_text(encoding='utf-8')
        self.assertNotIn('Source task', raw)
        self.assertIn('Description.', raw)
        self.assertIn('````markdown\n# Sample\n```gitbash\n# Shell\n```\n````', raw)
        self.assertEqual(intro.status.value, '未开始')

    def test_body_only_snapshot_preserves_newlines_and_child_headings(self):
        document = '## Source [已完成]\r\n\r\nBody.\r\n### Child\r\n```markdown\r\n# Example\r\n```\r\n'
        body = task_snapshot(document, (0,), include_title=False)
        self.assertEqual(body, document.split('\r\n', 1)[1])
        self.assertEqual(task_snapshot(document, (), include_title=False), document)
        self.assertEqual(task_snapshot('# Title only', (0,), include_title=False), '')

    def test_unclosed_fence_cannot_swallow_later_stages(self):
        with self.assertRaises(ValueError):
            create_subproject(self.parent, self.target, '# Source\n```gitbash\necho test\n')
        self.assertFalse((self.target / '.worknode').exists())

    def test_external_directory_records_actual_parent_for_later_page_sync(self):
        external = self.root / 'unrelated/module'
        external.mkdir(parents=True)
        save_config(str(external.parent), AIProjectConfig(model='wrong-nearest-parent'))
        create_subproject(self.parent, external, DOCUMENT)
        self.assertEqual(find_parent_project(str(external)), self.parent)
        self.assertEqual(load_config(str(external)).model, 'parent-model')
        _, values = read_parent_section(str(external), '模型')
        self.assertEqual(values['model'], 'parent-model')
        parent = load_config(str(self.parent))
        parent.model = 'updated-parent'
        save_config(str(self.parent), parent)
        inherit_parent_config(str(external))
        self.assertEqual(load_config(str(external)).model, 'updated-parent')

    def test_detached_parent_keeps_child_configuration_without_syncing_unrelated_defaults(self):
        external = self.root / 'external'
        external.mkdir()
        create_subproject(self.parent, external, DOCUMENT)
        (self.parent / '.worknode').rename(self.parent / '.worknode-offline')
        self.assertIsNone(inherit_parent_config(str(external)))
        self.assertEqual(load_config(str(external)).model, 'parent-model')
        self.assertIsNotNone(ensure_project(str(external)))
        with self.assertRaises(ValueError):
            read_parent_section(str(external), '模型')

    def test_existing_plan_current_directory_and_ancestors_are_not_overwritten(self):
        (self.target / '.worknode').mkdir()
        plan = self.target / '.worknode/schedule.md'
        plan.write_text('existing plan', encoding='utf-8')
        for directory in (self.parent, self.root, self.target):
            with self.subTest(directory=directory), self.assertRaises(ValueError):
                create_subproject(self.parent, directory, DOCUMENT)
        self.assertEqual(plan.read_text(encoding='utf-8'), 'existing plan')
        self.assertFalse((self.target / '.worknode/settings.yaml').exists())

    def test_invalid_parent_or_task_does_not_create_child_files(self):
        for path in (None, (9,)):
            with self.assertRaises(ValueError):
                create_subproject(self.parent, self.target, DOCUMENT, path)
        self.assertFalse((self.target / '.worknode').exists())
        (self.parent / '.worknode/settings.yaml').write_text('model: [', encoding='utf-8')
        with self.assertRaises(yaml.YAMLError):
            create_subproject(self.parent, self.target, DOCUMENT)
        self.assertFalse((self.target / '.worknode').exists())

    def test_dialog_cancel_is_read_only_and_confirm_requires_valid_directory(self):
        dialog = CreateSubprojectDialog(str(self.parent), 'Main plan', whole_project=True)
        self.addCleanup(dialog.close)
        labels = '\n'.join(label.text() for label in dialog.findChildren(QLabel))
        self.assertIn('需求分析 → 开发设计 → 测试验证 → 交付', labels)
        self.assertNotIn('了解项目', labels)
        dialog._accept()
        self.assertNotEqual(dialog.result(), QDialog.DialogCode.Accepted)
        self.assertTrue(dialog.error.text())
        dialog.directory_edit.setText(str(self.target))
        dialog.reject()
        self.assertFalse((self.target / '.worknode').exists())
        dialog._accept()
        self.assertEqual(dialog.result(), QDialog.DialogCode.Accepted)
        self.assertEqual(Path(dialog.directory()), self.target)
        self.assertTrue(all(not button.icon().isNull() and not button.styleSheet() for button in dialog.findChildren(QPushButton)))

    def test_menu_action_routes_and_copies_current_editor_document(self):
        menu_handler = Mock()
        menu = build_menu(None, {'create_subproject': menu_handler})
        self.addCleanup(menu.close)
        action = next(action for action in menu.actions() if action.data() == 'create_subproject')
        self.assertEqual(menu_entry(action, menu, action.text())[0], "folder")
        action.trigger()
        menu_handler.assert_called_once()
        from ui.start_work import StartWorkPanel
        source = self.parent / '.worknode/schedule.md'
        step = parse_schedule(str(source)).children[0].children[0]
        latest = DOCUMENT.replace('Keep this comment.', 'Latest saved editor comment.')
        fake = SimpleNamespace(_project=SimpleNamespace(local_path=str(self.parent), name='parent'),
                               _main_window=SimpleNamespace(open_project_dir=Mock()),
                               editor=SimpleNamespace(save_if_modified=lambda: True, current_step=step, document_text=lambda: latest),
                               log_signal=SimpleNamespace(emit=Mock()))
        dialog = SimpleNamespace(exec=lambda: QDialog.DialogCode.Accepted, directory=lambda: str(self.target))
        with patch('ui.components.create_subproject_dialog.CreateSubprojectDialog', return_value=dialog):
            StartWorkPanel._on_tree_create_subproject(fake, step)
        self.assertIn('Latest saved editor comment.', (self.target / '.worknode/schedule.md').read_text(encoding='utf-8'))
        fake._main_window.open_project_dir.assert_called_once_with(str(self.target))

    def test_menu_cancel_and_failed_source_save_do_not_create_project(self):
        from ui.start_work import StartWorkPanel
        step = parse_schedule(str(self.parent / '.worknode/schedule.md'))
        fake = SimpleNamespace(_project=SimpleNamespace(local_path=str(self.parent), name='parent'),
                               _main_window=SimpleNamespace(open_project_dir=Mock()),
                               editor=SimpleNamespace(save_if_modified=lambda: True, current_step=step, document_text=lambda: DOCUMENT),
                               log_signal=SimpleNamespace(emit=Mock()))
        dialog = SimpleNamespace(exec=lambda: QDialog.DialogCode.Rejected)
        with patch('ui.components.create_subproject_dialog.CreateSubprojectDialog', return_value=dialog):
            StartWorkPanel._on_tree_create_subproject(fake, step)
        self.assertFalse((self.target / '.worknode').exists())
        fake._main_window.open_project_dir.assert_not_called()
        fake.editor.save_if_modified = lambda: False
        with patch('ui.components.create_subproject_dialog.CreateSubprojectDialog') as factory:
            StartWorkPanel._on_tree_create_subproject(fake, step)
        factory.assert_not_called()

    def test_deep_copy_runs_in_background_and_captures_original_task_before_switching(self):
        from ui.start_work import StartWorkPanel
        step = parse_schedule(str(self.parent / '.worknode/schedule.md')).children[0].children[0]
        fake = SimpleNamespace(_project=SimpleNamespace(local_path=str(self.parent), name='parent'),
            _main_window=SimpleNamespace(open_project_dir=Mock()),
            editor=SimpleNamespace(save_if_modified=lambda: True, current_step=step, document_text=lambda: DOCUMENT),
            log_signal=SimpleNamespace(emit=Mock()))
        jobs = []
        dialog = SimpleNamespace(exec=lambda: QDialog.DialogCode.Accepted, directory=lambda: str(self.target))
        with patch('ui.components.create_subproject_dialog.CreateSubprojectDialog', return_value=dialog), \
             patch('ui.start_work.run_cpu', side_effect=lambda fn, ready, failed: jobs.append((fn, ready, failed))):
            StartWorkPanel._on_tree_create_subproject(fake, step)
            self.assertTrue(fake._subproject_creation_pending)
            self.assertFalse((self.target / '.worknode/schedule.md').exists())
            StartWorkPanel._on_tree_create_subproject(fake, step)
            self.assertEqual(len(jobs), 1)
        fake._project = SimpleNamespace(local_path=str(self.root / 'other'), name='other')
        fake.editor.document_text = lambda: '# Other project\n'
        jobs[0][1](jobs[0][0]())
        self.assertFalse(fake._subproject_creation_pending)
        fake._main_window.open_project_dir.assert_called_once_with(str(self.target))
        self.assertIn('Keep this comment.', (self.target / '.worknode/schedule.md').read_text(encoding='utf-8'))

    def test_failed_background_copy_reports_error_and_releases_busy_state(self):
        from ui.start_work import StartWorkPanel
        step = parse_schedule(str(self.parent / '.worknode/schedule.md'))
        fake = SimpleNamespace(_project=SimpleNamespace(local_path=str(self.parent), name='parent'),
            _main_window=SimpleNamespace(open_project_dir=Mock()),
            editor=SimpleNamespace(save_if_modified=lambda: True, current_step=step, document_text=lambda: DOCUMENT),
            log_signal=SimpleNamespace(emit=Mock()))
        jobs = []
        dialog = SimpleNamespace(exec=lambda: QDialog.DialogCode.Accepted, directory=lambda: str(self.target))
        with patch('ui.components.create_subproject_dialog.CreateSubprojectDialog', return_value=dialog), \
             patch('ui.start_work.run_cpu', side_effect=lambda fn, ready, failed: jobs.append((fn, ready, failed))), \
             patch('ui.start_work.QMessageBox.warning') as warning:
            StartWorkPanel._on_tree_create_subproject(fake, step)
            jobs[0][2]('完整会话复制失败')
        self.assertFalse(fake._subproject_creation_pending)
        warning.assert_called_once_with(fake, '创建子项目失败', '完整会话复制失败')
        fake._main_window.open_project_dir.assert_not_called()


if __name__ == '__main__':
    unittest.main()
