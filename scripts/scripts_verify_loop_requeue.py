"""Manual restarts share the current scheduler and its concurrency limit."""
from scripts_verify_loop_plugin import unittest, parse_loop, body, LoopRunner, Pump, patch, accepted


class RequeueTests(unittest.TestCase):
    def test_controller_persists_and_rekeys_live_run(self):
        from scripts_verify_loop_plugin import QWidget, QPlainTextEdit, SimpleNamespace, Path, tempfile, LoopController
        from core.md_plugins.loop import find_loops
        from core.project.predefined_tasks import project_definition_document
        raw = '````loop {name: demo, concurrency: 1}\n' + body(('a', 'b', 'c')) + '\n````'
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            panel = QWidget()
            edit = QPlainTextEdit(raw)
            scripts, persisted = [], []
            preview = SimpleNamespace(_sync_incremental_markdown=lambda text: None,
                web=SimpleNamespace(page=lambda: SimpleNamespace(runJavaScript=scripts.append)))
            panel.editor = SimpleNamespace(detail_edit=edit, detail_preview=preview,
                document_text=edit.toPlainText, save=lambda: persisted.append(edit.toPlainText()) or True)
            controller = LoopController(panel)
            spec = find_loops(raw)[0]
            runner, calls, pump = self.make_runner(concurrency=1)
            runner.spec = spec
            checkpoints = []
            state = dict(runner=runner, spec=spec, document=project_definition_document(raw, str(root)),
                         save=lambda: checkpoints.append(runner.spec.concurrency))
            controller.runs[(str(root), spec.key)] = state
            with patch('ui.loop_runner.QTimer.singleShot', pump.later):
                runner.start(); pump.drain()
                controller.set_concurrency(root, spec.key, 2)
                pump.drain()
            new = find_loops(edit.toPlainText())[0]
            self.assertEqual(len(calls), 2)
            self.assertEqual(checkpoints, [2])
            self.assertTrue(persisted)
            self.assertNotIn((str(root), spec.key), controller.runs)
            self.assertIs(controller.runs[(str(root), new.key)], state)
            self.assertIn(new.key, ''.join(scripts))
            panel.close()

    def test_edit_concurrency_and_dynamic_limit(self):
        from core.md_plugins.loop import change_concurrency, find_loops
        from dataclasses import replace
        raw = '````loop {name: demo, concurrency: 1}\n' + body(('a', 'b', 'c')) + '\n````'
        old = find_loops(raw)[0]
        for text in (raw, raw.replace('\n', '\r\n')):
            for limit in (1, 3, 10):
                changed, new = change_concurrency(text, old.key, limit)
                self.assertEqual(find_loops(changed)[0].concurrency, limit)
                self.assertEqual(new.items, old.items)
                self.assertEqual(changed.splitlines()[1:], text.splitlines()[1:])
        for invalid in (0, -1, 11):
            with self.assertRaises(ValueError):
                change_concurrency(raw, old.key, invalid)
        runner, calls, pump = self.make_runner(concurrency=1)
        with patch('ui.loop_runner.QTimer.singleShot', pump.later):
            runner.start(); pump.drain()
            self.assertEqual(len(calls), 1)
            runner.spec = replace(runner.spec, concurrency=2)
            runner._pump()
            self.assertEqual(len(calls), 2)
            runner.spec = replace(runner.spec, concurrency=1)
            self.finish(calls[0]); pump.drain()
            self.assertEqual(len(calls), 2)
            self.finish(calls[1]); pump.drain()
            self.assertEqual(len(calls), 3)
            self.finish(calls[2]); pump.drain()
            self.assertFalse(runner.active)

    def make_runner(self, kind='queue', concurrency=2):
        spec = parse_loop(body(('a', 'b', 'c')), dict(name='requeue', container=kind, concurrency=str(concurrency)))
        calls, pump = [], Pump()
        def launch(row, node, prompt, result, finish):
            calls.append((row['item'], result, finish))
            return str(len(calls))
        runner = LoopRunner(spec, [('check', 'verify')], launch=launch, changed=lambda: None,
                            finished=lambda: None, cancel=lambda _: None)
        return runner, calls, pump

    def finish(self, call):
        call[1](accepted('verified'))
        call[2](0)

    def test_concurrent_restarts_share_limit_and_preserve_other_rows(self):
        runner, calls, pump = self.make_runner()
        with patch('ui.loop_runner.QTimer.singleShot', pump.later):
            runner.start(); pump.drain()
            self.assertEqual([c[0] for c in calls], ['a', 'b'])
            self.finish(calls[0]); pump.drain()
            completed_at = runner.rows[0]['last_completed_at']
            from datetime import datetime
            datetime.fromisoformat(completed_at)
            self.assertEqual(calls[-1][0], 'c')
            runner.enqueue_restart(0)
            self.assertEqual(runner.rows[0]['last_completed_at'], completed_at)
            runner.enqueue_restart(0)
            runner.enqueue_restart(1)
            runner.enqueue_restart(1)
            pump.drain()
            self.assertEqual(len(calls), 3)
            self.assertEqual(len(runner.busy), 2)
            self.finish(calls[2]); pump.drain()
            self.assertEqual(calls[-1][0], 'a')
            self.finish(calls[1]); pump.drain()
            self.assertEqual(calls[-1][0], 'b')
            self.assertEqual(len(runner.busy), 2)
            self.assertEqual(runner.rows[2]['status'], 'ai_done')
            self.finish(calls[3]); self.finish(calls[4]); pump.drain()
            self.assertFalse(runner.active)
            self.assertTrue(all(r['status'] == 'ai_done' for r in runner.rows))
            self.assertTrue(all(r.get('last_completed_at') for r in runner.rows))
            self.assertEqual(len(calls), 5)
            # Old callbacks cannot add results to the new attempt.
            self.finish(calls[1]); pump.drain()
            self.assertEqual(len(runner.rows[1]['results']), 1)

    def test_container_order_and_stop(self):
        for kind, expected in [('queue', ['a', 'b', 'c', 'a']),
                               ('list', ['a', 'b', 'c', 'a']),
                               ('stack', ['c', 'c', 'b', 'a'])]:
            runner, calls, pump = self.make_runner(kind, 1)
            with patch('ui.loop_runner.QTimer.singleShot', pump.later):
                runner.start(); pump.drain()
                runner.enqueue_restart(0)
                for i in range(4):
                    self.finish(calls[i]); pump.drain()
                    self.assertLessEqual(len(runner.busy), 1)
                self.assertEqual([c[0] for c in calls], expected)
        runner, calls, pump = self.make_runner()
        with patch('ui.loop_runner.QTimer.singleShot', pump.later):
            runner.start(); pump.drain()
            runner.enqueue_restart(0)
            runner.stop()
            self.finish(calls[0]); pump.drain()
            self.assertFalse(runner.active)
            self.assertFalse(any(r.get('restart_requested') for r in runner.rows))
            self.assertEqual(len(calls), 2)


if __name__ == '__main__':
    unittest.main()
