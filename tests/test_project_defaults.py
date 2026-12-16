"""Real scan merge/persistence and owned read-only UI runs, without model calls."""
import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PyQt6.QtCore import QCoreApplication, Qt
from PyQt6.QtWidgets import QApplication, QDialog

from core.ai_module.ai_config import AIProjectConfig, load_config, save_config
from core.ai_module.project_context import build_project_context, settings_write_violation, bind_project_context
from core.ai_module.config import AIConfig
from core.specifications.project_defaults import (FIELDS, parse_defaults, merge_defaults,
    scan_prompt, scan_revision, save_defaults)
from core.documents.working_copy import SaveConflict
from ui.components.project_defaults_dialog import ProjectDefaultsDialog
from ui.start_work import StartWorkPanel


def generated(version='v1'):
    return {key: '# ' + key + '\n' + version + '\nSource: README.md' for key in FIELDS}


class ProjectDefaultsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if QApplication.instance() is None:
            QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.root = Path(self.folder.name)
        (self.root/'README.md').write_text('# Example project', encoding='utf-8')

    def test_default_focus_is_project_root_without_restricting_outside_writes(self):
        config = AIProjectConfig()
        self.assertEqual(config.project_context['code_roots'], ['.'])
        snapshot = build_project_context(self.root)
        self.assertEqual(snapshot['code_roots'], [str(self.root)])
        bound = bind_project_context(AIConfig(cwd=str(self.root)))
        self.assertFalse(settings_write_violation(bound, self.root/'src/new.py'))
        self.assertFalse(settings_write_violation(bound, self.root.parent/'other/new.py'))

    def test_actual_upstream_assets_and_strict_output_schema_are_used(self):
        prompt = scan_prompt(self.root)
        self.assertIn('You are updating the project constitution', prompt)
        self.assertTrue('Identify underspecified areas' in prompt)
        self.assertIn('Create a specification', prompt)
        self.assertTrue('/speckit.converge' in prompt)
        self.assertEqual(parse_defaults('```json\n'+json.dumps(generated())+'\n```'), generated())
        for value in (dict(generated(), code_roots=['/']), {**generated(), 'requirements': ''},
                      {**generated(), 'acceptance': 42}):
            with self.assertRaises(ValueError):
                parse_defaults(json.dumps(value))
        with self.assertRaises(ValueError):
            parse_defaults('{"project_spec":"a","project_spec":"b"}')

    def test_three_way_refresh_preserves_custom_text_clear_references_and_scope(self):
        first, updated, kept = merge_defaults(AIProjectConfig(), generated())
        self.assertEqual(len(updated), 5)
        self.assertEqual(kept, [])
        first.project_spec = 'Human project rules'
        first.project_context['requirements']['text'] = ''  # Intentional clearing remains an edit.
        first.project_context['acceptance']['file'] = 'README.md'
        first.project_context['code_roots'] = ['src']
        second, updated, kept = merge_defaults(first, generated('v2'))
        self.assertEqual(set(updated), {'requirements_design', 'development_design'})
        self.assertEqual(second.project_spec, 'Human project rules')
        self.assertEqual(second.project_context['requirements']['text'], '')
        self.assertEqual(second.project_context['acceptance'], first.project_context['acceptance'])
        self.assertEqual(second.project_context['code_roots'], ['src'])
        third, _, _ = merge_defaults(second, generated('v3'))
        self.assertEqual(third.project_context['requirements']['text'], '')
        self.assertEqual(third.project_context['development_design']['text'], generated('v3')['development_design'])
        self.assertEqual(first.project_context['development_design']['text'], generated()['development_design'])

    def test_save_patches_only_project_fields_and_refuses_concurrent_changes(self):
        save_config(str(self.root), AIProjectConfig(model='custom-model', project_spec='Human rules'))
        path = self.root/'.worknode/settings.yaml'
        original = path.read_text(encoding='utf-8')
        path.write_text(original + '\ncustom_setting: keep-me\n', encoding='utf-8')
        expected = scan_revision(self.root)
        config, _, _ = save_defaults(self.root, generated(), expected)
        self.assertEqual(config.project_spec, 'Human rules')
        self.assertEqual(load_config(str(self.root)).model, 'custom-model')
        self.assertIn('custom_setting: keep-me', path.read_text(encoding='utf-8'))
        self.assertEqual(load_config(str(self.root)).project_context_defaults, generated())
        stale = scan_revision(self.root)
        path.write_text(path.read_text(encoding='utf-8')+'\n# concurrent edit\n', encoding='utf-8')
        current = path.read_bytes()
        with self.assertRaises(SaveConflict):
            save_defaults(self.root, generated('v2'), stale)
        self.assertEqual(path.read_bytes(), current)
        path.write_text('invalid: [', encoding='utf-8')
        with self.assertRaises(ValueError):
            scan_revision(self.root)

    def test_scan_action_works_without_git_and_keeps_task_and_session_objects(self):
        project = SimpleNamespace(local_path=str(self.root), url='', session_id='keep-session')
        panel = SimpleNamespace(_project=project, log_signal=Mock(), ai_assistant=Mock(),
                                _sync_ai_window_choices=Mock(), _open_ai_config=Mock())
        panel.ai_assistant.get_run_options.return_value = {'provider': 'chatgpt'}
        with patch('ui.components.project_defaults_dialog.ProjectDefaultsDialog') as factory:
            factory.return_value.exec.return_value = QDialog.DialogCode.Accepted
            factory.return_value.generated = generated()
            StartWorkPanel._scan_project_defaults(panel)
        self.assertIs(panel._project, project)
        self.assertEqual(project.session_id, 'keep-session')
        factory.assert_called_once_with(str(self.root), AIProjectConfig(), panel, provider='chatgpt')
        panel._open_ai_config.assert_called_once_with('项目配置')
        self.assertEqual(load_config(str(self.root)).project_context['requirements']['text'], generated()['requirements'])

    def test_cancelled_scan_never_saves(self):
        panel = SimpleNamespace(_project=SimpleNamespace(local_path=str(self.root)),
                                log_signal=Mock(), ai_assistant=Mock())
        panel.ai_assistant.get_run_options.return_value = {}
        with patch('ui.components.project_defaults_dialog.ProjectDefaultsDialog') as factory:
            factory.return_value.exec.return_value = QDialog.DialogCode.Rejected
            StartWorkPanel._scan_project_defaults(panel)
        self.assertFalse((self.root/'.worknode/settings.yaml').exists())

    def test_owned_ai_draft_uses_readonly_permissions_and_all_provider_profiles(self):
        config = AIProjectConfig(service_profiles={'opencode': {'model': 'demo/model',
            'opencode_options': {'cli_path': 'custom-opencode', 'agent': 'build'}}})
        for provider in ('claude', 'chatgpt', 'opencode'):
            calls = []
            dialog = ProjectDefaultsDialog(str(self.root), config, provider=provider,
                auto_start=False, run_factory=lambda *args, **kw: calls.append((args, kw)), catalog_factory=Mock())
            try:
                dialog.start()
                runtime = calls[0][0][1]
                # Scans generate a draft in read-only mode, without invoking a planning session.
                self.assertEqual(runtime.permission_mode, 'rejectAll' if provider == 'chatgpt' else 'default')
                self.assertFalse(runtime.enable_hypium)
                self.assertEqual(runtime.mcp_servers, [])
                self.assertFalse(runtime.resume)
                self.assertIsNone(runtime.session_id)
                if provider == 'claude':
                    self.assertEqual(runtime.allowed_tools, ['Read', 'Glob', 'Grep', 'LS'])
                    self.assertIn('Bash', runtime.disallowed_tools)
                if provider == 'opencode':
                    self.assertEqual(runtime.model, 'demo/model')
                    self.assertEqual(runtime.opencode_options['cli_path'], 'custom-opencode')
                    self.assertEqual(runtime.opencode_options['agent'], 'plan')
                with patch('ui.components.ai_draft_dialog.request_stop_ai'), \
                     patch('ui.components.ai_draft_dialog.remove_client'):
                    calls[0][1]['on_output'](json.dumps(generated()), 'success')
                    calls[0][1]['on_finished'](0)
                    self.app.processEvents()
                self.assertEqual(dialog.result(), QDialog.DialogCode.Accepted)
                self.assertEqual(dialog.generated, generated())
            finally:
                dialog.done(QDialog.DialogCode.Rejected)
                dialog.deleteLater()
        self.assertEqual(config.service_profiles['opencode']['opencode_options']['agent'], 'build')


if __name__ == '__main__':
    unittest.main()
