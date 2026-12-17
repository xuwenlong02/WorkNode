"""Task payload privacy across source selection, prompt preview and receipts."""
import tempfile
from pathlib import Path
from types import MethodType, SimpleNamespace
import unittest
from unittest.mock import patch

from core.ai_module.task_prompt import render_tasks_for_ai, tasks_for_ai
from core.ai_module.task_completion import completion_request
from core.context_mirror.curated import CuratedContext
from core.context_mirror.inventory import build_inventory
from core.context_mirror.render import render_manifest
from core.md_plugins import PluginContext
from core.md_plugins.execution import compile_document
from core.md_plugins.flowchart_ai import parse_flowchart_content, render_pipeline_for_node
from core.md_plugins.plugin import MarkdownPlugin, PLUGINS, get, register, registered_names
from core.md_plugins.prompt_context import filter_plugin_content, task_prose
from core.md_plugins.task_list import parse_tasklist_fences
from core.md_plugins.tasklist_edit import write_task_ai_result
from ui.start_work import StartWorkPanel


SOURCE = ('# Build\npublic_step_prose\n'
          '@LESSON hidden_legacy(project=secret_project)\n'
          '```lesson { name: hidden_lesson, param: private_project }\nsecret_lesson\n```\n'
          '`````tasklist { name: tasks }\n'
          '- [] ai_pending\npublic_pending\n'
          '```flowref { name: private_flow }\nprivate_flow_goal\n```\n'
          '```lesson { name: inner_lesson }\nsecret_nested_lesson\n```\n'
          '```powershell { output: secret_output }\nsecret_shell\n```\n'
          '@LESSON hidden_task_legacy\n'
          '```python\n@decorator\ndef example(): return "ordinary_code"\n```\n'
          '- [▶] ai_running\npublic_running\n'
          '- [!] ai_blocked\npublic_blocked\n'
          '- () secret_local\nsecret_local_body\n'
          '- [🤖] secret_ai_done\nsecret_ai_done_body\n'
          '- [x] secret_done\nsecret_done_body\n'
          '`````\n'
          '````loop { name: secret_container }\n'
          '```tasklist\n- [] secret_hidden_child\nsecret_hidden_body\n```\n````\n')
PRIVATE = ('hidden_legacy', 'secret_project', 'hidden_lesson', 'private_project', 'secret_lesson',
           'private_flow', 'inner_lesson', 'secret_nested_lesson', 'secret_output', 'secret_shell', 'hidden_task_legacy',
           'secret_local', 'secret_ai_done', 'secret_done', 'secret_container', 'secret_hidden_child',
           'secret_hidden_body', 'ai_blocked', 'public_blocked')


class TaskPromptPrivacyTests(unittest.TestCase):
    def panel(self, source=SOURCE):
        step = SimpleNamespace(title='Build', content=source.splitlines(), lessons=['private_lesson'])
        panel = SimpleNamespace(editor=SimpleNamespace(editor_text=source, current_step=step),
            _project=None, _pending_answers_section=lambda **_: '')
        panel._process_step_content = MethodType(StartWorkPanel._process_step_content, panel)
        return panel

    def assert_private(self, text):
        for marker in PRIVATE:
            self.assertNotIn(marker, text, marker)

    def test_only_active_square_tasks_and_public_bodies_are_selected(self):
        tasks = tasks_for_ai(SOURCE)
        self.assertEqual([t.title for t in tasks], ['ai_pending', 'ai_running'])
        prompt = render_tasks_for_ai(tasks)
        self.assert_private(prompt)
        for marker in ('public_pending', 'public_running', 'ordinary_code', '@decorator'):
            self.assertIn(marker, prompt)
        # Even a direct formatter call must not expose local/blocked/completed tasks.
        self.assert_private(render_tasks_for_ai(parse_tasklist_fences(SOURCE)))

    def test_all_registered_plugins_and_aliases_are_opaque_including_nested_tasklists(self):
        for name in registered_names():
            if get(name).name == 'tasklist':
                continue
            with self.subTest(plugin=name):
                raw = (f'````{name} {{ private: private_arg }}\nprivate_body\n'
                       '```tasklist\n- [] private_child\n```\n````\n')
                self.assertEqual(task_prose('before\n' + raw + 'after'), 'before\nafter')
                self.assertFalse(tasks_for_ai(raw))
        with patch.dict(PLUGINS):
            register(MarkdownPlugin('future_plugin', lambda *_: '', container=True))
            self.assertEqual(task_prose('```future_plugin\nnew_private_body\n```'), '')

    def test_malformed_or_unclosed_plugins_do_not_expose_body(self):
        for mark, name in (('```', 'lesson'), ('~~~~', 'powershell'), ('`````', 'loop')):
            source = f'public\n{mark}{name} {{ broken parameter\nprivate_body\n- [] private_task\n'
            self.assertEqual(task_prose(source), 'public')
            self.assertFalse(tasks_for_ai(source))

    def test_ordinary_code_examples_are_literal_and_never_extracted_as_tasks(self):
        code = ('````markdown\n```tasklist\n- [] literal_example\n```\n'
                '@LESSON literal_lesson\n````\n')
        self.assertEqual(filter_plugin_content(code, keep_tasklists=True), code)
        self.assertEqual(task_prose(code), code.strip())
        self.assertFalse(tasks_for_ai(code))
        self.assertEqual(task_prose('before\r\n```ps\r\nprivate\r\n```\r\nafter'), 'before\r\nafter')

    def test_task_source_filters_every_status_alias(self):
        allowed = ('', ' ', '▶', '~', '⏳')
        excluded = ('!', '⛔', '🤖', 'A', 'a', '✓', 'x', 'X', '✔', '√')
        for mark in allowed + excluded:
            for local in (False, True):
                with self.subTest(mark=mark, local=local):
                    brackets = ('(', ')') if local else ('[', ']')
                    item = f'- {brackets[0]}{mark}{brackets[1]} item\n'
                    for source in ('```tasklist\n'+item+'```', '#### Tasks\n'+item):
                        self.assertEqual(bool(tasks_for_ai(source)), not local and mark in allowed)

    def test_blocked_only_lists_are_omitted_even_from_direct_rendering_and_receipts(self):
        for mark in ('!', '⛔'):
            source = f'```tasklist\n- [{mark}] wait_for_user\nblocked_body\n```'
            self.assertFalse(tasks_for_ai(source))
            prompt = render_tasks_for_ai(parse_tasklist_fences(source))
            self.assertNotIn('wait_for_user', prompt)
            self.assertNotIn('blocked_body', prompt)
            # Even a caller supplying an unfiltered prompt cannot request a receipt.
            self.assertEqual(completion_request(source, '\n### wait_for_user\n@STATUS 阻塞\nblocked_body'), ({}, ''))

    def test_real_prompt_and_preview_share_policy_with_all_task_checkbox_combinations(self):
        settings = SimpleNamespace(skill_path='', lesson_path='private_library')
        for use_task in (False, True):
            for use_task_list in (False, True):
                with self.subTest(use_task=use_task, use_task_list=use_task_list):
                    panel = self.panel()
                    with patch('ui.start_work.load_settings', return_value=settings):
                        prompt = StartWorkPanel._build_ai_prompt(panel, 'user_request', SOURCE, 'Build', {},
                            use_task=use_task, use_task_list=use_task_list)
                        parts = StartWorkPanel._build_step_ai_parts(panel, panel.editor.current_step)
                    self.assert_private(prompt)
                    self.assert_private('\n'.join(part['text'] for part in parts))
                    self.assertEqual('public_step_prose' in prompt, use_task)
                    self.assertEqual('ai_pending' in prompt, use_task_list)
                    self.assertEqual('public_pending' in prompt, use_task_list)
                    self.assertIn('user_request', prompt)

    def test_supplementary_input_cannot_reintroduce_plugins_or_local_tasks(self):
        panel = self.panel('public_source')
        with patch('ui.start_work.load_settings', return_value=SimpleNamespace(skill_path='')):
            prompt = StartWorkPanel._build_ai_prompt(panel, SOURCE, '', '', {}, use_task=False)
        self.assert_private(prompt)
        self.assertIn('public_step_prose', prompt)
        self.assertIn('ai_pending', prompt)

    def test_fresh_flutter_task_payload_contains_no_lesson_reference_or_parameters(self):
        source = '# 2. 编译运行\n```lesson { name: flutter_test, param: example_auto }\n```'
        panel = self.panel(source)
        with patch('ui.start_work.load_settings', return_value=SimpleNamespace(skill_path='')):
            prompt = StartWorkPanel._build_ai_prompt(panel, '解决依赖错误', source, '2. 编译运行', {})
        self.assertNotIn('flutter_test', prompt)
        self.assertNotIn('example_auto', prompt)
        self.assertNotIn('lesson', prompt)
        self.assertIn('解决依赖错误', prompt)

    def test_completion_receipts_keep_original_plugin_bodies_only_for_local_writeback(self):
        prompt = render_tasks_for_ai(tasks_for_ai(SOURCE))
        receipts, instructions = completion_request(SOURCE, prompt)
        self.assertEqual([task.title for task in receipts.values()], ['ai_pending', 'ai_running'])
        self.assert_private(instructions)
        task = next(iter(receipts.values()))
        updated = write_task_ai_result(SOURCE, task, '完成并验证。')
        self.assertIn('- [🤖] ai_pending', updated)
        self.assertIn('secret_shell', updated)
        self.assertIn('private_flow_goal', updated)
        self.assertIn('secret_nested_lesson', updated)
        self.assertEqual(SOURCE.count('secret_local'), updated.count('secret_local'))

    def test_system_prompt_and_default_directories_no_longer_expose_lesson_library(self):
        with tempfile.TemporaryDirectory() as root:
            knowledge, skills, lessons = (str(Path(root, name)) for name in ('knowledge', 'skills', 'private_lessons'))
            for path in (knowledge, skills, lessons):
                Path(path).mkdir()
            settings = SimpleNamespace(knowledge_path=knowledge, skill_path=skills, lesson_path=lessons)
            panel = self.panel()
            panel._project = SimpleNamespace(local_path=root, name='example', url='')
            panel._ai_cfg = SimpleNamespace(project_spec='', include_project_tree=False, enable_user_tool=False)
            panel._mcp_prompt_notes = lambda *_: []
            with patch('ui.start_work.load_settings', return_value=settings):
                prompt = StartWorkPanel._build_system_prompt(panel, {},
                    curated=CuratedContext(lessons=['private_curated_lesson'], include_report=True))
                directories = StartWorkPanel._build_ai_add_dirs(panel)
            self.assertNotIn(lessons, prompt)
            self.assertNotIn('private_curated_lesson', prompt)
            self.assertNotIn('private_lesson', prompt)
            self.assertEqual(directories, [knowledge, skills])

    def test_ai_inventory_does_not_derive_import_hints_from_hidden_plugins_or_tasks(self):
        source = ('```powershell\nimport private_plugin_module\n```\n'
                  '```tasklist\n- () local\nimport private_local_module\n'
                  '- [x] done\nimport private_done_module\n'
                  '- [!] blocked\nimport private_blocked_module\n- [] current\npublic_task\n```')
        with tempfile.TemporaryDirectory() as root:
            cfg = SimpleNamespace(skills=[], project_spec='', model='')
            manifest = build_inventory(root, editor_text=source, cfg=cfg, for_ai=True,
                step=SimpleNamespace(title='Build', output_files=[], skills=[], lessons=['private_lesson']))
            prompt = render_manifest(manifest, for_ai=True)
        self.assertNotIn('private_', prompt)
        self.assertEqual(manifest.injected_knowledge['lessons'], [])
        self.assertEqual(sum(manifest.injected_knowledge['task_counts'].values()), 1)

    def test_ai_inventory_respects_task_switches_when_deriving_file_hints(self):
        source = ('import private_step_module\n#### Tasks\n- [] current\nimport private_task_module\n')
        with tempfile.TemporaryDirectory() as root:
            manifest = build_inventory(root, editor_text=source, for_ai=True, use_task=False, use_task_list=False)
        self.assertFalse(manifest.missing_suggested)
        self.assertEqual(sum(manifest.injected_knowledge['task_counts'].values()), 0)

    def test_explicit_plugin_ai_tasks_do_not_include_nested_lessons_or_legacy_references(self):
        source = 'public_instruction\n@LESSON private_reference\n```lesson { name: private_lesson }\nsecret\n```'
        plan = compile_document(source, PluginContext())
        self.assertEqual([body for _, body in plan['steps']], ['public_instruction'])
        chart = parse_flowchart_content('[] A: ' + source, name='flow')
        prompt = render_pipeline_for_node(chart, chart.nodes[0])
        self.assertIn('public_instruction', prompt)
        self.assertNotIn('private_reference', prompt)
        self.assertNotIn('private_lesson', prompt)
        self.assertNotIn('secret', prompt)

    def test_compiled_tasklist_skips_blocked_completed_and_keeps_local_commands_out_of_ai_steps(self):
        source = ('````tasklist\n- [] current\npublic_work\n'
                  '- [x] private_done\nprivate_done_body\n'
                  '- [A] private_ai_done\nprivate_ai_done_body\n'
                  '- [!] private_blocked\nprivate_blocked_body\n'
                  '- [⛔] private_blocked_alias\n```powershell\nprivate_blocked_shell\n```\n'
                  '- () local\n```powershell\nprivate_shell\n```\n````')
        plan = compile_document(source, PluginContext())
        ai_bodies = '\n'.join(body for name, body in plan['steps'] if name not in plan['executors'])
        self.assertIn('public_work', ai_bodies)
        self.assertNotIn('private_', ai_bodies)
        self.assertEqual([body for name, body in plan['steps'] if name in plan['executors']], ['private_shell'])

    def test_compiled_blocked_only_list_has_no_runnable_tasks(self):
        source = '```tasklist\n- [!] blocked\nblocked_body\n- [⛔] also_blocked\n```'
        with self.assertRaisesRegex(ValueError, '任务列表没有待处理任务'):
            compile_document(source, PluginContext())


if __name__ == '__main__':
    unittest.main()
