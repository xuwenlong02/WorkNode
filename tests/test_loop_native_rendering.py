"""Loop content reuses native renderers, with isolated state and original fences."""
from dataclasses import replace
from html.parser import HTMLParser
import json
import unittest
from unittest.mock import Mock, patch

from core.md_plugins import PluginContext, render_markdown
from core.md_plugins.execution import compile_document, render_plan
from core.md_plugins.loop import execution_plan, parse_loop
from core.md_plugins.loop_preview import render_repository
from core.md_plugins.plugin import PLUGINS, MarkdownPlugin, get, register


class Elements(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.elements = []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        self.elements.append((tag, dict(attrs)))


def loop(body):
    return parse_loop('## 容器\n- repo-a\n- repo-b\n## 提示词\n检查\n## 执行\n'+body, {'name': '循环'})


CHART = '```flowchart {name: 检查, direction: LR}\n[] A: 检查 {{item}}\n[] B: 汇总\nA --> B\n```'


class NativeRenderingTests(unittest.TestCase):
    def test_builtin_plugins_use_the_same_render_entry_inside_and_outside_loops(self):
        for name, source in (
            ('flowchart', CHART),
            ('flowref', '```flowref {name: 检查}\n```'),
            ('tasklist', '```tasklist\n- [] 检查\n验证 {{item}}\n```'),
        ):
            with self.subTest(plugin=name), patch.dict(PLUGINS):
                original = get(name)
                spy = Mock(wraps=original.render)
                register(replace(original, render=spy))
                render_markdown(source, PluginContext(document=CHART))
                self.assertTrue(spy.called)
                spy.reset_mock()
                spec = loop(source)
                plan = execution_plan(spec, CHART)
                before = json.dumps(plan, ensure_ascii=False)
                html = render_repository(spec, plan, dict(item='repo-a', index=1, status='pending', step=0),
                                         PluginContext(document=CHART))
                self.assertTrue(spy.called, name+' must call its native renderer')
                self.assertIn('repo-a', html)
                self.assertNotIn('onFlowRunClick', html)
                self.assertNotIn('data-flow-name=', html)
                self.assertEqual(json.dumps(plan, ensure_ascii=False), before)

    def test_completed_template_tasks_do_not_shift_live_task_states_or_hide_content(self):
        source = '```tasklist\n- [✓] 原有结论\n已记录\n- [] 检查\n检查 {{item}}\n- [] 汇总\n整理 {{item}}\n```'
        spec = loop(source)
        plan = execution_plan(spec, '')
        before = json.dumps(plan, ensure_ascii=False)
        html = render_repository(spec, plan, dict(item='repo-a', index=1, status='running', step=1, in_flight=True))
        tasks = [attrs for tag, attrs in Elements(html).elements if tag == 'div' and 'data-title' in attrs and 'data-status' in attrs]
        self.assertEqual([(t['data-title'], t['data-status']) for t in tasks],
                         [('原有结论', 'done'), ('检查', 'ai_done'), ('汇总', 'in_progress')])
        self.assertIn('已记录', html)
        self.assertIn('检查 repo-a', html)
        self.assertIn('整理 repo-a', html)
        self.assertEqual(json.dumps(plan, ensure_ascii=False), before)

    def test_local_task_keeps_native_command_presentation_and_copy_target(self):
        spec = loop('````tasklist\n- ( ) 构建\n```powershell\nWrite-Output {{item}}\n```\n````')
        plan = execution_plan(spec, '')
        ctx = PluginContext()
        html = render_repository(spec, plan, dict(item='repo-a', index=1, status='pending', step=0), ctx)
        self.assertIn('collapsible-code-block', html)
        self.assertIn('Write-Output repo-a', html)
        self.assertIn('wb-plugin-copy', html)
        self.assertIn('<fieldset disabled', html)
        self.assertEqual(ctx.code_blocks[0]['code'], 'Write-Output repo-a')
        self.assertEqual(len(plan['executors']), 1)

    def test_native_nested_container_does_not_inherit_parent_execution_bindings(self):
        with patch.dict(PLUGINS):
            register(MarkdownPlugin('native-box', lambda body, ctx: render_markdown(body, ctx), container=True))
            source = '````native-box\n'+CHART+'\n````'
            ctx = PluginContext(document=source, variables={'item': 'repo-a'})
            html = render_plan(compile_document(source, ctx), ctx)
            self.assertIn('flow-canvas', html)
            self.assertIn('检查 repo-a', html)
            self.assertNotIn('onFlowRunClick', html)


if __name__ == '__main__':
    unittest.main()
