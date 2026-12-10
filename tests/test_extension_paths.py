"""Global package paths drive live discovery, independently of project/cwd paths."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from config.runtime_paths import APP_ROOT
from config.settings import load_settings, save_settings, plugins_directory, mcp_directory
from core.ai_module.extensions import manifests, package_directory
from core.file_editors.registry import EditorRegistry
from models.data_models import AppSettings
from tests.test_extension_packages import make_package


class ExtensionPathsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PyQt6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        setting_file = patch('config.settings.SETTINGS_FILE', str(self.root/'settings.json'))
        setting_file.start()
        self.addCleanup(setting_file.stop)
        environment = patch.dict(os.environ, {'WORKNODE_MCP_EXTENSIONS_DIR': ''})
        environment.start()
        self.addCleanup(environment.stop)

    def test_empty_settings_use_shipped_defaults_and_keep_installed_editor_data_separate(self):
        self.assertEqual(plugins_directory(), APP_ROOT/'externals/plugins')
        self.assertEqual(mcp_directory(), APP_ROOT/'externals/mcp')
        registry = EditorRegistry(root=self.root/'installed')
        self.assertEqual(registry.bundled, APP_ROOT/'externals/plugins/file-editors')
        self.assertEqual(registry.root, self.root/'installed')
        self.assertEqual({item['id'] for item in registry.discover(bundled=True)}, {'onlyoffice', 'onlyoffice-desktop'})

    def test_saved_global_paths_update_live_discovery_and_preserve_other_settings(self):
        settings = AppSettings(plugin_path=str(self.root/'shared plugins'), mcp_path=str(self.root/'shared mcp'),
                               skill_path='skills-stay-here', lesson_path='lessons-stay-here')
        save_settings(settings)
        loaded = load_settings()
        self.assertEqual(loaded.plugin_path, settings.plugin_path)
        self.assertEqual(loaded.mcp_path, settings.mcp_path)
        self.assertEqual(loaded.skill_path, settings.skill_path)
        self.assertEqual(loaded.lesson_path, settings.lesson_path)
        registry = EditorRegistry(root=self.root/'installed')
        self.assertEqual(registry.bundled, Path(settings.plugin_path)/'file-editors')
        make_package(Path(settings.mcp_path))
        self.assertEqual(package_directory(), Path(settings.mcp_path))
        self.assertEqual(tuple(manifests()), ('sample',))
        settings.plugin_path = str(self.root/'new plugins')
        settings.mcp_path = str(self.root/'new mcp')
        save_settings(settings)
        self.assertEqual(registry.bundled, Path(settings.plugin_path)/'file-editors')
        self.assertEqual(package_directory(), Path(settings.mcp_path))
        self.assertEqual(manifests(), {})

    def test_relative_paths_are_app_relative_and_explicit_sdk_environment_still_works(self):
        save_settings(AppSettings(plugin_path='custom/plugins', mcp_path='custom/mcp'))
        self.assertEqual(plugins_directory(), APP_ROOT/'custom/plugins')
        self.assertEqual(mcp_directory(), APP_ROOT/'custom/mcp')
        with patch.dict(os.environ, {'WORKNODE_MCP_EXTENSIONS_DIR': str(self.root/'sdk-packages')}):
            self.assertEqual(package_directory(), self.root/'sdk-packages')

    def test_global_settings_form_loads_and_saves_package_directories(self):
        from ui.settings_panel import SettingsPanel
        save_settings(AppSettings(plugin_path=str(self.root/'old plugins'), mcp_path=str(self.root/'old mcp')))
        panel = SettingsPanel()
        self.addCleanup(panel.close)
        self.assertEqual(panel.plugin_path_edit.text(), str(self.root/'old plugins'))
        panel.plugin_path_edit.setText(str(self.root/'selected plugins'))
        panel.mcp_path_edit.setText(str(self.root/'selected mcp'))
        with patch('ui.settings_panel.QMessageBox.information'), patch.object(panel, '_apply_theme'):
            panel._save()
        self.assertEqual(plugins_directory(), self.root/'selected plugins')
        self.assertEqual(mcp_directory(), self.root/'selected mcp')
