"""Per-page parent synchronization, staged editing, scope isolation and save behavior."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import yaml
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PyQt6.QtWidgets import QApplication, QDialog, QLineEdit, QLabel
from core.ai_module import ai_config as ac
from core.project.ai_config_sync import PAGE_FIELDS, read_parent_section
from core.project.config_inheritance import inherit_parent_config
from models.data_models import AppSettings
from ui.ai_config_dialog import AIConfigDialog


class SyncTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='wb_config_sync_')
        self.addCleanup(self.temp.cleanup)
        self.parent = Path(self.temp.name)
        self.child = self.parent / 'group/child'
        self.child.mkdir(parents=True)
        self.source = ac.AIProjectConfig(
            model='parent-model', fallback_model='parent-fallback', tier_models={'opus': 'parent-opus'},
            allowed_tools=['Read', 'mcp__example__*'], disallowed_tools=['Write'], permission_mode='rejectAll',
            permission_prompt_tool_name='parent-prompt-tool', strict=True,
            skills=['parent-only-skill'], skill_descriptions={'parent-only-skill': 'parent description'}, skill_context_mode='full',
            project_spec='parent specification', predefined_tasks='```flowchart name="parent-flow"\nA[work]\n```',
            add_dirs=['shared'], add_dirs_note='parent directories', default_dirs_disabled=['skill_path'],
            system_prompt_preset='claude_think', system_prompt_append='parent appended prompt',
            mcp_servers=[dict(name='parent-server', type='stdio', command='node', args=['server.js'])],
            mcp_prompts={'user': 'parent MCP prompt'}, enable_hypium=False, enable_user_tool=False,
            enable_ask_user=False, enable_history=False, enable_actions=False,
            price_input_per_m=1.1, price_output_per_m=2.2, price_cache_read_per_m=0.1, price_cache_write_per_m=0.2,
            env_vars=[dict(key='ANTHROPIC_AUTH_TOKEN', value='parent-test-secret')],
            max_turns=12, max_budget_usd=9, continue_conversation=True, thinking=True, max_thinking_tokens=9000,
            effort='high', output_format='text', auto_handoff_tokens=170000,
            enable_session_store=False, session_store_flush='immediate', include_project_tree=True, tool_output_limit=5432)
        ac.save_config(str(self.parent), self.source)
        ac.save_config(str(self.child), ac.AIProjectConfig(model='child-model', project_spec='child specification'))
        for target, value in [('config.settings.load_settings', AppSettings()), ('ui.ai_config_dialog.ai_config.get_skill_catalog', [])]:
            mock = patch(target, return_value=value)
            mock.start()
            self.addCleanup(mock.stop)
        ping = patch.object(AIConfigDialog, '_ping')
        ping.start()
        self.addCleanup(ping.stop)
        guard = patch.object(AIConfigDialog, '_confirm_config_changes', return_value=True)
        guard.start()  # Page-copy assertions; save decisions have dedicated Qt tests.
        self.addCleanup(guard.stop)

    def dialog(self):
        dialog = AIConfigDialog(str(self.child))
        self.addCleanup(lambda: dialog.done(QDialog.DialogCode.Rejected))
        return dialog

    def test_sections_are_disjoint_and_have_independent_icon_buttons(self):
        fields = [field for names in PAGE_FIELDS.values() for field in names]
        self.assertEqual(len(fields), len(set(fields)))
        dialog = self.dialog()
        self.assertEqual(set(dialog._sync_buttons), set(PAGE_FIELDS))
        self.assertNotIn('概览', dialog._sync_buttons)
        self.assertTrue(all(button.isEnabled() and not button.icon().isNull() and not button.styleSheet()
                            for button in dialog._sync_buttons.values()))

    def test_each_page_changes_only_its_own_fields_and_does_not_save(self):
        for page, fields in PAGE_FIELDS.items():
            with self.subTest(page=page):
                dialog = self.dialog()
                # An unrelated draft must survive every page-specific synchronization.
                if page != '项目配置':
                    dialog.spec_text.setPlainText('unsaved child draft')
                else:
                    dialog.model_edit.setText('unsaved child model')
                before = deepcopy(ac.to_dict(dialog._collect_all()))
                disk = Path(ac.project_config_path(str(self.child))).read_bytes()
                dialog._sync_parent_page(page)
                after = ac.to_dict(dialog._collect_all())
                for field in before.keys() - set(fields):
                    self.assertEqual(after[field], before[field], (page, field))
                _, expected = read_parent_section(str(self.child), page)
                for field in fields:
                    self.assertEqual(after[field], expected[field], (page, field))
                self.assertEqual(Path(ac.project_config_path(str(self.child))).read_bytes(), disk)
                self.assertTrue(dialog._dirty)
                dialog.done(QDialog.DialogCode.Rejected)

    def test_other_page_invalid_mcp_draft_does_not_block_model_sync(self):
        dialog = self.dialog()
        dialog.mcp_servers_panel.set_servers([dict(name='unfinished',command='python',args='[')],notify=True)
        dialog._sync_parent_page('模型')
        self.assertEqual(dialog.model_edit.text(), 'parent-model')
        self.assertEqual(dialog._mcp_collect()[0]['args'], '[')

    def test_nearest_parent_and_latest_saved_values_are_read_each_time(self):
        intermediate = self.child.parent
        ac.save_config(str(intermediate), ac.AIProjectConfig(model='nearest-parent'))
        dialog = self.dialog()
        dialog._sync_parent_page('模型')
        self.assertEqual(dialog.model_edit.text(), 'nearest-parent')
        ac.save_config(str(intermediate), ac.AIProjectConfig(model='latest-parent'))
        dialog._sync_parent_page('模型')
        self.assertEqual(dialog.model_edit.text(), 'latest-parent')
        self.assertIn(str(intermediate), dialog._sync_labels['模型'].text())

    def test_invalid_parent_yaml_does_not_change_child_or_reveal_secrets(self):
        dialog = self.dialog()
        source = Path(ac.project_config_path(str(self.parent)))
        source.write_text('model: [invalid-test-secret', encoding='utf-8')
        dialog._sync_parent_page('模型')
        self.assertEqual(dialog.model_edit.text(), 'child-model')
        self.assertFalse(dialog._dirty)
        self.assertIn('同步失败', dialog._sync_labels['模型'].text())
        self.assertNotIn('invalid-test-secret', dialog._sync_labels['模型'].text())

    def test_cancel_does_not_write_and_apply_keeps_parent_and_other_pages_unchanged(self):
        parent_bytes = Path(ac.project_config_path(str(self.parent))).read_bytes()
        child_bytes = Path(ac.project_config_path(str(self.child))).read_bytes()
        dialog = self.dialog()
        dialog._sync_parent_page('模型')
        dialog.reject()
        self.assertEqual(Path(ac.project_config_path(str(self.child))).read_bytes(), child_bytes)
        dialog = self.dialog()
        dialog._sync_parent_page('模型')
        with patch('ui.ai_config_dialog.QMessageBox.information'):
            dialog._on_apply()
        saved = ac.load_config(str(self.child))
        self.assertEqual(saved.model, 'parent-model')
        self.assertEqual(saved.project_spec, 'child specification')
        self.assertEqual(Path(ac.project_config_path(str(self.parent))).read_bytes(), parent_bytes)

    def test_existing_child_overrides_do_not_prevent_explicit_page_sync(self):
        inherit_parent_config(str(self.child))
        dialog = self.dialog()
        self.assertEqual(dialog.model_edit.text(), 'child-model')
        dialog._sync_parent_page('模型')
        with patch('ui.ai_config_dialog.QMessageBox.information'):
            dialog._on_apply()
        self.assertEqual(ac.load_config(str(self.child)).model, 'parent-model')
        self.assertEqual(ac.load_config(str(self.child)).project_spec, 'child specification')
        inherit_parent_config(str(self.child))
        self.assertEqual(ac.load_config(str(self.child)).model, 'parent-model')

    def test_environment_is_masked_and_relative_directories_keep_parent_location(self):
        dialog = self.dialog()
        dialog._sync_parent_page('环境')
        self.assertEqual(dialog.env_table.cellWidget(0, 1).echoMode(), QLineEdit.EchoMode.Password)
        self.assertFalse(any('parent-test-secret' in label.text() for label in dialog.findChildren(QLabel)))
        _, values = read_parent_section(str(self.child), '附加目录')
        self.assertEqual(values['add_dirs'], [str((self.parent / 'shared').resolve())])

    def test_no_parent_disables_buttons_and_empty_parent_uses_defaults(self):
        with patch('core.project.config_inheritance.find_parent_project', return_value=None):
            dialog = self.dialog()
        self.assertTrue(all(not button.isEnabled() for button in dialog._sync_buttons.values()))
        (self.parent / '.worknode/settings.yaml').unlink()
        dialog = self.dialog()
        dialog._sync_parent_page('模型')
        self.assertEqual(dialog.model_edit.text(), ac.default_config().model)
        self.assertIn('默认值', dialog._sync_labels['模型'].text())


if __name__ == '__main__':
    unittest.main()
