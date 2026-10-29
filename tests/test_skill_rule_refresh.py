"""Resumed runs must not retain retired skill requirements or cached bodies."""
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import Mock, patch

from core.ai_module.skills import SkillRegistry
from core.ai_module.skill_revision import source_revision
from core.ai_module import flow_run_store as store
from ui.pipeline_rules import pipeline_rules_revision, pipeline_skill_names


class RuleRefreshTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.skill = self.root / 'SKILL.md'
        self.ref = self.root / 'validation.md'
        self.skill.write_text('# 旧规则\n要求远端安装及签名。\n[协议](validation.md)', encoding='utf-8')
        self.ref.write_text('old validation', encoding='utf-8')
        self.registry = SkillRegistry()
        self.registry.register_file(self.skill, name='local-check')

    def test_full_prompt_reads_changed_skill_without_reregistering(self):
        self.skill.write_text('# 新规则\n使用当前库 path，不配置签名。', encoding='utf-8')
        text = self.registry.build_prompt(['local-check'])
        self.assertIn('使用当前库 path，不配置签名。', text)
        self.assertNotIn('要求远端安装及签名', text)
        self.assertIn('使用当前库 path', self.registry.render('local-check'))

    def test_lazy_prompt_changes_revision_and_requires_current_read(self):
        before = self.registry.build_prompt(['local-check'], mode='on_demand')
        self.ref.write_text('validate local path only', encoding='utf-8')
        after = self.registry.build_prompt(['local-check'], mode='on_demand')
        self.assertNotEqual(before, after)
        self.assertIn('本轮实际使用的技能必须重新读取当前文件', after)
        self.assertIn('已取消的要求不得继续作为必需项', after)
        self.assertNotIn('要求远端安装及签名', after)

    def test_revisions_handle_recursive_references_and_cycles(self):
        self.ref.write_text('[entry](SKILL.md)', encoding='utf-8')
        before = source_revision(str(self.skill))
        self.ref.write_text('[entry](SKILL.md)\nchanged', encoding='utf-8')
        self.assertNotEqual(before, source_revision(str(self.skill)))
        self.assertEqual(self.registry.revision([]), '')
        self.assertEqual(self.registry.revision(['local-check', 'missing']),
                         self.registry.revision(['missing', 'local-check', 'local-check']))

    def test_deleted_skill_cannot_fall_back_to_cached_body(self):
        self.skill.unlink()
        for mode in ['full', 'on_demand']:
            text = self.registry.build_prompt(['local-check'], mode=mode)
            self.assertNotIn('要求远端安装及签名', text)
            self.assertIn('不得沿用历史定义', text)

    def test_skill_update_resets_only_session_and_preserves_completed_conclusions(self):
        root = str(self.root)
        old = self.registry.revision(['local-check'])
        store.ensure_run_state(root, 'flow', 'task', 'same-flow', rules_fingerprint=old)
        store.save_session_id(root, 'flow', 'task', 'old-session')
        store.save_node_conclusion(root, 'flow', 'task', 'backup', 'backup completed')
        store.save_session_id(root, 'flow', 'other-task', 'other-session')
        self.ref.write_text('new path validation', encoding='utf-8')
        new = self.registry.revision(['local-check'])
        self.assertEqual(store.ensure_run_state(root, 'flow', 'task', 'same-flow', rules_fingerprint=new), '')
        self.assertEqual(store.read_node_conclusion(root, 'flow', 'task', 'backup'), 'backup completed')
        self.assertEqual(store.read_session_id(root, 'flow', 'other-task'), 'other-session')
        store.save_session_id(root, 'flow', 'task', 'new-session')
        self.assertEqual(store.ensure_run_state(root, 'flow', 'task', 'same-flow', rules_fingerprint=new), 'new-session')

    def test_legacy_run_without_rule_version_is_upgraded_without_reusing_old_session(self):
        root = str(self.root)
        store.ensure_run_state(root, 'flow', 'task', 'same-flow')
        store.save_session_id(root, 'flow', 'task', 'legacy-session')
        result = store.ensure_run_state(root, 'flow', 'task', 'same-flow',
                                       rules_fingerprint=self.registry.revision(['local-check']))
        self.assertEqual(result, '')

    def test_no_skills_preserves_legacy_compatibility_and_removal_resets_session(self):
        root = str(self.root)
        store.ensure_run_state(root, 'flow', 'task', 'same-flow')
        store.save_session_id(root, 'flow', 'task', 'legacy-session')
        self.assertEqual(store.ensure_run_state(root, 'flow', 'task', 'same-flow', rules_fingerprint=''), 'legacy-session')
        store.ensure_run_state(root, 'flow', 'task', 'same-flow', rules_fingerprint='rules')
        store.save_session_id(root, 'flow', 'task', 'with-skills')
        self.assertEqual(store.ensure_run_state(root, 'flow', 'task', 'same-flow', rules_fingerprint=''), '')

    def test_pipeline_revision_uses_frozen_selection_and_current_files(self):
        panel = SimpleNamespace(_skills_for_run=Mock(return_value=['other']), _active_curated=lambda: None)
        options = {'skills': ['local-check']}
        with patch('ui.pipeline_rules.get_skill_registry', return_value=self.registry), \
             patch('ui.pipeline_rules.ai_config.ensure_skills_registered'):
            before = pipeline_rules_revision(panel, options)
            self.skill.write_text('updated local rules', encoding='utf-8')
            self.assertNotEqual(before, pipeline_rules_revision(panel, options))
            self.assertEqual(pipeline_skill_names(panel, options), ['local-check'])
        panel._skills_for_run.assert_not_called()


if __name__ == '__main__':
    unittest.main()
