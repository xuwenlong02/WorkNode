"""Marketplace JSON -> UI -> persisted config -> SDK transport map."""
import os
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QCoreApplication, Qt
from core.ai_module.external_mcp import import_servers, normalize_servers
from core.ai_module import ai_config
from core.ai_module.config import ClaudeConfig
from core.ai_module.options_builder import build_base_opts
from ui.ai_config_dialog import AIConfigDialog

MEMORY = '{"servers":{"memory":{"command":"npx","args":["-y","@modelcontextprotocol/server-memory"]}}}'


class ExternalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if QApplication.instance() is None:
            QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
        cls.app = QApplication.instance() or QApplication(['external-mcp-test'])

    def test_memory_roundtrip(self):
        entries = import_servers(MEMORY)
        with tempfile.TemporaryDirectory() as root:
            dialog = AIConfigDialog(root)
            dialog._fill_mcp(entries)
            cfg = dialog._collect_all()
            self.assertEqual(cfg.mcp_servers, entries)
            ai_config.save_config(root, cfg)
            loaded = ai_config.load_config(root)
            runtime = build_base_opts(ClaudeConfig(cwd=root, mcp_servers=loaded.mcp_servers))
            self.assertEqual(runtime['mcp_servers']['memory']['args'], ['-y', '@modelcontextprotocol/server-memory'])
            self.assertEqual(runtime['mcp_servers']['memory']['type'], 'stdio')
            dialog.close()

    def test_remote_headers_and_env_roundtrip(self):
        entries = import_servers('{"mcpServers":{"remote":{"type":"http","url":"https://example.test/mcp","headers":{"Authorization":"Bearer example"}},"local":{"command":"python","args":["file with spaces.py"],"env":{"PATH":"a;b","VALUE":"x=y"}}}}')
        with tempfile.TemporaryDirectory() as root:
            dialog = AIConfigDialog(root)
            dialog._fill_mcp(entries)
            self.assertEqual(dialog._mcp_collect(), entries)
            dialog.close()

    def test_reject_invalid_config(self):
        for value in [{'servers': {'x': 4}}, [{'name':'memory','command':'npx','args':'-y'}],
                      [{'name':'code_analysis','command':'npx'}], [{'name':'x','type':'sdk','url':'https://example.test'}],
                      [{'name':'x','command':'npx'},{'name':'x','command':'python'}]]:
            with self.assertRaises(ValueError):
                normalize_servers(value)


if __name__ == '__main__':
    unittest.main()
