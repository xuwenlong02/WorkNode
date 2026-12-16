"""Run status is provider-neutral and does not retain request or output contents."""
import tempfile
import unittest
from unittest.mock import patch

from core.ai_module.client import run_ai
from core.ai_module.config import AIConfig
from core.ai_module.run_tracker import RunTracker


class RunTrackerTests(unittest.TestCase):
    def test_projects_are_isolated_and_snapshots_are_copies(self):
        with tempfile.TemporaryDirectory() as root:
            tracker = RunTracker(clock=lambda: 1000)
            first = tracker.begin('a', project_root=root, provider='claude')
            tracker.begin('b', project_root=root + '-other', provider='chatgpt')
            tracker.output(first, 'system:sdd')
            self.assertEqual(tracker.active_for(root), [{'phase': 'planning', 'elapsed': 0}])
            tracker.active_for(root)[0]['phase'] = 'changed'
            self.assertEqual(tracker.active_for(root)[0]['phase'], 'planning')
            tracker.output(first, 'system:waiting')
            tracker.output(first, 'system:waiting', has_text=False)
            self.assertEqual(tracker.active_for(root)[0]['phase'], 'running')

    def test_old_completion_cannot_finish_replacement(self):
        tracker = RunTracker()
        old = tracker.begin('same', project_root='demo', provider='claude')
        new = tracker.begin('same', project_root='demo', provider='claude')
        tracker.output(old, 'thinking')
        tracker.finish(old, 1)
        self.assertEqual(tracker.active_for('demo')[0]['phase'], 'starting')
        tracker.finish(new, 0, cancelled=True)
        self.assertEqual(tracker.active_for('demo'), [])
        self.assertEqual(tracker.result('same'), 'stopped')
        tracker.finish(new, 0)
        self.assertEqual(tracker.result('same'), 'stopped')

    def test_real_entry_point_relays_original_callbacks(self):
        tracker = RunTracker()
        seen = []
        with tempfile.TemporaryDirectory() as project:
            class Fake:
                _cancelled = False

                def run(self, **callbacks):
                    callbacks['on_output']('private payload', 'assistant_stream(1)')
                    self_snapshot = tracker.active_for(project)
                    seen.extend(self_snapshot)
                    callbacks['on_finished'](0)

            with patch('core.ai_module.run_tracker._tracker', tracker), patch('core.ai_module.client._get_client', return_value=Fake()):
                run_ai('private prompt', AIConfig(cwd=project), client_key='ws::demo',
                       on_output=lambda *a: seen.append(a), on_finished=seen.append)
            self.assertEqual(seen, [('private payload', 'assistant_stream(1)'), {'phase': 'responding', 'elapsed': 0}, 0])
            self.assertEqual(tracker.result('ws::demo'), 'finished')
