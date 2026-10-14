"""Graph dialog migration: symbol impact lives in the shared MCP workspace."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from pathlib import Path
import sys
import tempfile
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PyQt6.QtWidgets import QApplication
from core.context_mirror.snapshot import build_context_snapshot
from ui.context_mirror_dialog import ContextMirrorDialog

class SharedGraphDialogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_one_workspace_and_existing_impact_capability(self):
        with tempfile.TemporaryDirectory() as project:
            snapshot = build_context_snapshot(project, base_user_prompt='hi', system_prompt='sys', config_fields={})
            dialog = ContextMirrorDialog(snapshot, None, {'project_dir': project})
            self.addCleanup(dialog.close)
            self.assertEqual(dialog._tabs.count(), 8)
            self.assertFalse(hasattr(dialog, '_blast_view'))
            self.assertFalse(hasattr(dialog, '_symbol_graph'))
            browser = dialog._codegraph_browser
            self.assertGreaterEqual(browser._tool.findData('impact_analysis'), 0)
            dialog.focus_graph('src/client.cpp')
            self.assertEqual(browser._query.text(), 'src/client.cpp')
            self.assertIs(dialog._tabs.currentWidget(), browser.parentWidget())
            dialog.set_snapshot(snapshot, {})
            self.assertEqual(dialog._tabs.count(), 8)

if __name__ == '__main__':
    unittest.main()
