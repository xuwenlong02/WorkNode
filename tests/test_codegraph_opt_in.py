"""The experimental graph only enters AI requests after explicit project opt-in."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from core.ai_module import ai_config
from core.ai_module.config import ClaudeConfig
from core.ai_module.mcp.code_analysis import runtime, worknode
from core.ai_module.options_builder import build_base_opts
from core.context_mirror.tool_estimates import tool_rows
from ui.ai_config_dialog import AIConfigDialog
from ui.components.codegraph_browser import CodeGraphBrowser
from ui.start_work import StartWorkPanel
from PyQt6.QtWidgets import QApplication, QWidget


class CodegraphOptInTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication(sys.argv)

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='graph opt in ')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def test_missing_flag_and_legacy_servers_stay_disabled(self):
        self.assertFalse(ai_config.default_config().enable_code_analysis)
        self.assertFalse(ClaudeConfig(cwd=str(self.root)).enable_code_analysis)
        config_path = self.root / '.worknode/settings.yaml'
        config_path.parent.mkdir()
        config_path.write_text('mcp_servers:\n- name: codegraph-mcp\n  command: stale-node\n- name: code_analysis\n  command: stale-python\n', encoding='utf-8')
        cfg = ai_config.load_config(str(self.root))
        self.assertFalse(cfg.enable_code_analysis)
        self.assertEqual(runtime.effective_servers(str(self.root), cfg.mcp_servers), [])

    def test_host_and_standalone_disabled_registration_never_prepares_a_runtime(self):
        for module in (worknode, runtime):
            with self.subTest(module=module.__name__), patch.object(runtime, '_host_runtime', return_value=None), \
                 patch.object(module, 'builtin_server', side_effect=AssertionError('must not register')):
                options = SimpleNamespace(mcp_servers={'code_analysis': {}, 'codegraph-mcp': {}, 'other': {'command': 'other'}},
                                          allowed_tools=['Read', 'mcp__codegraph-mcp__*', 'mcp__code_analysis__search'],
                                          disallowed_tools=['mcp__other__danger'], system_prompt={'append': 'Keep this prompt.'})
                self.assertFalse(module.install_codegraph(options, SimpleNamespace(cwd=str(self.root))))
                self.assertEqual(options.mcp_servers, {'other': {'command': 'other'}})
                self.assertEqual(options.allowed_tools, ['Read'])
                self.assertEqual(options.system_prompt, {'append': 'Keep this prompt.'})
                self.assertEqual(options.disallowed_tools, ['mcp__other__danger'])

    def test_sdk_options_follow_toggle_and_preserve_unrelated_servers(self):
        cfg = ClaudeConfig(cwd=str(self.root), mcp_servers=[dict(name='other', command='other'),
                           dict(name='codegraph-mcp', command='stale-node')],
                           allowed_tools=['Read', 'mcp__codegraph-mcp__*'])
        disabled = build_base_opts(cfg)
        self.assertEqual(set(disabled['mcp_servers']), {'other'})
        self.assertNotIn('mcp__codegraph-mcp__*', disabled['allowed_tools'])
        cfg.enable_code_analysis = True
        enabled = build_base_opts(cfg)
        self.assertEqual(set(enabled['mcp_servers']), {'other', 'codegraph-mcp'})
        self.assertNotEqual(enabled['mcp_servers']['codegraph-mcp']['command'], 'stale-node')
        self.assertEqual(enabled['mcp_servers']['other'], disabled['mcp_servers']['other'])
        cfg.enable_code_analysis = False
        self.assertEqual(build_base_opts(cfg)['mcp_servers'], disabled['mcp_servers'])

    def test_prompt_and_token_estimate_follow_project_toggle(self):
        cfg = ai_config.default_config()
        cfg.mcp_prompts = {'codegraph-mcp': 'Custom graph policy.'}
        panel = SimpleNamespace(_ai_cfg=cfg)
        self.assertNotIn('代码知识图谱', dict(StartWorkPanel._mcp_prompt_notes(panel)))
        self.assertNotIn('mcp:codegraph', {row['key'] for row in tool_rows(ai_config.to_dict(cfg), str(self.root))})
        cfg.enable_code_analysis = True
        self.assertEqual(dict(StartWorkPanel._mcp_prompt_notes(panel))['代码知识图谱'], 'Custom graph policy.')
        self.assertIn('mcp:codegraph', {row['key'] for row in tool_rows(ai_config.to_dict(cfg), str(self.root))})

    def test_context_browser_does_not_auto_sync_existing_index_while_disabled(self):
        database = self.root / '.worknode/codegraph/graph.db'
        database.parent.mkdir(parents=True)
        database.touch()
        widget = CodeGraphBrowser(str(self.root))
        self.addCleanup(widget.close)
        with patch.object(widget, '_load') as load:
            widget._initial_load()
        load.assert_not_called()
        self.assertIn('默认关闭', widget._status.text())

    def test_project_checkbox_can_enable_save_reload_and_disable(self):
        from models.data_models import AppSettings
        with patch('config.settings.load_settings', return_value=AppSettings()), \
             patch.object(AIConfigDialog, '_start_ping_timer'), \
             patch('core.ai_module.ai_config.get_skill_catalog', return_value=[]), \
             patch('ui.ai_config_dialog.QMessageBox.information'):
            dialog = AIConfigDialog(str(self.root), initial_page='MCP', workflow_preview_factory=QWidget)
            self.addCleanup(dialog.close)
            self.assertFalse(dialog.code_analysis_enable.isChecked())
            self.assertTrue(dialog.code_analysis_enable.isEnabled())
            dialog.code_analysis_enable.setChecked(True)
            dialog._on_apply()
            self.assertTrue(ai_config.load_config(str(self.root)).enable_code_analysis)
            reopened = AIConfigDialog(str(self.root), initial_page='MCP', workflow_preview_factory=QWidget)
            self.addCleanup(reopened.close)
            self.assertTrue(reopened.code_analysis_enable.isChecked())
            reopened.code_analysis_enable.setChecked(False)
            reopened._on_apply()
            self.assertFalse(ai_config.load_config(str(self.root)).enable_code_analysis)


if __name__ == '__main__':
    unittest.main()
