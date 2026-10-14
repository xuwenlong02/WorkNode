"""Verify project storage with the installed SDK, without calling a model."""
import asyncio
import json
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from claude_agent_sdk import ClaudeAgentOptions
from claude_agent_sdk._internal import session_resume
from core.ai_module.project_runtime import configure_project_runtime, project_runtime, _TEMP_ROOT
from core.ai_module.project_memory import configure_project_memory
from core.ai_module.image_read_guard import merge_image_deny_settings


class Store:
    async def load(self, key):
        return [{'type': 'user', 'message': {'role': 'user', 'content': 'test'}}]


class Runner:
    @project_runtime
    async def run(self, user_prompt, options):
        configure_project_memory(options)
        await asyncio.sleep(0.01)
        materialized = await session_resume.materialize_resume_session(options)
        path = materialized.config_dir
        try:
            assert path.is_relative_to(Path(options.cwd, '.worknode', 'tmp'))
            assert list(path.rglob('*.jsonl'))
            assert (path / '.credentials.json').is_file()
            return path
        finally:
            await materialized.cleanup()

    @project_runtime
    async def fail(self, user_prompt, options):
        raise asyncio.CancelledError()


class RuntimeTests(unittest.TestCase):
    def test_saved_runtime_model_routing_refreshes_after_user_changes_model(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = self.source(root)
            original = {'model': 'glm-5.2', 'env': {'ANTHROPIC_DEFAULT_HAIKU_MODEL': 'glm-5.2', 'TOKEN': 'fake'}}
            (source/'settings.json').write_text(json.dumps(original))
            first = self.options(root/'project', source)
            configure_project_runtime(first)
            target = Path(first.env['CLAUDE_CONFIG_DIR'])/'settings.json'
            saved = json.loads(target.read_text())
            saved['permissions'] = {'allow': ['Read'], 'deny': ['Write(secret)']}
            target.write_text(json.dumps(saved))
            original['model'] = 'glm-5.3'
            original['env']['ANTHROPIC_DEFAULT_HAIKU_MODEL'] = 'glm-5.3'
            (source/'settings.json').write_text(json.dumps(original))
            second = self.options(root/'project', source)
            configure_project_runtime(second)
            updated = json.loads(target.read_text())
            self.assertEqual(updated['model'], 'glm-5.3')
            self.assertEqual(updated['env']['ANTHROPIC_DEFAULT_HAIKU_MODEL'], 'glm-5.3')
            self.assertEqual(updated['env']['TOKEN'], 'fake')
            self.assertEqual(updated['permissions'], saved['permissions'])
            self.assertEqual(json.loads((source/'settings.json').read_text()), original)
            third = self.options(root/'project', source)
            third.env['ANTHROPIC_DEFAULT_HAIKU_MODEL'] = 'explicit-project-model'
            configure_project_runtime(third)
            self.assertEqual(json.loads(target.read_text())['env']['ANTHROPIC_DEFAULT_HAIKU_MODEL'], 'explicit-project-model')

    def source(self, root):
        source = root / 'original-config'
        source.mkdir()
        (source / '.credentials.json').write_text('{"example":"fake-token"}', encoding='utf-8')
        (source / '.claude.json').write_text('{"example":true}', encoding='utf-8')
        (source / 'settings.json').write_text(json.dumps({
            'permissions': {'deny': ['Read(secret)']}, 'autoMemoryEnabled': False}), encoding='utf-8')
        return source

    def options(self, root, source):
        return ClaudeAgentOptions(cwd=str(root), env={'CLAUDE_CONFIG_DIR': str(source), 'KEEP': 'yes'},
            resume='12345678-1234-4234-8234-123456789012', session_store=Store())

    def test_paths_auth_and_settings_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = self.source(root)
            originals = {p.name: p.read_bytes() for p in source.iterdir()}
            options = self.options(root / 'project', source)
            host_environment = dict(os.environ)
            configure_project_runtime(options)
            for key in ('CLAUDE_CONFIG_DIR', 'CLAUDE_CODE_TMPDIR', 'TMP', 'TEMP', 'TMPDIR', 'XDG_CACHE_HOME'):
                self.assertTrue(Path(options.env[key]).is_relative_to(root / 'project' / '.worknode'))
            self.assertEqual(options.env['KEEP'], 'yes')
            self.assertEqual(dict(os.environ), host_environment)
            config = Path(options.env['CLAUDE_CONFIG_DIR'])
            for name, data in originals.items():
                self.assertEqual((config / name).read_bytes(), data)
                self.assertEqual((source / name).read_bytes(), data)
            self.assertEqual((config / '.gitignore').read_text(), '*\n')
            options.settings = '{"permissions":{"deny":["Read(other)"]}}'
            configure_project_memory(options)
            settings = json.loads(Path(options.settings).read_text(encoding='utf-8'))
            self.assertEqual(settings['permissions']['deny'], ['Read(secret)', 'Read(other)'])
            self.assertFalse(settings['autoMemoryEnabled'])
            self.assertEqual(Path(settings['autoMemoryDirectory']), root / 'project' / '.worknode' / 'memory')

    def test_real_sdk_resume_concurrent_projects_and_cleanup(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = self.source(root)
            options = [self.options(root / name, source) for name in ('a', 'b')]
            async def check():
                paths = await asyncio.gather(*(Runner().run('', option) for option in options))
                self.assertNotEqual(paths[0], paths[1])
                self.assertTrue(all(not path.exists() for path in paths))
                self.assertIsNone(_TEMP_ROOT.get())
                with self.assertRaises(asyncio.CancelledError):
                    await Runner().fail('', options[0])
                self.assertIsNone(_TEMP_ROOT.get())
            asyncio.run(check())

    def test_image_settings_isolated_by_content(self):
        with tempfile.TemporaryDirectory() as directory:
            paths = []
            for name in ('a', 'b'):
                source = Path(directory, name + '.json')
                source.write_text(json.dumps({'env': {'TEST': name}}), encoding='utf-8')
                options = SimpleNamespace(cwd=directory, settings=str(source))
                merge_image_deny_settings(options)
                paths.append(options.settings)
                self.assertTrue(Path(options.settings).is_relative_to(Path(directory, '.worknode', 'files')))
                merge_image_deny_settings(options)
                self.assertEqual(options.settings, paths[-1])
            self.assertNotEqual(*paths)
            self.assertEqual(json.loads(Path(paths[0]).read_text())['env']['TEST'], 'a')


if __name__ == '__main__':
    unittest.main(verbosity=2)
