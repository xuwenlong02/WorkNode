"""项目 memory 路由及 settings 合并验证，不启动模型。"""
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from core.ai_module.project_memory import configure_project_memory


class MemoryTests(unittest.TestCase):
    def test_absolute_path_independent_of_resume_environment(self):
        with tempfile.TemporaryDirectory() as directory:
            options = SimpleNamespace(cwd=directory, settings=None,
                                      env={'CLAUDE_CONFIG_DIR': 'C:/Temp/claude-resume-test'})
            configure_project_memory(options)
            settings_path = options.settings
            settings = json.loads(Path(settings_path).read_text(encoding='utf-8'))
            self.assertEqual(Path(settings['autoMemoryDirectory']), Path(directory, '.worknode', 'memory'))
            self.assertTrue(Path(settings['autoMemoryDirectory']).is_dir())
            self.assertEqual(options.env['CLAUDE_CONFIG_DIR'], 'C:/Temp/claude-resume-test')
            configure_project_memory(options)
            self.assertEqual(options.settings, settings_path)

    def test_preserves_settings_file_and_inline_json(self):
        with tempfile.TemporaryDirectory() as directory:
            original = {'permissions': {'deny': ['Read(**/*.png)']}, 'autoMemoryEnabled': False}
            path = Path(directory, 'user-settings.json')
            path.write_text(json.dumps(original), encoding='utf-8')
            for value in (str(path), json.dumps(original)):
                options = SimpleNamespace(cwd=directory, settings=value)
                configure_project_memory(options)
                settings = json.loads(Path(options.settings).read_text(encoding='utf-8'))
                self.assertEqual(settings['permissions'], original['permissions'])
                self.assertFalse(settings['autoMemoryEnabled'])
            self.assertEqual(json.loads(path.read_text()), original)

    def test_projects_isolated(self):
        with tempfile.TemporaryDirectory() as directory:
            options = [SimpleNamespace(cwd=str(Path(directory, name)), settings=None) for name in ('a', 'b')]
            for option in options:
                configure_project_memory(option)
            paths = [json.loads(Path(o.settings).read_text())['autoMemoryDirectory'] for o in options]
            self.assertNotEqual(paths[0], paths[1])


if __name__ == '__main__':
    unittest.main(verbosity=2)
