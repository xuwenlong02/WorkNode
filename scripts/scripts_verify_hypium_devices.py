"""Device discovery and replay selection; never operates a real device."""
import os
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from core.ai_module.mcp.hypium_tool.devices import list_devices
from core.ai_module.mcp.hypium_tool import server
from core.testing.test_evidence import replay_prompt
from ui.start_work import StartWorkPanel


class DevicesTest(unittest.TestCase):
    def test_discovery(self):
        for output, expected in [('A\r\nB\r\nA\r\n', ['A', 'B']),
                                 ('[Empty]\n', []), ('', []),
                                 ('127.0.0.1:5555\n', ['127.0.0.1:5555'])]:
            with patch('subprocess.run', return_value=SimpleNamespace(
                    returncode=0, stdout=output, stderr='')) as run:
                self.assertEqual(list_devices()['devices'], expected)
                self.assertEqual(run.call_args.args[0], ['hdc', 'list', 'targets'])
                self.assertEqual(run.call_args.kwargs['timeout'], 15)

    def test_discovery_failures(self):
        for error in [FileNotFoundError(), subprocess.TimeoutExpired('hdc', 15)]:
            with patch('subprocess.run', side_effect=error), self.assertRaises(RuntimeError):
                list_devices()
        for result in [SimpleNamespace(returncode=1, stdout='', stderr='offline'),
                       SimpleNamespace(returncode=0, stdout='[Fail] no server', stderr='')]:
            with patch('subprocess.run', return_value=result), self.assertRaises(RuntimeError):
                list_devices()

    def test_mcp_exposes_discovery(self):
        self.assertIn('mcp__hypium__hypium_list_devices', server.HYPIUM_TOOL_NAMES)
        spec = next(t for t in server._TOOLS if t['name'] == 'hypium_list_devices')
        self.assertIs(spec['func'], list_devices)
        self.assertNotIn('hypium_list_devices', server._BATCH_OPERATIONS)

    def panel(self, busy=False):
        self.runs, self.messages = [], []
        return SimpleNamespace(
            _project=object(), _any_run_alive=lambda: busy,
            ai_output_signal=SimpleNamespace(emit=self.messages.append),
            _dispatch_ai_run=lambda *a, **kw: self.runs.append((a, kw)),
        )

    def test_one_device_no_prompt(self):
        panel = self.panel()
        with patch('ui.start_work.QInputDialog.getItem') as choose:
            StartWorkPanel._start_replay_on_device(panel, {'steps': []}, ['ONLY-SN'])
            choose.assert_not_called()
        self.assertEqual(len(self.runs), 1)
        self.assertIn('ONLY-SN', self.runs[0][0][0])
        self.assertIn('不得换设备或再次询问 SN', self.runs[0][0][0])

    def test_multiple_devices_selected_sn(self):
        panel = self.panel()
        with patch('ui.start_work.QInputDialog.getItem', return_value=('SECOND', True)) as choose:
            StartWorkPanel._start_replay_on_device(panel, {'steps': []}, ['FIRST', 'SECOND'])
            self.assertEqual(choose.call_args.args[3], ['FIRST', 'SECOND'])
            self.assertFalse(choose.call_args.args[5])  # list selection, not free text
        self.assertIn('SECOND', self.runs[0][0][0])
        self.assertNotIn('FIRST', self.runs[0][0][0])

    def test_cancel_empty_or_busy_does_not_run(self):
        panel = self.panel()
        with patch('ui.start_work.QInputDialog.getItem', return_value=('FIRST', False)):
            StartWorkPanel._start_replay_on_device(panel, {}, ['FIRST', 'SECOND'])
        self.assertFalse(self.runs)
        StartWorkPanel._start_replay_on_device(panel, {}, [])
        self.assertFalse(self.runs)
        panel = self.panel(busy=True)
        StartWorkPanel._start_replay_on_device(panel, {}, ['ONLY'])
        self.assertFalse(self.runs)

    def test_lookup_is_background_and_ignores_switched_project(self):
        panel = self.panel()
        selected = []
        panel._start_replay_on_device = lambda *args: selected.append(args)
        with patch('utils.async_worker.run_cpu', return_value=object()) as worker:
            StartWorkPanel._discover_replay_device(panel, {'steps': []})
            self.assertIs(worker.call_args.args[0], list_devices)
            StartWorkPanel._discover_replay_device(panel, {})
            self.assertEqual(worker.call_count, 1)
            panel._project = object()
            worker.call_args.args[1]({'devices': ['ONLY']})
            self.assertFalse(selected)
            self.assertIsNone(panel._replay_device_lookup)

    def test_new_card_prompt_discovers_instead_of_manual_sn(self):
        prompt = replay_prompt({'steps': []})
        self.assertIn('hypium_list_devices', prompt)
        self.assertIn('多台时让用户从设备列表选择', prompt)
        self.assertNotIn('先请用户明确真机设备 SN', prompt)


if __name__ == '__main__':
    unittest.main(verbosity=2)
