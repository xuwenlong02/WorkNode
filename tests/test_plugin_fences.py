"""Nested fence boundaries agree across preview, execution and source editing."""
import base64
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import unittest
import subprocess
import sys

from core.md_plugins import PluginContext, render_markdown
from core.md_plugins.editing import plugin_body, update_plugin
from core.md_plugins.exec_fences import extract_exec_fences
from core.md_plugins.execution import compile_document
from core.md_plugins.fences import FenceState, iter_fences, match_plugin_fence
from core.md_plugins.flowchart_ai import parse_flowchart_fences, structure_body
from core.md_plugins.nesting import plugin_ancestors, replace_nested
from core.md_plugins.process import extract_plugin_fences
from core.md_plugins.prompt_context import task_prose
from core.md_plugins.task_list import (
    document_flow_sites, extract_tasklist_fences, flowref_site_prompts,
    parse_tasklist_fences, task_item_titles,
)


def block(info, body, size=3, newline='\n'):
    mark = '`' * size
    return f'{mark}{info}{newline}{body}{newline}{mark}'


class NestedFenceTests(unittest.TestCase):
    def test_markdown_modules_can_be_imported_before_plugin_registration(self):
        for module in ('core.markdown.prose', 'core.markdown.task_prose',
                       'core.markdown.linkify', 'core.project.schedule_parser'):
            result = subprocess.run([sys.executable, '-c', 'import ' + module], capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr.decode(errors='replace'))

    def test_equal_and_shorter_code_blocks_preserve_task_body_and_following_tasks(self):
        for outer, inner in ((3, 3), (4, 3), (5, 4)):
            with self.subTest(outer=outer, inner=inner):
                code = block('python', '- [] example task\n#### example heading', inner)
                raw = block('tasklist { name: "Tasks" }', '- [] First\n' + code + '\nafter code\n- [] Second', outer)
                tasks = parse_tasklist_fences(raw)
                self.assertEqual([task.title for task in tasks], ['First', 'Second'])
                self.assertIn(code + '\nafter code', tasks[0].body)
                self.assertEqual(list(task_item_titles(raw).values()), ['First', 'Second'])
                self.assertEqual(extract_tasklist_fences(raw), [(0, len(raw.splitlines()) - 1)])
                html = render_markdown(raw + '\n\nOutside', PluginContext())
                self.assertIn('language-python', html)
                self.assertIn('<p>after code</p>', html)
                self.assertTrue(html.endswith('<p>Outside</p>'))

    def test_stack_boundaries_hide_nested_tasks_until_outer_closure(self):
        code = block('python', '- [] example')
        inner = block('action', 'Summary\n' + code + '\nAction tail')
        raw = block('tasklist', '- [] First\n' + inner + '\nTask tail')
        state, boundaries = FenceState(), []
        for index, line in enumerate(raw.splitlines()):
            if state.update(line):
                boundaries.append(index)
        self.assertEqual(boundaries, [0, len(raw.splitlines()) - 1])
        self.assertFalse(state.in_fence)
        html = render_markdown(raw, PluginContext())
        self.assertIn('action-result-block', html)
        self.assertIn('language-python', html)
        self.assertIn('Action tail', html)
        self.assertIn('Task tail', html)

    def test_literal_examples_never_become_executable_plugins(self):
        command = block('powershell', 'Write-Output sample')
        for marker in ('`', '~'):
            literal = marker * 4 + 'text\n' + command + '\n' + marker * 4
            raw = block('tasklist', '- [] First\n' + literal, 5)
            ctx = PluginContext()
            html = render_markdown(raw, ctx)
            self.assertIn('Write-Output sample', html)
            self.assertEqual(ctx.code_blocks, [])
            self.assertEqual(extract_exec_fences(literal), [])
            self.assertEqual(task_prose(literal), literal)

    def test_longer_nested_fence_is_reported_as_invalid(self):
        raw = block('tasklist', '- [] First\n' + block('python', 'print(1)', 4))
        html = render_markdown(raw, PluginContext())
        self.assertIn('plugin-syntax-error', html)
        self.assertIn('内层围栏的标记数量不能多于外层围栏', html)
        with self.assertRaisesRegex(ValueError, '内层围栏'):
            compile_document(raw, PluginContext())

    def test_shorter_bare_and_tilde_code_blocks(self):
        for code in (block('', 'literal', 3), '~~~python\nprint(1)\n~~~'):
            raw = block('tasklist', '- [] First\n' + code + '\nTask tail', 4)
            self.assertEqual(plugin_body(raw), '- [] First\n' + code + '\nTask tail')
            self.assertIn('<pre><code', render_markdown(raw, PluginContext()))

    def test_crlf_source_spans_and_nested_edits_keep_the_complete_source(self):
        command = block('powershell', 'Write-Output hi', newline='\r\n')
        raw = block('tasklist { name: "Tasks" }', '- [] First\r\n' + command + '\r\nKeep  ', newline='\r\n')
        document = 'Before\r\n\r\n' + raw + '\r\n\r\nAfter'
        spans = []
        _, tokens = extract_plugin_fences(document, PluginContext(), spans)
        self.assertEqual([document[a:b] for a, b in spans], [raw])
        encoded = base64.b64encode(raw.encode()).decode()
        self.assertIn(encoded, tokens[0][1])
        self.assertEqual(plugin_ancestors(raw, command), (raw,))
        updated = update_plugin(command, {'title': 'Changed'})
        result = replace_nested(raw, command, updated)
        self.assertIn(updated, result)
        self.assertIn('Keep  \r\n', result)
        self.assertNotIn('\n', result.replace('\r\n', ''))

    def test_flowchart_nodes_keep_nested_code_and_subsequent_real_nodes(self):
        code = block('python', 'fake: not a node\nA --> B')
        action = block('action', 'Summary\n' + code + '\nfake2: still content')
        raw = block('flowchart { name: "Build" }', '[] one: First\n' + action + '\n[] two: Second\none --> two')
        chart = parse_flowchart_fences(raw)[0]
        self.assertEqual([node.id for node in chart.nodes], ['one', 'two'])
        self.assertIn(action, chart.nodes[0].body)
        self.assertIn(code, structure_body(chart.nodes[0].body))
        literal = block('text', raw, 4)
        self.assertEqual(parse_flowchart_fences(literal), [])

    def test_flowref_prompt_and_task_ownership_survive_equal_length_examples(self):
        code = block('python', 'print(1)')
        ref = block('flowref { name: "Build" }', 'Private goal\n' + code + '\nPrompt tail')
        raw = block('tasklist', '- [] First\n' + ref + '\n- [] Second')
        self.assertEqual(document_flow_sites(raw)[0][:2], ('Build', 'First'))
        self.assertEqual(flowref_site_prompts(raw), [('Build', 'First', 'Private goal\n' + code + '\nPrompt tail')])
        self.assertNotIn('Private goal', task_prose(raw))

    def test_compilation_and_exec_extraction_do_not_leak_nested_commands(self):
        command = block('powershell', 'Write-Output private')
        raw = block('tasklist', '- () First\n' + command + '\n- [] Second\nDo work')
        plan = compile_document(raw, PluginContext(document=raw))
        self.assertEqual(len(plan['steps']), 2)
        self.assertEqual(extract_exec_fences(raw), [])
        self.assertEqual(extract_exec_fences(command), [('powershell', 'Write-Output private')])
        self.assertEqual(task_prose('Before\n' + raw + '\nAfter'), 'Before\nAfter')

    def test_loop_sections_discovery_and_concurrency_share_nested_boundaries(self):
        from core.md_plugins.loop import change_concurrency, find_loops
        task = block('tasklist', '- [] First\n' + block('python', '## 容器\nnot a section') + '\nTask tail')
        raw = block('loop { name: "Batch" }', '## 容器\n- one\n- two\n## 提示词\nProcess\n## 执行\n' + task)
        loops = find_loops(raw)
        self.assertEqual(len(loops), 1)
        self.assertEqual(loops[0].execution, task)
        updated, spec = change_concurrency(raw, loops[0].key, 2)
        self.assertEqual(spec.concurrency, 2)
        self.assertEqual(plugin_body(updated), plugin_body(raw))
        self.assertIsNotNone(match_plugin_fence(updated))

    def test_inout_markers_inside_code_remain_in_their_original_section(self):
        code = block('text', 'IN:\nOUT:\nliteral markers')
        raw = block('inout', 'Example\nIN:\n' + code + '\nOUT:\nActual output')
        html = render_markdown(raw, PluginContext())
        self.assertIn('<pre><code class="language-text">IN:\nOUT:\nliteral markers', html)
        self.assertIn('Actual output', html)

    def test_unclosed_equal_length_child_does_not_expose_its_parent_tail(self):
        raw = '```tasklist\n- [] First\n```python\nprint(1)\n```\nPrivate tail'
        blocks = list(iter_fences(raw))
        self.assertEqual(len(blocks), 1)
        self.assertFalse(blocks[0].closed)
        self.assertEqual(task_prose('Before\n' + raw), 'Before')


class NestedFencePreviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tests.test_plugin_common_menu import CommonPluginMenuTests
        from PyQt6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication([])
        cls.fixture = CommonPluginMenuTests()

    def test_actual_preview_registers_the_whole_plugin_and_the_following_code(self):
        from tests.test_plugin_common_menu import CommonPluginMenuTests
        code = block('python', 'print("nested")')
        raw = block('tasklist', '- [] First\n' + code + '\nTail\n- [] Second')
        outside = block('json', '{"outside": true}')
        preview, tree = self.fixture.render(raw + '\n\n' + outside)
        sources = [entry for entry in preview._edit_sources if entry['kind'] in ('plugin', 'code')]
        self.assertEqual([entry['raw'].rstrip() for entry in sources], [raw, outside])
        self.assertEqual(len(CommonPluginMenuTests.sources(tree)), 1)


if __name__ == '__main__':
    unittest.main()
