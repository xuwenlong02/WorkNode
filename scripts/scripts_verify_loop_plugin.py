"""Loop parsing, bounded scheduling, host dispatch and persistence; no paid AI/WebEngine."""
import json
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from ui.start_work import StartWorkPanel  # Import WebEngine-dependent modules before QApplication.
from PyQt6.QtWidgets import QApplication, QWidget, QLineEdit, QPlainTextEdit, QComboBox
from core.md_plugins.loop import parse_loop, find_loops, execution_steps, substitute
from core.md_plugins import PluginContext, render_markdown
from core.md_plugins.templates import template_for
from core.md_plugins.scenarios import scenarios_for
from ui.loop_runner import LoopRunner
from ui.loop_controller import LoopController
from ui.components.plugin_insert_dialog import build_fence, PluginInsertDialog

app = QApplication.instance() or QApplication([])


def accepted(text):
    return text + '\n```loop_result\n' + json.dumps(dict(status='completed', summary=text, remaining=[],
        checks=[dict(requirement='测试任务', status='passed', evidence=text)]), ensure_ascii=False) + '\n```'


def body(items=('repo-a', 'repo-b'), execution='检查 {{item}} 并测试'):
    return '## 容器\n' + '\n'.join('- ' + item for item in items) + '\n## 提示词\n保持兼容性\n## 执行\n' + execution


class Pump:
    def __init__(self):
        self.queue = []
    def later(self, delay, call):
        self.queue.append(call)
    def drain(self):
        for _ in range(2000):
            if not self.queue:
                return
            self.queue.pop(0)()
        raise AssertionError('scheduler failed to settle')


class SyntaxTests(unittest.TestCase):
    def test_order_defaults_and_clamp(self):
        for kind, expected in [('queue', ('a', 'b')), ('list', ('a', 'b')), ('stack', ('b', 'a'))]:
            spec = parse_loop(body(('a', 'b')), {'name': 'loop', 'container': kind, 'concurrency': '50'})
            self.assertEqual(spec.ordered_items, expected)
            self.assertEqual(spec.concurrency, 10)
        self.assertEqual(parse_loop(body(), {'name': 'x'}).concurrency, 1)

    def test_invalid_values_and_empty_container(self):
        for arguments in ({}, {'name': 'x', 'concurrency': '0'}, {'name': 'x', 'concurrency': '-1'},
                          {'name': 'x', 'concurrency': '1.5'}, {'name': 'x', 'container': 'set'},
                          {'name': 'x', 'executor': 'skill'}, {'name': 'x', 'other': 'value'}):
            with self.assertRaises(ValueError):
                parse_loop(body(), arguments)
        with self.assertRaises(ValueError):
            parse_loop(body(()), {'name': 'x'})

    def test_nested_code_sections_and_literal_placeholders(self):
        execution = '```python\n## 提示词\nx = "# // { ` }"\n```'
        spec = parse_loop(body(('E:/repo [a] {b} # //',), execution), {'name': '特殊字符'})
        self.assertEqual(spec.execution, execution)
        self.assertEqual(substitute('{{item}} {{index}}/{{total}}', 'repo-{{index}}', 1, 15), 'repo-{{index}} 1/15')

    def test_fence_discovery_and_render_errors(self):
        raw = template_for('loop').fence
        spec = find_loops(raw)[0]
        self.assertEqual(find_loops('`````tasklist { name: "Tasks" }\n- [ ] test\n' + raw + '\n`````')[0], spec)
        self.assertEqual(find_loops('`````python\n' + raw + '\n`````'), [])
        self.assertEqual(find_loops('~~~python\n' + raw + '\n~~~'), [])
        self.assertIn('loop-block', render_markdown(raw, PluginContext()))
        self.assertIn('plugin-syntax-error', render_markdown('```loop old-name\ntext\n```', PluginContext()))
        self.assertTrue(scenarios_for('loop'))

    def test_flowchart_plan_cycle_and_reuse(self):
        chart = '```flowchart { name: "检查" }\n[✓] inspect: 检查\n[] test: 测试\ninspect --> test\n```'
        spec = parse_loop(body(execution=''), {'name': 'x', 'executor': 'flowchart', 'target': '检查'})
        steps = execution_steps(spec, chart)
        self.assertEqual([s[0] for s in steps], ['inspect', 'test'])  # Template status never skips a repository.
        with self.assertRaises(ValueError):
            execution_steps(spec, chart.replace('inspect --> test', 'inspect --> test\ntest --> inspect'))
        with self.assertRaises(ValueError):
            execution_steps(spec, chart + '\n' + chart)
        inline = parse_loop(body(execution=chart), {'name': 'x', 'executor': 'flowchart'})
        # Execution-body composition prefixes IDs to distinguish repeated plugins.
        self.assertEqual(execution_steps(inline, ''), [('1. ' + n, b) for n, b in steps])

    def test_guided_form_roundtrip_and_choices(self):
        values = {'name': '仓库分析', 'container': 'stack', 'concurrency': '3', 'executor': 'task',
                  'items': 'a\nb\nc', 'prompt': '{{item}} 要求', 'execution': '```text\n## 执行\n```'}
        raw, _ = build_fence('loop', values)
        spec = find_loops(raw)[0]
        self.assertEqual(spec.ordered_items, ('c', 'b', 'a'))
        self.assertEqual(spec.concurrency, 3)
        dialog = PluginInsertDialog(plugin_name='loop', preview_factory=QWidget)
        from ui.widgets.line_items_editor import LineItemsEditor
        for widget in dialog.form_host.findChildren((QLineEdit, QPlainTextEdit, QComboBox, LineItemsEditor)):
            key = widget.property('wb_field_key')
            if key in values:
                if isinstance(widget, QComboBox): widget.setCurrentText(values[key])
                elif isinstance(widget, (QPlainTextEdit, LineItemsEditor)): widget.setPlainText(values[key])
                else: widget.setText(values[key])
        self.assertEqual(dialog.collect_values()['container'], 'stack')
        self.assertTrue(dialog.insert_btn.isEnabled())
        self.assertTrue(dialog.form_scroll.widgetResizable())
        dialog.close()


class RunnerTests(unittest.TestCase):
    def setUp(self):
        self.pump = Pump()
        self.patch = patch('ui.loop_runner.QTimer.singleShot', self.pump.later)
        self.patch.start()
        self.addCleanup(self.patch.stop)
        self.calls, self.finished, self.cancelled = [], [], []

    def runner(self, spec, steps):
        def launch(row, node, prompt, received, completed):
            self.calls.append((row['index'], node, prompt, received, completed))
            return f'run-{len(self.calls)}'
        return LoopRunner(spec, steps, launch=launch, changed=lambda: None,
                          finished=lambda: self.finished.append(True), cancel=self.cancelled.append)

    def test_fifteen_items_concurrency_and_node_order(self):
        spec = parse_loop(body(tuple(f'repo-{i}' for i in range(15))), {'name': 'x', 'concurrency': 3})
        runner = self.runner(spec, [('A', '检查'), ('B', '测试')])
        runner.start(); self.pump.drain()
        self.assertEqual(len(self.calls), 3)
        processed = 0
        while runner.active:
            self.assertLessEqual(len(runner.busy), 3)
            index, node, prompt, result, done = self.calls[processed]
            if node == 'B':
                self.assertIn('最近工作结论', prompt)
                self.assertEqual(prompt.count('```loop_result'), 1)
            result(accepted(f'item {index} node {node} verified'))
            done(0, '')
            done(0, '')  # Duplicate completion must not advance another node.
            processed += 1
            self.pump.drain()
        self.assertEqual(len(self.calls), 30)
        self.assertEqual(len(self.finished), 1)
        self.assertTrue(all(row['status'] == 'ai_done' and row['step'] == 2 for row in runner.rows))
        self.assertEqual(len({(call[0], call[1]) for call in self.calls}), 30)

    def test_failure_and_empty_result_continue_others(self):
        runner = self.runner(parse_loop(body(('a', 'b', 'c')), {'name': 'x'}), [('A', 'inspect')])
        runner.start(); self.pump.drain()
        self.calls[0][4](1, 'failed'); self.pump.drain()
        self.calls[1][4](0, ''); self.pump.drain()
        self.calls[2][3](accepted('verified')); self.calls[2][4](0, ''); self.pump.drain()
        self.assertEqual([r['status'] for r in runner.rows], ['failed', 'failed', 'ai_done'])

    def test_stop_cancels_active_and_never_launches_pending(self):
        runner = self.runner(parse_loop(body(('a', 'b', 'c')), {'name': 'x', 'concurrency': 2}), [('A', 'inspect')])
        runner.start(); self.pump.drain()
        runner.stop()
        for call in self.calls:
            call[3]('late result'); call[4](0, '')
        self.pump.drain()
        self.assertEqual(len(self.calls), 2)
        self.assertEqual(len(self.cancelled), 2)
        self.assertEqual(len(self.finished), 1)
        self.assertTrue(all(r['status'] == 'cancelled' for r in runner.rows))

    def test_stop_between_nodes_and_stack_launch_order(self):
        runner = self.runner(parse_loop(body(('a', 'b', 'c')), {'name': 'x', 'container': 'stack'}), [('A', 'inspect'), ('B', 'test')])
        runner.start(); self.pump.drain()
        self.assertIn('处理对象：c', self.calls[0][2])
        self.calls[0][3](accepted('first node verified'))
        self.calls[0][4](0, '')
        runner.stop()  # The next node is queued, but has not launched yet.
        self.pump.drain()
        self.assertEqual(len(self.calls), 1)
        self.assertEqual(runner.rows[0]['step'], 1)
        self.assertTrue(all(r['status'] == 'cancelled' for r in runner.rows))


class HostTests(unittest.TestCase):
    def test_first_prompt_without_previous_ai_run(self):
        from core.ai_module.ai_config import AIProjectConfig, save_config
        with tempfile.TemporaryDirectory() as directory:
            save_config(directory, AIProjectConfig(project_spec='首次加载约束', enable_code_analysis=False))
            panel = SimpleNamespace(_project=SimpleNamespace(local_path=directory, name='test', url=''))
            panel._mcp_prompt_notes = StartWorkPanel._mcp_prompt_notes.__get__(panel)
            self.assertFalse(hasattr(panel, '_ai_cfg'))
            prompt = StartWorkPanel._build_system_prompt(panel, {}, use_task=False, use_task_list=False)
            self.assertIn('首次加载约束', prompt)
            self.assertFalse(panel._ai_cfg.enable_code_analysis)

    def test_skill_executor_and_failed_save_launch_nothing(self):
        with tempfile.TemporaryDirectory() as directory:
            raw = '````loop { name: "技能测试", executor: "skill", target: "code-review" }\n' + body(('repo-name',), '') + '\n````'
            spec = find_loops(raw)[0]
            raw = ('# project\n## own_task\ncurrent_task_shared\n' + raw
                   + '\n```flowref {name: sibling}\nsibling_plugin_private\n```\n'
                   '## other_task\nother_task_secret\n')
            panel = QWidget()
            panel._project = SimpleNamespace(local_path=directory)
            panel._workspace = SimpleNamespace(key='workspace')
            panel._main_window = object()
            panel.editor = SimpleNamespace(document_text=lambda: raw)
            panel._build_system_prompt = lambda *a, **kw: 'constraints'
            panel.ai_assistant = SimpleNamespace(add_run=lambda *a, **k: None, remove_run=lambda *a, **k: None)
            panel.ai_output_signal = SimpleNamespace(emit=lambda t: None)
            calls = []
            def dispatch(*args, **kwargs):
                self.assertIn('current_task_shared', args[0])
                self.assertNotIn('sibling_plugin_private', args[0])
                self.assertNotIn('other_task_secret', args[0])
                calls.append(kwargs)
                return 'run-id'
            panel._dispatch_ai_run = dispatch
            controller = LoopController(panel)
            pump = Pump()
            with patch('ui.loop_runner.QTimer.singleShot', pump.later), patch.object(controller, 'show_status'), patch('core.ai_module.ai_config.ensure_skills_registered'), patch('core.ai_module.skills.get_skill_registry', return_value=SimpleNamespace(get=lambda name: object())):
                controller.action(spec.key, 'run', execution=('', 'acceptEdits', {})); pump.drain()
                self.assertEqual(calls[0]['skills_override'], ['code-review'])
                calls[0]['on_result'](accepted('review done')); calls[0]['on_finished'](0, ''); pump.drain()
                with patch('pathlib.Path.write_text', side_effect=OSError('disk full')):
                    controller.action(spec.key, 'run', execution=('', 'acceptEdits', {})); pump.drain()
                self.assertEqual(len(calls), 1)
                self.assertFalse(controller.active)
            panel.close()

    def test_global_flowchart_isolated_sessions_cwd_and_results(self):
        from core.ai_module.ai_config import AIProjectConfig, save_config
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ('repo-a', 'repo-b'): (root / name).mkdir()
            chart = '```flowchart { name: "检查" }\n[] A: 检查\n[] B: 测试\nA --> B\n```'
            save_config(directory, AIProjectConfig(predefined_tasks=chart, project_spec='首次循环必须携带的项目约束'))
            raw = '````loop { name: "批量", executor: "flowchart", target: "检查", concurrency: 2 }\n' + body(execution='') + '\n````'
            spec = find_loops(raw)[0]
            panel = QWidget()
            panel._project = SimpleNamespace(local_path=directory, session_id='untouched-mainline', name='首次循环', url='')
            panel._workspace = SimpleNamespace(key='workspace')
            panel._main_window = object()
            panel.editor = SimpleNamespace(document_text=lambda: raw)
            # Exercise production prompt building, including first-use config.
            panel._build_system_prompt = StartWorkPanel._build_system_prompt.__get__(panel)
            panel._mcp_prompt_notes = StartWorkPanel._mcp_prompt_notes.__get__(panel)
            tokens, calls = set(), []
            # add_run 现在带 scope / stop 关键字参数：假件只认登记号
            panel.ai_assistant = SimpleNamespace(add_run=lambda t, **k: tokens.add(t), remove_run=lambda t, **k: tokens.discard(t))
            panel.ai_output_signal = SimpleNamespace(emit=lambda text: None)
            def dispatch(*args, **kwargs):
                self.assertIn('首次循环必须携带的项目约束', args[1])
                calls.append(kwargs)
                kwargs['session_sink'](kwargs['session_resume_id'] or f'session-{len(calls)}')
                return f'run-{len(calls)}'
            panel._dispatch_ai_run = dispatch
            controller = LoopController(panel)
            pump = Pump()
            with patch('ui.loop_runner.QTimer.singleShot', pump.later), patch.object(controller, 'show_status'):
                controller.action(spec.key, 'run', execution=('', 'acceptEdits', {})); pump.drain()
                self.assertEqual(len(calls), 2)
                self.assertEqual({Path(c['cwd_override']).name for c in calls}, {'repo-a', 'repo-b'})
                self.assertEqual([c['session_resume_id'] for c in calls], ['', ''])
                for call in list(calls):
                    call['on_result'](accepted('verified A')); call['on_finished'](0, '')
                pump.drain()
                self.assertEqual([c['session_resume_id'] for c in calls[2:]], ['session-1', 'session-2'])
                for call in calls[2:]:
                    call['on_result'](accepted('verified B')); call['on_finished'](0, '')
                pump.drain()
            self.assertFalse(controller.active)
            self.assertFalse(tokens)
            self.assertEqual(panel._project.session_id, 'untouched-mainline')
            saved = list(root.glob('.worknode/loop_runs/*/*.json'))
            self.assertEqual(len(saved), 1)
            data = json.loads(saved[0].read_text(encoding='utf-8'))
            self.assertEqual([r['status'] for r in data['rows']], ['ai_done', 'ai_done'])
            self.assertEqual(data['rows'][0]['results'][1]['result'], accepted('verified B'))
            controller.show_status(root, spec.key)
            controller.dialogs[-1].close()
            panel.close()


if __name__ == '__main__':
    unittest.main()
