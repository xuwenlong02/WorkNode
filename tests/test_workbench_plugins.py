"""Package boundaries and a real four-slot authoring/install/unload cycle."""
import asyncio
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from core.workbench_plugins import KINDS, PluginContext, PluginRegistry
from core.workbench_plugins.authoring import authoring_prompt, parse_bundle, template, write_bundle
from core.md_plugins.lesson import list_lessons, lesson_entry


class WorkbenchPluginTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)
        self.registry = PluginRegistry(self.folder / 'plugins', self.folder / 'mcp', self.folder / 'lessons')

    def bundle(self, kind='navigation', name='example'):
        return write_bundle(json.dumps(template(kind, name)), self.folder / 'drafts')[0]

    def test_all_four_templates_validate_install_and_remain_discoverable_without_imports(self):
        for kind in KINDS:
            folder = self.bundle(kind, 'example-' + kind.replace('_', '-'))
            target = self.registry.install(folder)
            item = next(p for p in self.registry.discover() if p.directory == target)
            self.assertEqual(item.kind, kind)
            self.assertTrue(item.enabled)
        self.assertEqual(len(self.registry.discover()), 4)
        self.assertEqual(self.registry.errors, [])

    def test_discovery_is_static_factory_import_is_lazy_and_each_mount_has_its_own_state(self):
        folder = self.bundle()
        (folder / 'plugin.py').write_text('state = []\ndef create(context):\n state.append(1)\n return len(state)\n', encoding='utf-8')
        self.registry.install(folder)
        item = self.registry.find('example')
        self.assertEqual(self.registry.create(item, PluginContext()), 1)
        self.assertEqual(self.registry.create(item, PluginContext()), 1)
        (item.directory / 'plugin.py').write_text('raise RuntimeError("broken import")', encoding='utf-8')
        self.assertEqual(len(self.registry.discover()), 1)
        with self.assertRaisesRegex(RuntimeError, 'broken import'):
            self.registry.create(item, PluginContext())

    def test_disable_and_remove_preserve_package_data_and_other_plugins(self):
        self.registry.install(self.bundle(name='keep'))
        target = self.registry.install(self.bundle())
        (target / 'user-data.txt').write_text('keep this', encoding='utf-8')
        self.registry.enable('example', False)
        self.assertFalse(self.registry.find('example').enabled)
        self.assertEqual([p.id for p in self.registry.discover(include_disabled=False)], ['keep'])
        self.registry.enable('example', True)
        self.assertTrue(self.registry.find('example').enabled)
        archive = self.registry.remove('example')
        self.assertEqual((archive / 'user-data.txt').read_text(), 'keep this')
        self.assertIsNone(self.registry.find('example'))
        self.assertIsNotNone(self.registry.find('keep'))

    def test_default_disabled_plugin_requires_explicit_enabling(self):
        folder = self.bundle()
        manifest = json.loads((folder / 'plugin.json').read_text(encoding='utf-8'))
        manifest['default_enabled'] = False
        (folder / 'plugin.json').write_text(json.dumps(manifest), encoding='utf-8')
        self.registry.install(folder)
        self.assertFalse(self.registry.find('example').enabled)
        self.registry.enable('example', True)
        self.assertTrue(self.registry.find('example').enabled)

    def test_lesson_lifecycle_is_shared_by_the_actual_notebook_loader(self):
        target = self.registry.install(self.bundle('lesson'))
        root = str(self.registry.lesson_root)
        self.assertEqual(list_lessons(root), [('example', str(target / 'example.md'))])
        self.registry.enable('lesson:example', False)
        self.assertEqual(list_lessons(root), [])
        self.assertFalse(Path(lesson_entry(root, 'example')).exists())
        self.registry.enable('lesson:example', True)
        self.assertTrue(Path(lesson_entry(root, 'example')).is_file())

    def test_invalid_paths_syntax_and_duplicate_install_do_not_overwrite_existing_packages(self):
        for path in ('../outside.py', '/outside.py', 'C:/outside.py', 'a\\outside.py', '.disabled'):
            bundle = template('navigation')
            bundle['files'][path] = 'pass'
            with self.assertRaises(ValueError):
                parse_bundle(json.dumps(bundle))
        bundle = template('navigation')
        bundle['files']['plugin.py'] = 'broken syntax !'
        with self.assertRaises(SyntaxError):
            parse_bundle(json.dumps(bundle))
        folder = self.bundle()
        target = self.registry.install(folder)
        before = (target / 'plugin.py').read_bytes()
        with self.assertRaisesRegex(ValueError, '已安装'):
            self.registry.install(folder)
        self.assertEqual((target / 'plugin.py').read_bytes(), before)

    def test_invalid_manifest_does_not_hide_a_valid_plugin_or_execute_it(self):
        self.registry.install(self.bundle())
        bad = self.registry.root / 'broken'
        bad.mkdir()
        (bad / 'plugin.json').write_text('{', encoding='utf-8')
        self.assertEqual([p.id for p in self.registry.discover()], ['example'])
        self.assertIn('broken', self.registry.errors[0])

    def test_mcp_plugins_share_the_existing_runtime_disable_marker(self):
        from tests.test_extension_packages import make_package
        from core.ai_module.extensions import manifests
        make_package(self.registry.mcp_root)
        with patch('core.ai_module.extensions.package_directory', return_value=self.registry.mcp_root):
            self.assertIn('sample', manifests())
            self.registry.enable('mcp:sample', False)
            self.assertNotIn('sample', manifests())
            self.registry.enable('mcp:sample', True)
            self.assertIn('sample', manifests())

    def test_ai_template_exposes_a_real_mcp_tool_only_when_project_opted_in(self):
        from core.workbench_plugins.registry import configured_tool_servers
        from core.ai_module.external_mcp import probe_server
        target = self.registry.install(self.bundle('ai_tool'))
        with patch('core.workbench_plugins.registry.PluginRegistry', return_value=self.registry):
            self.assertEqual(configured_tool_servers(SimpleNamespace(extensions={})), {})
            server = configured_tool_servers(SimpleNamespace(extensions={'example': {'enabled': True}}))['example']
        self.assertIn(str(target).replace('\\', '/'), server['args'][0])
        # Real stdio initialize + tools/list; no external service and no model call.
        tools = asyncio.run(probe_server(dict(server, name='example'), str(target)))
        self.assertEqual(tools, ['connection_status'])

    def test_prompt_preserves_the_slot_contract_and_requires_real_evidence(self):
        prompt = authoring_prompt('接入 profiler', template('project_action'), source='C:/tools/DevEco')
        self.assertIn('公开文档', prompt)
        self.assertIn('不可伪造', prompt)
        self.assertIn('C:/tools/DevEco', prompt)
        self.assertIn('shutdown()', prompt)


if __name__ == '__main__':
    unittest.main()
