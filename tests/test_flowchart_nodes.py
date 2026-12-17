"""Typed nodes must behave identically in the editor, project policy and loop plan."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from core.ai_module.ai_config import load_config
from core.execution.resources import ResourcePool
from core.md_plugins.flowchart_ai import render_pipeline_for_node
from core.md_plugins.flowchart_edit import canvas_document, new_flowchart_source, read_chart, update_canvas_source
from core.md_plugins.loop import execution_plan, LoopSpec
from core.md_plugins.node_execution import node_execution
from core.project.predefined_tasks import project_definitions
from core.project.project_manager import create_project
from core.project.workflow_policy import INITIAL_SPECS, INITIAL_WORKFLOW
from tests.pipeline_completion_stub import accepted_pipeline_result
from ui.pipeline_runner import PipelineRunner, RUNNING, HALTED, DONE
from ui.plugin_command import completion_result


RESOURCE = '<!-- worknode:resources [{"name":"phone"}] -->\n'
USER = '<!-- worknode:node user -->\n确认安装成功'


def script(terminal):
    return f'<!-- worknode:node script {terminal} -->\n~~~text\necho hello\n# A --> B\n~~~'


def source(*bodies):
    raw = new_flowchart_source()
    graph = canvas_document(raw)
    graph['nodes'] = graph['nodes'][:len(bodies)]
    graph['edges'] = graph['edges'][:len(bodies)-1]
    for node, body in zip(graph['nodes'], bodies):
        node['data']['body'] = RESOURCE + body
    return update_canvas_source(raw, graph)


class NodeExecutionTests(unittest.TestCase):
    def test_lossless_nodes_compile_without_submitting_scripts_or_resource_metadata_to_ai(self):
        for terminal in ('powershell', 'wsl', 'gitbash'):
            raw = source('整理资料', script(terminal), USER)
            self.assertEqual(update_canvas_source(raw, canvas_document(raw)), raw)
            graph = read_chart(raw)
            prompt = render_pipeline_for_node(graph, graph.nodes[0])
            self.assertNotIn('worknode:', prompt)
            self.assertNotIn('echo hello', prompt)
            spec = LoopSpec('test', 'queue', 2, ('a', 'b'), 'goal', 'task', '', raw)
            plan = execution_plan(spec, raw)
            self.assertEqual(len(plan['resources']), 3)
            self.assertEqual([body for _, body in plan['steps']], ['整理资料', 'echo hello\n# A --> B', '确认安装成功'])
            self.assertEqual(list(plan['executors'].values()),
                             [dict(kind='local', terminal=terminal, script=True), dict(kind='user')])
            self.assertEqual(len(plan['edges']), 2)

    def test_invalid_terminal_missing_instruction_and_damaged_script_are_rejected(self):
        for body in (script('unknown'), USER.splitlines()[0], '<!-- worknode:node script wsl -->\nhello'):
            with self.assertRaises(ValueError):
                source(body)

    def test_new_project_has_editable_specs_and_a_runnable_forward_graph(self):
        with tempfile.TemporaryDirectory() as folder, patch('core.project.project_manager._init_claude_session'):
            project = create_project('sample', '', folder, '')
            config = load_config(project.local_path)
            self.assertEqual(config.project_context['workflow'], INITIAL_WORKFLOW)
            self.assertEqual(config.project_context_defaults, INITIAL_SPECS)
            self.assertEqual(config.project_spec, INITIAL_SPECS['project_spec'])
            self.assertEqual(config.project_context['code_roots'], ['.'])
            raw = project_definitions(project.local_path)['flowchart', '项目流程']
            self.assertNotIn('-.->', raw)
            self.assertIn('-.->', config.project_context['workflow'])
            titles = [n.id for n in read_chart(raw).nodes]
            self.assertEqual(titles, ['需求分析', '开发设计', '测试验证', '交付'])
            self.assertEqual(config.project_context['acceptance']['text'], INITIAL_SPECS['acceptance'])
            self.assertEqual([s.title for s in project.root_step.children], titles)

    def test_child_keeps_its_own_default_cwd_and_explicit_parent_references(self):
        from core.project.config_inheritance import inherited_project_context
        from core.project.workflow_policy import working_directory
        with tempfile.TemporaryDirectory() as folder:
            parent = Path(folder)
            child = parent / 'child'
            child.mkdir()
            (parent / 'src').mkdir()
            context = inherited_project_context({'code_roots':['.', 'src'], 'ai_spec_file':'spec.md'}, parent)
            self.assertEqual(working_directory(child, context), str(child))
            self.assertEqual(context['code_roots'][1], str(parent / 'src'))
            self.assertEqual(context['ai_spec_file'], str(parent / 'spec.md'))
            source = inherited_project_context({'code_roots':['src']}, parent)
            self.assertEqual(working_directory(child, source), str(parent / 'src'))

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.pool = ResourcePool(Path(temporary.name))
        self.pending, self.calls, self.writes = [], [], []
        timer = patch('ui.pipeline_runner.QTimer.singleShot', side_effect=lambda ms, cb: self.pending.append(cb))
        timer.start()
        self.addCleanup(timer.stop)

    def run_one(self, raw, **kwargs):
        runner = PipelineRunner(read_chart(raw), pool=self.pool, compose=lambda plan:'AI only',
            launch=lambda plan, prompt, done:self.calls.append((plan.execution.kind, prompt, done)),
            write_back=lambda node,status:self.writes.append(status) or True,
            read_fingerprint=lambda:'same', **kwargs)
        runner.start()
        self.pending.pop(0)()
        return runner

    def test_serial_and_loop_pool_contend_and_every_executor_releases(self):
        lease, _ = self.pool.try_acquire([{'name':'phone'}], 'a loop')
        runner = self.run_one(source('AI task', script('wsl'), USER))
        self.assertEqual(runner.phase, RUNNING)
        self.assertEqual(self.calls, [])
        self.assertEqual(self.writes, [])
        self.pool.release(lease)
        for expected in ('ai', 'script', 'user'):
            self.pending.pop(0)()
            kind, prompt, done = self.calls[-1]
            self.assertEqual(kind, expected)
            self.assertIsNone(self.pool.try_acquire([{'name':'phone'}])[0])
            if kind == 'ai':
                done(0, '', accepted_pipeline_result(prompt))
            else:
                self.assertNotIn('pipeline_result', prompt)
                done(0, '', completion_result('ok','ok','check','verified'))
            self.assertFalse(self.pool.held)
        self.assertEqual(runner.phase, DONE)
        self.assertEqual(self.writes[-1], 'done')

    def test_manual_cancel_or_nonzero_exit_halts_before_dependent_node(self):
        for body in (USER, script('powershell')):
            runner = self.run_one(source(body,'after'))
            self.calls[-1][2](1, 'not confirmed')
            self.assertEqual(runner.phase, HALTED)
            self.assertFalse(self.pending)
            self.assertFalse(self.pool.held)

    def test_failed_ai_prerequisite_does_not_launch_its_script(self):
        runner = self.run_one(source('AI task', script('wsl')))
        self.calls[0][2](1, 'failed')
        self.pending.pop(0)()
        self.assertEqual(runner.phase, HALTED)
        self.assertEqual(len(self.calls), 1)
        self.assertFalse(self.pool.held)

    def test_invalid_setup_releases_resource_and_stops(self):
        runner = self.run_one(source('AI task'), check_prompt=lambda prompt:(False, 'too long'))
        self.assertEqual(runner.phase, HALTED)
        self.assertFalse(self.calls)
        self.assertFalse(self.pool.held)

    def test_stop_retains_permit_until_actual_process_exit(self):
        stop = Mock()
        runner = self.run_one(source(script('gitbash')), cancel_node=stop)
        runner.notify_stop()
        stop.assert_called_once()
        self.assertTrue(self.pool.held)
        self.calls[-1][2](0)
        self.assertFalse(self.pool.held)
        self.assertEqual(runner.phase, HALTED)

    def test_metadata_alone_never_selects_a_local_shell(self):
        self.assertEqual(node_execution(RESOURCE + 'echo hello').kind, 'ai')
