"""Loop calls resolve live templates while isolating parameters and checkpoints."""
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from core.ai_module.ai_config import AIProjectConfig, save_config
from core.md_plugins import PluginContext, render_markdown
from core.md_plugins.editing import plugin_source
from core.md_plugins.loop import change_concurrency, execution_plan, find_loops, loop_for_key
from core.md_plugins.loop_reference import new_reference, resolve_reference
from core.md_plugins.loop_state import fresh_rows, history_paths, plan_fingerprint, restore_rows
from core.md_plugins.params import parse_info_rest
from core.md_plugins.prompt_context import task_prose
from core.md_plugins.workflow_library import append_library, reference_choices
from core.project.predefined_tasks import project_definition_document
from core.project.workflow_source import new_source


TEMPLATE = new_source('loop', '批量验证')


class LoopReferenceTests(unittest.TestCase):
    def resolve(self, raw, templates=(TEMPLATE,)):
        block = plugin_source(raw)
        args, _ = parse_info_rest(block['args'])
        return resolve_reference(block['body'], args, append_library(raw, templates))

    def test_minimal_handwritten_reference_inherits_template_but_has_own_identity(self):
        spec = self.resolve('```loopref { name: 批量验证 }\n```')
        inline = find_loops(TEMPLATE)[0]
        self.assertEqual((spec.items, spec.prompt, spec.execution), (inline.items, inline.prompt, inline.execution))
        self.assertTrue(spec.instance_id)
        self.assertNotEqual(spec.key, inline.key)
        self.assertEqual(spec.name, inline.name)

    def test_parameter_overrides_and_private_prompt_do_not_change_shared_template(self):
        raw = ('```loopref { name: 批量验证, id: 回归, items: ["repo-a", "repo-b"], concurrency: 2, container: stack }\n'
               '仅检查兼容性\n```')
        spec = self.resolve(raw)
        self.assertEqual(spec.ordered_items, ('repo-b', 'repo-a'))
        self.assertEqual(spec.concurrency, 2)
        self.assertTrue(spec.prompt.endswith('仅检查兼容性'))
        self.assertIn('处理 {{item}}', spec.prompt)
        self.assertEqual(find_loops(TEMPLATE)[0].items, ('待处理对象',))

    def test_batch_list_repeats_a_single_project_chart_without_copying_its_nodes(self):
        chart = new_source('flowchart', '仓库检测提交')
        raw = ('```loopref { name: 仓库检测提交, id: batch, items: ["repo-a", "repo-b"], '
               'container: list, concurrency: 3 }\n只做检查\n```')
        with tempfile.TemporaryDirectory() as project:
            save_config(project, AIProjectConfig(predefined_tasks=chart))
            lookup = project_definition_document(raw, project)
        spec, = find_loops(raw, lookup)
        self.assertEqual((spec.target, spec.executor, spec.execution), ('仓库检测提交', 'flowchart', ''))
        self.assertEqual((spec.items, spec.container, spec.concurrency), (('repo-a', 'repo-b'), 'list', 3))
        self.assertIn('{{item}}', spec.prompt)
        self.assertTrue(spec.prompt.endswith('只做检查'))
        plan = execution_plan(spec, lookup)
        self.assertEqual(plan['edges'], [('分析问题', '执行任务'), ('执行任务', '验证结果')])
        html = render_markdown(raw, PluginContext(document=lookup))
        self.assertIn('data-loop-action="resume"', html)
        self.assertEqual(html.count('class="loop-item-heading"'), 2)
        self.assertNotIn('围栏插件语法错误', html)
        updated, edited = change_concurrency(raw, spec.key, 2, lookup)
        self.assertEqual((edited.items, edited.instance_id), (spec.items, spec.instance_id))
        self.assertNotIn('flowchart', updated)

    def test_single_chart_requires_items_and_duplicate_definitions_are_not_offered(self):
        chart = new_source('flowchart', '发布')
        ref = new_reference('发布')
        with self.assertRaisesRegex(ValueError, '处理列表'):
            resolve_reference('', {'name': '发布'}, chart)
        duplicate = chart + '\n\n' + chart
        with self.assertRaisesRegex(ValueError, '唯一匹配'):
            resolve_reference('', {'name': '发布', 'items': ['a']}, duplicate)
        for kind in ('flowref', 'loopref'):
            self.assertEqual(reference_choices(duplicate + '\n' + ref, kind), {})

    def test_picker_honors_loop_precedence_and_ignores_examples_and_private_charts(self):
        chart = new_source('flowchart', '批量验证')
        example = '````text\n' + new_source('flowchart', '仅示例') + '\n````'
        lookup = append_library(chart + '\n' + example, [TEMPLATE])
        self.assertEqual(reference_choices(lookup, 'flowref'), {'批量验证': 'flowchart'})
        self.assertEqual(reference_choices(lookup, 'loopref'), {'批量验证': 'loop'})
        self.assertEqual(resolve_reference('', {'name': '批量验证'}, lookup).items, ('待处理对象',))
        ambiguous = append_library(chart, [TEMPLATE, TEMPLATE])
        self.assertEqual(reference_choices(ambiguous, 'loopref'), {})
        with self.assertRaisesRegex(ValueError, '唯一匹配'):
            resolve_reference('', {'name': '批量验证', 'items': ['a']}, ambiguous)

    def test_invalid_args_missing_template_and_ambiguous_templates_fail_closed(self):
        for params in ('', 'name: 未定义', 'name: 批量验证, concurrency: 0',
                       'name: 批量验证, items: repo-a', 'name: 批量验证, items: []',
                       'name: 批量验证, items: [""]', 'name: 批量验证, container: other',
                       'name: 批量验证, executor: task'):
            with self.subTest(params=params), self.assertRaises(ValueError):
                self.resolve('```loopref { ' + params + ' }\n```')
        with self.assertRaisesRegex(ValueError, '唯一匹配'):
            self.resolve(new_reference('批量验证'), (TEMPLATE, TEMPLATE))

    def test_templates_and_literal_examples_never_become_runtime_sites(self):
        ref = new_reference('批量验证')
        literal = '````text\n' + ref + '\n````'
        document = append_library('# 任务\n' + literal + '\n\n' + ref, [TEMPLATE])
        specs = find_loops(document)
        self.assertEqual(len(specs), 1)
        self.assertTrue(specs[0].instance_id)
        self.assertEqual(find_loops(append_library('', [TEMPLATE])), [])

    def test_reference_inside_tasklist_resolves_from_full_lookup_document(self):
        first, second = new_reference('批量验证'), new_reference('批量验证')
        source = '````tasklist\n- [] 第一项\n' + first + '\n- [] 第二项\n' + second + '\n````'
        lookup = append_library(source, [TEMPLATE])
        specs = find_loops(source, lookup)
        self.assertEqual(len(specs), 2)
        self.assertNotEqual(specs[0].key, specs[1].key)
        self.assertEqual(len(find_loops(first, lookup)), 1)

    def test_duplicate_call_id_is_rejected_even_when_overrides_differ(self):
        first = new_reference('批量验证', site='same')
        second = first.replace('id: same', 'id: same, items: ["repo-b"]')
        source = first + '\n\n' + second
        lookup = append_library(source, [TEMPLATE])
        spec = find_loops(source, lookup)[0]
        with self.assertRaisesRegex(ValueError, '不同的 id'):
            loop_for_key(source, spec.key, lookup)
        html = render_markdown(source, PluginContext(document=lookup))
        self.assertIn('不同的 id', html)
        self.assertNotIn('data-loop-action="run"', html)

    def test_renderer_has_existing_controls_and_no_definition_leaks_to_task_prose(self):
        ref = new_reference('批量验证')
        lookup = append_library(ref, [TEMPLATE])
        html = render_markdown(ref, PluginContext(document=lookup))
        spec = find_loops(ref, lookup)[0]
        self.assertIn('data-loop-key="' + spec.key + '"', html)
        self.assertIn('data-loop-concurrency', html)
        self.assertIn('data-loop-action="resume"', html)
        self.assertNotIn('plugin-syntax-error', html)
        self.assertEqual(task_prose('共享正文\n' + ref), '共享正文')

    def test_concurrency_updates_only_the_reference_header_inside_nested_source(self):
        ref = new_reference('批量验证', site='run1').replace('id: run1', 'id: run1, items: ["repo-a", "repo-b"]')
        source = ('# 保留\n````tasklist\n- [] 任务\n' + ref + '\n````\n尾注').replace('\n', '\r\n')
        lookup = append_library(source, [TEMPLATE])
        spec = find_loops(source, lookup)[0]
        updated, new = change_concurrency(source, spec.key, 2, lookup)
        self.assertEqual(new.concurrency, 2)
        self.assertEqual(new.instance_id, spec.instance_id)
        self.assertEqual(updated.splitlines()[:3], source.splitlines()[:3])
        self.assertEqual(updated.splitlines()[4:], source.splitlines()[4:])
        from core.md_plugins.loop import loop_sites
        args, _ = parse_info_rest(loop_sites(updated, lookup)[0][1]['args'])
        self.assertEqual(args['items'], ['repo-a', 'repo-b'])
        self.assertEqual(args['id'], 'run1')
        self.assertNotIn('\n', updated.replace('\r\n', ''))
        self.assertNotIn('flowchart', updated)

    def test_concurrency_limits_allow_ten_even_for_a_single_item(self):
        ref = new_reference('批量验证')
        lookup = append_library(ref, [TEMPLATE])
        original = find_loops(ref, lookup)[0]
        self.assertEqual(len(original.items), 1)
        for limit in (1, 10):
            with self.subTest(limit=limit):
                updated, spec = change_concurrency(ref, original.key, limit, lookup)
                resolved = find_loops(updated, append_library(updated, [TEMPLATE]))[0]
                self.assertEqual(resolved.concurrency, limit)
                self.assertEqual(resolved.items, original.items)
                self.assertEqual(spec.instance_id, original.instance_id)
        for invalid in (0, 11, True, 1.5, '2'):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                change_concurrency(ref, original.key, invalid, lookup)

    def test_project_lookup_prefers_catalogue_over_existing_old_inline_copy(self):
        ref = new_reference('批量验证')
        with tempfile.TemporaryDirectory() as project:
            save_config(project, AIProjectConfig(predefined_tasks=TEMPLATE))
            source = TEMPLATE.replace('- 待处理对象', '- older-copy') + '\n\n' + ref
            lookup = project_definition_document(source, project)
            specs = find_loops(source, lookup)
            self.assertEqual(len(specs), 2)
            self.assertEqual(specs[0].items, ('older-copy',))
            self.assertEqual(specs[1].items, ('待处理对象',))

    def test_template_changes_update_plan_and_invalidate_changed_requirements(self):
        ref = new_reference('批量验证')
        first = self.resolve(ref)
        updated = TEMPLATE.replace('分析 {{item}} 的问题与约束。', '检查 {{item}} 的新验收要求。')
        second = self.resolve(ref, (updated,))
        self.assertEqual(first.instance_id, second.instance_id)
        before = execution_plan(first, append_library(ref, [TEMPLATE]))
        after = execution_plan(second, append_library(ref, [updated]))
        self.assertNotEqual(before['steps'], after['steps'])
        data = dict(version=2, definition=first.definition, plan=before,
                    fingerprint=plan_fingerprint(first, before), rows=fresh_rows(first))
        rows = restore_rows(data, second, after, plan_fingerprint(second, after))
        self.assertTrue(all(row['step'] == 0 for row in rows))

    def test_history_search_never_borrows_another_calls_checkpoint(self):
        a = self.resolve(new_reference('批量验证', site='a'))
        b = self.resolve(new_reference('批量验证', site='b'))
        with tempfile.TemporaryDirectory() as root:
            folder = Path(root) / '.worknode/loop_runs' / a.key
            folder.mkdir(parents=True)
            record = folder / 'saved.json'
            record.write_text(json.dumps(dict(definition=a.definition)), encoding='utf-8')
            self.assertEqual(history_paths(root, b), [])
            changed = replace(a, execution=a.execution + '\n[] 新任务: 补充验证')
            self.assertEqual(history_paths(root, changed), [record])

    def test_existing_inline_keys_and_fingerprints_keep_the_legacy_schema(self):
        spec = find_loops(TEMPLATE)[0]
        legacy = {k: v for k, v in spec.__dict__.items() if k != 'instance_id'}
        expected = sha256(json.dumps(legacy, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:24]
        self.assertEqual(spec.key, expected)
        self.assertEqual(spec.definition, legacy)


if __name__ == '__main__':
    unittest.main()
