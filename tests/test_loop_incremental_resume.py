"""Plan edits preserve independent node evidence; resume executes only reopened nodes."""
from collections import deque
from copy import deepcopy
from dataclasses import replace
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from core.md_plugins.loop import LoopSpec, execution_plan
from core.md_plugins.loop_state import (confirm_progress, display_rows, fresh_rows, node_states,
    plan_fingerprint, restore_rows, set_node_status)
from ui.loop_runner import LoopRunner


def accepted(text):
    return text + '\n```loop_result\n' + json.dumps(dict(status='completed', summary=text, remaining=[],
        checks=[dict(requirement='node task', status='passed', evidence=text)])) + '\n```'


class IncrementalResumeTests(unittest.TestCase):
    def setUp(self):
        self.spec = LoopSpec('incremental', 'queue', 2, ('repo-a', 'repo-b'), 'check', 'task', '', 'original')
        self.plan = dict(steps=[('A', 'inspect'), ('B', 'independent check'), ('C', 'verify A'), ('D', 'verify B')],
                         edges=[('A', 'C'), ('B', 'D')], executors={})
        self.data = self.record(self.spec, self.plan)
        for index in range(2):
            self.data = confirm_progress(self.data, index, 4, 'checked original work')

    @staticmethod
    def record(spec, plan):
        return dict(version=2, definition=spec.definition, plan=deepcopy(plan),
                    fingerprint=plan_fingerprint(spec, plan), rows=fresh_rows(spec))

    def restored(self, plan, spec=None, data=None, display=False):
        spec = spec or self.spec
        return restore_rows(data or self.data, spec, plan, plan_fingerprint(spec, plan), for_display=display)

    def run_rows(self, spec, plan, rows):
        calls, pending = [], deque()

        def launch(row, node, prompt, result, finished):
            calls.append((row['item'], node, prompt))
            result(accepted(node + ' verified'))
            finished(0)
            return 'test-run'

        runner = LoopRunner(spec, plan['steps'], rows=rows, launch=launch, changed=lambda: None,
                            finished=lambda: None, cancel=lambda _: None)
        with patch('ui.loop_runner.QTimer.singleShot', side_effect=lambda delay, callback: pending.append(callback)):
            runner.start()
            for _ in range(100):
                if not pending:
                    break
                pending.popleft()()
            self.assertFalse(pending)
        self.assertFalse(runner.active)
        return calls, runner.rows

    def test_modify_one_branch_resets_only_it_and_its_descendants(self):
        original = deepcopy(self.data)
        plan = deepcopy(self.plan)
        plan['steps'][0] = ('A', 'new inspection requirement')
        rows = self.restored(plan)
        self.assertEqual(node_states(rows[0], plan['steps']), ['pending', 'confirmed', 'pending', 'confirmed'])
        self.assertEqual(rows[0]['step'], 0)
        calls, finished = self.run_rows(self.spec, plan, rows)
        self.assertEqual([node for item, node, _ in calls if item == 'repo-a'], ['A', 'C'])
        self.assertEqual(finished[0]['results'][1]['result'], self.data['rows'][0]['results'][1]['result'])
        self.assertEqual(self.data, original)
        # The newly saved checkpoint must survive a process restart as well.
        saved = self.record(self.spec, plan)
        saved['rows'] = finished
        self.assertEqual(node_states(self.restored(plan, data=saved)[0], plan['steps']), ['done', 'confirmed', 'done', 'confirmed'])

    def test_added_independent_flow_node_keeps_later_completed_node(self):
        chart = '```flowchart {name: check}\n[] A: inspect\n[] B: verify\nA --> B\n```'
        spec = replace(self.spec, execution=chart)
        before = execution_plan(spec, chart)
        data = confirm_progress(self.record(spec, before), 0, 2, 'verified A and B')
        changed = replace(spec, execution=chart.replace('A --> B', '[] X: extra independent check\nA --> B'))
        plan = execution_plan(changed, changed.execution)
        rows = self.restored(plan, changed, data)
        self.assertEqual(node_states(rows[0], plan['steps']), ['confirmed', 'pending', 'confirmed'])
        self.assertEqual(rows[0]['step'], 1)
        calls, _ = self.run_rows(changed, plan, rows)
        self.assertEqual([node for item, node, _ in calls if item == 'repo-a'], ['1. X'])

    def test_insert_between_dependencies_reopens_downstream_not_unrelated_branch(self):
        plan = dict(self.plan, steps=[*self.plan['steps'][:2], ('X', 'extra step'), *self.plan['steps'][2:]],
                    edges=[('A', 'X'), ('X', 'C'), ('B', 'D')])
        rows = self.restored(plan)
        self.assertEqual(node_states(rows[0], plan['steps']), ['confirmed', 'confirmed', 'pending', 'pending', 'confirmed'])
        calls, _ = self.run_rows(self.spec, plan, rows)
        self.assertEqual([node for item, node, _ in calls if item == 'repo-a'], ['X', 'C'])

    def test_block_ordinals_can_shift_without_losing_independent_completions(self):
        old = dict(steps=[('1. A', 'one'), ('2. B', 'two')], edges=[])
        data = confirm_progress(self.record(self.spec, old), 0, 2, 'verified')
        plan = dict(steps=[('1. X', 'new'), ('2. A', 'one'), ('3. B', 'two')], edges=[])
        rows = self.restored(plan, data=data)
        self.assertEqual(node_states(rows[0], plan['steps']), ['pending', 'confirmed', 'confirmed'])
        calls, finished = self.run_rows(self.spec, plan, rows)
        self.assertEqual([node for item, node, _ in calls if item == 'repo-a'], ['1. X'])
        self.assertEqual(finished[0]['results'][1]['manual_confirmation']['node'], '2. A')

    def test_executor_and_dependency_changes_invalidate_the_affected_branch(self):
        for plan in (dict(self.plan, executors={'B': {'kind': 'local', 'command': 'new command'}}),
                     dict(self.plan, edges=[('A', 'C'), ('A', 'B'), ('B', 'D')])):
            with self.subTest(plan=plan):
                self.assertEqual(node_states(self.restored(plan)[0], plan['steps']),
                                 ['confirmed', 'pending', 'confirmed', 'pending'])

    def test_unchanged_scoped_ids_keep_same_named_siblings_independent(self):
        old = dict(steps=[('1. A', 'one'), ('2. A', 'two'), ('3. C', 'verify one')], edges=[('1. A', '3. C')])
        data = confirm_progress(self.record(self.spec, old), 0, 3, 'verified')
        plan = dict(old, steps=[('1. A', 'changed one'), *old['steps'][1:]])
        rows = self.restored(plan, data=data)
        self.assertEqual(node_states(rows[0], plan['steps']), ['pending', 'confirmed', 'pending'])

    def test_removal_reopens_changed_dependents_and_keeps_independent_results(self):
        plan = dict(steps=self.plan['steps'][1:], edges=[('B', 'D')])
        rows = self.restored(plan)
        self.assertEqual(node_states(rows[0], plan['steps']), ['confirmed', 'pending', 'confirmed'])

    def test_display_and_history_use_the_same_reconciliation_as_resume(self):
        plan = deepcopy(self.plan)
        plan['steps'][0] = ('A', 'changed')
        with tempfile.TemporaryDirectory() as root:
            folder = Path(root) / '.worknode/loop_runs' / self.spec.key
            folder.mkdir(parents=True)
            path = folder / 'previous.json'
            path.write_text(json.dumps(self.data), encoding='utf-8')
            shown, _ = display_rows(root, self.spec, plan)
            continued = self.restored(plan)
            self.assertEqual(node_states(shown[0], plan['steps']), node_states(continued[0], plan['steps']))
            self.assertEqual(shown[0]['status'], 'pending')
            self.assertEqual(json.loads(path.read_text(encoding='utf-8'))['rows'][0]['step'], 4)

    def test_manual_and_failed_independent_nodes_keep_their_status_after_a_gap(self):
        old = dict(steps=[('A', 'inspect'), ('B', 'other')], edges=[])
        for status, expected in (('blocked', 'blocked'), ('in_progress', 'manual_running')):
            data = set_node_status(self.record(self.spec, old), 0, 1, status, 'human work')
            plan = dict(old, steps=[('A', 'changed'), old['steps'][1]])
            self.assertEqual(node_states(self.restored(plan, data=data)[0], plan['steps']), ['pending', expected])
        data = confirm_progress(self.record(self.spec, old), 0, 1, 'A verified')
        data['rows'][0].update(status='failed', error='B failed', recheck=True)
        plan = dict(steps=[('X', 'extra'), *old['steps']], edges=[])
        rows = self.restored(plan, data=data)
        self.assertEqual(node_states(rows[0], plan['steps']), ['pending', 'confirmed', 'failed'])
        calls, _ = self.run_rows(self.spec, plan, rows)
        self.assertEqual([node for item, node, _ in calls if item == 'repo-a'], ['X', 'B'])
        self.assertIn('先核对 Git 差异', next(prompt for item, node, prompt in calls if item == 'repo-a' and node == 'B'))

    def test_new_items_and_layout_only_edits_preserve_existing_states(self):
        spec = replace(self.spec, items=('repo-b', 'repo-c', 'repo-a'), concurrency=3)
        plan = dict(self.plan, views=[{'layout': 'changed position only'}])
        rows = self.restored(plan, spec)
        self.assertEqual([(r['item'], r['step']) for r in rows], [('repo-b', 4), ('repo-c', 0), ('repo-a', 4)])

    def test_tampering_and_unverified_completions_cannot_be_promoted_across_a_gap(self):
        plan = dict(self.plan, steps=[('X', 'new'), *self.plan['steps']])
        corrupt = deepcopy(self.data)
        corrupt['fingerprint'] = 'invalid'
        with self.assertRaises(ValueError):
            self.restored(plan, data=corrupt)
        unverified = deepcopy(self.data)
        unverified['rows'][0]['results'][0] = dict(node='A', result='unverified assertion')
        with self.assertRaisesRegex(ValueError, '验收'):
            self.restored(plan, data=unverified)


if __name__ == '__main__':
    unittest.main()
