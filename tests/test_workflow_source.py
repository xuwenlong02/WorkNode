"""Reusable workflow templates stay separate from independently runnable loops."""
import tempfile
import unittest

from core.ai_module.ai_config import AIProjectConfig, save_config
from core.md_plugins.editing import plugin_source
from core.md_plugins.flowchart_ai import count_flowchart_name
from core.md_plugins.flowchart_edit import new_flowchart_source
from core.md_plugins.loop import execution_plan, find_loops
from core.project.predefined_tasks import definitions, project_definition_document, replace_definition
from core.project.workflow_drafts import WorkflowSourceDrafts
from core.project.workflow_source import canvas_source, identity, invocation, new_source
from core.md_plugins.workflow_library import append_library


class WorkflowSourceTests(unittest.TestCase):
    def test_catalogue_discovers_only_outer_templates_and_preserves_nested_fences_and_crlf(self):
        chart = new_flowchart_source('检查')
        loop = new_source('loop', '批量检查', execution=chart).replace('\n', '\r\n')
        document = '# 工作流\r\n\r\n' + loop + '\r\n\r\n' + chart + '\n说明\n'
        self.assertEqual(definitions(document), {('loop', '批量检查'): loop, ('flowchart', '检查'): chart})
        renamed = loop.replace('name: 批量检查,', 'name: 新批量检查,', 1)
        self.assertEqual(replace_definition(document, loop, renamed), document.replace(loop, renamed, 1))

    def test_names_are_unique_across_kinds_and_unclosed_loop_is_rejected(self):
        loop = new_source('loop', '检查')
        for document in (new_flowchart_source('检查') + '\n\n' + loop, loop.rsplit('\n', 1)[0],
                         loop.replace('name: 检查,', 'name: "",', 1)):
            with self.subTest(document=document), self.assertRaises(ValueError):
                definitions(document)

    def test_source_drafts_validate_both_kinds_and_merge_without_touching_prose(self):
        chart = new_flowchart_source('检查')
        loop = new_source('loop', '循环检查')
        source = '# 保留说明\n\n' + chart + '\n\n' + loop + '\n尾注\n'
        drafts = WorkflowSourceDrafts()
        drafts.stage(chart, chart.replace('检查问题原因', '分析约束'))
        drafts.stage(loop, loop.replace('- 待处理对象', '- repo-a\n- repo-b'))
        updated = drafts.document(source)
        self.assertIn('分析约束', updated)
        self.assertEqual(find_loops(updated)[0].items, ('repo-a', 'repo-b'))
        self.assertTrue(updated.startswith('# 保留说明\n\n'))
        self.assertTrue(updated.endswith('\n尾注\n'))
        drafts.stage(loop, loop.replace('concurrency: 1', 'concurrency: 0'))
        with self.assertRaisesRegex(ValueError, '正整数'):
            drafts.document(source)
        self.assertIn('concurrency: 0', drafts.value(loop))

    def test_loop_from_existing_chart_keeps_node_bodies_edges_and_local_executors(self):
        chart = ('````flowchart { name: 检查, direction: LR }\n'
                 '[] 分析: 检查 {{item}}\n[] 构建:\n'
                 '    ```powershell\n    Write-Output "{{item}}"\n    ```\n'
                 '[] 汇总: 记录结果\n分析 --> 构建\n分析 --> 汇总\n构建 --> 汇总\n````')
        loop = new_source('loop', '批量检查', execution=chart)
        self.assertEqual(identity(loop), ('loop', '批量检查'))
        self.assertIn('direction: LR', canvas_source(loop))
        plan = execution_plan(find_loops(loop)[0], loop)
        from core.md_plugins.execution import compile_document
        from core.md_plugins.plugin import PluginContext
        original = compile_document(chart, PluginContext(document=chart))
        for field in ('steps', 'edges', 'executors'):
            self.assertEqual(plan[field], original[field])
        self.assertEqual(plan['executors']['1. 构建']['kind'], 'local')
        self.assertEqual(count_flowchart_name(chart + '\n\n' + loop, '检查'), 1)

    def test_task_instances_have_distinct_runtime_identities_and_do_not_change_template(self):
        template = new_source('loop', '批量检查')
        first = invocation(template, '# 任务一')
        second = invocation(template, '# 任务一\n' + first + '\n# 任务二')
        lookup = append_library(first + '\n\n' + second, [template])
        specs = list(find_loops(lookup))
        self.assertEqual([s.name for s in specs], ['批量检查', '批量检查'])
        self.assertNotEqual(specs[0].key, specs[1].key)
        self.assertEqual(specs[0].execution, specs[1].execution)
        copied = [find_loops(append_library(invocation(template), [template]))[0] for _ in range(2)]
        self.assertNotEqual(copied[0].key, copied[1].key)
        self.assertEqual(plugin_source(first)['info'], 'loopref')
        self.assertNotIn('flowchart', first)

    def test_lookup_contains_shared_charts_but_never_inactive_loop_templates(self):
        chart = new_flowchart_source('检查')
        template = new_source('loop', '批量检查', execution=chart)
        with tempfile.TemporaryDirectory() as project:
            save_config(project, AIProjectConfig(predefined_tasks=chart + '\n\n' + template))
            instance = invocation(template, '')
            lookup = project_definition_document(instance, project)
            self.assertEqual(len(list(find_loops(lookup))), 1)
            self.assertEqual(count_flowchart_name(lookup, '检查'), 1)
            self.assertEqual(count_flowchart_name(lookup, '批量检查 · 每项流程'), 0)
            # A loop can still use an existing shared flowchart in its execution.
            from core.md_plugins import loop_edit
            reference = new_source('loop', '引用检查', execution=invocation(chart))
            spec = find_loops(reference)[0]
            self.assertEqual(len(execution_plan(spec, project_definition_document(reference, project))['steps']), 3)
            loop_edit.validate_source(reference)


if __name__ == '__main__':
    unittest.main()
