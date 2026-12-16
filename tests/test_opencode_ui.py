"""OpenCode service selection, profile isolation, native history and dispatch wiring."""
import os

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import tempfile
import unittest
from copy import deepcopy
from types import MethodType, SimpleNamespace
from unittest.mock import Mock, patch

from PyQt6.QtCore import QCoreApplication, Qt
from PyQt6.QtWidgets import QApplication, QDialog, QMessageBox

if QApplication.instance() is None:
    QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)

from core.ai_module import ai_config
from core.ai_module.ai_usage import aggregate, make_record
from core.ai_module.model_catalog import ModelChoice
from core.ai_module.opencode.session_store import append_message
from core.ai_module.pricing import usage_cost
from core.ai_module.session_providers import record_session_provider
from tests.document_preview_stub import NativeDocumentPreview
from ui.ai_config_dialog import AIConfigDialog
from ui.floating_ai_window import FloatingAIWindow
from ui.start_work import StartWorkPanel


class OpenCodeUITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_selector_keeps_model_and_permissions_separate(self):
        window = FloatingAIWindow()
        self.addCleanup(window.deleteLater)
        window.set_service_model_defaults('opencode', 'gateway/model', '', 'plan')
        window.set_model_catalog('opencode', [ModelChoice('gateway/other', 'Other', variants=('high',))])
        window._provider_combo.setCurrentIndex(window._provider_combo.findData('opencode'))
        self.assertEqual(window.get_run_options()['provider'], 'opencode')
        self.assertEqual(window.get_selected_permission_mode(), 'plan')
        self.assertFalse(window._effort_slider.isEnabled())
        self.assertNotIn('effort', window.get_run_options())
        window._model_combo.setCurrentIndex(window._model_combo.findData('gateway/other'))
        window._opencode_variant.setCurrentIndex(window._opencode_variant.findData('high'))
        window._opencode_agent.setCurrentText('plan')
        self.assertEqual(window.get_run_options()['opencode_options'], {'agent': 'plan', 'variant': 'high'})
        window._provider_combo.setCurrentIndex(0)
        window._provider_combo.setCurrentIndex(window._provider_combo.findData('opencode'))
        self.assertEqual(window.get_run_options()['model'], 'gateway/other')
        self.assertEqual(window.get_run_options()['opencode_options']['variant'], 'high')

    def test_stream_is_temporary_and_final_text_is_committed_once(self):
        from ui.main_window import MainWindow
        target = Mock()
        state = SimpleNamespace(result_parts=[], output_observer=Mock())
        context = SimpleNamespace(display_target=lambda _: target)
        host = SimpleNamespace(_take_run=lambda *_: state, _display_ai=Mock(), _set_output_phase=Mock())
        MainWindow._handle_ai_output(host, context, 'run-a', 'Part', 'assistant_stream(part-a)')
        MainWindow._handle_ai_output(host, context, 'run-a', 'Part complete', 'assistant_stream(part-a)')
        MainWindow._handle_ai_output(host, context, 'run-a', '', 'assistant_stream(part-a)')
        MainWindow._handle_ai_output(host, context, 'run-a', 'Part complete', 'success')
        self.assertEqual(target.update_stream.call_count, 2)
        target.remove_transient.assert_called_once()
        host._display_ai.assert_called_once_with(context, 'Part complete', 'run-a')
        self.assertEqual(state.result_parts, ['Part complete'])

    def test_settings_save_opencode_without_changing_claude(self):
        with tempfile.TemporaryDirectory() as folder, \
                patch.object(AIConfigDialog, '_ping'), patch.object(AIConfigDialog, '_refresh_archify_status'), \
                patch('ui.components.ai_model_catalog.run_cpu', return_value=object()):
            dialog = AIConfigDialog(folder)
            self.addCleanup(lambda: dialog.done(QDialog.DialogCode.Rejected))
            old_model = dialog._config.model
            services = dialog._services
            services.selector.setCurrentIndex(services.selector.findData('opencode'))
            dialog.model_edit.setText('gateway/model')
            services.cli_path.setText('C:/OpenCode/opencode.exe')
            services.variant.setText('high')
            services.agent.setCurrentText('plan')
            services.providers.setPlainText('{"gateway":{"npm":"@ai-sdk/openai-compatible"}}')
            collected = dialog._collect_all()
            services.validate(collected)
            self.assertEqual(collected.model, old_model)
            profile = collected.service_profiles['opencode']
            self.assertEqual(profile['model'], 'gateway/model')
            self.assertEqual(profile['opencode_options']['agent'], 'plan')
            self.assertEqual(profile['opencode_options']['variant'], 'high')
            self.assertEqual(profile['opencode_options']['cli_path'], 'C:/OpenCode/opencode.exe')
            self.assertTrue(dialog.price_input.isEnabled())
            self.assertFalse(dialog.max_turns.isEnabled())
            with patch.object(dialog._changes, 'ask', return_value=QMessageBox.StandardButton.Save) as ask:
                services.selector.setCurrentIndex(0)
            ask.assert_called_once()
            self.assertEqual(dialog.model_edit.text(), old_model)

    def test_start_work_dispatch_passes_opencode_profile_and_native_limits(self):
        with tempfile.TemporaryDirectory() as folder:
            config = ai_config.default_config()
            config.max_turns, config.max_budget_usd = 8, 2
            config.service_profiles['opencode'] = {'model': 'gateway/model', 'permission_mode': 'plan',
                'env_vars': [{'key': 'WORKNODE_GATEWAY_KEY', 'value': 'offline-value'}],
                'opencode_options': {'agent': 'plan', 'variant': 'high'}}
            ai_config.save_config(folder, config)
            calls = []
            panel = SimpleNamespace(_main_window=SimpleNamespace(run_ai=lambda **kwargs: calls.append(kwargs) or 'fixture'),
                _project=SimpleNamespace(local_path=folder, session_id='legacy-claude'), _workspace=None,
                _fork_source_session_id=None, _force_new_session=False, _ai_session_started=True,
                _temp_tools=[], ai_output_signal=Mock(), _effective_add_dirs=lambda cfg: [],
                _active_curated=lambda: None, _skills_for_run=lambda *args: [], _tools_for_run=lambda cfg: [],
                _consume_pending_answers=lambda *args, **kwargs: None, _persist_session_id=lambda sid: None)
            panel._build_extra_args = MethodType(StartWorkPanel._build_extra_args, panel)
            with patch('ui.start_work.build_context_snapshot', return_value=None):
                StartWorkPanel._dispatch_ai_run(panel, 'request', '', '', {}, manage_running=False,
                    holds_session=True, run_options_override={'provider': 'opencode'})
            sent = calls[0]
            self.assertEqual(sent['provider'], 'opencode')
            self.assertEqual(sent['model'], 'gateway/model')
            self.assertEqual(sent['opencode_options'], {'agent': 'plan', 'variant': 'high'})
            self.assertIsNone(sent['max_turns'])
            self.assertIsNone(sent['max_budget_usd'])
            self.assertFalse(sent['resume'])
            self.assertTrue(sent['spec_review_enabled'])
            with patch('ui.start_work.build_context_snapshot', return_value=None):
                StartWorkPanel._dispatch_ai_run(panel, 'request', '', '', {}, manage_running=False,
                    holds_session=True, run_options_override={'provider': 'opencode', 'spec_review_enabled': False})
            self.assertFalse(calls[-1]['spec_review_enabled'])

    def test_session_dialog_loads_local_mirror_and_accepts_native_history(self):
        from ui.components.session_manager_dialog import SessionManagerDialog
        class Preview(NativeDocumentPreview):
            def set_project_path(self, path):
                self._project_path = path
        with tempfile.TemporaryDirectory() as folder, \
                patch('ui.components.session_manager_dialog.MarkdownPreview', Preview), \
                patch.object(SessionManagerDialog, '_read_native') as native:
            sid = 'ses_fixture'
            record_session_provider(folder, sid, 'opencode')
            append_message(folder, sid, 'assistant', 'Saved conclusion', message_id='msg_fixture')
            dialog = SessionManagerDialog(folder, sid, provider='opencode')
            self.addCleanup(dialog.deleteLater)
            self.assertEqual(dialog.session_list.count(), 1)
            dialog.session_list.setCurrentRow(0)
            self.assertIn('Saved conclusion', dialog.messages_preview._buffer)
            native.assert_called()
            rows = [SimpleNamespace(uuid='msg_native', type='assistant', message={'content': [{'type': 'text', 'text': 'Native conclusion'}]})]
            native.call_args.args[1](rows)
            self.assertIn('Native conclusion', dialog.messages_preview._buffer)
            chosen = []
            dialog.session_selected.connect(chosen.append)
            dialog._on_new_session_clicked()
            self.assertEqual(chosen, [''])

    def test_prices_and_usage_keep_service_identity_and_reasoning_subset(self):
        config = ai_config.default_config()
        config.price_input_per_m = 100
        config.service_profiles['opencode'] = {'model': 'gateway/model', 'price_input_per_m': 2}
        original = deepcopy(config)
        usage = {'provider': 'opencode', 'model': 'gateway/model', 'input_tokens': 1_000_000,
                 'output_tokens': 30, 'reasoning_tokens': 10, 'cost_usd': 9, 'cost_basis': 'OpenCode 估算'}
        self.assertEqual(usage_cost(usage, config), (2.0, '配置单价计算'))
        self.assertEqual(config, original)
        unknown = {**usage, 'model': 'gateway/other'}
        self.assertEqual(usage_cost(unknown, config), (9, 'OpenCode 估算'))
        record = make_record(usage, cost_usd=2, cost_basis='配置单价计算')
        result = aggregate([record])
        self.assertEqual(result['output_tokens'], 30)
        self.assertEqual(result['reasoning_tokens'], 10)
        self.assertEqual(result['by_provider']['opencode']['runs'], 1)


if __name__ == '__main__':
    unittest.main()
