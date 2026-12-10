"""Native AI composer and fence launch integration, without AI or WebEngine views."""
import json
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from ui.start_work import StartWorkPanel, PipelineRun  # Import before QApplication.
from ui.components.ai_assistant import AIAssistant
from ui.loop_controller import LoopController
from core.ai_module import ai_config
from core.md_plugins.loop import find_loops
from core.md_plugins.flowchart_ai import find_flowchart_by_name
from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QWidget


class ExecutionPopupTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        panel = self.panel = QWidget()
        panel._project = SimpleNamespace(local_path=str(self.root), session_id='')
        panel._workspace = None
        panel._main_window = SimpleNamespace(run_ai=Mock(return_value='run-1'))
        self.source = 'original document'
        panel.editor = SimpleNamespace(document_text=lambda: self.source,
                                       current_step=SimpleNamespace(title='step', level=1))
        panel.ai_output_signal = SimpleNamespace(emit=Mock())
        panel.ai_assistant = AIAssistant(panel)
        panel._skills_for_run = lambda *a: ['skill-a']
        panel._tools_for_run = lambda *a: ['Read']
        panel._active_curated = lambda: None
        panel._start_flow_run = Mock()
        panel._on_flow_run_requested = StartWorkPanel._on_flow_run_requested.__get__(panel)
        self.addCleanup(panel.close)
        self.addCleanup(lambda: panel.ai_assistant._ai_window and panel.ai_assistant._ai_window.close())

    def open_flow(self, name='flow'):
        self.panel._on_flow_run_requested(name, 'task')
        return self.panel.ai_assistant._ai_window

    def test_checkbox_defaults_scope_and_no_config_write(self):
        w = self.open_flow()
        self.assertFalse(w.codegraph_cb.isChecked())
        w.set_codegraph_default(False, 'first')
        w.codegraph_cb.setChecked(True)
        w.set_codegraph_default(False, 'first')
        self.assertTrue(w.get_run_options()['enable_code_analysis'])
        w.set_codegraph_default(False, 'second')
        self.assertFalse(w.codegraph_cb.isChecked())
        w.set_codegraph_default(True, 'second')
        self.assertTrue(w.codegraph_cb.isChecked())
        w.codegraph_cb.setChecked(False)
        w.set_codegraph_default(True, 'second')
        self.assertFalse(w.codegraph_cb.isChecked())
        self.assertFalse((self.root / '.worknode/settings.yaml').exists())

    def test_fence_waits_for_send_allows_empty_input_and_restores_draft(self):
        ai = self.panel.ai_assistant
        normal = Mock()
        ai.ai_run_requested.connect(normal)
        ai.trigger()
        ai._ai_window.set_text('unfinished normal request')
        w = self.open_flow()
        self.assertTrue(w.isVisible())
        self.assertIn('flow', w.subtitle.text())
        self.assertFalse(w.use_task_cb.isEnabled())
        self.assertFalse(self.panel._start_flow_run.called)
        self.assertFalse((self.root / '.worknode').exists())
        w.codegraph_cb.setChecked(True)
        w.exec_btn.click()
        self.panel._start_flow_run.assert_called_once()
        name, task, text, permission, options = self.panel._start_flow_run.call_args.args
        self.assertEqual((name, task, text, permission), ('flow', 'task', '', 'acceptEdits'))
        self.assertTrue(options['enable_code_analysis'])
        self.assertEqual(options['skills'], ['skill-a'])
        self.assertEqual(options['tools'], ['Read'])
        self.assertFalse(w.isVisible())
        self.assertFalse(normal.called)
        self.assertIsNone(ai._execution_callback)
        self.assertTrue(w.use_task_cb.isEnabled())
        self.assertEqual(w.get_text(), 'unfinished normal request')

    def test_cancel_and_replacement_do_not_leave_a_hidden_fence_request(self):
        ai = self.panel.ai_assistant
        for cancel in (lambda w: w.close_btn.click(), lambda w: w.close(),
                       lambda w: QTest.keyClick(w.ai_prompt, Qt.Key.Key_Escape)):
            w = self.open_flow()
            cancel(w)
            self.assertFalse(self.panel._start_flow_run.called)
            self.assertIsNone(ai._execution_callback)
        self.open_flow('first')
        w = self.open_flow('second')
        w.set_text('additional requirements')
        w.exec_btn.click()
        self.assertEqual(self.panel._start_flow_run.call_args.args[:3],
                         ('second', 'task', 'additional requirements'))
        normal = Mock()
        ai.ai_run_requested.connect(normal)
        ai.trigger()
        w.set_text('normal request')
        w.exec_btn.click()
        normal.assert_called_once_with('normal request', 'acceptEdits')
        self.panel._start_flow_run.assert_called_once()

    def test_changed_project_step_or_source_cannot_launch_old_target(self):
        for mutate in (lambda: setattr(self.panel, '_project', SimpleNamespace(local_path=str(self.root))),
                       lambda: setattr(self.panel.editor.current_step, 'title', 'other step'),
                       lambda: setattr(self, 'source', 'changed document')):
            w = self.open_flow()
            mutate()
            w.exec_btn.click()
            self.assertFalse(self.panel._start_flow_run.called)
        self.assertEqual(self.panel.ai_output_signal.emit.call_count, 3)

    def test_other_flow_status_writeback_does_not_cancel_pending_request(self):
        self.source = ('```flowchart {name: flow}\n[] A: inspect\n```\n'
                       '```flowref {name: flow}\nprivate requirements\n```\n'
                       '```flow_status flow\n- [] A\n```')
        self.panel._on_flow_run_requested('flow', '')
        self.source = self.source.replace('- [] A', '- [▶] A')
        self.panel.ai_assistant._ai_window.exec_btn.click()
        self.panel._start_flow_run.assert_called_once()
        self.panel._start_flow_run.reset_mock()
        self.panel._on_flow_run_requested('flow', '')
        self.source = self.source.replace('private requirements', 'new requirements')
        self.panel.ai_assistant._ai_window.exec_btn.click()
        self.assertFalse(self.panel._start_flow_run.called)

    def test_restart_waits_for_send_and_cancel_does_not_reset_progress(self):
        self.panel._on_flow_run_requested('flow', 'task', restart=True)
        w = self.panel.ai_assistant._ai_window
        self.assertIn('重新执行', w.subtitle.text())
        self.assertFalse(self.panel._start_flow_run.called)
        self.assertFalse((self.root / '.worknode').exists())
        w.close()
        self.assertFalse(self.panel._start_flow_run.called)
        self.panel._on_flow_run_requested('flow', 'task', restart=True)
        self.panel.ai_assistant._ai_window.exec_btn.click()
        self.panel._start_flow_run.assert_called_once()
        self.assertEqual(self.panel._start_flow_run.call_args.args[:2], ('flow', 'task'))
        self.assertEqual(self.panel._start_flow_run.call_args.kwargs, {'restart': True})

    def test_dispatch_and_prompt_follow_same_per_run_toggle(self):
        panel = self.panel
        panel._temp_tools = None
        panel._build_extra_args = dict
        panel._effective_add_dirs = lambda cfg: []
        panel._consume_pending_answers = lambda *a, **kw: None
        cfg = ai_config.default_config()
        cfg.mcp_servers = [dict(name='other', command='other'), dict(name='codegraph-mcp', command='old')]
        cfg.mcp_prompts = {'codegraph-mcp': 'Custom graph policy.'}
        for saved in (False, True):
            if saved:
                cfg.enable_code_analysis = True
                ai_config.save_config(str(self.root), cfg)
            before = {p: p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
            for enabled in (True, False):
                options = {'enable_code_analysis': enabled}
                panel._ai_cfg = ai_config.load_config(str(self.root))
                notes = dict(StartWorkPanel._mcp_prompt_notes(panel, options))
                self.assertEqual('代码知识图谱' in notes, enabled)
                StartWorkPanel._dispatch_ai_run(panel, 'prompt', 'system', 'scope', {},
                    manage_running=False, session_sink=lambda sid: None, run_options_override=options)
                sent = panel._main_window.run_ai.call_args.kwargs
                self.assertIs(sent['enable_code_analysis'], enabled)
                self.assertEqual(any(s['name'] == 'codegraph-mcp' for s in sent['mcp_servers']), enabled)
                if saved:
                    self.assertIn('other', [s['name'] for s in sent['mcp_servers']])
            self.assertEqual(before, {p: p.read_bytes() for p in self.root.rglob('*') if p.is_file()})

    def test_pipeline_nodes_use_confirmed_options_and_supplement(self):
        panel = self.panel
        chart = find_flowchart_by_name('```flowchart {name: flow}\n[] A: inspect\n```', 'flow')
        plan = SimpleNamespace(id='A', node=None, order=1)
        pr = PipelineRun('pid', chart, 'flow', '', ('flow', '', ''), user_input='frozen goal',
                         permission_mode='plan', run_options={'model': 'frozen-model', 'enable_code_analysis': True})
        pr.runner = SimpleNamespace(plans=[plan])
        panel._pipeline_goal_text = lambda p: ''
        panel._pipeline_step_scope = lambda p: ''
        with patch('ui.start_work.render_pipeline_for_node', return_value='rendered') as render:
            StartWorkPanel._pipeline_compose(panel, pr, plan)
        self.assertEqual(render.call_args.kwargs['goal'], 'frozen goal')
        panel._pipeline_log = lambda *a: None
        panel._pipeline_node_result = lambda *a: None
        panel._pipeline_session_started = lambda *a: None
        panel._dispatch_ai_run = Mock()
        StartWorkPanel._pipeline_launch(panel, pr, plan, 'prompt', Mock())
        kw = panel._dispatch_ai_run.call_args.kwargs
        self.assertEqual(kw['permission_mode'], 'plan')
        self.assertEqual(kw['run_options_override'], pr.run_options)

    def test_loop_confirmation_freezes_options_across_nodes(self):
        self.source = ('````loop {name: batch}\n## 容器\n- repo-a\n## 提示词\nkeep API\n'
                       '## 执行\n```flowchart {name: check}\n[] A: inspect\n[] B: verify\nA --> B\n```\n````')
        key = find_loops(self.source)[0].key
        panel = self.panel
        panel._build_system_prompt = lambda *a, **kw: str(kw['run_options']['enable_code_analysis'])
        panel._dispatch_ai_run = Mock(return_value='run-id')
        controller = LoopController(panel)
        queue = []
        def drain():
            while queue:
                queue.pop(0)()
        def finish():
            kw = panel._dispatch_ai_run.call_args.kwargs
            kw['on_result']('```loop_result\n' + json.dumps(dict(status='completed', summary='done',
                remaining=[], checks=[dict(requirement='task', status='passed', evidence='verified')])) + '\n```')
            kw['on_finished'](0, '')
            drain()
        with patch('ui.loop_runner.QTimer.singleShot', side_effect=lambda delay, call: queue.append(call)), \
             patch.object(controller, 'show_status'):
            controller.action(key, 'run')
            w = panel.ai_assistant._ai_window
            self.assertTrue(w.isVisible())
            self.assertFalse(panel._dispatch_ai_run.called)
            self.assertFalse((self.root / '.worknode/loop_runs').exists())
            w.close_btn.click()
            self.assertFalse(controller.active)
            controller.action(key, 'run')
            w.codegraph_cb.setChecked(True)
            w.set_text('run tests')
            w.exec_btn.click()
            drain()
            self.assertEqual(panel._dispatch_ai_run.call_count, 1)
            self.assertIn('run tests', panel._dispatch_ai_run.call_args.args[0])
            self.assertIn('True', panel._dispatch_ai_run.call_args.args[1])
            w.codegraph_cb.setChecked(False)
            finish()
            self.assertEqual(panel._dispatch_ai_run.call_count, 2)
            self.assertTrue(panel._dispatch_ai_run.call_args.kwargs['run_options_override']['enable_code_analysis'])
            # Re-running one active item has its own confirmed settings. The
            # current node keeps its options until it exits; restart uses new ones.
            controller.action(key, 'retry:0')
            w.set_text('retry without graph')
            w.exec_btn.click()
            self.assertEqual(panel._dispatch_ai_run.call_count, 2)
            finish()
            self.assertEqual(panel._dispatch_ai_run.call_count, 3)
            self.assertFalse(panel._dispatch_ai_run.call_args.kwargs['run_options_override']['enable_code_analysis'])
            self.assertIn('retry without graph', panel._dispatch_ai_run.call_args.args[0])
            w.codegraph_cb.setChecked(True)
            finish()
            self.assertEqual(panel._dispatch_ai_run.call_count, 4)
            self.assertFalse(panel._dispatch_ai_run.call_args.kwargs['run_options_override']['enable_code_analysis'])
            finish()
            self.assertFalse(controller.active)


if __name__ == '__main__':
    unittest.main()
