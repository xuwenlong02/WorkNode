"""Folder lifecycle, static discovery and generic configuration of optional packages."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile
from unittest.mock import patch

from core.ai_module.extensions import manifests
from core.ai_module.providers import SPECS, refresh_providers


def make_package(root, name='sample'):
    directory = Path(root) / name
    package = 'worknode_fixture_' + name
    (directory / package).mkdir(parents=True)
    (directory / package / '__init__.py').write_text('', 'utf-8')
    manifest = {'id': name, 'host_api': 1, 'version': '1.0.0', 'python_package': package,
        'label': 'Example ' + name, 'description': 'Read and build project files',
        'features': ['Read reference documents', 'Build a project'],
        'capabilities': [{'key': 'tools', 'label': 'Use tools'}],
        'settings': [{'key': 'tools.cli_path', 'type': 'directory', 'label': 'CLI directory'}]}
    (directory / 'manifest.json').write_text(json.dumps(manifest), 'utf-8')
    return directory, manifest


class PackageDiscoveryTests(unittest.TestCase):
    def test_distribution_zip_reinstalls_as_discoverable_folder_without_build_artifacts(self):
        from scripts.package_mcp_extension import package
        with tempfile.TemporaryDirectory() as folder, tempfile.TemporaryDirectory() as restored:
            root = Path(folder)
            source, _ = make_package(root/'configured-mcp')
            (source/'__pycache__').mkdir()
            (source/'__pycache__/ignored.pyc').write_bytes(b'ignored')
            with patch('scripts.package_mcp_extension.ROOT', root), \
                    patch('scripts.package_mcp_extension.mcp_directory', return_value=root/'configured-mcp'):
                archive = package('sample')
            with zipfile.ZipFile(archive) as bundle:
                self.assertIn('sample/manifest.json', bundle.namelist())
                self.assertFalse(any('__pycache__' in name for name in bundle.namelist()))
                bundle.extractall(restored)
            with patch('core.ai_module.extensions.package_directory', return_value=Path(restored)):
                self.assertEqual(tuple(manifests()), ('sample',))

    def test_copy_and_remove_package_requires_no_install_and_never_imports_it(self):
        with tempfile.TemporaryDirectory() as folder, patch('core.ai_module.extensions.package_directory', return_value=Path(folder)):
            directory, _ = make_package(folder)
            (directory / 'worknode_fixture_sample/__init__.py').write_text("raise RuntimeError('must not import')", 'utf-8')
            self.assertIn('sample', manifests())
            self.assertNotIn('worknode_fixture_sample', sys.modules)
            (directory / 'manifest.json').rename(directory / 'disabled.json')
            self.assertEqual(manifests(), {})

    def test_bad_or_incompatible_manifest_does_not_break_other_packages(self):
        with tempfile.TemporaryDirectory() as folder, patch('core.ai_module.extensions.package_directory', return_value=Path(folder)):
            make_package(folder, 'good')
            invalid, value = make_package(folder, 'invalid')
            for changes in ({'host_api': 99}, {'settings': 'invalid'}, {'features': [None]},
                            {'tools': 'other_package.tools:run'}, {'python_package': '../escape'}):
                (invalid / 'manifest.json').write_text(json.dumps({**value, **changes}), 'utf-8')
                self.assertEqual(tuple(manifests()), ('good',))

    def test_setup_bootstraps_package_from_unrelated_terminal_directory(self):
        script = Path(__file__).resolve().parents[1] / 'core/ai_module/extension_setup.py'
        with tempfile.TemporaryDirectory() as folder, tempfile.TemporaryDirectory() as cwd:
            directory, value = make_package(folder)
            value['provider'] = {'label': 'Fixture', 'module': value['python_package'] + '.provider',
                'client_class': 'Client', 'setup_module': value['python_package'] + '.setup'}
            (directory / 'manifest.json').write_text(json.dumps(value), 'utf-8')
            (directory / value['python_package'] / 'setup.py').write_text('import sys,json; print(json.dumps(sys.argv[1:]))', 'utf-8')
            result = subprocess.run([sys.executable, str(script), 'sample', '--project', cwd, 'login'],
                cwd=cwd, env={**os.environ, 'WORKNODE_MCP_EXTENSIONS_DIR': folder},
                capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout), ['--project', cwd, 'login'])

    def test_setup_explicit_host_directory_overrides_an_unrelated_environment_path(self):
        script = Path(__file__).resolve().parents[1] / 'core/ai_module/extension_setup.py'
        with tempfile.TemporaryDirectory() as folder, tempfile.TemporaryDirectory() as cwd:
            directory, value = make_package(folder)
            value['provider'] = {'label': 'Fixture', 'module': value['python_package'] + '.provider',
                'client_class': 'Client', 'setup_module': value['python_package'] + '.setup'}
            (directory / 'manifest.json').write_text(json.dumps(value), 'utf-8')
            (directory / value['python_package'] / 'setup.py').write_text('import sys,json; print(json.dumps(sys.argv[1:]))', 'utf-8')
            result = subprocess.run([sys.executable, str(script), 'sample', '--packages', folder, '--project', cwd, 'login'],
                cwd=cwd, env={**os.environ, 'WORKNODE_MCP_EXTENSIONS_DIR': str(Path(cwd)/'not-installed')},
                capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout), ['--project', cwd, 'login'])


class PackageFormTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        from PyQt6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication([])

    def test_multiple_package_forms_and_absent_package_settings_are_preserved(self):
        from PyQt6.QtWidgets import QDialog, QVBoxLayout
        from core.ai_module.ai_config import default_config
        from ui.components.ai_extensions import AIExtensions
        with tempfile.TemporaryDirectory() as folder, patch('core.ai_module.extensions.package_directory', return_value=Path(folder)):
            make_package(folder, 'first')
            make_package(folder, 'second')
            dialog = QDialog()
            dialog._hook_dirty = lambda widget: None
            form = AIExtensions(dialog, QVBoxLayout(dialog))
            config = default_config()
            config.extensions = {'removed': {'enabled': True, 'custom': 'preserve'}}
            form.load(config)
            self.assertEqual(set(form.panels), {'first', 'second'})
            panel = form.panels['first']
            self.assertIn('Read reference', panel.feature_text.text())
            panel.enabled.setChecked(True)
            picker = panel.controls['tools.cli_path']
            self.assertTrue(picker.edit.isReadOnly())
            with patch('ui.components.tool_directory_picker.QFileDialog.getExistingDirectory', return_value=folder):
                picker.browse.click()
            self.assertEqual(picker.text(), folder)
            form.collect(config)
            self.assertEqual(config.extensions['first']['tools']['cli_path'], folder)
            self.assertEqual(config.extensions['removed']['custom'], 'preserve')
            picker.reset.click()
            form.collect(config)
            self.assertEqual(config.extensions['first']['tools']['cli_path'], '')
            (Path(folder)/'first/manifest.json').unlink()
            next_dialog = QDialog()
            next_dialog._hook_dirty = lambda widget: None
            next_form = AIExtensions(next_dialog, QVBoxLayout(next_dialog))
            self.assertEqual(set(next_form.panels), {'second'})
            dialog.deleteLater()
            next_dialog.deleteLater()

    def test_removed_provider_disappears_from_existing_assist_window(self):
        from core.ai_module.ai_config import default_config
        from ui.floating_ai_window import FloatingAIWindow
        from ui.components.ai_model_catalog import AIModelCatalog
        window = FloatingAIWindow()
        config = default_config()
        config.extensions = {'deveco': {'enabled': True, 'agent': {'enabled': True}}}
        owner = AIModelCatalog(window, view=window)
        try:
            with patch('ui.components.ai_model_catalog.run_cpu', return_value=object()):
                owner.set_context('.', config)
                index = window._provider_combo.findData('deveco')
                self.assertGreaterEqual(index, 0)
                window._provider_combo.setCurrentIndex(index)
                with tempfile.TemporaryDirectory() as folder, patch('core.ai_module.extensions.package_directory', return_value=Path(folder)):
                    owner.set_context('.', config)
                    self.assertNotIn('deveco', SPECS)
                    self.assertEqual(window._provider_combo.findData('deveco'), -1)
                    self.assertEqual(window.get_run_options()['provider'], 'claude')
        finally:
            refresh_providers()
            window.deleteLater()
