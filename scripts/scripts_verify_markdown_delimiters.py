"""Special characters survive parameter parsing, rendering and source round trips."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.md_plugins.params import parse_params, format_params, format_fence_info
from core.md_plugins.flowchart_ai import find_flowchart_by_name
from core.md_plugins.task_list import extract_tasklist_fences, tasklist_head_title
from core.md_plugins.process import extract_plugin_fences
from core.md_plugins.plugin import PluginContext


class DelimiterTests(unittest.TestCase):
    def test_nested_values(self):
        self.assertEqual(parse_params('a: {x: [one, two], y: (# //)}, b: (a, b), c: ok'),
                         {'a': '{x: [one, two], y: (# //)}', 'b': '(a, b)', 'c': 'ok'})

    def test_quote_contents(self):
        for mark in ('"', "'", '`', '``'):
            content = '# // { [ ( , ) ] }'
            self.assertEqual(parse_params(f'a: {mark}{content}{mark}, b: true'),
                             {'a': content, 'b': True})
        self.assertEqual(parse_params('a: ``# ` // [ }, ]` ``, b: ok'),
                         {'a': '# ` // [ }, ]` ', 'b': 'ok'})

    def test_lossless_format(self):
        values = {'name': '''# // "double", 'single' `code` [a] {b} (c)''',
                  'path': r'C:\new\test "quoted"',
                  'list': ['a,b', '"both\'quotes"', '`# //`', '[{()}]']}
        self.assertEqual(parse_params(format_params(values)), values)
        self.assertEqual(parse_params(r'path: "C:\new\test"')['path'], r'C:\new\test')

    def test_fence_names_with_backticks(self):
        name = '''# // `code` [a] {b} "quoted"'''
        for kind in ('flowchart', 'tasklist'):
            body = '[]A: # // `code` [a] {b}' if kind == 'flowchart' else '- () # // `code` [a] {b}'
            raw = '```' + format_fence_info(kind, {'name': name}) + '\n' + body + '\n```'
            if kind == 'flowchart':
                self.assertEqual(find_flowchart_by_name(raw, name).nodes[0].body, '# // `code` [a] {b}')
            else:
                self.assertEqual(extract_tasklist_fences(raw), [(0, 2)])
                self.assertEqual(tasklist_head_title(raw.splitlines()[0]), name)
            _, tokens = extract_plugin_fences(raw, PluginContext())
            self.assertEqual(len(tokens), 1)


if __name__ == '__main__':
    unittest.main()
