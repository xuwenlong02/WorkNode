"""Policy flowchart, append-only task mapping and provider-neutral instructions."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from core.ai_module.ai_config import AIProjectConfig, save_config
from core.ai_module.config import AIConfig
from core.ai_module.project_context import bind_project_context, project_instructions, verify_project_context
from core.ai_module.project_workflow import DEFAULT_SOURCE
from core.md_plugins.flowchart_edit import canvas_document, update_canvas_source, validate_source
from core.project.project_manager import create_project, load_project
from core.project.schedule_parser import parse_schedule
from core.project.workflow_policy import project_schedule, sync_project_schedule

PHASES = ['需求分析', '开发设计', '代码实现', '测试验证', '验收交付']
CUSTOM = '''```flowchart { name: "定制流程" }
[] 设计: 核对方案
[] 实现: 修改代码
[] 验证: 回归测试
设计 --> 实现 --> 验证
验证 -.-> 实现
```'''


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
