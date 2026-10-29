"""Project MCP toggle round-trip with a plain QWidget preview, never WebEngine."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PyQt6.QtWidgets import QApplication, QWidget
from core.ai_module import ai_config
from ui.ai_config_dialog import AIConfigDialog


class HarmonyDocsConfigTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication(sys.argv)

    def test_toggle_prompt_save_reopen_and_parent_sync_field(self):
        from models.data_models import AppSettings
        from core.project.ai_config_sync import PAGE_FIELDS
        with tempfile.TemporaryDirectory() as folder, \
             patch('config.settings.load_settings', return_value=AppSettings()), \
             patch.object(AIConfigDialog, '_start_ping_timer'), \
             patch('core.ai_module.ai_config.get_skill_catalog', return_value=[]), \
             patch('ui.ai_config_dialog.QMessageBox.information'):
            dialog = AIConfigDialog(folder, initial_page='MCP', workflow_preview_factory=QWidget)
            try:
                self.assertTrue(dialog.harmony_docs_enable.isChecked())
                self.assertIn('harmony_docs', dialog.mcp_prompt_boxes)
                dialog.harmony_docs_enable.setChecked(False)
                dialog._on_apply()
            finally:
                dialog.close()
            self.assertFalse(ai_config.load_config(folder).enable_harmony_docs)
            reopened = AIConfigDialog(folder, initial_page='MCP', workflow_preview_factory=QWidget)
            try:
                self.assertFalse(reopened.harmony_docs_enable.isChecked())
                reopened.harmony_docs_enable.setChecked(True)
                reopened._on_apply()
            finally:
                reopened.close()
            self.assertTrue(ai_config.load_config(folder).enable_harmony_docs)
            self.assertIn('enable_harmony_docs', PAGE_FIELDS['MCP'])


if __name__ == '__main__':
    unittest.main()
