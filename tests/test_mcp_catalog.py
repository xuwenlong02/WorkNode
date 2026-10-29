"""Global definitions, project selection, draft conflicts and transactional save."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import yaml

from core.ai_module import ai_config
from core.ai_module import mcp_catalog as catalog


ENTRY = dict(name='context-mode', type='stdio', command='context-mode', args=[])


class McpCatalogTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='worknode-mcp-catalog-')
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.path = self.root/'global/mcp.yaml'
        patcher = patch.object(catalog, 'catalog_path', return_value=self.path)
        patcher.start()
        self.addCleanup(patcher.stop)

    def install(self, entries=None):
        with catalog.edit_catalog(entries or [ENTRY], catalog.load_catalog()):
            pass

    def test_global_add_is_visible_without_activating_another_project(self):
        self.install()
        first = ai_config.AIProjectConfig(mcp_servers=[ENTRY])
        ai_config.save_config(str(self.root/'first'), first)
        raw = yaml.safe_load((self.root/'first/.worknode/settings.yaml').read_text(encoding='utf-8'))
        self.assertEqual(raw['selected_mcp_servers'], ['context-mode'])
        self.assertEqual(raw['mcp_servers'], [])
        self.assertEqual(ai_config.load_config(str(self.root/'first')).mcp_servers, [ENTRY])
        other = ai_config.load_config(str(self.root/'other'))
        self.assertEqual(other.mcp_servers, [])
        self.assertEqual(catalog.merged_catalog(other.mcp_servers), [ENTRY])
        self.assertFalse(ai_config.build_ai_config_extra(other)['mcp_servers'])

    def test_new_connections_keep_the_draft_display_order(self):
        entries = [ENTRY, dict(name='remote', type='http', url='https://example.test/mcp')]
        self.install(entries)
        self.assertEqual(catalog.load_catalog(), entries)

    def test_uncheck_only_changes_the_project_selection(self):
        self.install()
        root = str(self.root/'project')
        ai_config.save_config(root, ai_config.AIProjectConfig(mcp_servers=[ENTRY]))
        config = ai_config.load_config(root)
        config.mcp_servers = []
        ai_config.save_config(root, config)
        self.assertEqual(ai_config.load_config(root).mcp_servers, [])
        self.assertEqual(catalog.load_catalog(), [ENTRY])

    def test_updated_global_connection_is_resolved_by_existing_project_references(self):
        self.install()
        root = str(self.root/'project')
        ai_config.save_config(root, ai_config.AIProjectConfig(mcp_servers=[ENTRY]))
        updated = dict(ENTRY, command='new-context-mode')
        self.install([updated])
        self.assertEqual(ai_config.load_config(root).mcp_servers, [updated])
        self.install([dict(name='other', command='other', type='stdio')])
        self.assertEqual(ai_config.load_config(root).mcp_servers, [])

    def test_legacy_inline_settings_remain_active_without_a_read_side_effect(self):
        root = str(self.root/'legacy')
        ai_config.save_config(root, ai_config.AIProjectConfig(mcp_servers=[ENTRY]))
        self.assertEqual(ai_config.load_config(root).mcp_servers, [ENTRY])
        self.assertFalse(self.path.exists())

    def test_project_write_failure_rolls_back_the_catalog(self):
        self.install()
        previous = self.path.read_bytes()
        with self.assertRaisesRegex(OSError, 'write refused'):
            with catalog.edit_catalog([dict(ENTRY, command='new-command')], [ENTRY]):
                raise OSError('write refused')
        self.assertEqual(self.path.read_bytes(), previous)

    def test_stale_draft_preserves_unseen_additions_and_rejects_conflicting_edits(self):
        self.install()
        baseline = catalog.load_catalog()
        other = dict(name='other', type='stdio', command='other')
        self.install([ENTRY, other])
        with catalog.edit_catalog([dict(ENTRY, command='edited')], baseline):
            pass
        self.assertIn(other, catalog.load_catalog())
        with self.assertRaisesRegex(ValueError, '其他窗口'):
            with catalog.edit_catalog([], baseline):
                self.fail('Conflicting delete should not reach persistence')

    def test_corrupt_catalog_does_not_reset_selected_project_configuration(self):
        self.install()
        root = str(self.root/'project')
        ai_config.save_config(root, ai_config.AIProjectConfig(model='keep-model', mcp_servers=[ENTRY]))
        self.path.write_text('[bad yaml', encoding='utf-8')
        with self.assertRaises(yaml.YAMLError):
            ai_config.load_config(root)
        self.assertIn('keep-model', Path(ai_config.project_config_path(root)).read_text(encoding='utf-8'))

    def test_automatic_child_inheritance_does_not_select_parent_mcp(self):
        from core.project.config_inheritance import inherit_parent_config
        self.install()
        parent = self.root/'parent'
        child = parent/'child'
        child.mkdir(parents=True)
        ai_config.save_config(str(parent), ai_config.AIProjectConfig(mcp_servers=[ENTRY]))
        inherit_parent_config(str(child))
        self.assertEqual(ai_config.load_config(str(child)).mcp_servers, [])
        self.assertEqual(catalog.load_catalog(), [ENTRY])


if __name__ == '__main__':
    unittest.main()
