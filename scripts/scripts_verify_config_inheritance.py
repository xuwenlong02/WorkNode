"""Offline parent configuration inheritance checks (no UI, AI or user projects)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import tempfile
import unittest
import yaml

from core.project.config_inheritance import find_parent_project, inherit_parent_config
from core.ai_module.ai_config import load_config, default_config


class Tests(unittest.TestCase):
    def test_refresh_keeps_child_edits_but_updates_unchanged_fields(self):
        from core.ai_module.ai_config import save_config
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            child = root / 'child'
            (root / '.worknode').mkdir()
            child.mkdir()
            source = root / '.worknode/settings.yaml'
            source.write_text('model: parent1\nskills: [a]\nenable_hypium: true\nmcp_prompts: {user: old, hypium: old}\n', encoding='utf-8')
            inherit_parent_config(str(child))
            cfg = load_config(str(child))
            cfg.skills = []
            cfg.enable_hypium = False
            cfg.mcp_prompts['user'] = 'child'
            save_config(str(child), cfg)
            source.write_text('model: parent2\nskills: [b]\nenable_hypium: true\nmcp_prompts: {user: new, hypium: new}\n', encoding='utf-8')
            inherit_parent_config(str(child))
            cfg = load_config(str(child))
            self.assertEqual(cfg.model, 'parent2')
            self.assertEqual(cfg.skills, [])
            self.assertFalse(cfg.enable_hypium)
            self.assertEqual(cfg.mcp_prompts, {'user': 'child', 'hypium': 'new'})
            # Parent later matches the local choice: it remains a local override.
            source.write_text('model: parent3\nskills: []\n', encoding='utf-8')
            inherit_parent_config(str(child))
            source.write_text('model: parent4\nskills: [c]\n', encoding='utf-8')
            inherit_parent_config(str(child))
            self.assertEqual(load_config(str(child)).skills, [])

    def test_manual_yaml_edit_is_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            child = root / 'child'
            (root / '.worknode').mkdir()
            child.mkdir()
            source = root / '.worknode/settings.yaml'
            source.write_text('model: parent\n', encoding='utf-8')
            inherit_parent_config(str(child))
            target = child / '.worknode/settings.yaml'
            data = yaml.safe_load(target.read_text(encoding='utf-8'))
            data['model'] = 'manual'
            target.write_text(yaml.safe_dump(data), encoding='utf-8')
            source.write_text('model: updated\n', encoding='utf-8')
            inherit_parent_config(str(child))
            self.assertEqual(load_config(str(child)).model, 'manual')

    def test_nearest_ancestor_excludes_child_and_copies_entire_config(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            parent = root / 'parent'
            child = parent / 'group' / 'child'
            for directory in (root, parent, child):
                (directory / '.worknode').mkdir(parents=True)
            (root / '.worknode/settings.yaml').write_text('model: outer', encoding='utf-8')
            content = 'model: parent\nskills: [review]\nenv_vars: [{key: KEY, value: VALUE}]\nmcp_servers: [{name: demo}]\npredefined_tasks: template\nfuture_option: 42\n'
            (parent / '.worknode/settings.yaml').write_text(content, encoding='utf-8')
            (child / '.worknode/settings.yaml').write_text('model: child', encoding='utf-8')
            (child / '.worknode/session_id.txt').write_text('child-session', encoding='utf-8')
            self.assertEqual(find_parent_project(str(child)), parent)
            self.assertEqual(inherit_parent_config(str(child)), parent)
            child_config = yaml.safe_load((child / '.worknode/settings.yaml').read_text(encoding='utf-8'))
            self.assertEqual(child_config['model'], 'child')
            self.assertEqual(child_config['skills'], ['review'])
            self.assertEqual(child_config['future_option'], 42)
            self.assertEqual((child / '.worknode/session_id.txt').read_text(), 'child-session')
            self.assertEqual(len(list((child / '.worknode/config_backups').glob('*.yaml'))), 1)
            inherit_parent_config(str(child))
            self.assertEqual(len(list((child / '.worknode/config_backups').glob('*.yaml'))), 1)

    def test_nearest_parent_without_settings_uses_defaults(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            parent = root / 'parent'
            child = parent / 'child'
            (root / '.worknode').mkdir()
            (root / '.worknode/settings.yaml').write_text('model: wrong', encoding='utf-8')
            (parent / '.worknode').mkdir(parents=True)
            child.mkdir()
            inherit_parent_config(str(child))
            expected = default_config()
            # Connections are global; a newly inherited workspace starts unselected.
            expected.mcp_servers = []
            expected.selected_mcp_servers = []
            self.assertEqual(load_config(str(child)), expected)

    def test_no_ancestor_preserves_existing_configuration(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / '.worknode').mkdir()
            config = root / '.worknode/settings.yaml'
            config.write_text('model: existing', encoding='utf-8')
            # Isolate from machine-specific ancestors outside the temporary directory.
            from unittest.mock import patch
            with patch('core.project.config_inheritance.find_parent_project', return_value=None):
                self.assertIsNone(inherit_parent_config(str(root)))
            self.assertEqual(config.read_text(), 'model: existing')

    def test_invalid_parent_does_not_overwrite_child(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            child = root / 'child'
            (root / '.worknode').mkdir()
            (child / '.worknode').mkdir(parents=True)
            source = root / '.worknode/settings.yaml'
            target = child / '.worknode/settings.yaml'
            target.write_text('model: preserved', encoding='utf-8')
            for content in ('model: [', '- wrong'):
                source.write_text(content, encoding='utf-8')
                with self.assertRaises((ValueError, yaml.YAMLError)):
                    inherit_parent_config(str(child))
                self.assertEqual(target.read_text(), 'model: preserved')


if __name__ == '__main__':
    unittest.main()
