"""Source preservation and execution parity for the loop/canvas adapter."""
import unittest

from core.md_plugins.editing import plugin_source
from core.md_plugins.flowchart_edit import canvas_document
from core.md_plugins.loop import execution_plan, loop_section_spans, parse_loop
from core.md_plugins import loop_edit
from core.md_plugins.params import parse_info_rest


CHART = ('````flowchart { name: "检查", direction: LR }\n'
         '%% 保留图注释\n[] A: 分析 {{item}}\n[] B: 验证\nA --> B\n````')


def source(execution=CHART, params='name: "批量检查", container: stack, concurrency: 8'):
    return ('``````loop { ' + params + ' }\n'
            '## 提示词\n\n保持 {{item}} 兼容性\n\n'
            '## 容器\n- repo-a\n- repo-b\n\n'
            '## 执行\n\n' + execution + '\n\n``````')


def spec(raw):
    match = plugin_source(raw)
    params, _ = parse_info_rest(match['args'])
    return parse_loop(match['body'], params)


class LoopEditingTests(unittest.TestCase):
    def document(self, raw):
        return canvas_document(loop_edit.canvas_source(raw))

    def add_step(self, raw):
        document = self.document(raw)
        document['nodes'].append(dict(id='new', data=dict(name='汇总', body='汇总 {{item}}', source_id='')))
        document['edges'].append(dict(sourceNodeID=document['nodes'][-2]['id'], targetNodeID='new'))
        return loop_edit.update_source(raw, document)

    def test_new_loop_uses_actual_graph_and_existing_executor(self):
        raw = loop_edit.DEFAULT_SOURCE
        loop_edit.validate_source(raw)
        plan = execution_plan(spec(raw), raw)
        self.assertEqual(len(plan['steps']), 3)
        self.assertEqual(len(plan['edges']), 2)
        self.assertIn('{{item}}', plan['steps'][0][1])

    def test_noop_and_positions_preserve_crlf_order_parameters_and_comments(self):
        raw = source().replace('\n', '\r\n')
        payload = self.document(raw)
        payload['nodes'][0]['meta']['position'] = dict(x=400, y=900)
        self.assertEqual(loop_edit.update_source(raw, payload), raw)
        self.assertEqual(loop_edit.update_configuration(raw, loop_edit.configuration(raw)), raw)
        self.assertEqual(loop_edit.configuration(raw)['concurrency'], '8')  # not clamped to item count

    def test_rewiring_changes_execution_dependencies_and_preserves_other_sections(self):
        raw = source().replace('\n', '\r\n')
        payload = self.document(raw)
        payload['edges'] = [dict(sourceNodeID='node-1', targetNodeID='node-0')]
        updated = loop_edit.update_source(raw, payload)
        self.assertEqual(spec(updated).items, spec(raw).items)
        self.assertEqual(spec(updated).prompt, spec(raw).prompt)
        self.assertIn('%% 保留图注释', updated)
        self.assertNotIn('\n', updated.replace('\r\n', ''))
        self.assertTrue(execution_plan(spec(updated), updated)['steps'][0][0].endswith('B'))
        self.assertIn('B --> A', updated)

    def test_configuration_only_patches_requested_sections(self):
        raw = source()
        values = loop_edit.configuration(raw)
        values.update(name='新循环', items='repo-c\nrepo-d', concurrency='2')
        updated = loop_edit.update_configuration(raw, values)
        self.assertIn(CHART, updated)
        self.assertIn('## 提示词\n\n保持 {{item}} 兼容性\n\n', updated)
        self.assertEqual(spec(updated).name, '新循环')
        self.assertEqual(spec(updated).items, ('repo-c', 'repo-d'))
        self.assertEqual(spec(updated).concurrency, 2)

    def test_mixed_execution_remains_one_intact_node_with_local_executor(self):
        execution = ('### 检查\n检查 {{item}}\n\n'
                     '````tasklist\n- [] 分析\n说明依据\n- ( ) 验证\n'
                     '```powershell\nWrite-Output "## 执行"\n```\n````')
        raw = source(execution)
        payload = self.document(raw)
        self.assertEqual(len(payload['nodes']), 1)
        self.assertEqual(payload['nodes'][0]['data']['body'], execution)
        self.assertEqual(loop_edit.update_source(raw, payload), raw)
        before = execution_plan(spec(raw), raw)
        updated = self.add_step(raw)
        loop_edit.validate_source(updated)
        after = execution_plan(spec(updated), updated)
        self.assertEqual([body for _, body in after['steps'][:-1]], [body for _, body in before['steps']])
        self.assertEqual(list(after['executors'].values()), list(before['executors'].values()))
        self.assertEqual(spec(updated).items, spec(raw).items)

    def test_legacy_flow_target_becomes_explicit_reference_only_when_graph_changes(self):
        raw = source('只检查 {{item}}', 'name: 批量检查, executor: flowchart, target: 检查')
        payload = self.document(raw)
        self.assertIn('flowref', payload['nodes'][0]['data']['body'])
        self.assertEqual(loop_edit.update_source(raw, payload), raw)
        before = execution_plan(spec(raw), CHART)
        updated = self.add_step(raw)
        after = execution_plan(spec(updated), CHART)
        self.assertEqual(spec(updated).executor, 'task')
        self.assertEqual(spec(updated).target, '')
        self.assertEqual([body for _, body in after['steps'][:-1]], [body for _, body in before['steps']])
        self.assertIn('flowref { name: 检查 }', updated)

    def test_skill_executor_and_target_survive_graph_edits(self):
        raw = source('', 'name: 技能循环, executor: skill, target: review')
        self.assertEqual(loop_edit.update_source(raw, self.document(raw)), raw)
        updated = self.add_step(raw)
        self.assertEqual(spec(updated).executor, 'skill')
        self.assertEqual(spec(updated).target, 'review')
        self.assertEqual(len(execution_plan(spec(updated), '')['steps']), 2)

    def test_invalid_graph_or_configuration_is_rejected_before_writeback(self):
        raw = source()
        payload = self.document(raw)
        payload['edges'].append(dict(sourceNodeID='node-1', targetNodeID='node-0'))
        with self.assertRaisesRegex(ValueError, '循环'):
            loop_edit.update_source(raw, payload)
        for changes in (dict(concurrency='0'), dict(items=''), dict(prompt=''), dict(name='')):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                loop_edit.update_configuration(raw, {**loop_edit.configuration(raw), **changes})

    def test_fence_widening_keeps_deeply_nested_commands(self):
        raw = source()
        payload = self.document(raw)
        payload['nodes'][0]['data']['body'] = '``````powershell\nWrite-Output {{item}}\n``````'
        updated = loop_edit.update_source(raw, payload)
        loop_edit.validate_source(updated)
        self.assertTrue(updated.startswith('````````loop'))
        self.assertIn('``````powershell', updated)
        self.assertTrue(execution_plan(spec(updated), updated)['executors'])

    def test_section_offsets_shield_nested_headings(self):
        raw = source('```text\n## 容器\n- example\n## 执行\n```\n检查')
        match = plugin_source(raw)
        a, b = loop_section_spans(match['body'])['执行']
        self.assertIn('## 容器', match['body'][a:b])
        self.assertEqual(spec(raw).items, ('repo-a', 'repo-b'))


if __name__ == '__main__':
    unittest.main()
