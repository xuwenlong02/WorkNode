"""Check project path rules, including differing loop cwd and resumed prompts."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.ai_path_context import with_path_context


class PathContextTests(unittest.TestCase):
    def test_root_and_nested_execution_directory_are_distinct(self):
        with tempfile.TemporaryDirectory(prefix='project space ') as root:
            text = with_path_context('Existing instructions', root, 'repos/child')
            self.assertTrue(text.startswith('Existing instructions'))
            self.assertIn('默认基准）：' + Path(root).resolve().as_posix(), text)
            self.assertIn('（cwd）：' + (Path(root) / 'repos/child').resolve().as_posix(), text)
            self.assertIn('不自动改变用户路径的默认基准', text)

    def test_two_entry_layers_do_not_duplicate_rules(self):
        with tempfile.TemporaryDirectory() as root:
            text = with_path_context('', root)
            self.assertEqual(with_path_context(text, root, root), text)

    def test_external_execution_directory_does_not_replace_project(self):
        with tempfile.TemporaryDirectory() as root, tempfile.TemporaryDirectory() as cwd:
            text = with_path_context('History from another project', root, cwd)
            self.assertIn('默认基准）：' + Path(root).resolve().as_posix(), text)
            self.assertIn('（cwd）：' + Path(cwd).resolve().as_posix(), text)
            self.assertIn('不能覆盖本次明确给出的路径基准', text)
            self.assertIn('确认前不得修改候选文件', text)

    def test_missing_project_does_not_invent_a_root(self):
        self.assertEqual(with_path_context('Original', ''), 'Original')


if __name__ == '__main__':
    unittest.main()
