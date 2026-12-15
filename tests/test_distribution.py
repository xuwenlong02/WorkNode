"""Release inventory, writable-data separation and verified build-tool extraction."""
import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from unittest.mock import Mock
import zipfile

from config.runtime_paths import APP_ROOT, data_root, state_dir, terminal_profiles_path
from core.ai_module import ai_config
from tools.packaging.payload import inventory, split_requirements, stage
from tools.packaging.tooling import download, extract, tool


class DataPathsTests(unittest.TestCase):
    def test_qt_settings_are_also_isolated_from_development_registry(self):
        from ui.settings_store import app_settings
        factory=Mock()
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ,{'WORKNODE_DATA_DIR':directory}):
            app_settings('Session',factory=factory)
            self.assertEqual(Path(factory.call_args.args[0]),Path(directory).resolve()/'.worknode/ui/Session.ini')
        factory.reset_mock()
        with patch.dict(os.environ,{'WORKNODE_DATA_DIR':''}):
            app_settings('Session',factory=factory)
            factory.assert_called_once_with('WorkNode','Session')

    def test_source_checkout_keeps_existing_locations(self):
        with patch.dict(os.environ,{'WORKNODE_DATA_DIR':''}):
            self.assertEqual(data_root(),APP_ROOT)
            self.assertEqual(state_dir(),APP_ROOT/'.worknode')
            self.assertEqual(terminal_profiles_path(),APP_ROOT/'config/terminal_profiles.json')

    def test_installed_data_and_global_ai_settings_follow_user_root(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ,{'WORKNODE_DATA_DIR':folder}):
            root=Path(folder).resolve()
            self.assertEqual(data_root(),root)
            self.assertEqual(state_dir(),root/'.worknode')
            self.assertEqual(terminal_profiles_path(),root/'terminal_profiles.json')
            self.assertEqual(Path(ai_config._shared_dir()).resolve(),root/'.worknode')
            from core.specifications.presets import PresetCatalog
            self.assertEqual(PresetCatalog().root,root/'.worknode/specification_templates')
            from core.integrations.agent_tool_host import managed_tools_directory
            self.assertEqual(managed_tools_directory('example'),root/'.worknode/tools/example')
            from main import _ensure_worknode_dir
            self.assertEqual(Path(_ensure_worknode_dir()),root/'.worknode')
            self.assertTrue((root/'.worknode/skills').is_dir())


class PayloadTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)/'source'
        for name in ('main.py','mirror_main.py','README.md','LICENSE','config/__init__.py','config/mcp_prompt_defaults.yaml',
                     'core/ai_module/__init__.py','ui/flowchart_assets/editor.js',
                     'ui/flowchart_assets/third-party.licenses','ui/markdown_assets/flow_routing.js',
                     'ui/markdown_assets/flow-routing.wasm'):
            self.file(name)

    def file(self,name,body='sample'):
        path=self.root/name
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(body,encoding='utf-8')
        return path

    def test_personal_files_keys_and_development_trees_are_excluded(self):
        secrets=('settings.json','project_dirs.json','config/settings.json','config/terminal_profiles.json',
                 '.worknode/settings.yaml','externals/lessons/key2/private.p12','core/secret.key',
                 'core/secret.pem','core/.env','core/.claude/config.json','ui/node_modules/example/index.js',
                 'ui/flowchart_editor_web/src/main.jsx','docs/validation/evidence.md',
                 'externals/plugins/file-editors/onlyoffice/settings.json','externals/plugins/file-editors/onlyoffice/.env')
        for name in secrets:self.file(name,'do not distribute')
        self.file('docs/使用帮助.md')
        self.file('core/specifications/templates/lean.json')
        self.file('core/ai_module/LICENSE','upstream license')
        self.file('docs/examples/sample.md')
        self.file('docs/development-workbench.html')
        self.file('externals/plugins/file-editors/onlyoffice/plugin.json')
        self.file('externals/plugins/file-editors/onlyoffice/__init__.py')
        self.file('externals/plugins/file-editors/onlyoffice/compose.yaml')
        self.file('externals/plugins/workbench/my-button/plugin.json')
        self.file('externals/plugins/workbench/my-button/plugin.py')
        rows={path.as_posix() for path in inventory(self.root)}
        self.assertFalse(rows.intersection(secrets))
        self.assertIn('docs/使用帮助.md',rows)
        self.assertIn('core/specifications/templates/lean.json',rows)
        self.assertIn('core/ai_module/LICENSE',rows)
        self.assertIn('docs/examples/sample.md',rows)
        self.assertIn('docs/development-workbench.html',rows)
        self.assertIn('externals/plugins/file-editors/onlyoffice/plugin.json',rows)
        self.assertIn('externals/plugins/file-editors/onlyoffice/compose.yaml',rows)
        self.assertIn('externals/plugins/workbench/my-button/plugin.json',rows)
        self.assertIn('externals/plugins/workbench/my-button/plugin.py',rows)

    def test_stage_hashes_exact_current_source_and_resources(self):
        self.file('core/example.py','current uncommitted change')
        destination=Path(self.temp.name)/'payload'
        rows=stage(self.root,destination)
        row=next(item for item in rows if item['path']=='core/example.py')
        self.assertEqual(row['sha256'],hashlib.sha256(b'current uncommitted change').hexdigest())
        self.assertEqual((destination/'core/example.py').read_text(), 'current uncommitted change')

    def test_migrated_plugin_and_mcp_resources_include_native_host_without_other_external_libraries(self):
        packages = ('externals/plugins/file-editors/onlyoffice-desktop/plugin.json',
                    'externals/plugins/file-editors/onlyoffice-desktop/bin/win-x64/worknode-office-host.exe',
                    'externals/mcp/deveco/manifest.json',
                    'externals/mcp/deveco/worknode_deveco/__init__.py')
        private = ('externals/plugins/personal/notes.md', 'externals/skills/personal/SKILL.md',
                   'externals/lessons/private.md')
        for name in (*packages, *private):
            self.file(name)
        rows = {path.as_posix() for path in inventory(self.root)}
        self.assertTrue(set(packages).issubset(rows))
        self.assertFalse(rows.intersection(private))

    def test_missing_submodule_or_built_assets_fails_before_packaging(self):
        (self.root/'core/ai_module/__init__.py').unlink()
        with self.assertRaisesRegex(ValueError,'core/ai_module'):
            inventory(self.root)

    def test_knowledge_dependencies_are_optional_without_copying_index_options(self):
        base,optional=split_requirements('--index-url https://example.test/\n--trusted-host example.test\n'
                                         'PyQt6>=6.8\nchromadb\nsentence_transformers\n# comment\n')
        self.assertEqual(base,'PyQt6>=6.8\n')
        self.assertEqual(optional,'chromadb\nsentence_transformers\n')

    def test_release_check_reports_what_the_entry_reaches_but_the_package_lacks(self):
        """独立投屏的发布自检：入口走得到的模块（函数里的 import 也算）不在包里 / 不在依赖锁里就报出来，
        写在 try/except ModuleNotFoundError 里的可选 import 不算。"""
        from tools.packaging.payload import unshipped_dependencies
        self.file('core/__init__.py')
        self.file('utils/__init__.py')
        self.file('mirror_main.py','import config.settings\nimport utils.helper\nimport config.optional\n')
        self.file('config/settings.py','from core.ai_module.extensions import resolver\n')       # 顶层 import，没打包
        self.file('core/ai_module/__init__.py')
        self.file('core/ai_module/extensions.py','def resolver(): pass\n')
        self.file('utils/helper.py','def run():\n    import vendorlib\n')                       # 函数里的 import
        self.file('config/optional.py','try:\n    import core.ai_module.extensions\nexcept ModuleNotFoundError:\n    pass\n')
        shipped={'mirror_main.py','config/settings.py','utils/helper.py','config/optional.py'}
        self.assertEqual(unshipped_dependencies(self.root,'mirror_main',shipped,{'pyqt6'}),[
            'core.ai_module.extensions  ← config.settings ← mirror_main',
            'vendorlib（构建环境里也没有这个第三方库）  ← utils.helper ← mirror_main'])   # A ← B：A 被 B import
        # 补上 AI 模块之后只剩第三方那一项
        shipped|={'core/__init__.py','core/ai_module/__init__.py','core/ai_module/extensions.py'}
        self.assertEqual(unshipped_dependencies(self.root,'mirror_main',shipped,{'pyqt6'}),
                         ['vendorlib（构建环境里也没有这个第三方库）  ← utils.helper ← mirror_main'])
        # 函数里的第三方库进了依赖锁（锁里的名字不分大小写）之后就干净了；找不到入口文件时没有可达的引用
        self.file('utils/helper.py','import PyQt6\n')
        self.assertEqual(unshipped_dependencies(self.root,'mirror_main',shipped,{'PyQt6'}),[])
        self.assertEqual(unshipped_dependencies(self.root,'no_such_entry',shipped,{'pyqt6'}),[])   # 找不到入口文件：没有可达的引用

    def test_extraction_rejects_paths_outside_owned_directory(self):
        archive=Path(self.temp.name)/'invalid.zip'
        with zipfile.ZipFile(archive,'w') as bundle:bundle.writestr('../escape.py','invalid')
        with self.assertRaisesRegex(ValueError,'越界'):
            extract(archive,Path(self.temp.name)/'tools')
        self.assertFalse((Path(self.temp.name)/'escape.py').exists())

    def test_cached_tool_checksum_is_verified_and_root_compiler_is_selected(self):
        cache=Path(self.temp.name)/'downloads'
        cache.mkdir()
        archive=cache/'nsis-1.zip'
        with zipfile.ZipFile(archive,'w') as bundle:
            bundle.writestr('nsis-1/makensis.exe','compiler')
            bundle.writestr('nsis-1/Bin/makensis.exe','secondary compiler')
        record=dict(version='1',url='https://example.test/tool.zip',sha256=hashlib.sha256(archive.read_bytes()).hexdigest())
        with patch('urllib.request.urlopen',side_effect=AssertionError('cached verified tools must not download')):
            compiler=tool(record,cache,'nsis','makensis.exe')
        self.assertEqual(compiler.read_text(),'compiler')


if __name__=='__main__':unittest.main()
