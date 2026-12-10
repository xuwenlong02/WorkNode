"""Real threaded follow-up lifecycle plus the shared composer, without model requests."""
import asyncio
import json
import os
import sys
import tempfile
import threading
import unittest
from dataclasses import replace
from functools import partial
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from core.ai_module import client as clients
from core.ai_module.claude.client import ClaudeAIClient
from core.ai_module.config import AIConfig
from core.ai_module.runtime import ThreadedAIClient
from core.ai_module.live_prompts import LivePrompts, TurnEnded
from core.ai_module.shared_conversations import SharedConversation, shared_messages
from core.ai_module.session_providers import record_session_provider
from core.bridge.permission import PermissionBridge
from core.bridge.specification import SpecificationBridge
from claude_agent_sdk import ResultMessage, UserMessage
from tests.test_ai_providers import fixture_config, FIXTURE
from ui.components.ai_assistant import AIAssistant
from ui.main_window import MainWindow
from ui.project_workspace import ProjectWorkspace
from ui.work_products.ai_runner import ProductsAIRunner
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QMainWindow, QPushButton, QWidget


class PromptClient(ThreadedAIClient):
    def __init__(self, provider='claude', *, fail=False):
        self._provider_name = provider
        self._thread = None
        self.started = threading.Event()
        self.release = threading.Event()
        self.received = []
        self.cleaned = []
        self.fail = fail
        self.omit_followup_summary = False
        self.live_received = threading.Event()

    def is_running(self):
        return bool(self._thread and self._thread.is_alive())

    def _request_user_stop(self):
        self._cancelled = True

    async def _run_with_sdk(self, user_prompt, config, emit_output, emit_error, on_session_id=None, **kwargs):
        self.received.append((user_prompt, config))
        if on_session_id:
            on_session_id('native-' + config.provider)
        if len(self.received) == 1:
            self.started.set()
            await asyncio.to_thread(self.release.wait, 5)
        if not self._cancelled and not (self.omit_followup_summary and len(self.received) > 1):
            emit_output('完成：' + user_prompt, 'success')
        emit_error('fixture failed' if self.fail else '')
        self.cleaned.append(user_prompt)


class LivePromptClient(PromptClient):
    async def _run_with_sdk(self, user_prompt, config, emit_output, emit_error, on_session_id=None, **kwargs):
        self.received.append((user_prompt, config))
        if on_session_id:
            on_session_id('native-' + config.provider)
        async def send(text):
            self.received.append((text, config))
            self.live_received.set()
        await self._enable_live_prompts(send)
        self.started.set()
        await asyncio.to_thread(self.release.wait, 5)
        await self._disable_live_prompts()
        emit_output('完成当前任务及已收到的追加要求', 'success')
        emit_error('')
        self.cleaned.append(user_prompt)


class QueuedPromptTests(unittest.TestCase):
    def start(self, provider='claude', fail=False, review=False, live=False):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        client = (LivePromptClient if live else PromptClient)(provider, fail=fail)
        key = clients.run_client_key(temp.name, 'queue')
        clients._clients[key] = client
        self.addCleanup(lambda: clients._clients.pop(key, None))
        self.addCleanup(client.release.set)
        events = []
        sid = 'native-' + provider
        conversation = SharedConversation(temp.name, '0' * 32, provider)
        conversation.append('user', 'earlier context')
        conversation.bind(sid)
        record_session_provider(temp.name, sid, provider)
        client.run('original', AIConfig(cwd=temp.name, project_root=temp.name, provider=provider,
                                       session_id=sid, resume=True,
                                       spec_review_enabled=review),
                   on_output=lambda text, kind: events.append((kind, text)),
                   on_finished=lambda code: events.append(('finished', code)),
                   on_error=lambda error: events.append(('error', error)))
        self.assertTrue(client.started.wait(5), events)
        return client, key, events, temp.name

    def test_live_input_arrives_before_current_task_finishes_without_restarting_the_adapter(self):
        for provider in ('claude', 'chatgpt', 'opencode'):
            with self.subTest(provider=provider):
                client, key, events, root = self.start(provider, live=True)
                self.assertTrue(clients.append_ai_prompt(key, 'live amendment'))
                self.assertTrue(client.live_received.wait(3), events)
                self.assertFalse(client.release.is_set())
                self.assertFalse(any(kind == 'finished' for kind, _ in events))
                client.release.set()
                client._thread.join(5)
                self.assertTrue(any(kind == 'system:append_sent' for kind, _ in events))
                self.assertEqual([text for text, _ in client.received], ['original', 'live amendment'])
                self.assertEqual(client.cleaned, ['original'])
                self.assertEqual(events[-1], ('finished', 0))
                rows = shared_messages(root, 'native-' + provider, provider)
                self.assertTrue(any(row.type == 'user' and 'live amendment' in str(row.message) for row in rows))

    def test_live_specification_review_does_not_replace_the_active_client(self):
        reviewed, helpers = [], []
        async def review(client, prompt, config, *args):
            reviewed.append(prompt)
            helpers.append(client)
            return prompt + ' approved', replace(config, spec_review_enabled=False)
        with patch('core.ai_module.specification.prepare_execution', side_effect=review):
            client, key, events, _ = self.start(live=True, review=True)
            self.assertTrue(clients.append_ai_prompt(key, 'new live task'))
            self.assertTrue(client.live_received.wait(3), events)
            self.assertFalse(client.release.is_set())
            self.assertEqual(reviewed, ['original', 'new live task'])
            self.assertIs(helpers[0], client)
            self.assertIsNot(helpers[1], client)
            client.release.set()
            client._thread.join(5)
        self.assertEqual([text for text, _ in client.received],
                         ['original approved', '【WorkNode 已确认的追加规格】\nnew live task approved'])

    def test_codex_sends_native_steer_while_the_original_turn_is_still_running(self):
        with tempfile.TemporaryDirectory() as root:
            key = clients.run_client_key(root, 'steer-fixture')
            self.addCleanup(lambda: clients.remove_client(key))
            done, waiting = threading.Event(), threading.Event()
            errors, codes, sessions, outputs = [], [], [], []
            config = fixture_config(root, 'steer')
            def output(text, kind):
                outputs.append((kind, text))
                if kind.startswith('thinking') or 'waiting' in kind:
                    waiting.set()
            with patch('core.ai_module.chatgpt.client.codex_command', return_value=[sys.executable, '-u', str(FIXTURE)]):
                clients.run_ai('initial native task', config, client_key=key,
                    on_session_id=lambda sid: (sessions.append(sid), clients.append_ai_prompt(key, 'live native task')),
                    on_output=output, on_error=errors.append,
                    on_finished=lambda code: (codes.append(code), done.set()))
                self.assertTrue(done.wait(15), errors)
            self.assertEqual(codes, [0], errors)
            trace = [json.loads(line) for line in (Path(root)/'rpc.jsonl').read_text(encoding='utf-8').splitlines()]
            methods = [row.get('method') for row in trace]
            self.assertEqual(methods.count('turn/steer'), 1)
            self.assertEqual(methods.count('turn/start'), 1)
            self.assertNotIn('thread/resume', methods)
            self.assertNotIn('turn/interrupt', methods)
            steer = next(row['params'] for row in trace if row.get('method') == 'turn/steer')
            self.assertEqual(steer['expectedTurnId'], 'turn-1')
            self.assertEqual(steer['input'][0]['text'], 'live native task')
            self.assertEqual(sessions, ['codex-fixture'])
            self.assertTrue(any(kind == 'system:append_sent' for kind, _ in outputs))

    def test_every_service_runs_appended_work_in_order_in_the_same_session_after_cleanup(self):
        for provider in ('claude', 'chatgpt', 'opencode'):
            with self.subTest(provider=provider):
                client, key, events, root = self.start(provider)
                self.assertTrue(clients.append_ai_prompt(key, 'follow-up A'))
                self.assertTrue(clients.append_ai_prompt(key, 'follow-up B'))
                self.assertFalse(clients.append_ai_prompt(key + '-other-project', 'wrong target'))
                self.assertEqual(len(client.received), 1)
                self.assertFalse(any(kind == 'finished' for kind, _ in events))
                client.release.set()
                client._thread.join(10)
                self.assertFalse(client.is_running())
                self.assertEqual([text for text, _ in client.received], ['original', 'follow-up A', 'follow-up B'])
                self.assertEqual(client.cleaned, ['original', 'follow-up A', 'follow-up B'])
                for _text, config in client.received[1:]:
                    self.assertEqual(config.session_id, 'native-' + provider)
                    self.assertTrue(config.resume)
                    self.assertFalse(config.fork_session or config.init or config.clear or config.compact)
                self.assertEqual([event for event in events if event[0] == 'finished'], [('finished', 0)])
                self.assertFalse(clients.append_ai_prompt(key, 'too late'))
                messages = shared_messages(root, 'native-' + provider, provider)
                visible = [(row.type, row.message['content'][0]['text']) for row in messages if row.type in ('user', 'assistant')]
                self.assertEqual(visible, [('user', 'earlier context'), ('user', 'original'), ('assistant', '完成：original'),
                    ('user', 'follow-up A'), ('assistant', '完成：follow-up A'),
                    ('user', 'follow-up B'), ('assistant', '完成：follow-up B')])

    def test_stop_or_failure_leaves_pending_work_unexecuted_and_finishes_once(self):
        for fail in (False, True):
            with self.subTest(fail=fail):
                client, key, events, _ = self.start(fail=fail)
                self.assertTrue(clients.append_ai_prompt(key, 'not executed'))
                if not fail:
                    client._request_user_stop()
                client.release.set()
                client._thread.join(10)
                self.assertEqual(len(client.received), 1)
                self.assertEqual(len([kind for kind, _ in events if kind == 'finished']), 1)
                self.assertTrue(any('追加任务尚未执行' in str(text) for _, text in events))
                self.assertFalse(clients.append_ai_prompt(key, 'not accepted'))

    def test_appended_tasks_go_through_the_existing_specification_review(self):
        reviewed = []
        async def review(client, prompt, config, *args):
            reviewed.append(prompt)
            return prompt + ' approved', replace(config, spec_review_enabled=False)
        with patch('core.ai_module.specification.prepare_execution', side_effect=review):
            client, key, _events, _root = self.start(review=True)
            self.assertTrue(clients.append_ai_prompt(key, 'new task'))
            client.release.set()
            client._thread.join(10)
        self.assertEqual(reviewed, ['original', 'new task'])
        self.assertEqual([prompt for prompt, _ in client.received], ['original approved', 'new task approved'])

    def test_original_success_does_not_hide_an_appended_task_without_a_final_result(self):
        client, key, events, _ = self.start()
        client.omit_followup_summary = True
        self.assertTrue(clients.append_ai_prompt(key, 'unfinished follow-up'))
        client.release.set()
        client._thread.join(10)
        self.assertEqual(events[-1], ('finished', 1))
        self.assertTrue(any('完整结论' in str(text) for kind, text in events if kind == 'error'))

    def test_codex_subprocess_starts_one_thread_and_resumes_appended_task_without_interrupt(self):
        with tempfile.TemporaryDirectory() as root:
            key = clients.run_client_key(root, 'native-fixture')
            self.addCleanup(lambda: clients.remove_client(key))
            done = threading.Event()
            errors, codes, sessions = [], [], []
            def bound(sid):
                sessions.append(sid)
                if len(sessions) == 1:
                    self.assertTrue(clients.append_ai_prompt(key, 'follow-up native fixture'))
            with patch('core.ai_module.chatgpt.client.codex_command', return_value=[sys.executable, '-u', str(FIXTURE)]):
                clients.run_ai('initial native fixture', fixture_config(root), client_key=key,
                    on_session_id=bound, on_error=errors.append,
                    on_finished=lambda code: (codes.append(code), done.set()))
                self.assertTrue(done.wait(20), errors)
            self.assertEqual(codes, [0], errors)
            self.assertFalse(any(errors))
            self.assertEqual(sessions, ['codex-fixture', 'codex-fixture'])
            trace = [json.loads(line) for line in (Path(root)/'rpc.jsonl').read_text(encoding='utf-8').splitlines()]
            methods = [row.get('method') for row in trace]
            self.assertEqual(methods.count('thread/start'), 1)
            self.assertEqual(methods.count('thread/resume'), 1)
            self.assertEqual(methods.count('turn/start'), 2)
            self.assertNotIn('turn/interrupt', methods)


class PromptComposerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_busy_icon_animates_and_mirrors_only_the_selected_task(self):
        host = QMainWindow()
        self.addCleanup(host.deleteLater)
        assistant = AIAssistant(host)
        self.addCleanup(assistant.clear_runs)
        ctx = SimpleNamespace(panel=SimpleNamespace(ai_assistant=assistant))
        host._active_workspace = lambda: ctx
        host._codedev_btns = {'ai': QPushButton(host)}
        for name in ('_sync_code_dev_actions', '_sync_code_dev_ai_icon'):
            setattr(host, name, getattr(MainWindow, name).__get__(host))
        assistant.button_state_changed.connect(host._sync_code_dev_actions)
        assistant.button_icon_changed.connect(partial(host._sync_code_dev_ai_icon, ctx))
        states = Mock()
        assistant.button_state_changed.connect(states)
        a, b = ('task', 'a'), ('task', 'b')
        assistant.set_scope(a)
        assistant.add_run('a', scope=a)
        assistant.add_run('b', scope=b)
        source, mirror = assistant.ai_float_btn, host._codedev_btns['ai']
        self.assertEqual(source.text(), 'AI 协助')
        self.assertEqual(mirror.text(), source.text())
        self.assertFalse(source.icon().isNull())
        first, state_count = source.icon().cacheKey(), states.call_count
        QTest.qWait(180)
        self.assertNotEqual(source.icon().cacheKey(), first)
        self.assertEqual(mirror.icon().cacheKey(), source.icon().cacheKey())
        self.assertEqual(states.call_count, state_count)  # Frames must not re-layout the toolbar.
        self.assertFalse(assistant.stop_btn.isHidden())
        with patch.object(assistant, '_toggle_ai_window') as open_input:
            source.click()
        open_input.assert_called_once()
        self.assertEqual(assistant._active_runs, {'a', 'b'})

        # A background project's animation must not overwrite the active code button.
        active = ctx
        host._active_workspace = lambda: None
        key = mirror.icon().cacheKey()
        QTest.qWait(120)
        self.assertEqual(mirror.icon().cacheKey(), key)
        host._active_workspace = lambda: active
        host._sync_code_dev_actions()
        self.assertEqual(mirror.icon().cacheKey(), source.icon().cacheKey())

        assistant.remove_run('a')
        self.assertEqual(source.text(), '🤖 AI 协助')
        self.assertTrue(source.icon().isNull() and mirror.icon().isNull())
        self.assertTrue(assistant.stop_btn.isHidden())
        self.assertEqual(assistant._button_animation.state(), assistant._button_animation.State.Stopped)
        assistant.set_scope(b)
        self.assertFalse(mirror.icon().isNull())
        assistant.remove_run('b')
        self.assertTrue(source.icon().isNull() and mirror.icon().isNull())
        QTest.qWait(120)
        self.assertTrue(source.icon().isNull() and mirror.icon().isNull())

    def test_send_closes_and_reopening_can_append_without_stopping(self):
        assistant = AIAssistant()
        self.addCleanup(assistant.close)
        self.addCleanup(lambda: assistant._ai_window and assistant._ai_window.hide())
        assistant.set_scope(('project', 'task'))
        appended, started, stopped = [], [], Mock()
        def first(text, permission, options):
            started.append(text)
            assistant.bind_prompt_run('active', scope=options['_assistant_scope'],
                append=lambda text: appended.append(text) or True, stop=stopped, label='当前文件')
        assistant.request_execution('修改当前文件', first)
        window = assistant._ai_window
        window.set_text('first task')
        window.exec_btn.click()
        self.assertFalse(window.isVisible())
        self.assertTrue(window._running)
        self.assertFalse(window._provider_combo.isEnabled())
        self.assertFalse(window._perm_btn.isEnabled())
        for text in ('additional task A', 'additional task B'):
            assistant.trigger()
            self.assertTrue(window.isVisible())
            window.set_text(text)
            window.exec_btn.click()
            self.assertFalse(window.isVisible())
            self.assertEqual(window.get_text(), '')
            self.assertTrue(window._running)
        self.assertEqual(started, ['first task'])
        self.assertEqual(appended, ['additional task A', 'additional task B'])
        assistant.trigger()
        self.assertTrue(window.isVisible())
        window.set_text('after reopening')
        window.exec_btn.click()
        self.assertFalse(window.isVisible())
        self.assertEqual(appended[-1], 'after reopening')
        self.assertEqual(assistant._active_runs, {'active'})
        stopped.assert_not_called()
        self.assertFalse(assistant._stopping)

    def test_products_queue_does_not_start_early_and_stop_prevents_automatic_launch(self):
        host = SimpleNamespace(run_ai=Mock(return_value='run-1'))
        runner = ProductsAIRunner(host)
        done = []
        request = dict(cwd='.', run_label='document', output_widget=object(),
                       on_finished=lambda code, error='': done.append((code, error)))
        self.assertTrue(runner.run(prompt='first', **request))
        self.assertTrue(runner.run(prompt='second', **request))
        self.assertEqual(host.run_ai.call_count, 1)
        first = host.run_ai.call_args.kwargs
        first['on_session_id']('same-session')
        first['on_finished'](0, '')
        self.app.processEvents()
        self.assertEqual(host.run_ai.call_count, 2)
        second = host.run_ai.call_args.kwargs
        self.assertEqual(second['session_id'], 'same-session')
        self.assertTrue(second['resume'])
        self.assertTrue(runner.run(prompt='never run', **request))
        with patch('ui.work_products.ai_runner.run_cpu', return_value=None):
            runner.stop()
        second['on_finished'](0, '')
        self.app.processEvents()
        self.assertEqual(host.run_ai.call_count, 2)
        self.assertFalse(runner.is_running)
        self.assertTrue(any('排队任务未执行' in error for _, error in done))

    def test_products_runs_from_different_projects_start_in_parallel(self):
        # 真机反馈（2026-11-19）：ijkplayer 生成文档时对别的项目点「AI 修改」被全局
        # 排队——跨项目独立任务必须并行（每 run 独立 client_key，不会互杀）。
        host = SimpleNamespace(run_ai=Mock(return_value='run-1'))
        runner = ProductsAIRunner(host)
        request = dict(run_label='按模板生成文件', output_widget=object(),
                       on_finished=lambda code, error='': None)
        self.assertTrue(runner.run(prompt='a', cwd='X:/projA', **request))
        self.assertTrue(runner.run(prompt='b', cwd='X:/projB', **request))
        self.assertEqual(host.run_ai.call_count, 2, '不同项目不排队')
        # 同项目同任务 → 撞同一会话键，必须排队（防 CLI 会话锁冲突）
        self.assertTrue(runner.run(prompt='c', cwd='X:/projA', **request))
        self.assertEqual(host.run_ai.call_count, 2)
        # 同项目不同任务 → 会话键不同，并行
        self.assertTrue(runner.run(prompt='d', cwd='X:/projA', run_label='AI 修改',
                                   output_widget=object(), on_finished=lambda code, error='': None))
        self.assertEqual(host.run_ai.call_count, 3)
        # 排队者在会话空闲后自动起跑；全部收尾后 is_running 归 False
        first = host.run_ai.call_args_list[0].kwargs
        first['on_finished'](0, '')
        self.app.processEvents()
        self.assertEqual(host.run_ai.call_count, 4)
        for call in host.run_ai.call_args_list[1:]:
            call.kwargs['on_finished'](0, '')
        self.app.processEvents()
        self.assertFalse(runner.is_running)

    def test_products_stop_skips_queued_and_flags_all_active(self):
        host = SimpleNamespace(run_ai=Mock(return_value='run-1'))
        runner = ProductsAIRunner(host)
        done = []
        request = dict(run_label='document', output_widget=object(),
                       on_finished=lambda code, error='': done.append((code, error)))
        runner.run(prompt='a', cwd='X:/projA', **request)
        runner.run(prompt='queued', cwd='X:/projA', **request)
        runner.run(prompt='b', cwd='X:/projB', **request)
        self.assertEqual(host.run_ai.call_count, 2)
        with patch('ui.work_products.ai_runner.run_cpu', return_value=None):
            runner.stop()
        self.assertTrue(runner.cancelled)
        self.assertTrue(any('排队任务未执行' in error for _, error in done))
        for call in host.run_ai.call_args_list:
            call.kwargs['on_finished'](1, '已停止')
        self.app.processEvents()
        self.assertFalse(runner.is_running)

    def test_products_runner_carries_skills_and_tool_picks(self):
        # 2026-11-19 真机反馈：工作产出各页的 AI 一直不带项目技能——修复后
        # 技能（悬浮窗勾选 > 项目配置）与工具勾选随请求透传。
        host = SimpleNamespace(run_ai=Mock(return_value='run-1'))
        runner = ProductsAIRunner(host)
        base = dict(cwd='X:/projA', output_widget=None)
        runner.run(prompt='default', run_label='task-a', **base)
        first = host.run_ai.call_args.kwargs
        self.assertIsNone(first['skills'])
        from ui.work_products.ai_runner import products_allowed_tools
        self.assertEqual(first['allowed_tools'], products_allowed_tools())
        runner.run(prompt='picked', run_label='task-b', skills=['flutter-fix'], tools=['Read', 'Grep'], **base)
        second = host.run_ai.call_args.kwargs
        self.assertEqual(second['skills'], ['flutter-fix'])
        self.assertEqual(second['allowed_tools'], ['Read', 'Grep'], '用户勾选优先于默认白名单')
        runner.run(prompt='empty-pick', run_label='task-c', skills=[], tools=[], **base)
        third = host.run_ai.call_args.kwargs
        self.assertIsNone(third['skills'], '空勾选=显式不带，回落语义交给配置层')

    def test_panel_run_options_carries_skills_from_config_and_override(self):
        from core.ai_module.runtime_choices import panel_run_options
        from core.ai_module.ai_config import AIProjectConfig, default_config
        cfg = default_config()
        cfg.skills = ['auto-testing', 'flutter-fix']
        kwargs = panel_run_options(cfg, {}, 'acceptEdits')
        self.assertEqual(kwargs['skills'], ['auto-testing', 'flutter-fix'])
        kwargs = panel_run_options(cfg, {'skills': ['only-this']}, 'acceptEdits')
        self.assertEqual(kwargs['skills'], ['only-this'])
        kwargs = panel_run_options(cfg, {'skills': []}, 'acceptEdits')
        self.assertIsNone(kwargs['skills'])
        bare = panel_run_options(AIProjectConfig(), {}, 'acceptEdits')
        self.assertNotIn('skills', bare)

    def test_every_output_header_can_open_an_append_composer_for_its_own_live_run(self):
        window = QMainWindow()
        self.addCleanup(window.deleteLater)
        window._workspaces = {}
        window.append_log = Mock()
        window.append_ai_task = Mock(return_value=True)
        ctx = ProjectWorkspace('_skill', window, lightweight=True)
        window._workspaces[ctx.key] = ctx
        target = QWidget(window)
        run = ctx.begin_run(output_widget=target, label='技能分析')
        MainWindow._open_append_task(window, target, run.run_id)
        popup = run.append_assistant
        composer = popup._ai_window
        self.addCleanup(composer.hide)
        self.assertTrue(composer.isVisible())
        self.assertTrue(composer._running)
        composer.set_text('继续检查用法')
        composer.exec_btn.click()
        window.append_ai_task.assert_called_once_with(ctx, run.run_id, '继续检查用法')
        self.assertFalse(composer.isVisible())
        MainWindow._open_append_task(window, target, run.run_id)
        self.assertIs(run.append_assistant, popup)
        self.assertTrue(composer.isVisible())
        self.assertTrue(composer._running)
        MainWindow._open_append_task(window, QWidget(window), run.run_id)
        window.append_log.assert_called_once()  # A forged run ID on another preview cannot append here.


class LiveDeliveryTests(unittest.IsolatedAsyncioTestCase):
    def inbox(self):
        box = LivePrompts()
        box.loop = asyncio.get_running_loop()
        box.prepare = self.prepare
        box.delivered = Mock()
        box.emit = Mock()
        return box

    async def prepare(self, text):
        return text + ' prepared'

    async def test_receipt_requires_native_acceptance_and_ambiguous_failure_is_not_retried(self):
        box = self.inbox()
        entered, release = asyncio.Event(), asyncio.Event()
        calls = []
        async def send(text):
            calls.append(text)
            entered.set()
            await release.wait()
            raise TimeoutError('delivery uncertain')
        await box.activate(send)
        self.assertTrue(box.submit('amendment'))
        await asyncio.wait_for(entered.wait(), 2)
        box.delivered.assert_not_called()
        self.assertFalse(any(args[1] == 'system:append_sent' for args, _ in box.emit.call_args_list))
        release.set()
        await box.settle()
        await box.deactivate()
        self.assertEqual(calls, ['amendment prepared'])
        self.assertIsNone(box.next())
        self.assertTrue(any(args[1] == 'system:append_failed' for args, _ in box.emit.call_args_list))

    async def test_turn_completion_race_retains_prepared_input_for_safe_resume(self):
        box = self.inbox()
        async def ended(_):
            raise TurnEnded()
        await box.activate(ended)
        box.submit('follow-up')
        await box.settle()
        await box.deactivate()
        item = box.next()
        self.assertEqual((item.text, item.prepared), ('follow-up', 'follow-up prepared'))
        box.delivered.assert_not_called()

    async def test_stop_cancels_pending_spec_review_without_sending(self):
        box = self.inbox()
        entered = asyncio.Event()
        async def review(text):
            entered.set()
            await asyncio.Future()
        box.prepare = review
        send = Mock()
        await box.activate(send)
        box.submit('needs approval')
        await asyncio.wait_for(entered.wait(), 2)
        await box.deactivate(cancel=True)
        box.close()
        send.assert_not_called()
        box.delivered.assert_not_called()
        self.assertFalse(box.submit('too late'))

    async def test_claude_sends_during_receive_and_drains_separate_or_coalesced_results(self):
        from core.ai_module.claude.client import ClaudeAIClient
        from claude_agent_sdk import ClaudeAgentOptions, ResultMessage, UserMessage
        for coalesced in (True, False, None):
            with self.subTest(coalesced=coalesced), tempfile.TemporaryDirectory() as root:
                box = self.inbox()
                client = ClaudeAIClient()
                client._live_prompts, client._live_enabled = box, True
                received, release = asyncio.Event(), asyncio.Event()
                queries, outputs, errors = [], [], []
                def result(text):
                    return ResultMessage(subtype='success', duration_ms=1, duration_api_ms=1,
                        is_error=False, num_turns=1, session_id='native-claude', result=text)
                class SDK:
                    async def __aenter__(self):
                        return self
                    async def __aexit__(self, *_):
                        pass
                    async def query(self, text):
                        queries.append(text)
                        if len(queries) == 2:
                            received.set()
                    async def receive_messages(self):
                        await release.wait()
                        if not coalesced:
                            yield result('original response')
                        if coalesced is None:
                            return  # Lost transport must not turn the old result into success.
                        yield UserMessage(content='live prepared')
                        yield result('combined response')
                options = ClaudeAgentOptions(cwd=root)
                with patch('core.ai_module.claude.client.ClaudeSDKClient', return_value=SDK()), \
                     patch('core.ai_module.claude.project_memory.configure_project_memory'):
                    task = asyncio.create_task(ClaudeAIClient._run_query.__wrapped__(client,
                        'original', options, lambda text, kind='': outputs.append((kind, text)), errors.append))
                    # Let the query establish its sender, then submit through the same
                    # public thread-safe inbox used by the Qt caller.
                    await asyncio.sleep(0)
                    box.submit('live')
                    await asyncio.wait_for(received.wait(), 2)
                    self.assertFalse(task.done())
                    release.set()
                    if coalesced is None:
                        with self.assertRaisesRegex(RuntimeError, '追加任务尚未返回完整结果'):
                            await asyncio.wait_for(task, 2)
                    else:
                        await asyncio.wait_for(task, 2)
                self.assertEqual(queries, ['original', 'live prepared'])
                self.assertEqual(errors, [] if coalesced is None else [''])
                self.assertEqual(outputs[-1], ('success', 'original response' if coalesced is None else 'combined response'))
                self.assertIn('replay-user-messages', options.extra_args)

    @staticmethod
    def deferring_sdk(queries, **streams):
        """假 SDK：``streams`` 给 receive_messages 的生成器，其余方法只记录。"""
        class SDK:
            async def __aenter__(self):
                return self

            async def __aexit__(self, *_):
                pass

            async def query(self, text):
                queries.append(text)

            def receive_messages(self):
                return streams['messages']()

            def __getattr__(self, name):
                raise AssertionError('unexpected SDK call: ' + name)

        return SDK()

    async def run_query(self, client, sdk, errors, outputs=None):
        from claude_agent_sdk import ClaudeAgentOptions
        with tempfile.TemporaryDirectory() as root, \
             patch('core.ai_module.claude.client.ClaudeSDKClient', return_value=sdk), \
             patch('core.ai_module.claude.project_memory.configure_project_memory'):
            return await ClaudeAIClient._run_query.__wrapped__(
                client, 'original', ClaudeAgentOptions(cwd=root),
                (lambda text, kind='': outputs.append((kind, text))) if outputs is not None else (lambda *_: None),
                errors.append)

    async def test_stream_wait_ignores_time_blocked_on_a_user_card(self):
        """静默兜底不能把「正在等用户回答提问 / 权限卡片」的 run 判死（卡片可等 3600 秒）。"""
        cards = {
            '_ask_bridge': lambda bridge: bridge.ask({'_question_id': 'q1', 'questions': []}),
            '_perm_bridge': lambda bridge: bridge.ask_decision('Bash', {'command': 'ls'}),
        }
        for name, call in cards.items():
            with self.subTest(card=name), \
                 patch.object(ClaudeAIClient, '_STREAM_IDLE_GRACE', 0.15), \
                 patch.object(ClaudeAIClient, '_STREAM_IDLE_POLL', 0.02):
                box = self.inbox()
                client = ClaudeAIClient()
                client._live_prompts, client._live_enabled = box, True
                client._ask_bridge, client._perm_bridge = SpecificationBridge(), PermissionBridge()
                card_shown, resume = asyncio.Event(), asyncio.Event()
                outputs, errors = [], []

                def messages():
                    async def stream():
                        card_shown.set()
                        await resume.wait()  # CLI 卡在工具调用里等用户回答：期间不出任何消息
                        yield ResultMessage(subtype='success', duration_ms=1, duration_api_ms=1,
                                            is_error=False, num_turns=1, session_id='s', result='continued')
                    return stream()

                task = asyncio.create_task(self.run_query(client, self.deferring_sdk([], messages=messages), errors, outputs))
                await asyncio.wait_for(card_shown.wait(), 2)
                bridge = getattr(client, name)
                card = asyncio.create_task(call(bridge))
                await asyncio.sleep(0)
                self.assertTrue(bridge.waiting)
                await asyncio.sleep(0.5)  # 远超静默兜底
                self.assertFalse(task.done(), '等用户回答的 run 不能被静默兜底判死')
                request_id = 'q1' if name == '_ask_bridge' else next(iter(bridge._pending))
                self.assertTrue(bridge.resolve(request_id, {'answered': True, 'allow': True}))
                await asyncio.wait_for(card, 2)
                await asyncio.sleep(0.1)  # 作答后静默计时重新开始：这点时间不该触发兜底
                self.assertFalse(task.done(), '用户已作答，静默计时应重新开始')
                resume.set()
                await asyncio.wait_for(task, 2)
                self.assertFalse(bridge.waiting)
                self.assertEqual(errors, [''])
                self.assertIn(('success', 'continued'), outputs)

    async def test_stream_wait_still_ends_a_truly_silent_stream(self):
        """没有卡片在等用户时，真静默照旧收尾；手里有追加内容则照旧报错。"""
        for appended in (False, True):
            with self.subTest(appended=appended), \
                 patch.object(ClaudeAIClient, '_STREAM_IDLE_GRACE', 0.15), \
                 patch.object(ClaudeAIClient, '_STREAM_IDLE_POLL', 0.02):
                box = self.inbox()
                client = ClaudeAIClient()
                client._live_prompts, client._live_enabled = box, True
                queries, errors = [], []

                def messages():
                    async def stream():
                        yield UserMessage(content='echo')
                        await asyncio.Future()  # 之后再无消息
                    return stream()

                task = asyncio.create_task(self.run_query(client, self.deferring_sdk(queries, messages=messages), errors))
                await asyncio.sleep(0)
                if appended:
                    box.submit('follow-up')
                    await asyncio.wait_for(box.settle(), 2)
                    self.assertEqual(queries, ['original', 'follow-up prepared'])
                    with self.assertRaisesRegex(RuntimeError, '尚未确认收到追加内容'):
                        await asyncio.wait_for(task, 2)
                else:
                    await asyncio.wait_for(task, 2)  # 静默到点即收尾，不必等下一个事件
                    self.assertEqual(errors, [''])
                    self.assertEqual(queries, ['original'])


if __name__ == '__main__':
    unittest.main()
