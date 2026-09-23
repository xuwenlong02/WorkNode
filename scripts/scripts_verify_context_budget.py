"""Context reduction preserves full results and executable task semantics."""
import asyncio
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.ai_module.context_budget import make_output_hook, record_context_metrics
from core.ai_module.skills import SkillRegistry
from core.ai_module.ai_config import AIProjectConfig, save_config, load_config, build_ai_config_extra


class ContextBudgetTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def invoke(self, tool, output, limit=1000):
        return asyncio.run(make_output_hook(str(self.root), limit)(
            {'tool_name': tool, 'tool_response': output}))

    def test_bash_preserves_schema_and_complete_result(self):
        original = {'stdout': 'HEAD' + 'x' * 10000 + 'TAIL', 'stderr': 'err' * 800,
                    'interrupted': False, 'exitCode': 1}
        result = self.invoke('Bash', original)['hookSpecificOutput']['updatedToolOutput']
        self.assertEqual(result['exitCode'], 1)
        self.assertFalse(result['interrupted'])
        self.assertLessEqual(len(result['stdout']) + len(result['stderr']), 1000)
        self.assertTrue(result['stdout'].startswith('HEAD'))
        self.assertTrue(result['stdout'].endswith('TAIL'))
        files = list((self.root / '.worknode/tool_outputs').glob('*.json'))
        self.assertEqual(json.loads(files[0].read_text(encoding='utf-8')), original)
        view = files[0].with_suffix('.txt').read_text(encoding='utf-8')
        self.assertLessEqual(max(map(len, view.splitlines())), 240)

    def test_mcp_text(self):
        result = self.invoke('mcp__test__read', {'content': [{'type': 'text', 'text': 'x'*4000}], 'isError': True})
        output = result['hookSpecificOutput']['updatedMCPToolOutput']
        self.assertTrue(output['isError'])
        self.assertLessEqual(len(output['content'][0]['text']), 1000)

    def test_protected_results(self):
        for tool, output in [('Read', {'stdout': 'x'*10000}), ('Edit', {'stdout': 'x'*10000}),
                             ('mcp__x', {'content': [{'type': 'image', 'data': 'x'*10000}]}),
                             ('mcp__x', {'structuredContent': {}, 'content': [{'type':'text','text':'x'*10000}]}),
                             ('Bash', {'stdout': 'short'})]:
            self.assertEqual(self.invoke(tool, output), {})
        self.assertEqual(self.invoke('Bash', {'stdout': 'x'*10000}, 0), {})
        with patch.object(Path, 'write_text', side_effect=OSError('disk full')):
            self.assertEqual(self.invoke('Bash', {'stdout': 'x'*10000}), {})

    def test_skills_lazy_and_full(self):
        path = self.root / 'SKILL.md'
        path.write_text('# Example\n' + 'long body '*2000, encoding='utf-8')
        reg = SkillRegistry()
        reg.register_file(path, name='example')
        lazy = reg.build_prompt(['example'], mode='on_demand')
        self.assertIn(path.resolve().as_posix(), lazy)
        self.assertNotIn('long body', lazy)
        self.assertLess(len(lazy), len(reg.build_prompt(['example'])) // 10)
        self.assertIn('long body', reg.build_prompt(['example'], variables={'x': 1}, mode='on_demand'))
        reg.register('memory', 'in memory body')
        self.assertIn('in memory body', reg.build_prompt(['memory'], mode='on_demand'))

    def test_metrics_and_config(self):
        cfg = AIProjectConfig(skill_context_mode='full', include_project_tree=True, tool_output_limit=8000)
        save_config(str(self.root), cfg)
        self.assertEqual(load_config(str(self.root)), cfg)
        self.assertEqual(build_ai_config_extra(cfg)['tool_output_limit'], 8000)
        record_context_metrics(str(self.root), 'private user text', 'private system', 14, 'full', True)
        text = (self.root / '.worknode/context_metrics.jsonl').read_text()
        self.assertNotIn('private', text)
        self.assertEqual(json.loads(text)['skills_chars'], 14)

    def test_hook_is_added_without_removing_existing_hooks(self):
        from claude_agent_sdk import ClaudeAgentOptions, HookMatcher
        from core.ai_module.config import ClaudeConfig
        from core.ai_module.context_budget import attach_output_hook
        existing = HookMatcher(matcher='Task', hooks=[])
        options = ClaudeAgentOptions(hooks={'PostToolUse': [existing]})
        attach_output_hook(options, ClaudeConfig(cwd=str(self.root)))
        self.assertIs(options.hooks['PostToolUse'][0], existing)
        hook = options.hooks['PostToolUse'][1].hooks[0]
        result = asyncio.run(hook({'tool_name': 'Bash', 'tool_response': {'stdout': 'x'*24000}}))
        self.assertIn('updatedToolOutput', result['hookSpecificOutput'])


if __name__ == '__main__':
    unittest.main()
