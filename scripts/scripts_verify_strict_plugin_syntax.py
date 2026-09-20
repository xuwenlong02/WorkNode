"""Invalid legacy fences render errors and never become executable definitions."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.md_plugins.params import parse_info_rest
from core.md_plugins.process import extract_plugin_fences
from core.md_plugins.plugin import PluginContext
from core.md_plugins.flowchart_ai import parse_flowchart_fences, extract_flow_states
from core.md_plugins.task_list import parse_tasklist_fences, document_flow_refs
from core.md_plugins.exec_fences import extract_exec_fences
from core.md_plugins.templates import TEMPLATES


class StrictSyntaxTests(unittest.TestCase):
    def test_invalid_params(self):
        for rest in ('old name', 'old | task', '{ name: "bad }', '{ name: x, name: y }',
                     '{ bad }', '{ name: }', '{ name: "x" direction: "TD" }',
                     '{ name: [a, b) }', '{ name: x } trailing'):
            with self.subTest(rest=rest), self.assertRaises(ValueError):
                parse_info_rest(rest)

    def test_legacy_errors(self):
        for header, body in (
            ('flowchart old', '[]A: Analyze'), ('flowref old', ''),
            ('flow_status old | task', '- [] A'), ('tasklist old', '- () A'),
            ('tasklist', 'Old title\n- () A'), ('lesson', 'old(project=x)'),
            ('output', 'file.txt'), ('wsl', 'echo hi\nOUT: file.txt'),
            ('flowchart { name: "x" direction: "TD" }', '[]A: Analyze'),
        ):
            with self.subTest(header=header):
                ctx = PluginContext()
                original = f'```{header}\n{body}\n```'
                spans = []
                _, tokens = extract_plugin_fences(original, ctx, spans)
                self.assertEqual(len(tokens), 1)
                self.assertIn('plugin-syntax-error', tokens[0][1])
                self.assertIn('color:#dc2626', tokens[0][1])
                self.assertEqual(spans, [(0, len(original))])
                self.assertEqual(ctx.code_blocks, [])
                self.assertEqual(ctx.args, {})

    def test_invalid_not_executable(self):
        self.assertEqual(parse_flowchart_fences('```flowchart old\n[]A: Analyze\n```'), [])
        self.assertEqual(extract_flow_states('```flow_status old | task\n- [] A\n```'), [])
        self.assertEqual(parse_tasklist_fences('```tasklist old\n- () A\n```'), [])
        self.assertFalse(document_flow_refs('```flowref old\n```'))
        for header, body in [('wsl old', 'echo hi'), ('wsl', 'echo hi\nOUT: old')]:
            self.assertEqual(extract_exec_fences(f'```{header}\n{body}\n```'), [])
        self.assertEqual(extract_exec_fences('```wsl { output: "a" }\necho hi\n```'), [('wsl', 'echo hi')])

    def test_templates_and_valid_neighbors(self):
        for template in TEMPLATES:
            _, tokens = extract_plugin_fences(template.fence, PluginContext())
            self.assertFalse(any('plugin-syntax-error' in html for _, html in tokens), template.name)
        source = '```wsl old\necho bad\n```\n```wsl\necho good\n```'
        ctx = PluginContext()
        _, tokens = extract_plugin_fences(source, ctx)
        self.assertEqual(len(tokens), 2)
        self.assertEqual([block['code'] for block in ctx.code_blocks], ['echo good'])


if __name__ == '__main__':
    unittest.main()
