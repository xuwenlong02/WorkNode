"""Policy flowchart, ordered task mapping and provider-neutral instructions."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from core.ai_module.ai_config import AIProjectConfig, load_config, save_config
from core.ai_module.config import AIConfig
from core.ai_module.project_context import bind_project_context, project_instructions, verify_project_context
from core.ai_module.project_workflow import DEFAULT_SOURCE
from core.md_plugins.flowchart_edit import canvas_document, update_canvas_source, validate_source
from core.project.project_manager import create_project, default_schedule, ensure_project, load_project
from core.project.schedule_parser import parse_schedule
from core.project.workflow_policy import INITIAL_WORKFLOW, project_schedule, sync_project_schedule

PHASES = ['需求分析', '开发设计', '代码实现', '测试验证', '验收交付']
DEFAULT_STAGES = ['需求分析', '开发设计', '测试验证', '交付']
CUSTOM = '''```flowchart { name: "定制流程" }
[] 设计: 核对方案
[] 实现: 修改代码
[] 验证: 回归测试
设计 --> 实现 --> 验证
验证 -.-> 实现
```'''


LEGACY = '''```flowchart { name: "项目流程", direction: "LR" }
[] 需求内容: 梳理本次需求、范围和依据，列出待确认的问题。
[] 项目AI规格: 核对项目 AI 规格、核心目录和操作边界，确认任务约束。
[] 验收标准: 把目标拆成可核对的验收项，明确验证方法。
[] 需求设计: 根据使用场景设计操作流程和预期结果。
[] 开发设计: 核对依赖、接口和现有实现，制订实施与验证方案。
[] 开发流程: 按确认的方案实施，逐项验证并交付成果，说明未完成事项。
需求内容 --> 项目AI规格 --> 验收标准 --> 需求设计 --> 开发设计 --> 开发流程
开发流程 -.-> 开发设计
开发设计 -.-> 需求设计
```'''
LEGACY_NOTE = '# 我的笔记\n\n写下想法，添加任务，或插入一条可以执行的 Lesson。\n\n'
FIVE_STAGE = '\n'.join(line.replace(' --> 开发流程', '') for line in LEGACY.splitlines()
                      if not line.startswith(('[] 开发流程:', '开发流程 -.->')))


class ProjectWorkflowTests(TestCase):
    def test_feedback_is_visible_and_editable_but_not_an_execution_dependency(self):
        with self.assertRaisesRegex(ValueError, '循环依赖'):
            validate_source(DEFAULT_SOURCE)
        payload = canvas_document(DEFAULT_SOURCE, feedback=True)
        self.assertEqual([n['data']['name'] for n in payload['nodes']], PHASES)
        self.assertEqual(sum(e['data']['style'] == '-.->' for e in payload['edges']), 2)
        self.assertEqual(update_canvas_source(DEFAULT_SOURCE, payload, feedback=True), DEFAULT_SOURCE)
        payload['nodes'][-1]['data']['body'] = '核对移动端交付材料'
        self.assertIn('验收交付: 核对移动端交付材料', update_canvas_source(DEFAULT_SOURCE, payload, feedback=True))

    def test_existing_tasks_status_bom_and_fences_are_preserved(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / 'schedule.md'
            original = '# 需求分析 [已完成]\r\n需求说明\r\n## 子任务\r\n```text\r\n# 代码实现\r\n```\r\n'
            before = original.encode('utf-8-sig')
            path.write_bytes(before)
            self.assertFalse(sync_project_schedule(path, {}))
            self.assertEqual(path.read_bytes(), before)
            self.assertTrue(sync_project_schedule(path, {'workflow': DEFAULT_SOURCE}))
            self.assertTrue(path.read_bytes().startswith(before))
            self.assertEqual([child.title for child in parse_schedule(str(path)).children], PHASES)
            self.assertEqual(parse_schedule(str(path)).children[0].status.value, '已完成')
            self.assertFalse(sync_project_schedule(path, {'workflow': DEFAULT_SOURCE}))
            with self.assertRaisesRegex(ValueError, '未闭合'):
                project_schedule('# 需求分析\n```python\n', DEFAULT_SOURCE)

    def test_new_and_existing_projects_use_their_policy(self):
        with TemporaryDirectory() as folder, patch('core.project.project_manager._init_claude_session'):
            project = create_project('demo', '', folder, '# 现有计划\n')
            self.assertEqual([s.title for s in project.root_step.children], ['现有计划'])
            save_config(project.local_path, AIProjectConfig(project_context={'workflow': CUSTOM}))
            loaded = load_project(project.local_path, initialize_ai=False)
            self.assertEqual([s.title for s in loaded.root_step.children], ['现有计划', '设计', '实现', '验证'])

    def test_upgrade_stock_project_once_and_keep_other_settings(self):
        with TemporaryDirectory() as folder:
            meta = Path(folder) / '.worknode'
            meta.mkdir()
            settings = meta / 'settings.yaml'
            before = '# 保留注释\nproject_context:\n  workflow: |-\n'
            tail = '  code_roots: ["."]\nother_field: 7  # 保留\n'
            settings.write_text(before + ''.join('    ' + line + '\n' for line in LEGACY.splitlines())
                                + tail, encoding='utf8')
            plan = meta / 'schedule.md'
            plan.write_bytes((LEGACY_NOTE + project_schedule('', LEGACY)).replace('\n', '\r\n').encode('utf-8-sig'))
            loaded = load_project(folder, initialize_ai=False)
            self.assertEqual([s.title for s in loaded.root_step.children], DEFAULT_STAGES)
            self.assertEqual(load_config(folder).project_context['workflow'], INITIAL_WORKFLOW)
            self.assertEqual(plan.read_bytes(), default_schedule().replace('\n', '\r\n').encode('utf-8-sig'))
            self.assertTrue(settings.read_text(encoding='utf8').startswith('# 保留注释\n'))
            self.assertTrue(settings.read_text(encoding='utf8').endswith(tail))
            with patch('core.project.workflow_policy.atomic_write') as write:
                load_project(folder, initialize_ai=False)
                write.assert_not_called()

    def test_five_stage_upgrade_keeps_specifications_and_edited_notes(self):
        with TemporaryDirectory() as folder:
            acceptance = {'text': '实际验收要求', 'file': 'acceptance.md'}
            save_config(folder, AIProjectConfig(project_spec='自定义规则', project_context={
                'workflow': FIVE_STAGE, 'acceptance': acceptance, 'ai_spec_file': 'rules.md'}))
            plan = Path(folder) / '.worknode/schedule.md'
            plan.write_text(project_schedule('', FIVE_STAGE), encoding='utf8')
            loaded = load_project(folder, initialize_ai=False)
            self.assertEqual([s.title for s in loaded.root_step.children], DEFAULT_STAGES)
            saved = load_config(folder)
            self.assertEqual(saved.project_context['workflow'], INITIAL_WORKFLOW)
            self.assertEqual(saved.project_spec, '自定义规则')
            self.assertEqual(saved.project_context['ai_spec_file'], 'rules.md')
            self.assertEqual(saved.project_context['acceptance'], acceptance)
            self.assertFalse(sync_project_schedule(plan, saved.project_context))

        note = '# 项目AI规格 [已完成]\n## 记录\n保留正文\n\n'
        result = project_schedule(note + '# 验收标准 [未开始]\n', INITIAL_WORKFLOW, previous=FIVE_STAGE)
        self.assertEqual(result, note + default_schedule())
        self.assertEqual(project_schedule(project_schedule('', FIVE_STAGE), INITIAL_WORKFLOW), default_schedule())

    def test_custom_stages_and_handwritten_notes_survive_upgrade(self):
        custom = LEGACY.replace('需求内容', '我的笔记')
        with TemporaryDirectory() as folder:
            save_config(folder, AIProjectConfig(project_context={'workflow': custom}))
            path = Path(folder) / '.worknode/schedule.md'
            original = project_schedule('', custom)
            path.write_bytes(original.encode())
            loaded = load_project(folder, initialize_ai=False)
            self.assertEqual(loaded.root_step.children[0].title, '我的笔记')
            self.assertEqual(loaded.root_step.children[-1].title, '开发流程')
            self.assertEqual(path.read_bytes(), original.encode())
            self.assertEqual(load_config(folder).project_context['workflow'], custom)
            original = LEGACY_NOTE + '手写记录\n\n' + project_schedule('', LEGACY) + '## 发布\n交付清单\n'
            path.write_bytes(original.encode())
            self.assertTrue(sync_project_schedule(path, {'workflow': LEGACY}))
            updated = path.read_text(encoding='utf8')
            self.assertTrue(updated.startswith(LEGACY_NOTE + '手写记录\n'))
            self.assertIn('# 开发流程 [未开始]\n## 发布\n交付清单\n', updated)
            self.assertNotIn('# 项目AI规格', updated)
            self.assertFalse(sync_project_schedule(path, {'workflow': LEGACY}))

    def test_old_notebook_does_not_keep_template_placeholders_after_switching_policy(self):
        template = LEGACY_NOTE + project_schedule('', LEGACY)
        self.assertEqual(project_schedule(template, CUSTOM), project_schedule('', CUSTOM))
        self.assertEqual(project_schedule(default_schedule(), CUSTOM), project_schedule('', CUSTOM))
        self.assertEqual(project_schedule(template, ''), '')
        self.assertEqual(project_schedule(LEGACY_NOTE, ''), '')
        manual = '# 我的笔记\n\n自定义内容\n\n'
        self.assertEqual(project_schedule(manual, ''), manual)

    def test_reorder_keeps_subtrees_and_uses_dependency_order(self):
        design = '# 设计 [已完成]\n旧设计\n## 确认\n```md\n# 实现\n```\n'
        check = '# 验证 [阻塞]\n> 暂停\n'
        original = '导言\n\n' + check + '\n' + design
        result = project_schedule(original, CUSTOM)
        self.assertEqual(result, '导言\n\n' + design + '\n# 实现 [未开始]\n\n' + check + '\n')
        self.assertEqual(project_schedule(result, CUSTOM), result)
        self.assertEqual(project_schedule(result, '', previous=CUSTOM), '导言\n\n' + design + '\n' + check + '\n')

    def test_missing_notebook_respects_saved_policy_or_free_notes(self):
        with TemporaryDirectory() as folder, patch('core.project.project_manager._init_claude_session'):
            for name, context in [('custom', {'workflow': CUSTOM}), ('empty', {})]:
                root = Path(folder) / name
                save_config(str(root), AIProjectConfig(project_context=context))
                project = create_project(name, '', folder, default_schedule().strip())
                expected = ['设计', '实现', '验证'] if context else []
                self.assertEqual([s.title for s in project.root_step.children], expected)
                Path(project.schedule_path).unlink()
                project = ensure_project(str(root), initialize_ai=False)
                self.assertEqual([s.title for s in project.root_step.children], expected)

    def test_shared_context_carries_workflow_for_each_provider_and_checks_revision(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            (root / '.worknode').mkdir()
            (root / '.worknode/schedule.md').write_text('', encoding='utf-8')
            for provider in ('claude', 'chatgpt', 'opencode'):
                config = bind_project_context(AIConfig(cwd=folder, provider=provider))
                context = project_instructions(config)
                self.assertNotIn('只执行本次授权的阶段', context)
                self.assertNotIn(DEFAULT_SOURCE, context)
            save_config(folder, AIProjectConfig(project_context={'workflow': CUSTOM}))
            with self.assertRaisesRegex(ValueError, '项目配置或需求/设计依据已变化'):
                verify_project_context(config)
            self.assertIn(CUSTOM, project_instructions(AIConfig(cwd=folder)))
            self.assertNotIn(DEFAULT_SOURCE, project_instructions(AIConfig(cwd=folder)))
            save_config(folder, AIProjectConfig(project_context={'workflow': CUSTOM.replace('-.->', '-->')}))
            with self.assertRaisesRegex(ValueError, '循环依赖'):
                bind_project_context(AIConfig(cwd=folder))
