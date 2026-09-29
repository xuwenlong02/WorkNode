"""Fixed submission rules must reach SDK requests even without project prompts."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.ai_module.config import ClaudeConfig
from core.ai_module.execution_policy import CODE_SUBMISSION_POLICY, CODE_CHANGE_EXPLANATION_POLICY, with_execution_policy
from core.ai_module.options_builder import build_system_prompt_config


class ExecutionPolicyTests(unittest.TestCase):
    def test_default_request_has_policy(self):
        result = build_system_prompt_config(ClaudeConfig())
        self.assertEqual(result['append'], with_execution_policy(''))
        self.assertIn(CODE_CHANGE_EXPLANATION_POLICY, result['append'])
        self.assertEqual(result['type'], 'preset')

    def test_custom_instructions_are_preserved(self):
        config = ClaudeConfig(system_prompt='Project instructions', system_prompt_append='Custom instructions')
        result = build_system_prompt_config(config)['append']
        self.assertIn('Project instructions\nCustom instructions', result)
        self.assertTrue(result.endswith(CODE_SUBMISSION_POLICY))

    def test_host_and_sdk_injection_is_idempotent(self):
        config = ClaudeConfig(system_prompt=with_execution_policy('Task instructions'))
        self.assertEqual(build_system_prompt_config(config)['append'].count(CODE_SUBMISSION_POLICY), 1)

    def test_resume_and_permission_mode_do_not_remove_rule(self):
        config = ClaudeConfig(resume=True, permission_mode='acceptEdits')
        self.assertIn(CODE_SUBMISSION_POLICY, build_system_prompt_config(config)['append'])


if __name__ == '__main__':
    unittest.main()
