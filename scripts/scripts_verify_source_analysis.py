"""Offline regression checks for source-owned analysis routing and persistence."""
import ast
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PyQt6.QtWidgets import QApplication, QWidget, QPushButton
from core.analysis_owner import owner_key, analysis_button
from core.ai_module.ai_run_group import build_run_marker, build_run_end_marker
from ui.source_analysis import SourceAnalysis

app = QApplication.instance() or QApplication([])


class Preview(QWidget):
    def set_project_path(self, root):
        self.root = root

    def set_markdown(self, text):
        self.text = text

    def append_markdown(self, text):
        self.text += text

    def set_active_run(self, run):
        return ''


def output_host():
    # Exercise the production routing slots without constructing the full app.
    tree = ast.parse(Path('ui/main_window.py').read_text(encoding='utf-8'))
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'MainWindow')
    names = {'_persist_ai_text', '_display_ai', '_begin_run_group', '_end_run_group',
             '_handle_permission_request', '_handle_ask_user'}
    funcs = [n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name in names]
    namespace = dict(ProjectWorkspace=object, append_session_output=Mock(),
                     build_run_marker=build_run_marker, build_run_end_marker=build_run_end_marker)
    for fn in funcs:
        exec(compile(ast.Module([fn], []), 'ui/main_window.py', 'exec'), namespace)
    host = SimpleNamespace(_maybe_raise_ai_dock=Mock(), _session_id_of=lambda ctx: 'main',
                           _set_output_phase=Mock(), _display_ai=Mock(),
                           _append_ai_output_ctx=Mock(), append_log=Mock())
    for name in names:
        setattr(host, name, namespace[name].__get__(host))
    return host, namespace['append_session_output']


class AnalysisTests(unittest.TestCase):
    def test_stop_halts_scheduler_and_inflight_clients_before_background_join(self):
        from core.ai_module.client import run_client_key
        with tempfile.TemporaryDirectory() as root:
            manager = SourceAnalysis(root, preview_factory=Preview)
            target = manager.target(owner_key('flow', 'Review', 'Task'))
            other = manager.target(owner_key('flow', 'Other', 'Task'))
            target._source_analysis_runs = {'a': 'workspace', 'b': 'workspace'}
            other._source_analysis_runs = {'other': 'workspace'}
            events, workers = [], []
            def halt():
                events.append('halt')
                target._source_analysis_runs.clear()  # Simulate synchronous finished cleanup.
            target._source_analysis_cancel = halt
            def background(fn, done, error=None):
                workers.append((fn, done))
                return object()
            with patch('core.ai_module.request_stop_claude', side_effect=lambda k: events.append(k)) as immediate, \
                 patch('core.ai_module.stop_claude') as stop_client, \
                 patch('utils.async_worker.run_cpu', side_effect=background):
                button = target._source_analysis_dialog.findChild(QPushButton)
                button.click()
                self.assertEqual(events, [run_client_key('workspace', 'a'), run_client_key('workspace', 'b'), 'halt'])
                self.assertFalse(button.isEnabled())
                self.assertEqual(len(workers), 1)
                workers[0][0]()
                self.assertEqual(stop_client.call_count, 2)
                self.assertEqual(other._source_analysis_runs, {'other': 'workspace'})
                workers[0][1](None)
                self.assertTrue(button.isEnabled())
                self.assertFalse(target._source_analysis_stopping)

    def test_stop_without_scheduler_uses_the_same_immediate_cancel_path(self):
        from core.ai_module.client import run_client_key
        with tempfile.TemporaryDirectory() as root:
            target = SourceAnalysis(root, preview_factory=Preview).target(owner_key('task', 'Task'))
            target._source_analysis_runs = {'run': 'workspace'}
            with patch('core.ai_module.request_stop_claude') as immediate, \
                 patch('core.ai_module.stop_claude') as stop_client, \
                 patch('utils.async_worker.run_cpu') as worker:
                target._source_analysis_dialog.findChild(QPushButton).click()
                immediate.assert_called_once_with(run_client_key('workspace', 'run'))
                worker.call_args.args[0]()
                stop_client.assert_called_once_with(run_client_key('workspace', 'run'))

    def test_immediate_stop_only_marks_exact_client_and_releases_pending_bridges(self):
        import core.ai_module.client as module
        a, b = module.ClaudeAIClient(), module.ClaudeAIClient()
        a._ask_bridge, a._perm_bridge = Mock(), Mock()
        with patch.object(module, '_clients', {'workspace::a': a, 'workspace::b': b}), \
             patch.object(a, '_schedule_interrupt') as interrupt:
            self.assertTrue(module.request_stop_claude('workspace::a'))
            self.assertTrue(a.is_cancelled)
            self.assertFalse(b.is_cancelled)
            interrupt.assert_called_once()
            a._ask_bridge.cancel_all.assert_called_once()
            a._perm_bridge.cancel_all.assert_called_once()

    def test_ordinary_tasks_have_no_analysis_button_in_either_renderer(self):
        from core.md_plugins.builtins import build_tasklist_html
        from core.md_plugins.task_list import TaskEntry
        from ui.widgets.markdown_preview import MarkdownPreview
        tasks = [TaskEntry(title='First'), TaskEntry(title='Second')]
        fence_html = build_tasklist_html(tasks)
        prose_html = MarkdownPreview._build_task_list_html(SimpleNamespace(), tasks, {})
        for rendered in (fence_html, prose_html):
            self.assertNotIn('data-analysis-owner', rendered)
            self.assertIn('First', rendered)
            self.assertIn('Second', rendered)
        flow_html = build_tasklist_html([TaskEntry(title='Manual flow', body='@FLOW Review')])
        self.assertIn('data-analysis-owner', flow_html)

    def test_receipts_do_not_take_ownership_of_mainline(self):
        import functools
        from unittest.mock import patch
        tree = ast.parse(Path('ui/start_work.py').read_text(encoding='utf-8'))
        cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'StartWorkPanel')
        fn = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == '_run_ai_with_prompt')
        def assigns(node, name):
            return isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets)
        start = next(i for i, n in enumerate(fn.body) if assigns(n, 'source_owner'))
        end = next(i for i, n in enumerate(fn.body) if assigns(n, 'completion_report'))
        panel = SimpleNamespace(ai_output_signal=SimpleNamespace(emit=Mock()), _analysis_log=Mock())
        namespace = dict(self=panel, functools=functools, analysis_owner='', holds_session=True,
                         session_sink=None, receipts={'one': SimpleNamespace(title='First'),
                                                     'two': SimpleNamespace(title='Second')})
        with patch('ui.source_analysis.manager_for') as manager:
            exec(compile(ast.Module(fn.body[start:end], []), 'ui/start_work.py', 'exec'), namespace)
            manager.assert_not_called()
        self.assertTrue(namespace['holds_session'])
        self.assertIsNone(namespace['session_sink'])
        self.assertIs(namespace['emit'], panel.ai_output_signal.emit)

    def test_close_reopen_and_disk_restore(self):
        with tempfile.TemporaryDirectory() as root:
            manager = SourceAnalysis(root, Preview)
            owner = owner_key('task', 'Task', 'Step')
            view = manager.target(owner)
            manager.append(owner, 'First result\n')
            manager.show(owner)
            view._source_analysis_dialog.close()
            manager.append(owner, 'Still running\n')
            self.assertIs(manager.target(owner), view)
            restored = SourceAnalysis(root, Preview).target(owner)
            self.assertEqual(restored.text, 'First result\nStill running\n')

    def test_project_and_concurrent_item_isolation(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            ma, mb = SourceAnalysis(a, Preview), SourceAnalysis(b, Preview)
            x, y = owner_key('loop', 'Build', 1, 'A'), owner_key('loop', 'Build', 2, 'B')
            ma.append(x, 'A1')
            ma.append(y, 'B1')
            ma.append(x, 'A2')
            mb.append(x, 'Other project')
            self.assertEqual(ma.target(x).text, 'A1A2')
            self.assertEqual(ma.target(y).text, 'B1')
            self.assertEqual(mb.target(x).text, 'Other project')

    def test_loop_item_analysis_follows_the_item_not_its_position(self):
        """循环容器前面插入元素后，原来那项的序号变了：它的 AI 分析记录跟着元素走（2026-12-04）。"""
        from hashlib import sha256
        with tempfile.TemporaryDirectory() as root:
            manager = SourceAnalysis(root, Preview)
            manager.append(owner_key('loop', 'Build', 4, 'repo-d'), 'done earlier\n')
            later = owner_key('loop', 'Build', 9, 'repo-d')       # 同一项排到了第 9 位
            self.assertEqual(manager.target(later).text, 'done earlier\n')
            self.assertEqual(SourceAnalysis(root, Preview).target(later).text, 'done earlier\n')
            self.assertEqual(manager.target(owner_key('loop', 'Build', 9, 'repo-e')).text, '')
            self.assertEqual(manager.target(owner_key('loop', 'Build', 4, 'repo-e')).text, '')
            self.assertEqual(manager.target(owner_key('loop', 'Other loop', 4, 'repo-d')).text, '')
        # 改动之前写的记录：文件按带序号的键命名、索引里没有它，换了序号也找得回来
        with tempfile.TemporaryDirectory() as root:
            legacy = owner_key('loop', 'Build', 1, 'repo-a')
            folder = Path(root) / '.worknode/source-analysis'
            folder.mkdir(parents=True)
            (folder / (sha256(legacy.encode()).hexdigest() + '.md')).write_text('legacy output\n', encoding='utf-8')
            self.assertEqual(SourceAnalysis(root, Preview).target(owner_key('loop', 'Build', 3, 'repo-a')).text, 'legacy output\n')
            self.assertEqual(SourceAnalysis(root, Preview).target(owner_key('loop', 'Build', 3, 'repo-b')).text, '')

    def test_multi_task_request_alias_survives_restart(self):
        with tempfile.TemporaryDirectory() as root:
            manager = SourceAnalysis(root, Preview)
            x, y = owner_key('task', 'A', 'S'), owner_key('task', 'B', 'S')
            view = manager.target(x, aliases=[y])
            manager.append(x, 'Shared request')
            self.assertIs(manager.target(y), view)
            self.assertEqual(SourceAnalysis(root, Preview).target(y).text, 'Shared request')

    def test_custom_stream_and_markers_never_persist_to_main_panel(self):
        with tempfile.TemporaryDirectory() as root:
            manager = SourceAnalysis(root, Preview)
            view = manager.target(owner_key('flow', 'F', '', 'S'))
            rs = SimpleNamespace(target=view, run_id='r1', session_id='sid', label='Node', color_idx=0)
            ctx = SimpleNamespace(ai_output=SimpleNamespace(owns=lambda _: False),
                                  display_target=lambda _: view, run=lambda _: rs)
            host, central = output_host()
            host._begin_run_group(ctx, rs)
            host._display_ai(ctx, 'Analysis body', 'r1')
            host._end_run_group(ctx, view, rs, 'r1', 'done')
            saved = Path(view._ai_output_path).read_text(encoding='utf-8')
            self.assertIn('Analysis body', saved)
            self.assertIn(build_run_marker('r1', 'Node', 0), saved)
            self.assertIn(build_run_end_marker('done'), saved)
            central.assert_not_called()

    def test_owner_button_escapes_html(self):
        button = analysis_button('task', '\"><script>bad()</script>')
        self.assertNotIn('<script>', button)
        self.assertIn('onViewAnalysis', button)

    def test_blocking_cards_open_source_and_connect_answers(self):
        import json
        target = SimpleNamespace(_source_analysis_dialog=Mock(), set_active_run=Mock(),
                                 append_permission=Mock(), append_ask_user=Mock())
        tabs = SimpleNamespace(owns=lambda _: False, show_view=Mock())
        ctx = SimpleNamespace(ai_output=tabs, display_target=lambda _: target)
        host, _ = output_host()
        host._take_run = lambda *args: SimpleNamespace(session_id='sid')
        host._connect_target_answer_signals = Mock()
        host._pending_permission_meta = {}
        host._pending_ask_meta = {}
        host._card_ui_hidden = lambda _: False
        host._handle_permission_request(ctx, 'run', 'permission', json.dumps(
            {'tool_name': 'Bash', 'input': {'command': 'pwd', 'description': 'Check location'}}))
        host._handle_ask_user(ctx, 'run', 'question', json.dumps({'questions': []}))
        self.assertEqual(target._source_analysis_dialog.show.call_count, 2)
        self.assertEqual(host._connect_target_answer_signals.call_count, 2)
        target.append_permission.assert_called_once()
        target.append_ask_user.assert_called_once()
        tabs.show_view.assert_not_called()

    def test_preview_resolves_step_scope_and_card_project(self):
        from unittest.mock import patch
        from ui.widgets.markdown_preview import MarkdownPreview
        preview = SimpleNamespace(_project_path='project', _analysis_source_scope='Step')
        manager = Mock()
        with patch('ui.source_analysis.manager_for', return_value=manager) as factory:
            MarkdownPreview._view_source_analysis(preview, owner_key('task', 'Task'))
            manager.show.assert_called_with(owner_key('task', 'Task', 'Step'))
            MarkdownPreview._view_source_analysis(preview, owner_key('flow', 'Flow', ''))
            manager.show.assert_called_with(owner_key('flow', 'Flow', '', 'Step'))
            with patch('core.ai_module.pending_questions.card_project', return_value='card-project'):
                MarkdownPreview._view_source_analysis(preview, owner_key('card', 'qid'))
                factory.assert_called_with('card-project')


if __name__ == '__main__':
    unittest.main()
