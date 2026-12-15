"""Checkpoint validation, restart recovery and repository-specific diagrams; no AI calls."""
import json
import os
from pathlib import Path
import sys
import tempfile
from copy import deepcopy
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from scripts_verify_loop_plugin import Pump, body, app, accepted
from PyQt6.QtWidgets import QWidget, QTableWidget
from core.md_plugins.loop import parse_loop, execution_plan, find_loops
from core.md_plugins.loop_state import plan_fingerprint, restore_rows, node_states
from ui.loop_runner import LoopRunner
from ui.loop_controller import LoopController
from ui.components.loop_graph import LoopGraphView


class CheckpointTests(unittest.TestCase):
    def setUp(self):
        self.spec = parse_loop(body(), {'name': 'x'})
        self.plan = {'steps': [('A', 'inspect'), ('B', 'fix'), ('C', 'verify')], 'edges': [('A', 'B'), ('B', 'C')]}
        self.rows = [dict(item=item, index=i, step=step, results=[{'node': n, 'result': accepted(n + ' verified')} for n, _ in self.plan['steps'][:step]],
                          session_id=f'session-{i}', status=status, in_flight=status == 'running', run_id='old-client')
                     for i, (item, step, status) in enumerate([('repo-a', 3, 'ai_done'), ('repo-b', 1, 'running')], 1)]
        self.data = dict(version=2, fingerprint=plan_fingerprint(self.spec, self.plan), plan=self.plan,
                         definition=self.spec.__dict__, rows=self.rows)

    def test_completed_skip_partial_keeps_session_and_evidence(self):
        restored = restore_rows(self.data, self.spec, self.plan, self.data['fingerprint'])
        self.assertEqual([r['status'] for r in restored], ['ai_done', 'pending'])
        self.assertEqual(restored[1]['step'], 1)
        self.assertEqual(restored[1]['session_id'], 'session-2')
        self.assertTrue(restored[1]['recheck'])
        self.assertEqual(restored[1]['results'][0]['result'], accepted('A verified'))
        self.assertEqual(self.data['rows'][1]['status'], 'running')
        self.assertEqual(restored[1]['run_id'], '')

    def test_body_topology_changes_reset_affected_nodes_and_reordering_keeps_item_progress(self):
        for kind in ('body', 'edges'):
            plan = deepcopy(self.plan)
            if kind == 'body': plan['steps'][0] = ('A', 'different implementation')
            if kind == 'edges': plan['edges'] = [('A', 'C'), ('B', 'C')]
            rows = restore_rows(self.data, self.spec, plan, plan_fingerprint(self.spec, plan))
            expected = ['pending', 'pending', 'pending'] if kind == 'body' else ['done', 'pending', 'pending']
            self.assertEqual(node_states(rows[0], plan['steps']), expected)
        # 容器重排（2026-12-04 起不再拒绝）：进度跟着元素走，各是各的
        spec = parse_loop(body(('repo-b', 'repo-a')), {'name': 'x'})
        restored = restore_rows(self.data, spec, self.plan, plan_fingerprint(spec, self.plan))
        self.assertEqual([(r['index'], r['item'], r['step'], r['status']) for r in restored],
                         [(1, 'repo-b', 1, 'pending'), (2, 'repo-a', 3, 'ai_done')])
        self.assertEqual([r['session_id'] for r in restored], ['session-2', 'session-1'])
        self.assertEqual([n for n, _ in self.plan['steps'][:restored[0]['step']]], ['A'])

    def test_corrupt_prefix_and_legacy_records_refused(self):
        for mutation in ('step', 'node', 'missing_result', 'snapshot', 'legacy'):
            data = deepcopy(self.data)
            if mutation == 'step': data['rows'][1]['step'] = 2
            if mutation == 'node': data['rows'][1]['results'][0]['node'] = 'B'
            if mutation == 'missing_result': data['rows'][0]['results'][1]['result'] = ''
            if mutation == 'snapshot': data['plan']['steps'][0] = ('A', 'corrupt')
            if mutation == 'legacy': data.pop('fingerprint')
            with self.assertRaises(ValueError):
                restore_rows(data, self.spec, self.plan, self.data['fingerprint'])

    def test_resume_runs_only_unfinished_and_includes_recheck(self):
        rows = restore_rows(self.data, self.spec, self.plan, self.data['fingerprint'])
        pump, calls, ended = Pump(), [], []
        def launch(row, node, prompt, received, finished):
            calls.append((row, node, prompt, received, finished))
            return 'new-client'
        runner = LoopRunner(self.spec, self.plan['steps'], rows=rows, launch=launch, changed=lambda: None,
                            finished=lambda: ended.append(True), cancel=lambda _: None)
        with patch('ui.loop_runner.QTimer.singleShot', pump.later):
            runner.start(); pump.drain()
            self.assertEqual(len(calls), 1)
            self.assertEqual(calls[0][1], 'B')
            self.assertEqual(calls[0][0]['session_id'], 'session-2')
            self.assertIn('先核对 Git 差异', calls[0][2])
            self.assertIn('A verified', calls[0][2])
            calls[0][3](accepted('B verified')); calls[0][4](0, ''); pump.drain()
            self.assertEqual(calls[1][1], 'C')
            self.assertNotIn('【中断节点恢复】', calls[1][2])
            self.assertIn('A verified', calls[1][2])
            calls[1][3](accepted('C verified')); calls[1][4](0, ''); pump.drain()
        self.assertEqual(len(calls), 2)
        self.assertEqual(len(ended), 1)

    def test_graph_states_are_repository_specific(self):
        graph = LoopGraphView()
        graph.resize(900, 260)
        graph.set_run(self.plan, self.rows[0])
        self.assertEqual(graph.states, ['done', 'done', 'done'])
        graph.set_run(self.plan, self.rows[1])
        self.assertEqual(graph.states, ['done', 'running', 'pending'])
        graph.set_run(self.plan, dict(self.rows[1], status='failed', in_flight=False, recheck=True))
        self.assertEqual(graph.states, ['done', 'failed', 'pending'])
        graph.set_run(self.plan, dict(self.rows[1], status='cancelled', in_flight=False, recheck=True))
        self.assertEqual(graph.states, ['done', 'interrupted', 'pending'])
        self.assertTrue(graph.scene().items())


class HostRecoveryTests(unittest.TestCase):
    def test_restart_recovery_selected_graph_and_changed_definition(self):
        from core.ai_module.ai_config import AIProjectConfig, save_config
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for item in ('repo-a', 'repo-b'): (root / item).mkdir()
            chart = '```flowchart { name: "检查" }\n[] A: inspect\n[] B: verify\nA --> B\n```'
            save_config(directory, AIProjectConfig(predefined_tasks=chart))
            raw = '````loop { name: "批量", executor: "flowchart", target: "检查" }\n' + body(execution='') + '\n````'
            spec = find_loops(raw)[0]
            plan = execution_plan(spec, chart)
            data = dict(version=2, definition=spec.__dict__, plan=plan, fingerprint=plan_fingerprint(spec, plan),
                        steps=['A', 'B'], active=True, name=spec.name,
                        rows=[dict(index=1, item='repo-a', step=2, status='ai_done', results=[dict(node='A', result=accepted('a1')), dict(node='B', result=accepted('b1'))], session_id='sid-a', cwd=str(root/'repo-a')),
                              dict(index=2, item='repo-b', step=1, status='running', in_flight=True, results=[dict(node='A', result=accepted('a2'))], session_id='sid-b', cwd=str(root/'repo-b'))])
            source = root / '.worknode/loop_runs' / spec.key / '20260101_000000_old.json'
            source.parent.mkdir(parents=True)
            source.write_text(json.dumps(data), encoding='utf-8')
            panel = QWidget()
            panel._project = SimpleNamespace(local_path=directory, session_id='mainline')
            panel._workspace = SimpleNamespace(key='workspace')
            panel._main_window = object()
            panel.editor = SimpleNamespace(document_text=lambda: raw)
            panel._build_system_prompt = lambda *a, **kw: 'constraints'
            tokens, calls = set(), []
            panel.ai_assistant = SimpleNamespace(add_run=lambda t, **k: tokens.add(t), remove_run=tokens.discard)
            panel.ai_output_signal = SimpleNamespace(emit=lambda _: None)
            def dispatch(prompt, system, scope, args, **kwargs):
                calls.append((prompt, kwargs))
                return 'run-id'
            panel._dispatch_ai_run = dispatch
            controller, pump = LoopController(panel), Pump()
            with patch('ui.loop_runner.QTimer.singleShot', pump.later), patch.object(controller, 'show_status'):
                controller.action(spec.key, 'resume', execution=('', 'acceptEdits', {})); pump.drain()
                self.assertEqual(len(calls), 1)
                self.assertEqual(calls[0][1]['session_resume_id'], 'sid-b')
                self.assertEqual(calls[0][1]['cwd_override'], str(root/'repo-b'))
                self.assertIn('a2', calls[0][0])
                self.assertIn('先核对 Git 差异', calls[0][0])
                entry = controller.runs[(str(root.resolve()), spec.key)]
                entry['runner'].cancel = lambda _: None
                entry['runner'].stop()
                with patch('ui.loop_controller.QMessageBox.warning') as warning:
                    controller.action(spec.key, 'resume', execution=('', 'acceptEdits', {}))
                    self.assertIn('仍在结束', warning.call_args.args[2])
                calls[0][1]['on_result']('late success must be ignored')
                calls[0][1]['on_finished'](0, ''); pump.drain()
                controller.action(spec.key, 'resume', execution=('', 'acceptEdits', {})); pump.drain()
                self.assertEqual(len(calls), 2)
                self.assertEqual(calls[1][1]['session_resume_id'], 'sid-b')
                self.assertIn('先核对 Git 差异', calls[1][0])
                calls[1][1]['on_result'](accepted('verified b2')); calls[1][1]['on_finished'](0, ''); pump.drain()
            self.assertFalse(tokens)
            self.assertEqual(panel._project.session_id, 'mainline')
            files = sorted(source.parent.glob('*.json'), key=lambda p: p.stat().st_mtime_ns)
            self.assertEqual(len(files), 3)
            self.assertEqual(json.loads(source.read_text())['rows'][1]['status'], 'running')
            resumed = json.loads(files[-1].read_text(encoding='utf-8'))
            self.assertEqual(resumed['resumed_from'], str(files[-2]))
            self.assertEqual([r['status'] for r in resumed['rows']], ['ai_done', 'ai_done'])
            controller.show_status(root, spec.key)
            dialog = controller.dialogs[-1]
            table = dialog.findChild(QTableWidget)
            graph = dialog.findChild(QTableWidget, 'loopRepositoryGraph')
            table.selectRow(1)
            from core.md_plugins.task_list import status_label
            self.assertEqual([graph.item(i, 1).text() for i in range(graph.rowCount())],
                             [status_label('ai_done'), status_label('ai_done')])
            dialog.close()
            save_config(directory, AIProjectConfig(predefined_tasks=chart.replace('inspect', 'changed implementation')))
            with patch('ui.loop_runner.QTimer.singleShot', pump.later), patch.object(controller, 'show_status'), \
                    patch('ui.loop_controller.QMessageBox.warning') as warning:
                controller.action(spec.key, 'resume', execution=('', 'acceptEdits', {}))
                warning.assert_not_called()
                pump.drain()
                processed = 2
                while processed < len(calls):
                    prompt, options = calls[processed]
                    processed += 1
                    options['on_result'](accepted('new implementation verified'))
                    options['on_finished'](0, '')
                    pump.drain()
                self.assertEqual(len(calls), 6)
                self.assertEqual(sum('changed implementation' in prompt for prompt, _ in calls[2:]), 2)
            panel.close()


if __name__ == '__main__':
    unittest.main()
