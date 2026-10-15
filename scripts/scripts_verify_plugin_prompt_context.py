"""Task prose is shared, while sibling plugins and other tasks stay isolated."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.md_plugins import PluginContext
from core.md_plugins.execution import compile_document
from core.md_plugins.flowchart_ai import parse_flowchart_content, resolve_pipeline_goal
from core.md_plugins.loop import find_loops
from core.md_plugins.prompt_context import enclosing_task_prose, task_prose

CHARTS = ('```flowchart {name: alpha}\n[] A: node_alpha\n```\n'
          '```flowchart {name: beta}\n[] B: node_beta\n```')
TASK_BODY = ('shared_before\n\n| target | repo |\n|---|---|\n| one | repo_a |\n'
             '```flowref {name: alpha}\nprivate_alpha\n```\n'
             'shared_between\n'
             '```flowref {name: beta}\nprivate_beta\n```\n'
             '```gitbash\necho secret_shell\n```\n'
             '````loop {name: unrelated}\nsecret_loop\n```flowref {name: alpha}\nsecret_nested\n```\n````\n'
             '```flow_status {name: alpha}\nsecret_status\n```\n'
             '```python\nprint("ordinary_sample")\n```\n'
             'shared_after')
DOCUMENT = ('`````tasklist {name: tasks}\n- [] current_task\n' + TASK_BODY
            + '\n- [] other_task\nother_task_secret\n'
            '```flowref {name: alpha}\nother_private\n```\n`````\n' + CHARTS)


class PluginPromptContextTests(unittest.TestCase):
    def chart(self, name):
        return parse_flowchart_content('[] A: Current node', name=name)

    def assert_shared(self, prompt):
        for marker in ('shared_before', 'shared_between', 'shared_after', '| one | repo_a |', 'ordinary_sample'):
            self.assertIn(marker, prompt)
        for marker in ('secret_shell', 'secret_loop', 'secret_nested', 'secret_status', 'other_task_secret', 'other_private'):
            self.assertNotIn(marker, prompt)

    def test_current_ref_merges_task_and_input(self):
        prompt = resolve_pipeline_goal(DOCUMENT, self.chart('alpha'), 'typed_extra', task_title='current_task')
        self.assert_shared(prompt)
        self.assertIn('private_alpha', prompt)
        self.assertIn('typed_extra', prompt)
        self.assertNotIn('private_beta', prompt)
        self.assertEqual(prompt.count('shared_before'), 1)

    def test_second_ref_in_same_task_inherits_its_task(self):
        prompt = resolve_pipeline_goal(DOCUMENT, self.chart('beta'), task_title='current_task')
        self.assert_shared(prompt)
        self.assertIn('private_beta', prompt)
        self.assertNotIn('private_alpha', prompt)

    def test_empty_ref_still_inherits_shared_body(self):
        prompt = resolve_pipeline_goal(DOCUMENT.replace('private_alpha', ''), self.chart('alpha'), task_title='current_task')
        self.assert_shared(prompt)
        self.assertNotIn('private_beta', prompt)

    def test_step_scope_with_private_ref(self):
        scope = '# task_heading\n' + TASK_BODY
        prompt = resolve_pipeline_goal(scope, self.chart('alpha'), step_scope=scope)
        self.assert_shared(prompt)
        self.assertIn('task_heading', prompt)
        self.assertIn('private_alpha', prompt)
        self.assertNotIn('private_beta', prompt)

    def test_explicit_site_label_still_inherits_heading_task(self):
        scope = '# task_heading\nshared_context\n```flowref {name: alpha, task: custom}\nprivate_alpha\n```'
        prompt = resolve_pipeline_goal(scope, self.chart('alpha'), task_title='custom', step_scope=scope)
        self.assertIn('shared_context', prompt)
        self.assertIn('private_alpha', prompt)

    def test_unknown_title_never_selects_another_task(self):
        self.assertEqual(resolve_pipeline_goal(DOCUMENT, self.chart('alpha'), task_title='missing'), '')

    def test_code_boundaries_and_unclosed_plugins(self):
        code = '````markdown\n```flowref {name: example}\ncode_example\n```\n````'
        self.assertEqual(task_prose('before\r\n' + code + '\r\nafter'), 'before\r\n' + code + '\r\nafter')
        self.assertEqual(task_prose('before\n```gitbash\nunclosed_secret\n'), 'before')
        self.assertEqual(task_prose('ordinary `flowref` inline\n~~~flowref\nsecret\n~~~'), 'ordinary `flowref` inline')

    def test_composed_plugins_inherit_prose_without_other_private_prompts(self):
        source = '### one\n' + TASK_BODY + '\n### two\nother_task_secret\n```flowref {name: alpha}\nother_private\n```'
        # The unrelated loop is display-only here; nested loop execution is unsupported.
        source = source.replace('````loop {name: unrelated}\nsecret_loop\n```flowref {name: alpha}\nsecret_nested\n```\n````\n', '')
        plan = compile_document(source, PluginContext(document=CHARTS))
        alpha = next(body for _, body in plan['steps'] if 'private_alpha' in body)
        beta = next(body for _, body in plan['steps'] if 'private_beta' in body)
        self.assert_shared(alpha)
        self.assert_shared(beta)
        self.assertNotIn('private_beta', alpha)
        self.assertNotIn('private_alpha', beta)
        commands = [body for name, body in plan['steps'] if name in plan['executors']]
        self.assertEqual(commands, ['echo secret_shell'])

    def test_loop_inherits_only_owning_list_task(self):
        loop = ('````loop {name: active}\n## 容器\n- repo\n## 提示词\nloop_private\n'
                '## 执行\ninspect\n````')
        source = ('`````tasklist {name: tasks}\n- [] own\nshared_own\n' + loop
                  + '\n```flowref {name: alpha}\nother_plugin_private\n```\n'
                  '- [] sibling\nsibling_secret\n`````')
        key = find_loops(source)[0].key
        context = enclosing_task_prose(source, lambda text: any(spec.key == key for spec in find_loops(text)))
        self.assertEqual(context, 'own\n\nshared_own')

    def test_loop_inherits_only_owning_heading(self):
        loop = '````loop {name: active}\n## 容器\n- repo\n## 提示词\nloop_private\n## 执行\ninspect\n````'
        source = '# project\n## first\nshared_own\n' + loop + '\n## second\nsibling_secret\n'
        key = find_loops(source)[0].key
        context = enclosing_task_prose(source, lambda text: any(spec.key == key for spec in find_loops(text)))
        self.assertEqual(context, '## first\nshared_own')


if __name__ == '__main__':
    unittest.main()
