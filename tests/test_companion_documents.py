"""The phone edits the actual schedule, with Windows rendering and revision checks."""
import json
import os
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock
from uuid import uuid4

from core.companion.accounts import AccountError, Accounts
from core.companion.api import CompanionAPI
from core.companion.documents import ScheduleDocuments


class DocumentTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.project = self.root / 'demo'
        self.file = self.project / '.worknode' / 'schedule.md'
        self.file.parent.mkdir(parents=True)
        self.original = '# 一 [未开始]\r\n原文\r\n## 同名\r\n子任务\r\n# 二\r\n```powershell\r\n# 不是标题\r\nGet-Date\r\n```\r\n'
        self.file.write_bytes(self.original.encode('utf-8'))
        self.store = ScheduleDocuments(lambda _project, source, document: '<article>' + source + '</article>')

    def test_subtree_edit_preserves_siblings_fences_and_windows_newlines(self):
        snap = self.store.handle(self.project, {'op': 'read', 'path': [0, 0]})
        self.assertEqual(snap['source'], '## 同名\r\n子任务\r\n')
        self.assertEqual([t['path'] for t in snap['tasks']], [[0], [0, 0], [1]])
        source = '## 同名\n子任务\n\n```tasklist\n- [ ] 新增任务\n```\n'
        saved = self.store.handle(self.project, dict(op='save', path=[0, 0], revision=snap['revision'], source=source))
        actual = self.file.read_bytes().decode('utf-8')
        self.assertEqual(actual.split('# 二')[1], self.original.split('# 二')[1])
        self.assertIn('```tasklist\r\n- [ ] 新增任务\r\n```', actual)
        self.assertEqual(saved['source'], source.replace('\n', '\r\n'))
        self.assertIn('```tasklist', saved['html'])
        self.assertTrue(self.store.handle(self.project, dict(path=[0, 0], revision=saved['revision']))['unchanged'])

    def test_conflict_rejects_stale_draft_and_does_not_touch_windows_changes(self):
        snap = self.store.handle(self.project, {'path': [0]})
        self.file.write_text('# 一\n电脑的新修改\n# 二\n保留\n', encoding='utf-8')
        expected = self.file.read_bytes()
        with self.assertRaises(AccountError) as caught:
            self.store.handle(self.project, dict(op='save', path=[0], revision=snap['revision'], source='# 一\n手机的草稿\n'))
        self.assertEqual(caught.exception.status, 409)
        self.assertEqual(self.file.read_bytes(), expected)
        self.assertFalse(list(self.file.parent.glob('.schedule-*.tmp')))

    def test_root_context_and_bom_survive_a_round_trip(self):
        from core.companion.projects import task_context
        self.file.write_bytes(b'\xef\xbb\xbf' + self.original.encode('utf-8'))
        snap = self.store.handle(self.project, {'path': []})
        self.assertIn('子任务', task_context(self.project, (snap['task_id'],)))
        source = snap['source'] + '\n补充内容\n'
        self.store.handle(self.project, dict(op='save', path=[], revision=snap['revision'], source=source))
        self.assertTrue(self.file.read_bytes().startswith(b'\xef\xbb\xbf'))

    def test_authentication_shared_project_boundary_and_single_selection(self):
        api = CompanionAPI([self.project], Accounts(self.root / 'accounts.json'), documents=self.store)
        api.accounts.apply('alice', 'password-123')
        api.accounts.decide('alice', True)
        token, _ = api.accounts.login('alice', 'password-123')
        headers = [('Authorization', 'Bearer ' + token)]
        project = api.projects.snapshots()[0]['id']
        route = f'/v1/projects/{project}/schedule'
        payload = json.dumps({'op': 'read', 'path': [0]}).encode()
        self.assertEqual(api.handle('POST', route, [], payload)[0], 401)
        status, snap = api.handle('POST', route, headers, payload)
        self.assertEqual(status, 200)
        self.assertIn('原文', snap['source'])
        self.assertEqual(api.handle('POST', '/v1/projects/elsewhere/schedule', headers, payload)[0], 404)
        for path in ('../outside', [-1], [True], [0, 0, 0, 0]):
            self.assertEqual(api.handle('POST', route, headers, json.dumps({'path': path}).encode())[0], 400)
        from uuid import uuid4
        task = dict(id=str(uuid4()), project_id=project, prompt='分析', task_ids=[t['id'] for t in snap['tasks'][:2]])
        self.assertEqual(api.handle('POST', '/v1/requests', headers, json.dumps(task).encode())[0], 400)
        api.documents = SimpleNamespace(handle=Mock(side_effect=AttributeError('missing desktop panel')))
        with self.assertLogs('core.companion.api', level='ERROR') as captured:
            status, error = api.handle('POST', route, headers, payload)
        self.assertEqual(status, 500)
        self.assertIn('Windows 端处理失败', error['error'])
        self.assertIn('missing desktop panel', captured.output[0])


class WindowsRenderingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        os.environ.setdefault('QTWEBENGINE_DISABLE_SANDBOX', '1')
        from ui.widgets.markdown_preview import MarkdownPreview
        from PyQt6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication(['phone-preview-test'])
        cls.preview_class = MarkdownPreview

    def test_real_workspace_registry_loads_tasks_and_output_on_the_gui_thread(self):
        from concurrent.futures import ThreadPoolExecutor
        import time
        from PyQt6.QtTest import QTest
        from PyQt6.QtWidgets import QWidget
        from ui.project_workspace import ProjectWorkspace
        from ui.components.schedule_editor import ScheduleEditor
        from ui.companion_documents import CompanionDocuments
        from core.project.schedule_parser import parse_schedule
        from core.ai_module.ai_output import append_session_output

        project = Path(self.enterContext(TemporaryDirectory())).resolve() / 'shared'
        schedule = project / '.worknode' / 'schedule.md'
        schedule.parent.mkdir(parents=True)
        source = '# 当前项目\n\n## 当前任务\n\n```tasklist\n- [ ] 检查同步\n```\n'
        schedule.write_text(source, encoding='utf-8')
        host = QWidget()
        editor = ScheduleEditor(host)
        editor.set_step(parse_schedule(str(schedule)), str(schedule))
        panel = SimpleNamespace(_project=SimpleNamespace(local_path=str(project)), editor=editor)
        ctx = ProjectWorkspace(str(project), host, panel=panel)
        host._workspaces = {name: ProjectWorkspace(name, host, lightweight=True)
                            for name in ('_skill', '_products', '_repositories')}
        host._workspaces[str(project)] = ctx
        host._active_workspace = lambda: ctx
        adapter = CompanionDocuments(host, host)
        api = CompanionAPI([project], Accounts(project.parent / 'accounts.json'), documents=adapter,
                           render_output=adapter.output)
        api.accounts.apply('alice', 'password-123')
        api.accounts.decide('alice', True)
        token, _ = api.accounts.login('alice', 'password-123')
        headers = [('Authorization', 'Bearer ' + token)]
        project_id = api.projects.snapshots()[0]['id']
        pool = ThreadPoolExecutor(max_workers=1)

        def call(method, target, value=None):
            future = pool.submit(api.handle, method, target, headers,
                                 json.dumps(value).encode() if value is not None else b'')
            deadline = time.monotonic() + 8
            while not future.done() and time.monotonic() < deadline:
                QTest.qWait(10)
            self.assertTrue(future.done(), 'The GUI thread must answer the relay worker')
            return future.result()

        try:
            route = f'/v1/projects/{project_id}/schedule'
            status, result = call('POST', route, dict(op='read', path=[]))
            self.assertEqual(status, 200, result)
            self.assertEqual([row['path'] for row in result['tasks']], [[0], [0, 0]])
            self.assertEqual(result['source'].replace('\r\n', '\n'), source)
            self.assertTrue('task-item' in result['html'])
            status, selected = call('POST', route, dict(op='read', path=[0, 0]))
            self.assertEqual(status, 200, selected)
            self.assertEqual(selected['title'], '当前任务')
            self.assertTrue('unchanged' in call('POST', route,
                dict(op='read', path=[0, 0], revision=selected['revision']))[1])
            # Shared projects must load even when no project tab is open on Windows.
            del host._workspaces[str(project)]
            status, result = call('POST', route, dict(op='read', path=[]))
            self.assertEqual(status, 200, result)
            self.assertEqual(len(result['tasks']), 2)
            append_session_output(str(project), 'phone-session', '**Windows 项目输出**')
            status, output = call('GET', f'/v1/projects/{project_id}/output')
            self.assertEqual(status, 200, output)
            self.assertIn('<strong>Windows 项目输出</strong>', output['logs_html'])
        finally:
            pool.shutdown(wait=False, cancel_futures=True)
            host.close()
            host.deleteLater()
            from PyQt6.QtCore import QCoreApplication, QEvent
            QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
            self.app.processEvents()

    def test_rendered_request_and_project_routes_keep_access_boundaries(self):
        from core.ai_module.ai_output import append_session_output
        project = Path(self.enterContext(TemporaryDirectory())).resolve() / 'shared'
        (project / '.worknode').mkdir(parents=True)
        (project / '.worknode' / 'schedule.md').write_text('# 任务\n', encoding='utf-8')
        from ui.companion_documents import CompanionDocuments
        adapter = CompanionDocuments(SimpleNamespace(_workspaces={}, _active_workspace=lambda: None))
        api = CompanionAPI([project], Accounts(project.parent / 'accounts.json'), render_output=adapter.output)
        tokens = {}
        for user in ('alice', 'bob'):
            api.accounts.apply(user, 'password-123')
            api.accounts.decide(user, True)
            tokens[user] = [('Authorization', 'Bearer ' + api.accounts.login(user, 'password-123')[0])]
        key = str(uuid4())
        project_id = api.projects.snapshots()[0]['id']
        api.requests.submit(key, project_id, '检查', 'alice')
        api.requests.transition(key, 'pending', 'running')
        api.requests.output(key, '**正在检查**')
        request_route = '/v1/requests/' + key
        try:
            result = api.handle('GET', request_route, tokens['alice'])
            self.assertEqual(result[0], 200)
            self.assertIn('<strong>正在检查</strong>', result[1]['logs_html'])
            self.assertEqual(api.handle('GET', request_route, tokens['bob'])[0], 404)
            self.assertEqual(api.handle('GET', request_route)[0], 401)
            append_session_output(str(project), 'session-test', '## Windows 日志\n\n**已同步**')
            route = f'/v1/projects/{project_id}/output'
            result = api.handle('GET', route, tokens['bob'])
            self.assertEqual(result[0], 200)
            self.assertIn('<strong>已同步</strong>', result[1]['logs_html'])
            (project / '.worknode' / 'schedule.md').unlink()
            self.assertEqual(api.handle('GET', route, tokens['alice'])[0], 404)
        finally:
            if adapter.preview:
                adapter.preview.close()
                adapter.preview.deleteLater()
            adapter.deleteLater()
            self.app.processEvents()

    def test_output_browser_preserves_folds_scroll_and_streaming_follow(self):
        browser = next((path for path in (Path('C:/Program Files/Google/Chrome/Application/chrome.exe'),
                        Path('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe')) if path.exists()), None)
        if browser is None:
            self.skipTest('Chrome/Edge is unavailable')
        from ui.companion_documents import CompanionDocuments
        from core.output_phases import phase_marker
        from core.ai_module.ai_run_group import build_run_marker
        project = Path(self.enterContext(TemporaryDirectory())).resolve()
        adapter = CompanionDocuments(SimpleNamespace(_workspaces={}, _active_workspace=lambda: None))
        source = build_run_marker('mobile02', '手机 AI 输出', 0) + phase_marker('analysis')
        source += '**检查任务内容**\n\n| 项目 | 结果 |\n| --- | --- |\n| schedule.md 同步 | 通过 |\n\n'
        source += '```python\nprint("Windows rendering")\n```\n'
        try:
            short = adapter._fragment(project, source, source)
            long = short.replace('</div>\n</details>', '<div id="tail">' + '<p>stream line</p>' * 120 + '</div></div>\n</details>')
            assertions = r'''
            function check(value, message) { if (!value) throw new Error(message); }
            function frame() { return new Promise(resolve => setTimeout(resolve, 80)); }
            (async function() {
                try {
                    wbSyncOutput(short, true, true); await frame();
                    var thought = document.querySelector('details.ai-phase-analysis');
                    check(thought.open, 'active analysis expands');
                    thought.querySelector('summary').click();
                    check(!thought.open, 'analysis can collapse');
                    wbSyncOutput(short + '<p>more</p>', true, true); await frame();
                    thought = document.querySelector('details.ai-phase-analysis');
                    check(!thought.open, 'refresh preserves manual collapse');
                    thought.querySelector('summary').click();
                    wbSyncOutput(long, true, true); await frame();
                    check(scrollY > 100, 'new output follows the bottom');
                    scrollTo(0, 100);
                    wbSyncOutput(long + '<p>new tail</p>', true, true); await frame();
                    check(Math.abs(scrollY - 100) < 2, 'reading history does not jump');
                    var before = document.querySelector('table');
                    wbSyncOutput(long + '<p>new tail</p>', true, true); await frame();
                    check(document.querySelector('table') === before, 'unchanged output preserves DOM');
                    wbSyncOutput(short, false, true); await frame(); scrollTo(0, 0);
                    document.body.dataset.testResult = 'passed';
                } catch (error) { document.body.dataset.testResult = 'failed: ' + error.message; }
            })();
            '''
            page = adapter._page('').replace('</body>', '<script>var short=' + json.dumps(short)
                    + ', long=' + json.dumps(long) + ';' + assertions + '</script></body>')
            file = project / 'output-check.html'
            file.write_text(page, encoding='utf-8')
            capture = Path('artifacts/mobile-companion/ai-output-rendered-0.4.1.png').resolve()
            capture.parent.mkdir(parents=True, exist_ok=True)
            result = subprocess.run([str(browser), '--headless', '--disable-gpu', '--no-first-run',
                        '--no-default-browser-check', '--disable-background-networking', '--hide-scrollbars',
                        '--window-size=390,844', '--virtual-time-budget=3000', '--dump-dom',
                        '--user-data-dir=' + str(project / 'browser-profile'), '--screenshot=' + str(capture),
                        file.as_uri()], capture_output=True, timeout=30)
            dom = result.stdout.decode('utf-8', errors='replace')
            marker = dom[dom.find('data-test-result='):dom.find('data-test-result=') + 180]
            self.assertTrue('data-test-result="passed"' in dom, marker or result.stderr[-500:])
        finally:
            if adapter.preview:
                adapter.preview.close()
                adapter.preview.deleteLater()
            adapter.deleteLater()
            self.app.processEvents()

    def test_ai_logs_replay_the_same_windows_cards_phases_and_markdown(self):
        from ui.companion_documents import CompanionDocuments
        from core.output_phases import phase_marker
        from core.ai_module.ai_run_group import build_run_marker, build_run_end_marker
        project = Path(self.enterContext(TemporaryDirectory())).resolve()
        target = self.preview_class()
        adapter = CompanionDocuments(SimpleNamespace(_workspaces={}, _active_workspace=lambda: None))
        try:
            target.append_markdown(build_run_marker('mobile01', '手机任务', 0) + phase_marker('analysis'))
            target.append_markdown('**检查代码**\n\n| 项目 | 状态 |\n| --- | --- |\n| 登录 | 通过 |\n')
            target.append_action_placeholder('read-1', 'Read: main.py')
            target.append_action_result('read-1', 'print("checked")')
            target.append_markdown(phase_marker('summary') + '## 最终结论\n\n已完成。\n' + build_run_end_marker())
            adapter.output_views['phone-request'] = target
            detail = dict(logs='原始流片段', conclusion='## 结果\n\n**全部通过**', state='finished')
            result = adapter.output(project, detail, 'phone-request')
            self.assertEqual(result['logs_html'], target.rendered_content())
            for fragment in ('ai-run-group', 'ai-phase-analysis', 'ai-phase-summary', '<table>',
                             '<strong>检查代码</strong>', 'print(&quot;checked&quot;)'):
                self.assertTrue(fragment in result['logs_html'], fragment)
            self.assertIn('<strong>全部通过</strong>', result['conclusion_html'])
            self.assertEqual(result['logs'], '原始流片段')
            template = adapter.handle(project, {'op': 'template'})['html']
            self.assertIn('function wbSyncOutput', template)
            self.assertIn('.ai-phase-analysis', template)
            # Project journals have no in-memory run view after a restart.
            restored = adapter.output(project, dict(logs=''.join(text for kind, text in target._append_log if kind == 'md'), conclusion=''))
            self.assertIn('ai-phase-analysis', restored['logs_html'])
            self.assertIn('ai-phase-summary', restored['logs_html'])
        finally:
            target.close()
            target.deleteLater()
            if adapter.preview:
                adapter.preview.close()
                adapter.preview.deleteLater()
            adapter.deleteLater()
            self.app.processEvents()

    def test_actions_wait_for_windows_and_stale_execution_is_rejected(self):
        from core.companion.requests import Requests
        from ui.companion_documents import CompanionDocuments
        project = Path(self.enterContext(TemporaryDirectory())).resolve()
        file = project / '.worknode' / 'schedule.md'
        file.parent.mkdir()
        file.write_text('# 选中任务\n正文\n', encoding='utf-8')
        editor = SimpleNamespace(save_if_modified=Mock(return_value=True),
                                 set_step=Mock(), detail_preview=SimpleNamespace(_bridge=Mock()))
        panel = SimpleNamespace(_project=SimpleNamespace(local_path=str(project)), editor=editor,
                                work_tree=Mock())
        host = SimpleNamespace(_workspaces={'project': SimpleNamespace(panel=panel)})
        adapter = CompanionDocuments(host)
        adapter.documents = ScheduleDocuments()
        inbox = Requests()
        revision = adapter.handle(project, {'path': [0]})['revision']
        key = str(uuid4())
        value = dict(op='action', path=[0], revision=revision, id=key,
                     method='onTaskRun', args=['任务'])
        context = dict(owner='alice', project_id='demo', requests=inbox)
        self.assertEqual(adapter.handle(project, value, **context), dict(id=key, state='pending'))
        editor.detail_preview._bridge.onTaskRun.assert_not_called()
        self.assertEqual(len(inbox.pending()), 1)
        self.assertEqual(adapter.handle(project, value, **context)['state'], 'pending')
        self.assertEqual(len(inbox.pending()), 1)
        action = inbox.detail(key, 'alice')['action']
        adapter.execute(project, action)
        editor.detail_preview._bridge.onTaskRun.assert_called_once_with('任务')
        self.assertEqual(editor.set_step.call_args.args[0].source_path, (0,))
        file.write_text('# 选中任务\nWindows 后续编辑\n', encoding='utf-8')
        with self.assertRaises(AccountError):
            adapter.execute(project, action)
        editor.detail_preview._bridge.onTaskRun.assert_called_once()
        adapter.deleteLater()

    def test_rendered_output_cannot_read_files_outside_shared_resources(self):
        from ui.companion_documents import CompanionDocuments
        from core.md_plugins.builtins import build_output_html
        directory = Path(self.enterContext(TemporaryDirectory())).resolve()
        project = directory / 'project'
        (project / '.worknode').mkdir(parents=True)
        outside = directory / 'private.txt'
        outside.write_text('PRIVATE-NOT-SHARED-123', encoding='utf-8')
        inside = project / 'report.txt'
        inside.write_text('SHARED-REPORT-456', encoding='utf-8')
        source = f'# 任务\n@OUTPUT {outside.as_posix()}\n@OUTPUT report.txt\n'
        (project / '.worknode' / 'schedule.md').write_text(source, encoding='utf-8')
        adapter = CompanionDocuments(SimpleNamespace(_workspaces={}, _active_workspace=lambda: None))
        try:
            result = adapter.handle(project, {'path': [0]})
            self.assertNotIn('PRIVATE-NOT-SHARED-123', result['html'])
            self.assertIn('SHARED-REPORT-456', result['html'])
            # The phone's guard is scoped: normal desktop rendering still works.
            self.assertIn('PRIVATE-NOT-SHARED-123', build_output_html(str(outside)))
        finally:
            if adapter.preview:
                adapter.preview.close()
                adapter.preview.deleteLater()
            adapter.deleteLater()
            self.app.processEvents()

    def test_phone_uses_the_windows_renderer_and_same_html_styles(self):
        from ui.companion_documents import CompanionDocuments
        directory = self.enterContext(TemporaryDirectory())
        project = Path(directory).resolve()
        (project / '.worknode').mkdir()
        source = '# 当前任务\n\n```tasklist\n- [ ] 验证同步\n```\n\n```powershell\nGet-Date\n```\n'
        (project / '.worknode' / 'schedule.md').write_text(source, encoding='utf-8')
        host = SimpleNamespace(_workspaces={}, _active_workspace=lambda: None)
        bridge = CompanionDocuments(host)
        try:
            result = bridge.handle(project, {'op': 'read', 'path': [0]})
            preview = bridge.preview
            preview._code_blocks = []
            expected = preview._markdown_to_html(source)
            self.assertTrue(expected in result['html'], 'Phone content must come from the actual Windows renderer')
            self.assertIn('task-item', result['html'])
            self.assertIn('collapsible-code-block', result['html'])
            self.assertIn('CompanionBridge.postMessage', result['html'])
            self.assertNotIn('src="qrc:///qtwebchannel', result['html'])
        finally:
            if bridge.preview:
                bridge.preview.close()
                bridge.preview.deleteLater()
            bridge.deleteLater()
            self.app.processEvents()


if __name__ == '__main__':
    unittest.main()
