"""Real OS permits plus deterministic loop scheduling; no device or AI calls."""
from contextlib import closing
from datetime import datetime
import heapq
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
from zoneinfo import ZoneInfo

from core.execution.resources import ResourcePool, availability, normalize_requests
from core.md_plugins.loop import LoopSpec, execution_plan
from core.md_plugins.loop_state import node_states, plan_fingerprint, restore_rows
from ui.loop_runner import LoopRunner


def request(name='phone', **options):
    return normalize_requests([dict(name=name, **options)])[0]


def accepted():
    return 'verified\n```loop_result\n' + json.dumps(dict(status='completed', summary='verified', remaining=[],
        checks=[dict(requirement='task', status='passed', evidence='test evidence')])) + '\n```'


class ResourcePoolTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root, self.now = Path(folder.name), 1800000000.0
        self.pool = ResourcePool(self.root, clock=lambda: self.now)
        self.addCleanup(lambda: [lock.release() for lock in self.pool.held.values()])

    def acquire(self, *requests):
        return self.pool.try_acquire(list(requests), 'test')

    def test_exclusive_and_shared_weighted_capacity_across_independent_pools(self):
        second = ResourcePool(self.root, clock=lambda: self.now)
        lease, reason = self.acquire(request(capacity=3, units=2))
        self.assertFalse(reason)
        self.assertIsNone(second.try_acquire([request(capacity=3, units=2)])[0])
        shared, reason = second.try_acquire([request(capacity=3, units=1)])
        self.assertFalse(reason)
        self.assertIsNone(self.acquire(request(capacity=3))[0])
        second.release(shared)
        self.pool.release(lease)
        free, _ = second.try_acquire([request(capacity=3, units=3)])
        self.assertIsNotNone(free)
        second.release(free)

    def test_multiple_claims_are_atomic_and_denial_consumes_no_rate_quota(self):
        held, _ = self.acquire(request('phone'))
        api = request('api', starts_per_period=1, period_seconds=60)
        self.assertIsNone(self.acquire(api, request('phone'))[0])
        lease, _ = self.acquire(api)
        self.assertIsNotNone(lease)
        self.pool.release(lease)
        self.assertIsNone(self.acquire(api)[0])
        self.pool.release(held)
        self.now += 60
        lease, _ = self.acquire(api, request('phone'))
        self.assertIsNotNone(lease)
        self.pool.release(lease)

    def test_sliding_window_is_shared_and_survives_release(self):
        limited = request(starts_per_period=2, period_seconds=10)
        for _ in range(2):
            lease, _ = self.acquire(limited)
            self.pool.release(lease)
            self.now += 1
        second = ResourcePool(self.root, clock=lambda: self.now)
        lease, reason = second.try_acquire([limited])
        self.assertIsNone(lease)
        self.assertIn('频率限制', reason)
        self.now += 8
        lease, _ = second.try_acquire([limited])
        self.assertIsNotNone(lease)
        second.release(lease)

    def test_availability_weekdays_overnight_and_timezone(self):
        item = request(windows=[dict(days=[0], start='22:00', end='02:00')])
        stamp = lambda value: datetime.fromisoformat(value).replace(tzinfo=ZoneInfo('Asia/Shanghai')).timestamp()
        self.assertGreater(availability(item, stamp('2026-12-14T21:00'))[0], 0)
        delay, end = availability(item, stamp('2026-12-15T01:00'))
        self.assertEqual(delay, 0)
        self.assertEqual(end, stamp('2026-12-15T02:00'))
        self.assertGreater(availability(item, end)[0], 6 * 86400)
        item['windows'].append(dict(days=[1], start='01:00', end='03:00'))
        self.assertEqual(availability(item, stamp('2026-12-15T01:00'))[1], stamp('2026-12-15T03:00'))

    def test_duration_does_not_steal_a_still_live_permit(self):
        lease, _ = self.acquire(request(max_hold_seconds=2))
        self.assertEqual(lease.deadline, self.now + 2)
        self.now += 3
        self.assertIsNone(ResourcePool(self.root, clock=lambda: self.now).try_acquire([request(max_hold_seconds=2)])[0])
        self.pool.release(lease)
        new, _ = self.acquire(request(max_hold_seconds=2))
        self.assertIsNotNone(new)
        self.pool.release(new)

    def test_waiting_on_a_live_lease_does_not_rewrite_database(self):
        lease, _ = self.acquire(request())
        with closing(sqlite3.connect(self.root / 'resources.sqlite3')) as observer:
            before = observer.execute('PRAGMA data_version').fetchone()
            for _ in range(3):
                self.assertIsNone(self.acquire(request('other'), request())[0])
            self.assertEqual(observer.execute('PRAGMA data_version').fetchone(), before)
        self.pool.release(lease)

    def test_other_process_is_excluded_and_a_crashed_owner_is_reclaimed(self):
        code = ('import sys; from core.execution.resources import ResourcePool; '
                'p=ResourcePool(sys.argv[1]); lease,error=p.try_acquire([{"name":"phone"}]); '
                'print("held" if lease else error,flush=True); sys.stdin.readline()')
        child = subprocess.Popen([sys.executable, '-u', '-c', code, str(self.root)], stdin=subprocess.PIPE,
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        try:
            self.assertEqual(child.stdout.readline().strip(), 'held')
            self.assertIsNone(self.acquire(request())[0])
            child.kill()
            child.wait(timeout=10)
            # Windows can signal process exit before its file locks are released.
            deadline = time.monotonic() + 1
            lease, reason = self.acquire(request())
            while lease is None and time.monotonic() < deadline:
                time.sleep(.01)
                lease, reason = self.acquire(request())
            self.assertIsNotNone(lease, reason)
            self.pool.release(lease)
        finally:
            if child.poll() is None:
                child.kill()
            child.communicate(timeout=10)

    def test_invalid_and_conflicting_definitions_fail_closed(self):
        for kwargs in ({'capacity': 0}, {'capacity': 1, 'units': 2}, {'starts_per_period': 1, 'period_seconds': 0},
                       {'windows': [{'start': '25:00', 'end': '01:00'}]}, {'timezone': 'invalid/timezone'}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                request(**kwargs)
        held, _ = self.acquire(request())
        with self.assertRaisesRegex(ValueError, '配置'):
            self.acquire(request(capacity=2))
        self.pool.release(held)

    def test_node_metadata_compiles_out_of_prompts_and_follows_flow_bindings(self):
        metadata = '<!-- worknode:resources ' + json.dumps([dict(name='phone', capacity=1)]) + ' -->\n'
        chart = '````flowchart {name: test}\n[] A: inspect\n[] B:\n    ' + metadata.replace('\n', '\n    ') + 'device test\nA --> B\n````'
        spec = LoopSpec('test', 'queue', 2, ('one', 'two'), 'goal', 'task', '', chart)
        plan = execution_plan(spec, chart)
        self.assertEqual(plan['resources']['1. B'][0]['name'], 'phone')
        self.assertFalse(any('worknode:resources' in body for _, body in plan['steps']))
        self.assertNotIn('1. A', plan['resources'])
        # Resource changes also participate in incremental checkpoint reconciliation.
        from core.md_plugins.loop_state import confirm_progress, fresh_rows
        data = dict(version=2, definition=spec.definition, plan=plan, fingerprint=plan_fingerprint(spec, plan), rows=fresh_rows(spec))
        data = confirm_progress(data, 0, 2, 'verified')
        changed = dict(plan, resources={'1. B': [request('different-phone')]})
        rows = restore_rows(data, spec, changed, plan_fingerprint(spec, changed))
        self.assertEqual(node_states(rows[0], plan['steps']), ['confirmed', 'pending'])


class Timeline:
    def __init__(self):
        self.now, self.sequence, self.queue = 1800000000.0, 0, []
    def later(self, delay, callback):
        self.sequence += 1
        heapq.heappush(self.queue, (self.now + delay / 1000, self.sequence, callback))
    def advance(self, seconds=0):
        target = self.now + seconds
        for _ in range(10000):
            if not self.queue or self.queue[0][0] > target:
                self.now = target
                return
            self.now, _, callback = heapq.heappop(self.queue)
            callback()
        raise AssertionError('scheduler failed to settle')


class ResourceRunnerTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.timeline = Timeline()
        self.pool = ResourcePool(folder.name, clock=lambda: self.timeline.now)
        self.addCleanup(lambda: [lock.release() for lock in self.pool.held.values()])
        for target, value in [('ui.loop_runner.QTimer.singleShot', self.timeline.later),
                              ('ui.loop_runner.time.monotonic', lambda: self.timeline.now)]:
            mock = patch(target, side_effect=value)
            mock.start()
            self.addCleanup(mock.stop)
        self.calls, self.cancelled = [], []

    def runner(self, resources, steps=None, items=('a', 'b'), concurrency=2):
        spec = LoopSpec('resources', 'queue', concurrency, items, 'goal', 'task', '', 'work')
        steps = steps or [('device', 'use device')]
        def launch(row, node, prompt, received, finished):
            self.calls.append(dict(item=row['item'], node=node, received=received, finished=finished))
            return row['item'] + '/' + node
        return LoopRunner(spec, steps, launch=launch, changed=lambda: None, finished=lambda: None,
                          cancel=self.cancelled.append, resources=resources, pool=self.pool)

    def complete(self, call):
        call['received'](accepted())
        call['finished'](0)
        self.timeline.advance()

    def test_three_stage_pipeline_keeps_upstream_parallel_and_device_serial(self):
        runner = self.runner({'device': [request()]}, steps=[('inspect', 'inspect'), ('build', 'build'), ('device', 'device')],
                             items=('a', 'b', 'c', 'd'))
        runner.start()
        self.timeline.advance()
        handled = set()
        for _ in range(20):
            next_call = next((call for call in self.calls if id(call) not in handled and call['node'] != 'device'), None)
            if next_call is None:
                break
            handled.add(id(next_call))
            self.complete(next_call)
        self.assertEqual(sum(call['node'] == 'inspect' for call in self.calls), 4)
        self.assertEqual(sum(call['node'] == 'build' for call in self.calls), 4)
        self.assertEqual(sum(call['node'] == 'device' for call in self.calls), 1)
        self.assertEqual(sum(bool(row.get('resource_wait')) for row in runner.rows), 3)
        for count in range(1, 5):
            current = next(call for call in self.calls if id(call) not in handled)
            self.assertEqual(current['node'], 'device')
            handled.add(id(current))
            self.complete(current)
            self.timeline.advance(.25)
            self.assertEqual(sum(call['node'] == 'device' for call in self.calls), min(count + 1, 4))
        self.assertFalse(runner.active)
        self.assertTrue(all(row['status'] == 'ai_done' for row in runner.rows))

    def test_34_waiters_use_one_probe_per_tick_and_one_wait_checkpoint(self):
        runner = self.runner({'device': [request()]}, items=tuple(map(str, range(35))), concurrency=5)
        saves = []
        runner.changed = lambda: saves.append(sum(bool(r.get('resource_wait')) for r in runner.rows))
        with patch.object(self.pool, 'try_acquire', wraps=self.pool.try_acquire) as acquire:
            runner.start()
            # Run only the initial pass so a regression cannot flood the real database.
            heapq.heappop(self.timeline.queue)[2]()
            self.assertEqual(acquire.call_count, 2)  # One grant, then one denial.
            self.assertEqual(saves, [0, 0, 34])
            self.assertEqual(len(self.timeline.queue), 1)
            self.timeline.advance(.25)
            self.assertEqual(acquire.call_count, 3)
            self.assertEqual(len(saves), 3)
            self.complete(self.calls[0])
            self.assertEqual([c['item'] for c in self.calls], ['0', '1'])
            self.assertEqual(sum(bool(r.get('resource_wait')) for r in runner.rows), 33)

    def test_denial_does_not_block_a_different_resolved_device_or_cache_a_grant(self):
        runner = self.runner({'device': [request('phone-{{item}}', capacity=2)]},
                             items=('a', 'a', 'a', 'a', 'b'), concurrency=5)
        runner.start()
        self.timeline.advance()
        self.assertEqual([c['item'] for c in self.calls], ['a', 'a', 'b'])
        self.assertEqual(len(self.pool.held), 3)
        self.assertEqual(sum(bool(r.get('resource_wait')) for r in runner.rows), 2)

    def test_simultaneous_completions_share_one_scan_and_refill_free_slots(self):
        runner = self.runner({'device': [request()]}, steps=[('build', 'build'), ('device', 'device')],
                             items=('a', 'b', 'c', 'd', 'e'), concurrency=3)
        runner.start()
        self.timeline.advance()
        for call in self.calls[:3]:
            call['received'](accepted())
            call['finished'](0)
        self.assertEqual(len(self.timeline.queue), 1)
        self.timeline.advance()
        self.assertEqual([(c['item'], c['node']) for c in self.calls[3:]],
                         [('a', 'device'), ('d', 'build'), ('e', 'build')])
        self.assertEqual(len(runner.busy), 3)
        self.assertEqual(len(self.timeline.queue), 1)

    def test_timeout_cancels_but_keeps_resource_until_actual_completion(self):
        runner = self.runner({'device': [request(max_hold_seconds=2)]})
        runner.start()
        self.timeline.advance()
        self.assertEqual(len(self.calls), 1)
        self.timeline.advance(3)
        self.assertEqual(self.cancelled, ['a/device'])
        self.assertEqual(len(self.calls), 1)
        self.assertTrue(self.pool.held)
        self.calls[0]['finished'](1, 'cancelled')
        self.timeline.advance(.25)
        self.assertEqual(len(self.calls), 2)
        self.complete(self.calls[1])
        self.assertFalse(runner.active)

    def test_stop_waiters_and_late_success_cannot_release_before_ack_or_mark_done(self):
        runner = self.runner({'device': [request()]})
        runner.start()
        self.timeline.advance()
        runner.stop()
        self.assertTrue(self.pool.held)
        self.assertFalse(any(row.get('resource_wait') for row in runner.rows))
        self.complete(self.calls[0])
        self.assertFalse(self.pool.held)
        self.assertTrue(all(row['step'] == 0 for row in runner.rows))
        self.timeline.advance(1)
        self.assertEqual(len(self.calls), 1)

    def test_wait_timeout_does_not_launch_or_hold_a_resource(self):
        held, _ = self.pool.try_acquire([request()])
        runner = self.runner({'device': [request(wait_timeout_seconds=1)]}, items=('a',))
        runner.start()
        self.timeline.advance(2)
        self.assertFalse(self.calls)
        self.assertFalse(runner.active)
        self.assertIn('等待资源超时', runner.rows[0]['error'])
        self.pool.release(held)

    def test_available_window_queues_until_open_and_cancels_at_close(self):
        self.timeline.now = datetime(2026, 12, 14, 17, 59, 59, tzinfo=ZoneInfo('Asia/Shanghai')).timestamp()
        rule = request(windows=[dict(days=[0], start='18:00', end='18:01')])
        runner = self.runner({'device': [rule]}, items=('a',))
        runner.start()
        self.timeline.advance()
        self.assertFalse(self.calls)
        self.assertIn('可用时段', runner.rows[0]['resource_wait'])
        self.timeline.advance(1)
        self.assertEqual(len(self.calls), 1)
        self.timeline.advance(60)
        self.assertEqual(self.cancelled, ['a/device'])
        self.assertTrue(self.pool.held)
        self.calls[0]['finished'](1, 'window closed')
        self.timeline.advance()
        self.assertFalse(runner.active)

    def test_rate_window_delays_next_node_start_after_release(self):
        runner = self.runner({'device': [request(starts_per_period=1, period_seconds=2)]})
        runner.start()
        self.timeline.advance()
        self.complete(self.calls[0])
        self.timeline.advance(1.75)
        self.assertEqual(len(self.calls), 1)
        self.assertIn('频率限制', runner.rows[1]['resource_wait'])
        self.timeline.advance(.25)
        self.assertEqual(len(self.calls), 2)
        self.complete(self.calls[1])
        self.assertFalse(runner.active)

    def test_launch_exception_releases_the_acquired_resource(self):
        runner = self.runner({'device': [request()]}, items=('a',))
        runner.launch = lambda *args: (_ for _ in ()).throw(RuntimeError('launch failed'))
        runner.start()
        self.timeline.advance()
        self.assertFalse(self.pool.held)
        self.assertEqual(runner.rows[0]['status'], 'failed')


if __name__ == '__main__':
    unittest.main()
