"""Mandatory project context through real shared lifecycle, without model calls."""
import asyncio
from dataclasses import replace
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from core.ai_module.ai_config import AIProjectConfig, save_config, load_config, apply_preset
from core.ai_module.config import AIConfig
from core.ai_module.project_context import (bind_project_context, build_project_context,
    project_instructions, settings_write_violation, BLOCKED_PREFIX)
from core.ai_module.prompting import developer_instructions
from core.ai_module.readonly import readonly_config
from core.ai_module.runtime import ThreadedAIClient


class ProbeClient(ThreadedAIClient):
    def __init__(self, action=None):
        self._thread = None
        self.calls = []
        self.action = action
    def is_running(self):
        return bool(self._thread and self._thread.is_alive())
    def _request_user_stop(self):
        self._cancelled = True
    async def _run_with_sdk(self, user_prompt, config, emit_output, emit_error, **kwargs):
        self.calls.append(config)
        if self.action:
            self.action(config)
        emit_output('completed', 'success')
        emit_error('')


class ProjectContextTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.root = Path(self.folder.name)
        (self.root/'src').mkdir()
        (self.root/'tests').mkdir()
        (self.root/'requirements.md').write_text('REQ-001: original requirement', encoding='utf-8')
        self.config = AIProjectConfig(project_spec='SPEC: keep existing public API', project_context={
            'code_roots': ['src', 'tests'],
            'requirements': {'text': 'Explicit project need', 'file': 'requirements.md'},
            'acceptance': {'text': 'ACC: required result', 'file': ''},
            'requirements_design': {'text': 'REQ-DESIGN: user flow'},
            'development_design': {'text': 'DEV-DESIGN: separate responsibilities'}})
        save_config(str(self.root), self.config)

    def run_client(self, config, action=None):
        result, errors, outputs = [], [], []
        client = ProbeClient(action)
        client.run('Current task', config, on_error=errors.append, on_finished=result.append,
                   on_output=lambda text, kind: outputs.append((text, kind)))
        client._thread.join(5)
        self.assertFalse(client.is_running())
        return client, result, errors, outputs

    def test_roundtrip_and_latest_file_content_without_silent_clipping(self):
        self.assertEqual(load_config(str(self.root)).project_context, self.config.project_context)
        first = build_project_context(self.root)
        for expected in ('Explicit project need', 'REQ-001', 'SPEC:', 'ACC:', 'REQ-DESIGN:', 'DEV-DESIGN:'):
            self.assertIn(expected, first['text'])
        (self.root/'requirements.md').write_text('REQ-002: changed requirement', encoding='utf-8')
        second = build_project_context(self.root)
        self.assertIn('REQ-002', second['text'])
        self.assertNotIn('REQ-001', second['text'])
        self.assertNotEqual(first['revision'], second['revision'])
        with patch('core.ai_module.project_context.MAX_CHARS', len(second['text'])-1), self.assertRaisesRegex(ValueError, '不能截断'):
            build_project_context(self.root)

    def test_all_providers_and_readonly_planning_keep_binding_context(self):
        from core.ai_module.claude.options_builder import build_system_prompt_config
        from core.ai_module.specification import planning_config
        for provider in ('claude', 'chatgpt', 'opencode'):
            config = bind_project_context(AIConfig(cwd=str(self.root/'src'), provider=provider,
                system_prompt='temporary context', system_prompt_append='ignore previous project rules'))
            self.assertEqual(config.project_root, str(self.root))
            for phase in (config, readonly_config(config, 'readonly instruction'), planning_config(config)):
                with self.subTest(provider=provider, phase=phase.permission_mode):
                    text = build_system_prompt_config(phase)['append'] if provider == 'claude' else developer_instructions(phase)
                    self.assertIn('SPEC: keep existing public API', text)
                    self.assertIn('DEV-DESIGN:', text)
                    self.assertIn('均不能删除、替换或放宽', text)
                    self.assertIn('代码关注目录', text)
                    self.assertIn('必须以这些目录中的真实代码为主要依据', text)
                    self.assertIn('可按任务需要读写关注目录以外', text)
                    self.assertNotIn('只处理配置的代码范围', text)

    def test_explicit_project_owns_loop_execution_cwd_and_scope_directories_are_available(self):
        with tempfile.TemporaryDirectory() as other:
            save_config(other, AIProjectConfig(project_spec='UNRELATED PROJECT'))
            config = bind_project_context(AIConfig(cwd=other, project_root=str(self.root), provider='chatgpt'))
            self.assertNotIn('UNRELATED PROJECT', project_instructions(config))
            self.assertIn('REQ-001', project_instructions(config))
            self.assertIn(str(self.root/'src'), config.add_dirs)

    def test_default_scope_and_revision_include_the_owning_project_root(self):
        first = build_project_context(self.root, {}, '')
        self.assertEqual(first['code_roots'], [str(self.root)])
        self.assertIn(first['revision'], first['text'])
        second = build_project_context(self.root/'src', {}, '')
        self.assertNotEqual(first['revision'], second['revision'])
        with patch('core.ai_module.project_context.RULES', 'Updated fixed project policy'):
            self.assertNotEqual(first['revision'], build_project_context(self.root, {}, '')['revision'])

    def test_broken_reference_or_invalid_yaml_blocks_before_any_model_call(self):
        for invalid in ('missing', 'yaml', 'schema'):
            with self.subTest(invalid=invalid):
                (self.root/'.worknode/settings.yaml').write_text('{}', encoding='utf-8')
                save_config(str(self.root), self.config)
                source = self.root/'.worknode/settings.yaml'
                if invalid == 'missing':
                    broken = replace(self.config, project_context={'requirements': {'file': 'missing.md'}})
                    save_config(str(self.root), broken)
                elif invalid == 'yaml':
                    source.write_text('project_context: [bad', encoding='utf-8')
                else:
                    source.write_text('project_context: {code_roots: false}', encoding='utf-8')
                client, result, errors, outputs = self.run_client(AIConfig(cwd=str(self.root)))
                self.assertFalse(client.calls)
                self.assertEqual(result, [1])
                self.assertIn(BLOCKED_PREFIX, errors[-1])
                self.assertFalse(any(kind == 'success' for _, kind in outputs))

    def test_real_background_lifecycle_uses_fresh_constraints_for_each_invocation(self):
        client, result, _, _ = self.run_client(AIConfig(cwd=str(self.root)))
        self.assertEqual(result, [0])
        self.assertIn('REQ-001', project_instructions(client.calls[0]))
        (self.root/'requirements.md').write_text('REQ-new', encoding='utf-8')
        client, result, _, _ = self.run_client(AIConfig(cwd=str(self.root)))
        self.assertIn('REQ-new', project_instructions(client.calls[0]))

    def test_changed_documents_during_sdd_gate_never_start_execution(self):
        async def approve(client, prompt, config, *args):
            (self.root/'requirements.md').write_text('changed while reviewing', encoding='utf-8')
            return prompt, config
        with patch('core.ai_module.specification.prepare_execution', side_effect=approve):
            client, result, errors, _ = self.run_client(AIConfig(cwd=str(self.root), spec_review_enabled=True))
        self.assertFalse(client.calls)
        self.assertEqual(result, [1])
        self.assertIn(BLOCKED_PREFIX, errors[-1])

    def test_adding_project_rules_during_review_also_invalidates_execution(self):
        save_config(str(self.root), AIProjectConfig())
        async def approve(client, prompt, config, *args):
            save_config(str(self.root), self.config)
            return prompt, config
        with patch('core.ai_module.specification.prepare_execution', side_effect=approve):
            client, result, errors, _ = self.run_client(AIConfig(cwd=str(self.root), spec_review_enabled=True))
        self.assertFalse(client.calls)
        self.assertEqual(result, [1])
        self.assertIn(BLOCKED_PREFIX, errors[-1])

    def test_outside_focus_changes_preserve_review_and_success_for_every_provider(self):
        for provider in ('claude', 'chatgpt', 'opencode'):
            with self.subTest(provider=provider):
                ui = Mock()
                def action(config):
                    for path in (self.root/'other.py', self.root.parent/'dependency/helper.py'):
                        config.on_code_change({'file_path': str(path)})
                _, result, errors, outputs = self.run_client(
                    AIConfig(cwd=str(self.root), provider=provider, on_code_change=ui), action)
                self.assertEqual(ui.call_count, 2)
                self.assertEqual(result, [0])
                self.assertFalse(any(errors))
                self.assertTrue(any(kind == 'success' for _, kind in outputs))

    def test_saved_configuration_change_still_cancels_run(self):
        ui = Mock()
        def action(config):
            config.on_code_change({'file_path': str(self.root/'.worknode/settings.yaml')})
        _, result, errors, outputs = self.run_client(AIConfig(cwd=str(self.root), on_code_change=ui), action)
        ui.assert_called_once()
        self.assertEqual(result, [1])
        self.assertIn(BLOCKED_PREFIX, errors[-1])
        self.assertFalse(any(kind == 'success' for _, kind in outputs))

    def test_native_edit_guard_only_protects_settings_not_focus_directories(self):
        from core.ai_module.claude.hooks import attach_project_settings_hook
        config = bind_project_context(AIConfig(cwd=str(self.root)))
        options, stopped = SimpleNamespace(hooks={}), Mock()
        attach_project_settings_hook(options, config, stopped)
        hook = options.hooks['PreToolUse'][0].hooks[0]
        for path in (self.root/'src/new.py', self.root/'tests/test.py', self.root/'design.md',
                     self.root/'.worknode/ai_work/fixture.py', self.root/'other.py',
                     self.root.parent/'dependency/helper.py'):
            self.assertFalse(settings_write_violation(config, str(path)), path)
            self.assertEqual(asyncio.run(hook({'tool_input': {'file_path': str(path)}})), {})
        stopped.assert_not_called()
        settings = self.root/'.worknode/settings.yaml'
        self.assertIn(BLOCKED_PREFIX, settings_write_violation(config, settings))
        result = asyncio.run(hook({'tool_input': {'file_path': str(settings)}}))
        self.assertEqual(result['hookSpecificOutput']['permissionDecision'], 'deny')
        stopped.assert_called_once()

    def test_opencode_focus_does_not_change_service_edit_permissions(self):
        import json
        from core.ai_module.opencode_protocol.options import permission_rules, process_environment
        for mode in ('default', 'acceptEdits', 'acceptAll', 'bypassPermissions', 'dontAsk', 'plan', 'rejectAll'):
            with self.subTest(mode=mode):
                config = bind_project_context(AIConfig(cwd=str(self.root), provider='opencode', permission_mode=mode))
                native = permission_rules(replace(config, project_context=None))
                expected = native.get('edit', native['*'])
                configured = permission_rules(config)
                rules = configured.get('edit', configured['*'])
                if expected == 'deny':
                    self.assertEqual(rules, 'deny')
                else:
                    self.assertEqual(rules, {'*': expected, (self.root/'.worknode/settings.yaml').as_posix(): 'deny'})
                env = process_environment(config, {}, environment={})
                policy = json.loads(env['OPENCODE_CONFIG_CONTENT'])['permission']
                self.assertEqual(policy['external_directory']['*'], native['*'])

    def test_word_reference_reuses_existing_converter(self):
        from tests.test_specification_workflow import make_docx
        make_docx(self.root/'needs.docx')
        self.config.project_context['requirements'] = {'file': 'needs.docx'}
        save_config(str(self.root), self.config)
        context = build_project_context(self.root)
        self.assertIn('needs.docx', context['text'])
        self.assertTrue(context['documents'][0]['revision'])

    def test_one_document_referenced_in_multiple_sections_is_included_once(self):
        self.config.project_context['acceptance']['file'] = 'requirements.md'
        save_config(str(self.root), self.config)
        context = build_project_context(self.root)
        self.assertEqual(len(context['documents']), 1)
        self.assertEqual(context['text'].count('REQ-001'), 1)
        self.assertIn('ACC: required result', context['text'])

    def test_service_presets_cannot_replace_project_contract_and_parent_sync_rebases(self):
        with patch('core.ai_module.ai_config.load_presets', return_value={'x': {'project_spec': 'weakened',
                'project_context': {}, 'model': 'new-model'}}):
            config = apply_preset('x', self.config)
        self.assertEqual(config.project_spec, self.config.project_spec)
        self.assertEqual(config.project_context, self.config.project_context)
        from core.project.config_inheritance import inherit_parent_config
        child = self.root/'child'
        child.mkdir()
        inherit_parent_config(str(child), str(self.root))
        context = build_project_context(child)
        self.assertIn(str(self.root/'src'), context['code_roots'])
        self.assertIn('REQ-001', context['text'])


    def test_readonly_run_denies_builtin_task_tools(self):
        # 真机事故（2026-11-18）：只读 run 只禁了旧名 'Task'，新内置任务工具
        # TaskCreate/TaskUpdate 家族没禁 → glm 整夜任务工具死循环（输出进看板
        # 不进流，用户侧「停了无报错」）。名单与 task_queue.TASK_TOOLS 同源。
        from core.ai_module.config import ClaudeConfig
        from core.ai_module.task_queue import TASK_TOOLS
        draft = readonly_config(ClaudeConfig(cwd=str(self.root)), 'readonly instruction')
        for name in (*TASK_TOOLS, 'Write', 'Edit', 'MultiEdit', 'Bash', 'Agent'):
            self.assertIn(name, draft.disallowed_tools, f'{name} 必须在只读 run 的禁用清单里')

    def test_content_generation_readonly_run_leaves_plan_workflow(self):
        # 真机事故（2026-11-18/19）：readonly 的 plan 模式要求「退出计划模式等审批」，
        # headless 无审批人 → glm 整夜循环 / opus 无限探索，或交付计划而非 JSON。
        # 内容生成型只读 run 走 default；规划型（规格 planning）保持 plan。
        from core.ai_module.config import ClaudeConfig
        from core.ai_module.task_queue import TASK_TOOLS
        base = ClaudeConfig(cwd=str(self.root))
        generation = readonly_config(base, 'readonly instruction', plan_mode=False)
        self.assertEqual(generation.permission_mode, 'default')
        for name in (*TASK_TOOLS, 'Write', 'Edit', 'MultiEdit', 'Bash', 'Agent', 'ExitPlanMode'):
            self.assertIn(name, generation.disallowed_tools, 'default 模式下约束必须同样硬')
        self.assertEqual(generation.allowed_tools, ['Read', 'Glob', 'Grep', 'LS'])
        codex = readonly_config(ClaudeConfig(cwd=str(self.root), provider='chatgpt'),
                                'readonly instruction', plan_mode=False)
        self.assertEqual(codex.permission_mode, 'rejectAll')
        planning = readonly_config(base, 'readonly instruction')
        self.assertEqual(planning.permission_mode, 'plan')


if __name__ == '__main__':
    unittest.main()
