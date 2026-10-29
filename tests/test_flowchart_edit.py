"""Visual editing preserves document source and shares execution validation."""
import unittest

from core.md_plugins.flowchart_ai import parse_flowchart_content
from core.md_plugins.flowchart_edit import canvas_document, update_canvas_source
from core.md_plugins.flowchart_graph import validated_node_order
from core.md_plugins.execution import compile_plugin
from core.md_plugins.plugin import PluginContext
from core.project.predefined_tasks import replace_definition


SOURCE = ('````flowchart { name: "检查", custom: ["keep", "值"] }\r\n'
          '%% 保留头部注释\r\ngraph LR\r\n'
          '[✓] 分析: 分析问题\r\n\r\n'
          '[] 验证: 执行以下命令\r\n    ```powershell\r\n    Write-Output "A --> B"\r\n    ```\r\n'
          '%% 保留尾部注释\r\n分析  -.->  验证\r\n\r\n````')


class FlowchartEditingTests(unittest.TestCase):
    def test_noop_and_position_only_keep_source_byte_for_byte(self):
        payload = canvas_document(SOURCE)
        self.assertEqual(update_canvas_source(SOURCE, payload), SOURCE)
        payload['nodes'][0]['meta']['position'] = dict(x=900, y=200)
        self.assertEqual(update_canvas_source(SOURCE, payload), SOURCE)

    def test_rename_patches_definition_and_edge_only(self):
        payload = canvas_document(SOURCE)
        payload['nodes'][0]['data']['name'] = '检查原因'
        self.assertEqual(update_canvas_source(SOURCE, payload), SOURCE.replace('分析:', '检查原因:').replace('分析  -.->', '检查原因  -.->'))

    def test_body_edit_preserves_other_node_and_unknown_parameters(self):
        payload = canvas_document(SOURCE)
        payload['nodes'][0]['data']['body'] = '新目标\n补充验证标准'
        updated = update_canvas_source(SOURCE, payload)
        self.assertIn('custom: ["keep", "值"]', updated)
        self.assertIn('[] 验证: 执行以下命令\r\n    ```powershell\r\n    Write-Output "A --> B"\r\n    ```', updated)
        self.assertIn('%% 保留头部注释', updated)
        self.assertIn('%% 保留尾部注释', updated)
        self.assertNotIn('\n', updated.replace('\r\n', ''))

    def test_add_node_and_reconnect_changes_actual_dependencies(self):
        payload = canvas_document(SOURCE)
        payload['nodes'].append(dict(id='new', data=dict(name='汇总', body='汇总结果', source_id='')))
        payload['edges'] = [dict(sourceNodeID='node-0',targetNodeID='new'), dict(sourceNodeID='new',targetNodeID='node-1')]
        document = canvas_document(update_canvas_source(SOURCE, payload))
        names = {n['id']:n['data']['name'] for n in document['nodes']}
        self.assertEqual([(names[e['sourceNodeID']],names[e['targetNodeID']]) for e in document['edges']], [('分析','汇总'),('汇总','验证')])

    def test_removing_node_removes_all_its_edges_and_keeps_comments(self):
        payload = canvas_document(SOURCE)
        payload['nodes'].pop(0)
        payload['edges'] = []
        updated = update_canvas_source(SOURCE, payload)
        self.assertNotIn('[✓] 分析', updated)
        self.assertIn('%% 保留头部注释', updated)
        self.assertIn('%% 保留尾部注释', updated)

    def test_nested_fence_widens_and_remains_a_single_node_body(self):
        payload = canvas_document(SOURCE)
        payload['nodes'][0]['data']['body'] = '说明\n````text\nA --> B\n````'
        updated = update_canvas_source(SOURCE, payload)
        self.assertTrue(updated.startswith('`````flowchart'))
        self.assertEqual(len(canvas_document(updated)['nodes']),2)

    def test_invalid_canvas_never_silently_changes_source(self):
        for mutate in (
            lambda p:p['nodes'][0]['data'].update(name='验证'),
            lambda p:p['nodes'][0]['data'].update(body=''),
            lambda p:p['edges'].append(dict(sourceNodeID='node-1',targetNodeID='node-0')),
            lambda p:p['edges'].append(dict(sourceNodeID='node-0',targetNodeID='node-0')),
            lambda p:p['edges'].append(dict(sourceNodeID='missing',targetNodeID='node-0')),
        ):
            payload = canvas_document(SOURCE)
            mutate(payload)
            with self.assertRaises(ValueError):
                update_canvas_source(SOURCE,payload)

    def test_parser_retains_duplicate_and_self_loop_diagnostics(self):
        for text in ('[] A: first\n[] A: second', '[] A: first\nA --> A',
                     '[] A: first\nA --> B', '[] A: first\n[] B: second\nA --> B\nB --> A'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                validated_node_order(parse_flowchart_content(text))
            with self.subTest(nested=text), self.assertRaises(ValueError):
                compile_plugin('flowchart',text,{},PluginContext())

    def test_direct_runner_blocks_invalid_graph_without_launch_or_writes(self):
        from ui.pipeline_runner import PipelineRunner, HALTED
        calls = []
        runner = PipelineRunner(parse_flowchart_content('[] A: task\nA --> A'),
            compose=lambda p:'', launch=lambda *a:calls.append('launch'),
            write_back=lambda *a:calls.append('write'), read_fingerprint=lambda:'x')
        runner.start()
        self.assertEqual(runner.phase,HALTED)
        self.assertEqual(calls,[])

    def test_project_catalogue_edits_only_selected_definition_and_rejects_collision(self):
        other = '```flowchart { name: "另一流程" }\n[] A: task\n```'
        text = '# 保留说明\n\n' + SOURCE + '\n\n' + other + '\n'
        replacement = SOURCE.replace('name: "检查"','name: "新检查"')
        self.assertEqual(replace_definition(text,SOURCE,replacement),text.replace(SOURCE,replacement))
        with self.assertRaises(ValueError):
            replace_definition(text,'',other)
        with self.assertRaises(ValueError):
            replace_definition(text,other + 'stale','')


if __name__ == '__main__':
    unittest.main()
