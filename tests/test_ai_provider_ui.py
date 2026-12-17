"""Exercise the shared AI-assist selector through the production dispatch paths."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from copy import deepcopy
import tempfile
from types import MethodType, SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt, QCoreApplication
QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)

from core.ai_module import ai_config
from core.ai_module.main_sessions import main_session, remember_main_session
from core.ai_module.runtime_choices import project_config_for_run
from core.ai_module.model_catalog import ModelChoice
from core.ai_module.providers import SPECS
from core.ai_module.session_providers import record_session_provider
from ui.components.ai_assistant import AIAssistant
from ui.floating_ai_window import FloatingAIWindow
from ui.start_work import StartWorkPanel


class ProviderUITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_models_presets_and_effort_follow_the_service_and_survive_reopening(self):
        window = FloatingAIWindow()
        self.addCleanup(window.deleteLater)
        window.set_model_choices('glm-project', [], 'medium')
        window.set_model_catalog('claude', [ModelChoice('haiku', 'Haiku')])
        self.assertFalse(window._model_combo.isEditable())
        self.assertEqual(window.get_run_options()['provider'], 'claude')
        self.assertEqual(window._provider_combo.findData('custom'), -1)
        self.assertEqual([window._provider_combo.itemData(i) for i in range(window._provider_combo.count())],
                         list(SPECS))
        window._model_combo.setCurrentIndex(window._model_combo.findData('haiku'))
        window._effort_slider.set_effort('max')
        window._provider_combo.setCurrentIndex(1)
        options = window.get_run_options()
        self.assertEqual(options['provider'], 'chatgpt')
        self.assertNotIn('model', options)
        self.assertNotIn('preset', options)
        self.assertFalse(window._preset_combo.isEnabled())
        self.assertFalse(window._tools_btn.isEnabled())
        self.assertEqual(window._model_combo.count(), 1)
        self.assertEqual(window._model_combo.currentData(), '')
        self.assertIn('Codex', window._model_combo.toolTip())
        self.assertIn('API Key', window._provider_note.text())
        window.set_model_catalog('chatgpt', [ModelChoice('codex-fixture-model', 'Codex Fixture')])
        window._model_combo.setCurrentIndex(window._model_combo.findData('codex-fixture-model'))
        window.set_model_choices('glm-project', [], 'medium')
        self.assertEqual(window.get_run_options()['model'], 'codex-fixture-model')
        window._provider_combo.setCurrentIndex(0)
        self.assertEqual(window.get_run_options()['model'], 'haiku')
        self.assertEqual(window.get_run_options()['effort'], 'max')
        self.assertTrue(window._preset_combo.isEnabled())
        window._provider_combo.setCurrentIndex(1)
        self.assertEqual(window.get_run_options()['model'], 'codex-fixture-model')

    def test_common_execution_dialog_passes_selected_provider_at_send_time(self):
        assistant = AIAssistant()
        self.addCleanup(assistant.deleteLater)
        received = []
        with patch.object(assistant, '_show_ai_window'):
            assistant.request_execution('生成文档', lambda *args: received.append(args))
        window = assistant._ai_window
        self.addCleanup(window.deleteLater)
        window._provider_combo.setCurrentIndex(1)
        self.assertFalse(received)
        assistant._on_execute_requested('生成要求')
        self.assertEqual(received[0][2]['provider'], 'chatgpt')
        with patch.object(assistant, '_show_ai_window'):
            assistant.request_execution('再次生成', lambda *args: received.append(args))
        self.assertEqual(assistant.get_run_options()['provider'], 'chatgpt')

    def test_late_catalog_replies_never_replace_the_selected_service_and_reuse_cache(self):
        assistant = AIAssistant()
        self.addCleanup(assistant.deleteLater)
        assistant._ensure_ai_window()
        window = assistant._ai_window
        self.addCleanup(window.deleteLater)
        calls = []
        def background(fn, ready, failed):
            calls.append((ready, failed))
            return object()
        with tempfile.TemporaryDirectory() as folder, patch('ui.components.ai_model_catalog.run_cpu', background):
            assistant.set_model_context(folder, ai_config.default_config())
            window._provider_combo.setCurrentIndex(1)
            self.assertEqual(len(calls), 2)
            calls[1][0]([ModelChoice('codex-current', 'Codex Current')])
            calls[0][0]([ModelChoice('claude-current', 'Claude Current')])
            ids = [window._model_combo.itemData(i) for i in range(window._model_combo.count())]
            self.assertIn('codex-current', ids)
            self.assertNotIn('claude-current', ids)
            window._provider_combo.setCurrentIndex(0)
            self.assertEqual(len(calls), 2)
            self.assertGreaterEqual(window._model_combo.findData('claude-current'), 0)

    def test_project_change_discards_inflight_catalog_and_failed_load_can_retry(self):
        assistant = AIAssistant()
        self.addCleanup(assistant.deleteLater)
        assistant._ensure_ai_window()
        window = assistant._ai_window
        self.addCleanup(window.deleteLater)
        calls = []
        def background(fn, ready, failed):
            calls.append((ready, failed))
            return object()
        with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second, \
             patch('ui.components.ai_model_catalog.run_cpu', background):
            assistant.set_model_context(first, ai_config.default_config())
            assistant.set_model_context(second, ai_config.default_config())
            calls[0][0]([ModelChoice('stale-model', 'Stale')])
            self.assertEqual(window._model_combo.findData('stale-model'), -1)
            calls[1][1]('offline catalog unavailable')
            self.assertTrue(window._model_refresh_btn.isEnabled())
            self.assertIn('加载失败', window._model_status_label.text())
            window._model_refresh_btn.click()
            self.assertEqual(len(calls), 3)
            calls[2][0]([ModelChoice('fresh-model', 'Fresh')])
            self.assertGreaterEqual(window._model_combo.findData('fresh-model'), 0)
            self.assertEqual(window._model_status_label.text(), '')

    def test_removed_model_resets_to_default_and_slash_picker_uses_same_catalog(self):
        window = FloatingAIWindow()
        self.addCleanup(window.deleteLater)
        window._provider_combo.setCurrentIndex(1)
        window.set_model_catalog('chatgpt', [ModelChoice('old-model', 'Old')])
        window._model_combo.setCurrentIndex(window._model_combo.findData('old-model'))
        window.set_model_catalog('chatgpt', [ModelChoice('new-model', 'New')])
        self.assertNotIn('model', window.get_run_options())
        window._show_model_submenu()
        self.assertEqual(window._cmd_popup.count(), window._model_combo.count())
        self.assertEqual(window._cmd_popup.item(1).data(Qt.ItemDataRole.UserRole), 'new-model')
        window._on_model_selected(window._cmd_popup.item(1))
        self.assertEqual(window.get_run_options()['model'], 'new-model')

    def test_completion_popup_fits_whole_rows_when_the_prefix_changes(self):
        from ui.widgets.theme import apply_theme
        apply_theme(self.app, 'light', persist=False)
        window = FloatingAIWindow()
        self.addCleanup(window.deleteLater)
        popup = window._cmd_popup
        self.addCleanup(popup.hide)
        for prefix in ('/', '/m', '/'):
            window._show_cmd_popup(prefix)
            popup.doItemsLayout()
            last = popup.visualItemRect(popup.item(popup.count() - 1))
            self.assertTrue(popup.viewport().rect().contains(last))
            self.assertEqual(last.bottom() + 1 + popup.spacing(), popup.viewport().height())

    def test_codex_profile_is_separate_and_does_not_change_project_settings(self):
        config = ai_config.default_config()
        config.model, config.max_turns, config.max_budget_usd = 'glm-project', 7, 2
        config.fallback_model = 'haiku'
        config.max_thinking_tokens = 8192
        config.disallowed_tools = ['Bash(rm:*)', 'mcp__private__*']
        config.env_vars = [{'key': 'CODEX_CLI_PATH', 'value': 'codex-fixture'}]
        original = deepcopy(config)
        codex = project_config_for_run(config, {'provider': 'chatgpt', 'preset': 'claude_think'})
        self.assertEqual(config, original)
        self.assertEqual(codex.model, '')
        self.assertIsNone(codex.max_turns)
        self.assertIsNone(codex.max_budget_usd)
        self.assertIsNone(codex.max_thinking_tokens)
        self.assertEqual(codex.disallowed_tools, config.disallowed_tools)
        self.assertEqual(codex.env_vars, config.env_vars)

    def test_main_session_follows_current_conversation_without_using_branch_history(self):
        with tempfile.TemporaryDirectory() as folder:
            remember_main_session(folder, 'legacy-claude')
            record_session_provider(folder, 'codex-main', 'chatgpt')
            record_session_provider(folder, 'codex-branch', 'chatgpt')
            remember_main_session(folder, 'codex-main', 'chatgpt')
            self.assertEqual(main_session(folder, 'codex-main', 'claude'), 'codex-main')
            self.assertEqual(main_session(folder, 'legacy-claude', 'chatgpt'), 'legacy-claude')
            self.assertNotEqual(main_session(folder, 'legacy-claude', 'chatgpt'), 'codex-branch')

    def test_start_work_dispatch_keeps_the_current_conversation_when_switching_services(self):
        with tempfile.TemporaryDirectory() as folder:
            cfg = ai_config.default_config()
            cfg.model, cfg.max_turns, cfg.max_budget_usd = 'glm-project', 10, 1
            ai_config.save_config(folder, cfg)
            calls = []
            def run(**kwargs):
                calls.append(kwargs)
                return 'run-fixture'
            panel = SimpleNamespace(
                _main_window=SimpleNamespace(run_ai=run),
                _project=SimpleNamespace(local_path=folder, session_id='legacy-claude'),
                _workspace=None, _fork_source_session_id=None, _force_new_session=False,
                _ai_session_started=True, _temp_tools=['Read'], ai_output_signal=Mock(),
                _effective_add_dirs=lambda cfg: [], _active_curated=lambda: None,
                _skills_for_run=lambda *args: [], _tools_for_run=lambda cfg: ['Read'],
                _consume_pending_answers=lambda *args, **kwargs: None,
                _persist_session_id=lambda sid: None,
            )
            panel._build_extra_args = MethodType(StartWorkPanel._build_extra_args, panel)
            with patch('ui.start_work.build_context_snapshot', return_value=None):
                StartWorkPanel._dispatch_ai_run(panel, 'request', '', '', {}, manage_running=False,
                    holds_session=True, run_options_override={'provider': 'chatgpt'})
                sent = calls[-1]
                self.assertEqual(sent['provider'], 'chatgpt')
                self.assertTrue(sent['resume'])
                self.assertEqual(sent['session_id'], 'legacy-claude')
                self.assertFalse(sent['model'])
                self.assertIsNone(sent['max_turns'])
                self.assertIsNone(sent['allowed_tools'])
                cfg.service_profiles['chatgpt'] = {
                    'model': 'saved-codex', 'effort': 'xhigh', 'permission_mode': 'plan',
                    'codex_cli_path': 'C:/Codex/codex.exe', 'codex_request_timeout': 80,
                    'env_vars': [{'key': 'CODEX_HOME', 'value': 'profile-home'}]}
                cfg.enable_session_store = False
                ai_config.save_config(folder, cfg)
                StartWorkPanel._dispatch_ai_run(panel, 'request', '', '', {}, manage_running=False,
                    holds_session=True, run_options_override={'provider': 'chatgpt'})
                sent = calls[-1]
                self.assertEqual(sent['model'], 'saved-codex')
                self.assertEqual(sent['effort'], 'xhigh')
                self.assertEqual(sent['permission_mode'], 'plan')
                self.assertEqual(sent['codex_cli_path'], 'C:/Codex/codex.exe')
                self.assertEqual(sent['codex_request_timeout'], 80)
                self.assertFalse(sent['enable_session_store'])
                self.assertEqual(sent['env_vars'], cfg.service_profiles['chatgpt']['env_vars'])
                record_session_provider(folder, 'codex-main', 'chatgpt')
                sent['on_session_id']('codex-main')
                self.assertEqual(panel._project.session_id, 'codex-main')
                StartWorkPanel._dispatch_ai_run(panel, 'request', '', '', {}, manage_running=False,
                    holds_session=True, run_options_override={'provider': 'claude'})
                sent = calls[-1]
                self.assertTrue(sent['resume'])
                self.assertEqual(sent['session_id'], 'codex-main')
                self.assertEqual(sent['model'], 'glm-project')
            self.assertEqual(ai_config.load_config(folder).max_turns, 10)

    def test_document_dialog_routes_codex_to_the_shared_runner_without_claude_turn_limit(self):
        from ui.work_products.doc_page import DocPageWidget as DocPage
        from ui.work_products.ai_runner import ProductsAIRunner
        with tempfile.TemporaryDirectory() as folder:
            cfg = ai_config.default_config()
            cfg.env_vars = [{'key': 'OPENAI_API_KEY', 'value': 'offline-fixture'}]
            ai_config.save_config(folder, cfg)
            captured = {}
            host = SimpleNamespace(run_ai=lambda **kw: captured.update(kw) or 'doc-run')
            page = SimpleNamespace(_ai_runner=ProductsAIRunner(host), _project_dir=folder,
                file_list=SimpleNamespace(checked_paths=lambda: []), _current_file='',
                _kind='design', _project_name='Fixture', KIND_TITLES=DocPage.KIND_TITLES,
                _ensure_ai_output=lambda: object(), tabs=SimpleNamespace(setCurrentWidget=lambda _: None))
            with patch('ui.work_products.doc_page.build_doc_prompt', return_value='doc request'), \
                 patch('ui.work_products.doc_page.cached_status', return_value=None):
                DocPage._on_generate_confirmed(page, '要求', 'acceptEdits', {'provider': 'chatgpt'})
            self.assertEqual(captured['provider'], 'chatgpt')
            self.assertIsNone(captured['max_turns'])
            self.assertFalse(captured['model'])
            self.assertEqual(captured['env_vars'], cfg.env_vars)

    def test_main_window_passes_provider_to_the_module_and_tags_usage(self):
        from ui.main_window import MainWindow
        rs = SimpleNamespace(run_id='ui-run')
        ctx = SimpleNamespace(key='fixture-workspace', begin_run=lambda **kw: rs)
        host = SimpleNamespace(_workspaces={'fixture': ctx}, _project_dir_of=lambda _: '',
            _begin_run_group=lambda *args: None, ai_usage_signal=Mock())
        with patch('ui.main_window.run_claude') as backend:
            MainWindow.run_ai(host, 'request', provider='chatgpt', workspace_key='fixture',
                codex_request_timeout=80, enable_session_store=False, tier_models={'haiku': 'small-model'})
        config = backend.call_args.kwargs['config']
        self.assertEqual(config.provider, 'chatgpt')
        self.assertIsNone(config.model)
        self.assertEqual(config.codex_request_timeout, 80)
        self.assertFalse(config.enable_session_store)
        self.assertEqual(config.tier_models, {'haiku': 'small-model'})
        backend.call_args.kwargs['on_usage']({'input_tokens': 1})
        self.assertEqual(host.ai_usage_signal.emit.call_args.args[-1]['provider'], 'chatgpt')

    def test_codex_usage_does_not_apply_the_projects_claude_prices(self):
        from ui.main_window import MainWindow
        from core.ai_module.ai_usage import read_usage
        cfg = ai_config.default_config()
        cfg.price_input_per_m = 100
        usage = {'provider': 'chatgpt', 'model': 'codex-fixture', 'input_tokens': 1000000}
        host = SimpleNamespace(_take_run=lambda *args: SimpleNamespace(on_usage=None), _display_ai=Mock())
        ctx = SimpleNamespace(panel=SimpleNamespace(_ai_cfg=cfg))
        with patch('ui.main_window.ai_config.compute_cost') as price:
            MainWindow._handle_ai_usage(host, ctx, 'run', usage)
            price.assert_not_called()
        self.assertNotIn('费用:', host._display_ai.call_args.args[1])
        with tempfile.TemporaryDirectory() as folder:
            panel = SimpleNamespace(_project=SimpleNamespace(local_path=folder), _ai_cfg=cfg)
            StartWorkPanel._record_usage(panel, usage)
            self.assertNotIn('cost_usd', read_usage(folder)[0])


if __name__ == '__main__':
    unittest.main()
