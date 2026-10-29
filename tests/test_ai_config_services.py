"""Service settings round trips, compatible UI controls and actual RPC readiness."""
from copy import deepcopy
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PyQt6.QtCore import QCoreApplication, Qt
from PyQt6.QtWidgets import QApplication, QDialog, QLineEdit

from core.ai_module import ai_config
from core.ai_module.model_catalog import ModelChoice
from core.ai_module.runtime_choices import project_config_for_run
from core.ai_module.service_profiles import config_for_service, store_service_config, validate_service_config
from core.ai_module.service_status import probe_connection
from ui.ai_config_dialog import AIConfigDialog


class ServiceProfileTests(unittest.TestCase):
    def test_legacy_project_retains_claude_settings_and_codex_defaults(self):
        config = ai_config.from_dict({'model': 'gateway-model', 'max_turns': 7, 'thinking': True,
                                     'env_vars': [{'key': 'CODEX_HOME', 'value': 'old-home'}]})
        previous = deepcopy(config)
        codex = config_for_service(config, 'chatgpt')
        self.assertEqual(config, previous)
        self.assertEqual(config_for_service(config, 'claude'), config)
        self.assertEqual(codex.model, '')
        self.assertFalse(codex.thinking)
        self.assertIsNone(codex.max_turns)
        self.assertEqual(codex.env_vars, config.env_vars)

    def test_service_values_and_shared_context_save_and_reload_without_cross_overwrite(self):
        base = ai_config.AIProjectConfig(model='claude-model', effort='high', project_spec='old spec',
            env_vars=[{'key': 'ANTHROPIC_AUTH_TOKEN', 'value': 'claude-test-secret'}])
        draft = config_for_service(base, 'chatgpt')
        draft.model, draft.effort, draft.permission_mode = 'codex-model', 'xhigh', 'plan'
        draft.env_vars = [{'key': 'OPENAI_API_KEY', 'value': 'codex-test-secret'}]
        draft.codex_cli_path, draft.codex_request_timeout = 'C:/Codex/codex.exe', 80
        draft.project_spec = 'shared spec'
        saved = store_service_config(base, draft, 'chatgpt')
        self.assertEqual(saved.model, 'claude-model')
        self.assertEqual(saved.env_vars, base.env_vars)
        self.assertEqual(saved.project_spec, 'shared spec')
        self.assertEqual(base.project_spec, 'old spec')
        with tempfile.TemporaryDirectory() as folder:
            ai_config.save_config(folder, saved)
            reloaded = ai_config.load_config(folder)
        resolved = project_config_for_run(reloaded, {'provider': 'chatgpt', 'preset': 'claude_think'})
        self.assertEqual(resolved.model, 'codex-model')
        self.assertEqual(resolved.effort, 'xhigh')
        self.assertEqual(resolved.permission_mode, 'plan')
        self.assertEqual(resolved.env_vars, draft.env_vars)
        self.assertEqual(resolved.codex_cli_path, draft.codex_cli_path)
        self.assertEqual(resolved.codex_request_timeout, 80)
        self.assertEqual(config_for_service(reloaded, 'claude').effort, 'high')

    def test_incompatible_settings_are_rejected_before_a_run(self):
        config = ai_config.AIProjectConfig()
        config.service_profiles['chatgpt'] = {'model': '', 'disallowed_tools': ['WebSearch', 'mcp__private__*']}
        validate_service_config(config, 'chatgpt')
        for values in ({'disallowed_tools': ['Bash(rm:*)']}, {'effort': 'max'}, {'codex_request_timeout': 0}):
            with self.subTest(values=values):
                invalid = deepcopy(config)
                invalid.service_profiles['chatgpt'].update(values)
                with self.assertRaises(ValueError):
                    validate_service_config(invalid, 'chatgpt')

    def test_profile_schema_errors_never_echo_secret_values(self):
        with self.assertRaises(ValueError) as error:
            ai_config.from_dict({'service_profiles': {'chatgpt': {'env_vars': 'secret-not-a-list'}}})
        self.assertNotIn('secret-not-a-list', str(error.exception))

    def test_claude_presets_never_copy_or_replace_other_service_settings(self):
        config = ai_config.AIProjectConfig()
        config.service_profiles['chatgpt'] = {'model': 'kept-codex', 'env_vars': [
            {'key': 'OPENAI_API_KEY', 'value': 'codex-profile-secret'}]}
        old_preset = {'model': 'new-claude', 'service_profiles': {'chatgpt': {'model': 'wrong-codex'}}}
        with patch('core.ai_module.ai_config.load_presets', return_value={'preset': old_preset}):
            applied = ai_config.apply_preset('preset', config)
        self.assertEqual(applied.model, 'new-claude')
        self.assertEqual(applied.service_profiles, config.service_profiles)
        with patch('core.ai_module.ai_config.load_presets', return_value={}), \
             patch('core.ai_module.ai_config.save_presets') as save:
            ai_config.save_as_preset('claude-only', config)
        self.assertNotIn('service_profiles', save.call_args.args[0]['claude-only'])

    def test_claude_tier_routes_and_flush_setting_reach_sdk_options(self):
        from core.ai_module.config import ClaudeConfig
        from core.ai_module.claude.options_builder import apply_ai_env, apply_session_store
        config = ClaudeConfig(tier_models={'haiku': 'small-model'},
            env_vars=[{'key': 'ANTHROPIC_DEFAULT_HAIKU_MODEL', 'value': 'explicit-model'}],
            cwd='project', session_store_flush='immediate')
        options = {'env': {'ANTHROPIC_AUTH_TOKEN': 'kept'}}
        apply_ai_env(options, config)
        self.assertEqual(options['env']['ANTHROPIC_DEFAULT_HAIKU_MODEL'], 'explicit-model')
        self.assertEqual(options['env']['ANTHROPIC_AUTH_TOKEN'], 'kept')
        config.env_vars = []
        apply_ai_env(options, config)
        self.assertEqual(options['env']['ANTHROPIC_DEFAULT_HAIKU_MODEL'], 'small-model')
        with patch('core.ai_module.claude.options_builder._build_session_store', return_value=object()):
            apply_session_store(options, config)
        self.assertEqual(options['session_store_flush'], 'immediate')

    def test_codex_readiness_uses_account_read_without_a_turn(self):
        from tests.test_ai_providers import FIXTURE, fixture_config
        for mode, expected in [('success', '已登录 ChatGPT'), ('status-api-key', 'API Key'), ('status-logged-out', '尚未登录')]:
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as folder:
                config = ai_config.AIProjectConfig(env_vars=fixture_config(folder, mode).env_vars)
                with patch('core.ai_module.chatgpt.status.codex_command',
                           return_value=[sys.executable, '-X', 'utf8', str(FIXTURE)]):
                    status = probe_connection(config, 'chatgpt', folder)
                self.assertIn(expected, status[1])
                trace = [json.loads(line) for line in (Path(folder) / 'rpc.jsonl').read_text(encoding='utf-8').splitlines()]
                methods = [item.get('method') for item in trace]
                self.assertIn('account/read', methods)
                self.assertNotIn('turn/start', methods)
                self.assertNotIn('thread/start', methods)
                self.assertFalse(next(item['params']['refreshToken'] for item in trace if item.get('method') == 'account/read'))

    def test_codex_detection_errors_are_redacted(self):
        async def failed(config):
            raise RuntimeError('rejected offline-test-secret')
        config = ai_config.AIProjectConfig(env_vars=[{'key': 'OPENAI_API_KEY', 'value': 'offline-test-secret'}])
        with patch('core.ai_module.chatgpt.status.read_status', failed):
            color, label, detail = probe_connection(config, 'chatgpt', '.')
        self.assertEqual(color, 'red')
        self.assertNotIn('offline-test-secret', detail)
        self.assertIn('[已隐藏]', detail)

    def test_project_restart_clears_each_service_pointer_without_deleting_history(self):
        from core.ai_module.main_sessions import clear_main_sessions, main_session, remember_main_session
        from core.ai_module.session_providers import record_session_provider, session_provider
        with tempfile.TemporaryDirectory() as folder:
            record_session_provider(folder, 'codex-main', 'chatgpt')
            remember_main_session(folder, 'codex-main', 'chatgpt')
            remember_main_session(folder, 'claude-main', 'claude')
            clear_main_sessions(folder)
            self.assertEqual(main_session(folder, '', 'chatgpt'), '')
            self.assertEqual(main_session(folder, '', 'claude'), '')
            self.assertEqual(session_provider(folder, 'codex-main'), 'chatgpt')

    def test_products_runner_passes_service_settings_and_uses_native_codex_permissions(self):
        from ui.work_products.ai_runner import ProductsAIRunner
        host = Mock()
        host.run_ai.return_value = 'run-id'
        runner = ProductsAIRunner(host)
        self.assertTrue(runner.run(prompt='request', cwd='.', run_label='test', output_widget=None,
            provider='chatgpt', codex_cli_path='C:/Codex/codex.exe', codex_request_timeout=80,
            disallowed_tools=['mcp__private__*'], enable_session_store=False))
        sent = host.run_ai.call_args.kwargs
        self.assertIsNone(sent['allowed_tools'])
        self.assertEqual(sent['codex_cli_path'], 'C:/Codex/codex.exe')
        self.assertEqual(sent['codex_request_timeout'], 80)
        self.assertFalse(sent['enable_session_store'])
        self.assertEqual(sent['disallowed_tools'], ['mcp__private__*'])


class ServiceConfigUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if QApplication.instance() is None:
            QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory(prefix='worknode-ai-settings-')
        self.addCleanup(self.folder.cleanup)
        self.background = []
        def worker(fn, ready, failed):
            self.background.append((fn, ready, failed))
            return object()
        for target, value in [('ui.ai_config_dialog.AIConfigDialog._ping', Mock()),
                              ('ui.ai_config_dialog.AIConfigDialog._refresh_archify_status', Mock()),
                              # Draft round-trip tests bypass the separately tested navigation decision.
                              ('ui.ai_config_dialog.AIConfigDialog._confirm_config_changes', Mock(return_value=True)),
                              ('ui.components.ai_model_catalog.run_cpu', worker)]:
            manager = patch(target, value)
            manager.start()
            self.addCleanup(manager.stop)
        self.dialog = AIConfigDialog(self.folder.name)
        self.addCleanup(lambda: self.dialog.done(QDialog.DialogCode.Rejected))

    def codex(self):
        self.dialog._services.selector.setCurrentIndex(1)

    def test_switching_preserves_unsaved_settings_and_common_context(self):
        dialog = self.dialog
        dialog.model_edit.setText('claude-new')
        dialog.spec_text.setPlainText('shared context')
        self.codex()
        self.assertEqual(dialog.model_edit.text(), '')
        self.assertEqual(dialog.spec_text.toPlainText(), 'shared context')
        dialog.model_edit.setText('codex-new')
        dialog.effort.setCurrentText('xhigh')
        dialog._services.cli_path.setText('C:/custom/codex.exe')
        dialog._services.timeout.setValue(90)
        dialog._fill_env([{'key': 'OPENAI_API_KEY', 'value': 'profile-test-secret'}])
        dialog._services.selector.setCurrentIndex(0)
        self.assertEqual(dialog.model_edit.text(), 'claude-new')
        self.assertEqual(dialog._env_collect(), [])
        self.codex()
        collected = dialog._collect_all()
        self.assertEqual(dialog.model_edit.text(), 'codex-new')
        self.assertEqual(dialog.effort.currentText(), 'xhigh')
        self.assertEqual(collected.model, 'claude-new')
        self.assertEqual(collected.service_profiles['chatgpt']['codex_request_timeout'], 90)
        self.assertEqual(dialog.env_table.cellWidget(0, 1).echoMode(), QLineEdit.EchoMode.Password)
        self.assertFalse(Path(ai_config.project_config_path(self.folder.name)).exists())
        with patch('ui.ai_config_dialog.QMessageBox.information'):
            dialog._on_apply()
        saved = ai_config.load_config(self.folder.name)
        self.assertEqual(saved.service_profiles['chatgpt']['model'], 'codex-new')

    def test_capabilities_are_visible_and_values_do_not_leak_to_claude(self):
        self.codex()
        dialog = self.dialog
        self.assertFalse(dialog.preset_btn.isEnabled())
        self.assertFalse(dialog.tool_allowed.isEnabled())
        self.assertFalse(dialog.max_budget.isEnabled())
        self.assertFalse(dialog.thinking.isEnabled())
        self.assertTrue(dialog._services.cli_path.isEnabled())
        self.assertTrue(dialog.prompt_append.isEnabled())
        self.assertEqual(dialog.effort.currentText(), '服务默认')
        self.assertEqual(dialog._collect_all().service_profiles['chatgpt']['effort'], '')
        self.assertEqual(dialog._services.selector.findData('custom'), -1)
        from core.ai_module.providers import SPECS
        self.assertEqual([dialog._services.selector.itemData(i) for i in range(dialog._services.selector.count())],
                         list(SPECS))
        dialog._services.selector.setCurrentIndex(0)
        self.assertTrue(dialog.tool_allowed.isEnabled())
        self.assertTrue(dialog.max_budget.isEnabled())
        self.assertEqual(dialog.effort.currentText(), 'medium')

    def test_config_model_dropdown_rejects_stale_service_results(self):
        dialog = self.dialog
        dialog._services.refresh_models()
        claude_ready = self.background[-1][1]
        self.codex()
        codex_ready = self.background[-1][1]
        codex_ready([ModelChoice('codex-model', 'Codex Model')])
        claude_ready([ModelChoice('claude-model', 'Claude Model')])
        self.assertFalse(dialog.model_edit.isEditable())
        self.assertGreaterEqual(dialog.model_edit.findData('codex-model'), 0)
        self.assertEqual(dialog.model_edit.findData('claude-model'), -1)
        dialog.model_edit.setCurrentIndex(dialog.model_edit.findData('codex-model'))
        self.assertEqual(dialog._collect_all().service_profiles['chatgpt']['model'], 'codex-model')

    def test_collection_does_not_mutate_loaded_configuration(self):
        original = deepcopy(self.dialog._config)
        self.dialog.model_edit.setText('draft-only')
        self.assertEqual(self.dialog._collect_all().model, 'draft-only')
        self.assertEqual(self.dialog._config, original)

    def test_model_refresh_is_independent_of_incomplete_mcp_input(self):
        self.dialog._mcp_collect = Mock(side_effect=ValueError('unfinished MCP JSON'))
        self.dialog._services.refresh_models()
        self.assertEqual(len(self.background), 1)

    def test_parent_sync_uses_same_service_and_preserves_other_drafts(self):
        with tempfile.TemporaryDirectory() as parent:
            child = Path(parent) / 'child'
            child.mkdir()
            parent_cfg = ai_config.AIProjectConfig(model='parent-claude')
            parent_cfg.service_profiles['chatgpt'] = {'model': 'parent-codex'}
            ai_config.save_config(parent, parent_cfg)
            dialog = AIConfigDialog(str(child))
            try:
                dialog._services.selector.setCurrentIndex(1)
                dialog._services.cli_path.setText('C:/pending/codex.exe')
                dialog.effort.setCurrentText('xhigh')
                dialog._sync_parent_page('模型')
                self.assertEqual(dialog.model_edit.text(), 'parent-codex')
                self.assertEqual(dialog.effort.currentText(), 'xhigh')
                self.assertEqual(dialog._services.cli_path.text(), 'C:/pending/codex.exe')
                self.assertEqual(dialog._collect_all().model, ai_config.DEFAULT_MODEL)
            finally:
                dialog.done(QDialog.DialogCode.Rejected)

    def test_reopening_preserves_codex_read_only_permissions_and_defaults(self):
        config = ai_config.AIProjectConfig()
        config.service_profiles['chatgpt'] = {'permission_mode': 'plan', 'model': '', 'effort': ''}
        ai_config.save_config(self.folder.name, config)
        dialog = AIConfigDialog(self.folder.name)
        try:
            dialog._services.selector.setCurrentIndex(1)
            self.assertEqual(dialog.permission_mode.currentData(), 'plan')
            self.assertEqual(dialog.model_edit.text(), '')
            self.assertIsNone(dialog._validate(dialog._collect_all()))
        finally:
            dialog.done(QDialog.DialogCode.Rejected)

    def test_assist_window_and_catalog_use_saved_codex_defaults_and_environment(self):
        from ui.components.ai_assistant import AIAssistant
        config = ai_config.AIProjectConfig()
        config.service_profiles['chatgpt'] = {'model': 'saved-codex', 'effort': 'xhigh',
            'codex_cli_path': 'C:/Codex/codex.exe',
            'env_vars': [{'key': 'CODEX_HOME', 'value': self.folder.name}]}
        assistant = AIAssistant()
        assistant._ensure_ai_window()
        window = assistant._ai_window
        try:
            assistant.set_model_context(self.folder.name, config)
            window._provider_combo.setCurrentIndex(1)
            self.assertEqual(window._model_combo.itemText(0), 'saved-codex')
            self.assertNotIn('effort', window.get_run_options())
            with patch('ui.components.ai_model_catalog.list_model_choices', return_value=[]) as query:
                self.background[-1][0]()
            runtime = query.call_args.args[0]
            self.assertEqual(runtime.codex_cli_path, 'C:/Codex/codex.exe')
            self.assertEqual(runtime.env_vars, config.service_profiles['chatgpt']['env_vars'])
        finally:
            window.deleteLater()
            assistant.deleteLater()

    def test_assist_permissions_follow_each_profile_and_explicit_override_is_preserved(self):
        from ui.floating_ai_window import FloatingAIWindow
        window = FloatingAIWindow()
        try:
            window.set_service_model_defaults('claude', 'claude-model', 'medium', 'plan')
            self.assertEqual(window.get_selected_permission_mode(), 'plan')
            for index in range(window._perm_list.count()):
                item = window._perm_list.item(index)
                item.setCheckState(Qt.CheckState.Checked if item.data(Qt.ItemDataRole.UserRole) == 'acceptEdits' else Qt.CheckState.Unchecked)
            self.assertTrue(window.get_run_options()['permission_explicit'])
            self.assertEqual(window.get_selected_permission_mode(), 'acceptEdits')
            window.set_service_model_defaults('chatgpt', '', '', 'bypassPermissions')
            window._provider_combo.setCurrentIndex(1)
            self.assertEqual(window.get_selected_permission_mode(), 'bypassPermissions')
            self.assertNotIn('permission_explicit', window.get_run_options())
            window._provider_combo.setCurrentIndex(0)
            self.assertEqual(window.get_selected_permission_mode(), 'acceptEdits')
        finally:
            window.deleteLater()


if __name__ == '__main__':
    unittest.main()
