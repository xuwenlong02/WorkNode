"""Fresh pipeline runs preserve history and cannot affect another invocation."""
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
import json
import re
import shutil
import subprocess
from unittest.mock import Mock, patch

from core.ai_module import flow_run_store as store
from core.md_plugins import flowchart_ai as flow
from core.md_plugins.builtins import build_flow_call_site_html
from core.md_plugins.task_list import STATUS_PENDING
from ui.components.schedule_editor import ScheduleEditor
from ui.pipeline_restart import restart_pipeline
from ui.widgets.markdown_preview import MarkdownPreview, _JsBridge


class RestartTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = temporary.name
        self.chart = flow.parse_flowchart_content('[✓] A: 检查\n[🤖] B: 构建\nA --> B', name='流程')
        self.block = flow.build_flow_state_fence('流程', self.chart, '任务甲')
        self.other = flow.build_flow_state_fence('流程', self.chart, '任务乙')

    def seed(self, task='任务甲', site=''):
        store.ensure_run_state(self.root, '流程', task, 'fingerprint', site, session_title=task or site)
        store.save_session_id(self.root, '流程', task, 'old-session-' + task + site, site)
        store.save_node_conclusion(self.root, '流程', task, 'A', '上次结论', site)

    def editor(self, source=None, save_ok=True):
        editor = SimpleNamespace(editor_text=source or self.block, save=Mock(return_value=save_ok))
        editor.detail_edit = SimpleNamespace(toPlainText=lambda: editor.editor_text,
            blockSignals=Mock(), setPlainText=lambda text: setattr(editor, 'editor_text', text))
        editor.detail_preview = SimpleNamespace(_flow_start_scroll=None, web=None, set_markdown=Mock())
        editor._display_flow_state_text = lambda text: ScheduleEditor._display_flow_state_text(editor, text)
        editor.reset_flow_state = lambda chart, task: ScheduleEditor.reset_flow_state(editor, chart, task)
        return editor

    def test_completed_flow_keeps_restart_button_without_resume_button(self):
        state = flow.find_flow_state(self.block, '流程', '任务甲', exact=True)
        html = build_flow_call_site_html(self.chart, state, None, '流程', '任务甲')
        self.assertIn('class="flow-restart-btn"', html)
        self.assertIn('onFlowRunClick(this, true)', html)
        self.assertNotIn('onFlowRunClick(this)"', html)
        self.assertIn('查看AI分析', html)

    def test_reset_chart_is_a_copy_and_original_definition_is_unchanged(self):
        fresh = flow.reset_flow_progress(self.chart)
        self.assertEqual([n.status for n in fresh.nodes], [STATUS_PENDING, STATUS_PENDING])
        self.assertEqual([n.status for n in self.chart.nodes], ['done', 'ai_done'])

    def test_bulk_reset_preserves_other_tasks_comments_newlines_and_adds_missing_node(self):
        block = self.block.replace('- [🤖] B\n', '').replace('- [✓] A', '  - [✓] A')
        source = ('before\n' + block + '\n' + self.other + '\nafter\n').replace('\n', '\r\n')
        updated = flow.update_flow_state_entries(source, '流程', '任务甲', {'A': 'pending', 'B': 'pending'}, exact=True)
        self.assertIn(self.other.replace('\n', '\r\n'), updated)
        self.assertEqual(flow.find_flow_state_status(updated, '流程', 'A', '任务甲', exact=True), 'pending')
        self.assertEqual(flow.find_flow_state_status(updated, '流程', 'B', '任务甲', exact=True), 'pending')
        self.assertIn('  - [ ] A\r\n', updated)
        self.assertEqual(updated.replace('\r\n', '').count('\n'), 0)
        self.assertTrue(updated.startswith('before\r\n') and updated.endswith('after\r\n'))

    def test_restart_archives_session_results_progress_and_isolates_other_task(self):
        self.seed(); self.seed('任务乙')
        editor = self.editor(self.block + '\n' + self.other)
        archive = Path(restart_pipeline(editor, self.root, flow.reset_flow_progress(self.chart), '任务甲'))
        self.assertEqual((archive / 'session.txt').read_text(encoding='utf-8'), 'old-session-任务甲')
        self.assertEqual((archive / 'nodes/A.md').read_text(encoding='utf-8'), '上次结论')
        self.assertEqual((archive / 'progress.md').read_text(encoding='utf-8'), self.block + '\n')
        self.assertEqual(store.read_session_id(self.root, '流程', '任务甲'), '')
        self.assertEqual(store.read_node_conclusion(self.root, '流程', '任务甲', 'A'), '')
        self.assertEqual(store.read_session_id(self.root, '流程', '任务乙'), 'old-session-任务乙')
        self.assertIn(self.other, editor.editor_text)
        self.assertEqual(flow.find_flow_state_status(editor.editor_text, '流程', 'A', '任务甲', exact=True), 'pending')
        self.assertEqual(store.session_titles(self.root)['old-session-任务甲'], '任务甲')

    def test_prose_step_archive_does_not_touch_another_steps_session(self):
        self.seed('', '步骤一'); self.seed('', '步骤二')
        editor = self.editor(flow.build_flow_state_fence('流程', self.chart))
        restart_pipeline(editor, self.root, self.chart, '', '步骤一')
        self.assertEqual(store.read_session_id(self.root, '流程', '', '步骤一'), '')
        self.assertEqual(store.read_session_id(self.root, '流程', '', '步骤二'), 'old-session-步骤二')

    def test_save_failure_restores_progress_and_session(self):
        self.seed()
        editor = self.editor(save_ok=False)
        with self.assertRaisesRegex(OSError, '进度未保存'):
            restart_pipeline(editor, self.root, self.chart, '任务甲')
        self.assertEqual(editor.editor_text, self.block)
        self.assertEqual(store.read_session_id(self.root, '流程', '任务甲'), 'old-session-任务甲')
        self.assertEqual(store.read_node_conclusion(self.root, '流程', '任务甲', 'A'), '上次结论')

    def test_archive_failure_cannot_reset_progress(self):
        self.seed(); editor = self.editor()
        with patch.object(store.os, 'rename', side_effect=PermissionError('文件占用')):
            with self.assertRaises(PermissionError):
                restart_pipeline(editor, self.root, self.chart, '任务甲')
        self.assertFalse(editor.save.called)
        self.assertEqual(editor.editor_text, self.block)
        self.assertEqual(store.read_session_id(self.root, '流程', '任务甲'), 'old-session-任务甲')

    def test_all_pending_still_starts_fresh_and_repeated_archive_names_are_unique(self):
        self.seed()
        editor = self.editor()
        first = restart_pipeline(editor, self.root, self.chart, '任务甲')
        self.seed()
        second = restart_pipeline(editor, self.root, self.chart, '任务甲')
        self.assertNotEqual(first, second)
        self.assertTrue(Path(first).is_dir() and Path(second).is_dir())
        self.assertEqual(editor.save.call_count, 2)

    def test_missing_invocation_cannot_archive_session(self):
        self.seed(); editor = self.editor(self.other)
        with self.assertRaisesRegex(OSError, '找不到'):
            restart_pipeline(editor, self.root, self.chart, '任务甲')
        self.assertEqual(store.read_session_id(self.root, '流程', '任务甲'), 'old-session-任务甲')

    def test_bridge_forwards_restart_with_viewport_and_preserves_normal_run_signal(self):
        bridge = _JsBridge()
        received = []
        bridge.flow_restart_requested.connect(lambda *args: received.append(args))
        bridge.onFlowRestart('流程', '任务甲', '{"y":120}')
        self.assertEqual(received, [('流程', '任务甲', '{"y":120}')])
        preview = SimpleNamespace(decode_scroll_restore=lambda value: json.loads(value),
            flow_run_requested=SimpleNamespace(emit=Mock()),
            flow_restart_requested=SimpleNamespace(emit=Mock()))
        MarkdownPreview._on_flow_run_view(preview, '流程', '任务甲', '{"y":120}', restart=True)
        preview.flow_restart_requested.emit.assert_called_once_with('流程', '任务甲')
        self.assertFalse(preview.flow_run_requested.emit.called)
        self.assertIsNone(preview._flow_start_scroll)

    def test_javascript_restart_routing_and_scoped_button_state(self):
        node = shutil.which('node')
        if not node:
            self.skipTest('Node.js unavailable')
        source = Path('ui/widgets/markdown_preview.py').read_text(encoding='utf-8')
        click = re.search(r'function onFlowRunClick\(btn, restart\) \{[\s\S]*?\n        \}', source)[0]
        scripts = []
        preview = SimpleNamespace(_last_pipeline_states={}, _page_ready=True,
            web=SimpleNamespace(page=lambda: SimpleNamespace(runJavaScript=scripts.append)))
        for state in ['running', 'halted', 'done']:
            MarkdownPreview.update_flow_pipeline_state(preview, '流程', state, task_title='任务甲')
        code = r'''
const assert = require('node:assert/strict');
const data = JSON.parse(require('node:fs').readFileSync(0, 'utf8'));
let calls = [];
const bridge = {onFlowRun: (...v) => calls.push(['run', ...v]),
                onFlowRestart: (...v) => calls.push(['restart', ...v])};
const flowOwner = () => ({name:'流程', task:'任务甲'});
const wbScrollAnchor = () => 'viewport';
eval(data.click);
const button = (kind, task) => ({disabled:false, textContent:kind,
    getAttribute: key => key === 'data-flow-name' ? '流程' : task,
    closest: () => null, setAttribute: function(){this.disabled=true},
    removeAttribute: function(){this.disabled=false},
    classList:{contains: v => v === kind, remove(){}, add(){}}});
const run = button('flow-run-btn', '任务甲');
const restart = button('flow-restart-btn', '任务甲');
const other = button('flow-restart-btn', '任务乙');
const prose = button('flow-restart-btn', '');
onFlowRunClick(run); onFlowRunClick(restart, true);
assert.deepEqual(calls, [['run','流程','任务甲','viewport'], ['restart','流程','任务甲','viewport']]);
const document = {querySelectorAll: () => [run,restart,other,prose]};
eval(data.scripts[0]);
assert(run.disabled && restart.disabled && !other.disabled && !prose.disabled);
onFlowRunClick(restart, true); assert.equal(calls.length, 2);
for (const script of data.scripts.slice(1)) {
    eval(script); assert(!run.disabled && !restart.disabled);
    assert.equal(restart.textContent, 'flow-restart-btn');
}
'''
        result = subprocess.run([node, '-e', code], input=json.dumps(dict(click=click, scripts=scripts)),
                                text=True, capture_output=True, timeout=15)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == '__main__':
    unittest.main()
