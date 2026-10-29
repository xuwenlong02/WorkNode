"""Settings fields update their native body storage without changing execution."""
import unittest

from core.md_plugins.content_parameters import content_parameters, update_content_parameters
from core.md_plugins.editing import plugin_body, plugin_source
from core.md_plugins.params import parse_info_rest
from tests.test_loop_edit import source, spec


class ContentParameterTests(unittest.TestCase):
    def test_loop_queue_and_prompt_preserve_execution_comments_headers_and_line_endings(self):
        raw = source().replace('\n', '\r\n')
        updated = update_content_parameters(raw, {'items': 'repo-c\nrepo-d', 'prompt': '验证 {{item}}\n记录依据'})
        self.assertEqual(spec(updated).items, ('repo-c', 'repo-d'))
        self.assertEqual(spec(updated).prompt, '验证 {{item}}\n记录依据')
        self.assertEqual(spec(updated).execution, spec(raw).execution)
        self.assertEqual(plugin_source(updated)['args'], plugin_source(raw)['args'])
        self.assertIn('%% 保留图注释', updated)
        self.assertNotIn('\n', updated.replace('\r\n', ''))
        self.assertEqual(update_content_parameters(raw, {}), raw)
        self.assertEqual(update_content_parameters(raw, content_parameters(raw)), raw)

    def test_invalid_loop_fields_never_return_a_partial_update(self):
        raw = source()
        for changes in ({'items': ''}, {'prompt': ''}, {'execution': 'unexpected'}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                update_content_parameters(raw, changes)

    def test_reference_prompts_keep_parameters_and_widen_nested_code_fences(self):
        for kind in ('flowref', 'loopref'):
            raw = '```' + kind + ' { name: "检查", id: "调用甲" }\r\n原目标\r\n```'
            text = '只检查接口\n```python\nprint("example")\n```'
            updated = update_content_parameters(raw, {'prompt': text})
            self.assertEqual(plugin_body(updated), text)
            self.assertGreater(len(plugin_source(updated)['mark']), 3)
            self.assertEqual(parse_info_rest(plugin_source(updated)['args']), parse_info_rest(plugin_source(raw)['args']))
            self.assertNotIn('\n', updated.replace('\r\n', ''))

    def test_other_plugins_keep_their_own_body_semantics(self):
        raw = '```powershell { output: "build.log" }\nWrite-Output result\n```'
        self.assertEqual(content_parameters(raw), {})
        with self.assertRaises(ValueError):
            update_content_parameters(raw, {'prompt': 'extra'})


if __name__ == '__main__':
    unittest.main()
