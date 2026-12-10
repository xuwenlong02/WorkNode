"""Completion failures must not advance, and explicit rework preserves history."""
from scripts_verify_loop_plugin import Pump, body, app, accepted
from core.md_plugins.loop import parse_loop
from core.md_plugins.loop_completion import parse_completion
from core.md_plugins.loop_state import rewind_repository, require_verified_prefix
from ui.loop_runner import LoopRunner
from unittest.mock import patch
import unittest
import json


class CompletionTests(unittest.TestCase):
    def test_rework_host_uses_session_and_new_record(self):
        from pathlib import Path
        from types import SimpleNamespace
        import tempfile
        from PyQt6.QtWidgets import QWidget
        from ui.loop_controller import LoopController
        from core.md_plugins.loop import find_loops, execution_plan
        from core.md_plugins.loop_state import plan_fingerprint
        with tempfile.TemporaryDirectory() as directory:
            raw = '````loop {name: rework}\n' + body(execution='执行完整技能') + '\n````'
            spec = find_loops(raw)[0]; plan = execution_plan(spec, '')
            rows = [dict(item=item, index=i+1, status='ai_done', step=1, session_id='sid-'+item,
                         results=[dict(node=plan['steps'][0][0], result='旧版未执行 TAG')])
                    for i, item in enumerate(spec.items)]
            data = dict(version=2, definition=spec.__dict__, plan=plan, fingerprint=plan_fingerprint(spec, plan), rows=rows)
            source = Path(directory)/'.worknode/loop_runs'/spec.key/'old.json'
            source.parent.mkdir(parents=True); source.write_text(json.dumps(data), encoding='utf-8')
            original = source.read_bytes()
            panel = QWidget()
            panel._project = SimpleNamespace(local_path=directory)
            panel._workspace = SimpleNamespace(key='test'); panel._main_window = object()
            panel.editor = SimpleNamespace(document_text=lambda: raw)
            panel._build_system_prompt = lambda *a, **kw: 'constraints'
            panel.ai_assistant = SimpleNamespace(add_run=lambda *a, **k: None, remove_run=lambda *a, **k: None)
            panel.ai_output_signal = SimpleNamespace(emit=lambda _: None)
            calls = []
            def dispatch(*a, **kw): calls.append(kw); return 'run'
            panel._dispatch_ai_run = dispatch
            controller, pump = LoopController(panel), Pump()
            with patch('ui.loop_runner.QTimer.singleShot', pump.later), patch.object(controller, 'show_status'), patch('ui.loop_controller.QMessageBox.warning') as warning:
                controller.action(spec.key, 'rework', dict(path=source, index=0, step=0), execution=('', 'acceptEdits', {})); pump.drain()
                warning.assert_not_called()
                self.assertEqual(len(calls), 1)
                self.assertEqual(calls[0]['session_resume_id'], 'sid-repo-a')
                calls[0]['on_result'](accepted('完整技能验收通过')); calls[0]['on_finished'](0, ''); pump.drain()
            self.assertEqual(source.read_bytes(), original)
            self.assertEqual(len(list(source.parent.glob('*.json'))), 2)
            panel.close()

    def test_reject_partial_and_invalid_declarations(self):
        for text in ['开发分支完成；br_3.22 与 TAG 属节点 2，本次未执行。',
                     accepted('ok') + '\n' + accepted('duplicate'),
                     accepted('ok').replace('"completed"', '"blocked"'),
                     accepted('ok').replace('"remaining": []', '"remaining": ["TAG 未创建"]'),
                     accepted('ok').replace('"passed"', '"unverified"'),
                     '```loop_result\n{}\n```']:
            with self.assertRaises(ValueError):
                parse_completion(text)
        self.assertEqual(parse_completion(accepted('verified'))['status'], 'completed')

    def test_partial_answer_stops_only_its_repository(self):
        spec = parse_loop(body(), {'name': 'publish', 'concurrency': '2'})
        calls, pump = [], Pump()
        def launch(row, node, prompt, result, done):
            calls.append((row['item'], node, prompt))
            result('TAG 留给下个节点' if row['item'] == 'repo-a' else accepted('verified'))
            done(0)
            return 'id'
        runner = LoopRunner(spec, [('发布技能', '完成技能所有阶段'), ('仓库检测', '检查报告')], launch=launch,
            changed=lambda: None, finished=lambda: None, cancel=lambda _: None)
        with patch('ui.loop_runner.QTimer.singleShot', pump.later):
            runner.start(); pump.drain()
        self.assertEqual(runner.rows[0]['step'], 0)
        self.assertEqual(runner.rows[0]['status'], 'failed')
        self.assertIn('TAG', runner.rows[0]['last_attempt']['result'])
        self.assertEqual(runner.rows[1]['status'], 'ai_done')
        self.assertEqual(len(calls), 3)
        for metadata in ('2. 仓库检测', '执行节点', '宿主流程目录', '技能内部步骤编号', '循环「', '发布技能'):
            self.assertNotIn(metadata, calls[0][2])
        self.assertIn('完成技能所有阶段', calls[0][2])
        self.assertIn('处理对象：repo-a', calls[0][2])
        self.assertIn('loop_result', calls[0][2])

    def test_old_false_completion_requires_explicit_rework(self):
        rows = [dict(item='repo', step=2, status='ai_done', session_id='original-session', results=[
            dict(node='A', result='TAG 尚未创建'), dict(node='B', result='不检测发布分支')])]
        with self.assertRaises(ValueError): require_verified_prefix(rows)
        with self.assertRaises(ValueError): rewind_repository(rows, 0, 1)
        reset = rewind_repository(rows, 0, 0)
        self.assertEqual(rows[0]['step'], 2)
        self.assertEqual(reset[0]['step'], 0)
        self.assertEqual(reset[0]['session_id'], 'original-session')
        self.assertEqual(len(reset[0]['superseded_results']), 2)
        self.assertTrue(reset[0]['recheck'])

    def test_rework_preserves_verified_prefix(self):
        rows = [dict(item='repo', step=2, status='ai_done', session_id='sid', results=[
            dict(node='A', result=accepted('first verified')), dict(node='B', result=accepted('second verified'))])]
        reset = rewind_repository(rows, 0, 1)
        self.assertEqual(reset[0]['step'], 1)
        self.assertEqual(reset[0]['results'], rows[0]['results'][:1])


if __name__ == '__main__': unittest.main()
