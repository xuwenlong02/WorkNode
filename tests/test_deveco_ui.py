"""Project opt-in, profile isolation, and run selection without starting a CLI."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import tempfile
import unittest
from unittest.mock import patch
from unittest.mock import Mock
from types import MethodType, SimpleNamespace

from PyQt6.QtCore import QCoreApplication, Qt
from PyQt6.QtWidgets import QApplication, QDialog

if QApplication.instance() is None:
    QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)

from core.ai_module.providers import SPECS
from core.ai_module.ai_config import default_config
from ui.ai_config_dialog import AIConfigDialog
from ui.floating_ai_window import FloatingAIWindow
from ui.components.ai_model_catalog import AIModelCatalog


@unittest.skipUnless('deveco' in SPECS, 'Optional adapter not installed')
class DevEcoUITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_project_opt_in_profiles_and_saved_paths(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(AIConfigDialog, '_ping'), \
             patch.object(AIConfigDialog, '_refresh_archify_status'), \
             patch.object(AIConfigDialog, '_confirm_config_changes', return_value=True), \
             patch('ui.components.ai_model_catalog.run_cpu', return_value=object()):
            dialog = AIConfigDialog(folder)
            self.addCleanup(lambda: dialog.done(QDialog.DialogCode.Rejected))
            self.addCleanup(dialog._changes.checkpoint)
            panel = dialog._extensions.panels['deveco']
            self.assertGreaterEqual(dialog._nav_row('扩展工具'),0)
            self.assertTrue(dialog._pages['扩展工具'].isAncestorOf(panel.group))
            self.assertFalse(dialog._pages['MCP'].isAncestorOf(panel.group))
            self.assertFalse(panel.enabled.isChecked())
            old = dialog._config.model
            panel.enabled.setChecked(True)
            panel.controls['agent.enabled'].setChecked(True)
            panel.controls['tools.enabled'].setChecked(True)
            panel.controls['tools.cli_path'].setText('C:/tools/cli.js')
            dialog._services.selector.setCurrentIndex(dialog._services.selector.findData('deveco'))
            dialog.model_edit.setText('gateway/model')
            dialog._services.cli_path.setText('C:/tools/deveco.exe')
            collected = dialog._collect_all()
            dialog._services.validate(collected)
            self.assertEqual(collected.model, old)
            self.assertEqual(collected.service_profiles['deveco']['provider_options']['cli_path'], 'C:/tools/deveco.exe')
            self.assertTrue(collected.extensions['deveco']['enabled'])
            self.assertEqual(collected.extensions['deveco']['tools']['cli_path'], 'C:/tools/cli.js')
            self.assertFalse(dialog.effort.isEnabled())
            self.assertIn('DevEco', dialog._services.opencode_group.title())
            self.assertTrue(dialog._services.cli_path.edit.isReadOnly())
            dialog._services.copy_setup_command()
            copied = self.app.clipboard().text()
            self.assertIn('extension_setup.py', copied)
            self.assertIn('deveco', copied)

    def test_runtime_choice_and_native_options_are_independent(self):
        window = FloatingAIWindow()
        self.addCleanup(window.deleteLater)
        cfg = default_config()
        cfg.extensions = {'deveco': {'enabled': True, 'agent': {'enabled': True}}}
        owner = AIModelCatalog(window, view=window)
        with patch('ui.components.ai_model_catalog.run_cpu', return_value=object()):
            owner.set_context('.', cfg)
            index = window._provider_combo.findData('deveco')
            self.assertTrue(window._provider_combo.model().item(index).isEnabled())
            window._provider_combo.setCurrentIndex(index)
            window.set_service_options('deveco', {'agent': 'plan'})
            options = window.get_run_options()
            self.assertEqual(options['provider'], 'deveco')
            self.assertEqual(options['provider_options']['agent'], 'plan')
            self.assertNotIn('opencode_options', options)
            cfg.extensions = {}
            owner.set_context('.', cfg)
            self.assertEqual(window.get_run_options()['provider'], 'claude')
            self.assertFalse(window._provider_combo.model().item(index).isEnabled())

    def test_start_work_dispatch_forwards_optional_profile_and_switches(self):
        from core.ai_module import ai_config
        from ui.start_work import StartWorkPanel
        with tempfile.TemporaryDirectory() as folder:
            cfg = default_config()
            cfg.extensions = {'deveco': {'enabled': True, 'agent': {'enabled': True}}}
            cfg.service_profiles['deveco'] = {'model': 'fixture/model', 'permission_mode': 'plan',
                                             'provider_options': {'agent': 'plan', 'variant': ''}}
            cfg.max_turns = 8
            ai_config.save_config(folder, cfg)
            calls = []
            panel = SimpleNamespace(_main_window=SimpleNamespace(run_ai=lambda **kwargs: calls.append(kwargs) or 'fixture'),
                _project=SimpleNamespace(local_path=folder, session_id='old-claude'), _workspace=None,
                _fork_source_session_id=None, _force_new_session=False, _ai_session_started=True,
                _temp_tools=[], ai_output_signal=Mock(), _effective_add_dirs=lambda cfg: [],
                _active_curated=lambda: None, _skills_for_run=lambda *args: [], _tools_for_run=lambda cfg: [],
                _consume_pending_answers=lambda *args, **kwargs: None, _persist_session_id=lambda sid: None)
            panel._build_extra_args = MethodType(StartWorkPanel._build_extra_args, panel)
            with patch('ui.start_work.build_context_snapshot', return_value=None):
                StartWorkPanel._dispatch_ai_run(panel, 'request', '', '', {}, manage_running=False,
                    holds_session=True, run_options_override={'provider': 'deveco', 'spec_review_enabled': False})
            self.assertEqual(calls[0]['provider'], 'deveco')
            self.assertEqual(calls[0]['provider_options']['agent'], 'plan')
            self.assertTrue(calls[0]['extensions']['deveco']['agent']['enabled'])
            self.assertIsNone(calls[0]['max_turns'])
            self.assertFalse(calls[0]['resume'])
