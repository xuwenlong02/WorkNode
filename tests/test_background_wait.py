"""等后台任务期间报进度与自愈（core/ai_module/claude/background_wait.py + _run_query 接线）。

全程假件：假的进程采样、假的 CLI 会话、临时目录里的任务输出文件；不连 SDK、不启动进程。
真机背景（2026-12-03）：模型说「构建已在后台运行，预计几分钟」之后 15 分钟没有任何输出——任务
4 秒就跑完了，完成通知被 CLI 压在队列里等下一次输入；另一轮真的长构建被 10 分钟静默兜底掐断。
"""
import asyncio
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from claude_agent_sdk import (  # noqa: E402
    AssistantMessage, ClaudeAgentOptions, ResultMessage, TextBlock, ToolResultBlock, ToolUseBlock, UserMessage,
)

import core.ai_module.claude.client as client_mod  # noqa: E402
from core.ai_module.claude import background_wait as bw  # noqa: E402
from core.ai_module.live_prompts import LivePrompts  # noqa: E402


def result(text='', **extra):
    fields = dict(subtype='success', duration_ms=0, duration_api_ms=0, is_error=False, num_turns=1,
                  session_id='ses-1', result=text)
    fields.update(extra)
    return ResultMessage(**fields)


class SystemMessage:
    def __init__(self, subtype, data, **attributes):
        self.subtype, self.data = subtype, data
        self.__dict__.update(attributes)


class TaskStartedMessage(SystemMessage):
    pass


class TaskNotificationMessage(SystemMessage):
    pass


def background_tool_call(command='./gradlew assembleDebug', tool_id='toolu_1'):
    return AssistantMessage(content=[ToolUseBlock(id=tool_id, name='Bash', input={'command': command, 'run_in_background': True})],
                            model='test')


def background_tool_result(task_id='bg123', tool_id='toolu_1'):
    return UserMessage(content=[ToolResultBlock(tool_use_id=tool_id, content=f'Command running in background with ID {task_id}')],
                       tool_use_result={'backgroundTaskId': task_id, 'stdout': '', 'stderr': ''})


def deferred(command='sleep 300'):
    return SimpleNamespace(id='deferred-1', name='Bash', input={'command': command})


# ---------------------------------------------------------------- 纯函数


class HelperTests(unittest.TestCase):
    def test_formatting(self):
        self.assertEqual(bw.format_duration(0), '00:00')
        self.assertEqual(bw.format_duration(65), '01:05')
        self.assertEqual(bw.format_duration(3723), '1:02:03')
        self.assertEqual(bw.format_size(0), '0 B')
        self.assertEqual(bw.format_size(1536), '1.5 KB')
        self.assertEqual(bw.format_size(3 * 1048576), '3.0 MB')
        self.assertEqual(bw.command_label('Bash', {'command': './gradlew assembleDebug\n--stacktrace'}), './gradlew assembleDebug')
        self.assertEqual(bw.command_label('Agent', {'description': '跑测试'}), '跑测试')
        self.assertEqual(bw.command_label('Bash', None), 'Bash')
        self.assertEqual(len(bw.command_label('Bash', {'command': 'x' * 200})), bw.LABEL_CHARS)

    def test_cli_pid_is_read_from_the_transport_and_missing_parts_mean_unknown(self):
        sdk = SimpleNamespace(_transport=SimpleNamespace(_process=SimpleNamespace(pid=4242)))
        self.assertEqual(bw.cli_pid(sdk), 4242)
        for broken in (object(), SimpleNamespace(_transport=None), SimpleNamespace(_transport=SimpleNamespace(_process=None)),
                       SimpleNamespace(_transport=SimpleNamespace(_process=SimpleNamespace(pid='7')))):
            self.assertIsNone(bw.cli_pid(broken), broken)

    def test_nudge_switch(self):
        self.assertTrue(bw.nudge_enabled())
        for value in ('0', 'off', 'false'):
            with patch.dict(os.environ, {'WORKNODE_BACKGROUND_NUDGE': value}):
                self.assertFalse(bw.nudge_enabled(), value)

    def test_output_files_and_tail(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / 'tmp'
            tasks = root / 'claude' / 'E--demo' / 'ses-1' / 'tasks'
            tasks.mkdir(parents=True)
            now = time.time()
            fresh, stale = tasks / 'bg1.output', tasks / 'old.output'
            other = root / 'claude' / 'E--demo' / 'ses-2' / 'tasks' / 'bg9.output'
            other.parent.mkdir(parents=True)
            fresh.write_bytes(b'\x1b[32m> Task :app:compile\x1b[0m\r\n\r\nBUILD FAILED\r\n' + ('x' * 500 + '\n').encode())
            stale.write_text('old', encoding='utf-8')
            other.write_text('other session', encoding='utf-8')
            os.utime(stale, (now - 5000, now - 5000))
            self.assertEqual(bw.output_files(str(root), 'ses-1', now - 60), [fresh])
            self.assertEqual(bw.output_files(str(root), '../ses-1', now - 60), [])
            self.assertEqual(bw.output_files('', 'ses-1', now - 60), [])
            self.assertEqual(bw.output_files(str(root), 'ses-1', now + 500), [])
            tail = bw.read_tail(fresh)
            self.assertEqual(tail.splitlines()[:2], ['> Task :app:compile', 'BUILD FAILED'])
            self.assertTrue(tail.splitlines()[2].endswith('…'))          # 超长行截断
            self.assertEqual(len(tail.splitlines()[2]), bw.LINE_CHARS)
            self.assertEqual(bw.read_tail(tasks / 'missing.output'), '')


# ---------------------------------------------------------------- 进程采样


class FakePsutilError(Exception):
    pass


class FakeProcess:
    def __init__(self, pid, name, created, cpu, children=()):
        self.pid, self._name, self._created, self._cpu = pid, name, created, cpu
        self.children_list = list(children)

    def children(self, recursive=True):
        return list(self.children_list)

    def create_time(self):
        return self._created

    def name(self):
        return self._name

    def cpu_times(self):
        return SimpleNamespace(user=self._cpu, system=0.0)


class FakePsutil:
    Error = FakePsutilError

    def __init__(self, root):
        self.root = root

    def Process(self, pid):
        if self.root is None or pid != self.root.pid:
            raise FakePsutilError('no such process')
        return self.root


class ProcessProbeTests(unittest.TestCase):
    def setUp(self):
        self.java = FakeProcess(11, 'java.exe', 500.0, 10.0)
        self.dart = FakeProcess(12, 'dart.exe', 501.0, 2.0)
        # conhost 随 CLI 启动；helper 是任务启动前就在的长驻进程（比如 MCP 服务）
        self.cli = FakeProcess(1, 'claude.exe', 100.0, 3.0, children=[
            FakeProcess(2, 'conhost.exe', 500.0, 5.0), FakeProcess(3, 'helper.exe', 100.0, 1.0), self.java, self.dart])
        self.probe = bw.ProcessProbe(1)

    def sample(self):
        with patch.dict(sys.modules, {'psutil': FakePsutil(self.cli)}):
            return self.probe.sample(490.0)

    def test_only_processes_created_with_the_task_count(self):
        first = self.sample()
        self.assertTrue(first.available)
        self.assertEqual(first.names, {'java.exe': 1, 'dart.exe': 1})
        self.assertEqual((first.count, first.cores, first.changed, first.busy), (2, None, False, False))
        self.assertEqual(first.summary, 'java.exe、dart.exe')

    def test_cpu_growth_process_changes_and_exit_are_activity(self):
        self.sample()
        self.java._cpu += 0.6
        working = self.sample()
        self.assertTrue(working.busy)
        self.assertIsNotNone(working.cores)
        self.assertGreater(working.cores, 0)
        self.assertFalse(working.changed)
        self.cli.children_list.remove(self.dart)
        self.assertTrue(self.sample().changed)
        self.cli.children_list = [child for child in self.cli.children_list if child.pid not in (11, 12)]
        finished = self.sample()
        self.assertEqual((finished.count, finished.changed, finished.busy), (0, True, False))
        idle = self.sample()
        self.assertEqual((idle.changed, idle.busy, idle.available), (False, False, True))

    def test_idle_processes_are_not_busy_and_a_missing_cli_means_blind(self):
        self.sample()
        steady = self.sample()
        self.assertEqual((steady.busy, steady.cores), (False, 0.0))   # 进程在、但 CPU 没涨
        self.cli = None
        self.assertEqual(self.sample(), bw.ProcessSample())


# ---------------------------------------------------------------- BackgroundWait


class FakeProbe:
    def __init__(self, *samples):
        self.samples = list(samples) or [bw.ProcessSample()]
        self.calls = []

    def sample(self, since_wall):
        self.calls.append(since_wall)
        return self.samples.pop(0) if len(self.samples) > 1 else self.samples[0]


def processes(names=None, **extra):
    return bw.ProcessSample(available=True, names=names or {}, **extra)


class WaitCase(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.root = Path(self.folder.name)
        self.clock, self.wall, self.awaiting = [1000.0], [1_700_000_000.0], [False]
        self.emitted, self.sent = [], []
        self.probe = FakeProbe(processes())                 # 拿得到进程信息，只是没有任务进程
        self.enabled, self.has_sender = [True], [True]
        self.wait = self.make()

    def make(self, probe=None, **extra):
        fields = dict(emit=lambda text, subtype='': self.emitted.append((subtype, text)),
                      sender=lambda: self.send if self.has_sender[0] else None,
                      tasks_root=str(self.root), session_id='ses-1', probe=probe or self.probe,
                      clock=lambda: self.clock[0], wall=lambda: self.wall[0],
                      awaiting_user=lambda: self.awaiting[0], nudge=self.enabled[0])
        fields.update(extra)
        return bw.BackgroundWait(**fields)

    async def send(self, text):
        self.sent.append(text)

    def tick(self, seconds, wait=None):
        """时钟往前拨 ``seconds``，再让等待对象采样一次（默认是 ``self.wait``）。"""
        self.clock[0] += seconds
        self.wall[0] += seconds
        return (wait or self.wait).tick()

    def lines(self, subtype):
        return [text for kind, text in self.emitted if kind == subtype]

    def output(self, text, name='bg123.output'):
        """写一段任务输出；修改时间钉在假时钟上（age 用假墙钟算）。返回文件实际大小。"""
        tasks = self.root / 'claude' / 'E--demo' / 'ses-1' / 'tasks'
        tasks.mkdir(parents=True, exist_ok=True)
        path = tasks / name
        path.write_bytes(text.encode('utf-8'))
        os.utime(path, (self.wall[0], self.wall[0]))
        return bw.format_size(path.stat().st_size)

    def track(self, command='./gradlew assembleDebug'):
        self.wait.observe(background_tool_call(command))
        self.wait.observe(background_tool_result())

    def test_tasks_are_tracked_from_tool_calls_and_closed_by_notifications(self):
        wait = self.wait
        wait.observe(background_tool_call())
        wait.observe(AssistantMessage(content=[ToolUseBlock(id='toolu_2', name='Bash', input={'command': 'ls'})], model='test'))
        self.assertFalse(wait.has_pending())                 # 没放后台的普通调用不算
        wait.observe(background_tool_result())
        self.assertTrue(wait.has_pending())
        self.assertEqual(wait.label, '（./gradlew assembleDebug）')
        wait.observe_system(TaskNotificationMessage('task_notification', {'task_id': 'zzz', 'status': 'completed'}))
        self.assertTrue(wait.has_pending())                  # 别的任务的通知不影响
        wait.observe_system(TaskNotificationMessage('task_notification', {'task_id': 'bg123', 'status': 'completed'}))
        self.assertFalse(wait.has_pending())
        wait.observe_system(TaskStartedMessage('task_started', {'task_id': 'agent-1', 'description': '子任务A'}))
        self.assertEqual(wait.label, '（子任务A）')
        wait.observe_system(SystemMessage('task_updated', {'task_id': 'agent-1', 'status': 'running'}))
        self.assertTrue(wait.has_pending())
        wait.observe_system(SystemMessage('task_updated', {'task_id': 'agent-1', 'patch': {'status': 'completed'}}))
        self.assertFalse(wait.has_pending())
        wait.note_result(result(deferred_tool_use=deferred()))
        self.assertEqual(wait.label, '（sleep 300）')
        self.assertFalse(wait.has_pending())                 # deferred 工具的任务 id 未知：只用来显示

    async def test_progress_block_refreshes_every_few_seconds_and_leaves_a_trace_every_minute(self):
        wait = self.wait
        self.track()
        size = self.output('> Task :app:compileDebug\n> Task :app:package\n')
        wait.begin()
        await wait.tick()                                    # 刚开始等待：还不刷新
        self.assertEqual(self.emitted, [])
        self.probe.samples = [processes({'java.exe': 3, 'dart.exe': 1}, cores=2.4, changed=True, busy=True)]
        await self.tick(5)
        self.assertEqual(self.lines('system:status'), ['⏳ 等待后台任务（./gradlew assembleDebug） · 00:05'])
        self.assertEqual(self.lines('system:waiting')[0].splitlines(), [
            '⏳ 等待后台任务（./gradlew assembleDebug） · 已等待 00:05 · 进程 4 个在跑（java.exe ×3、dart.exe），'
            f'近 5 秒约 2.4 核 · 输出 {size}（bg123.output，00:05没有新输出）',
            '> Task :app:compileDebug', '> Task :app:package'])
        await self.tick(2)
        self.assertEqual(len(self.lines('system:waiting')), 1)      # 不到点不刷新
        for _ in range(10):
            await self.tick(5)                                      # 12、17、…、57 秒各刷新一次
        self.assertEqual(len(self.lines('system:waiting')), 11)
        self.assertEqual(self.lines('system:status')[-1], '⏳ 等待后台任务（./gradlew assembleDebug） · 00:57')
        self.assertEqual(self.lines('system:info'), [])              # 不满一分钟不落记录
        await self.tick(5)                                          # 62 秒：补上第一分钟的记录
        self.assertEqual(len(self.lines('system:info')), 1)
        self.assertIn('⏳ 后台任务（./gradlew assembleDebug）：已等待 01:02 · 进程 4 个在跑（java.exe ×3、dart.exe）',
                      self.lines('system:info')[0])
        self.assertEqual(self.lines('system:info')[0].count('已等待'), 1)
        self.assertEqual(self.sent, [])                                # 一直在干活：不提醒

    async def test_no_progress_is_called_out_and_new_output_resets_it(self):
        wait = self.wait
        self.track('flutter build apk')
        size = self.output('Resolving dependencies...\n\nDownloading https://maven.example/x.pom\n')
        wait.begin()
        await self.tick(5)
        headline = self.lines('system:waiting')[0]
        self.assertEqual(headline.splitlines(), [
            f'⏳ 等待后台任务（flutter build apk） · 已等待 00:05 · 没有相关进程在跑 · 输出 {size}（bg123.output，00:05没有新输出）',
            'Resolving dependencies...', 'Downloading https://maven.example/x.pom'])
        await self.tick(20)
        headline = self.lines('system:waiting')[-1]
        self.assertIn(f'输出 {size}（bg123.output，00:25没有新输出）', headline)
        self.assertIn('已 00:25 没有活动', headline)
        # 输出文件长了一段 = 活动，「多久没活动」重新起算
        self.clock[0] += 5
        self.wall[0] += 5
        size = self.output('Resolving dependencies...\n\nDownloading https://maven.example/x.pom\nBUILD SUCCESSFUL in 25s\n')
        await wait.tick()
        latest = self.lines('system:waiting')[-1]
        self.assertEqual(latest.splitlines()[-1], 'BUILD SUCCESSFUL in 25s')
        self.assertIn(f'输出 {size}（bg123.output，刚刚有更新）', latest)
        self.assertNotIn('没有活动', latest)
        self.assertEqual(wait.quiet_seconds(), 0)
        self.assertEqual(self.probe.calls[-1], 1_700_000_000.0 - 10)    # 进程从任务启动前 10 秒起算

    async def test_progress_without_output_files_comes_from_processes(self):
        wait = self.wait
        self.track()
        self.probe.samples = [processes({'java.exe': 1})]
        wait.begin()
        await self.tick(5)
        self.assertIn('后台还没有输出', self.lines('system:waiting')[-1])
        self.assertIn('进程 1 个在跑（java.exe）', self.lines('system:waiting')[-1])
        await self.tick(5)
        self.assertEqual(wait.quiet_seconds(), 10)                 # 进程在、但没动：不算活动
        self.probe.samples = [processes({'java.exe': 1}, busy=True)]
        await self.tick(5)
        self.assertEqual(wait.quiet_seconds(), 0)                  # CPU 在涨
        self.probe.samples = [processes(changed=True)]
        await self.tick(5)
        self.assertEqual(wait.quiet_seconds(), 0)                  # 进程退出了
        self.assertIn('没有相关进程在跑', self.lines('system:waiting')[-1])

    async def test_resumed_closes_the_block_and_summarises_long_waits(self):
        wait = self.wait
        wait.begin()
        await self.tick(5)
        self.assertEqual(wait.resumed(), '')
        self.assertEqual(self.emitted[-1], ('system:waiting', ''))
        self.assertFalse(self.lines('system:info'))
        self.assertEqual(wait.resumed(), '')                       # 幂等
        wait.begin()
        await self.tick(45)
        self.assertEqual(wait.resumed(), '✅ 后台等待结束：共 00:45，AI 已继续')
        self.assertEqual((wait.waited_seconds(), wait.quiet_seconds()), (45, 0))

    async def test_silent_finished_task_gets_one_nudge_and_then_stops_keeping_the_run_alive(self):
        wait = self.wait
        self.track()
        self.output('Build failed due to use of deleted Android v1 embedding.\n')
        wait.begin()
        await self.tick(55)
        self.assertEqual(self.sent, [])                             # 还没满一分钟
        await self.tick(5)
        self.assertEqual(len(self.sent), 1)
        self.assertTrue(self.sent[0].startswith(
            '【WorkNode 续跑提醒】后台任务（./gradlew assembleDebug）已经 01:00 没有任何活动（没有新输出，相关进程也已退出）'),
            self.sent[0])
        self.assertIn('继续之前说到要做的后续工作', self.sent[0])
        self.assertFalse(wait.has_pending())                        # 提醒过一次就不再拖住运行
        notice = self.lines('system:info')[0]
        self.assertIn('⚠️ 后台任务（./gradlew assembleDebug）已经 01:00 没有任何活动', notice)
        self.assertIn('已代为发送续跑提醒', notice)
        self.assertIn('已提醒 AI 继续，等待回应 00:00', self.lines('system:waiting')[-1])
        for _ in range(20):
            await self.tick(5)
        self.assertEqual(len(self.sent), 1)                         # 不会每分钟催一次
        self.assertIn('等待回应 01:40', self.lines('system:waiting')[-1])
        self.assertEqual(len([text for text in self.lines('system:info') if '已代为发送' in text]), 1)

    async def test_nudge_is_skipped_when_it_should_not_happen(self):
        off = self.make(nudge=False)                                 # 开关关掉
        off.observe(background_tool_result())
        off.begin()
        await self.tick(60, off)
        self.assertEqual(self.sent, [])

        wait = self.wait
        self.track()
        wait.begin()
        self.awaiting[0] = True                                     # 正在等用户作答（提问 / 权限卡片）
        await self.tick(60)
        self.assertEqual(self.sent, [])
        self.awaiting[0] = False
        self.has_sender[0] = False                                  # 没有发消息的通道：说明原因，这一轮等待不再重试
        await self.tick(5)
        self.assertEqual(self.sent, [])
        self.assertIn('本次运行不支持中途发送消息', self.lines('system:info')[-1])
        self.assertTrue(wait.has_pending())
        await self.tick(5)
        self.assertEqual(len([text for text in self.lines('system:info') if '已代为发送' in text]), 1)

        only_deferred = self.make()                                  # 只是 deferred 工具、没有在册任务：不提醒
        only_deferred.note_result(result(deferred_tool_use=deferred()))
        only_deferred.begin()
        await self.tick(5, only_deferred)
        for _ in range(14):
            await self.tick(5, only_deferred)
        self.assertEqual(self.sent, [])

    async def test_a_new_wait_tries_again_after_the_channel_was_missing(self):
        wait = self.wait
        self.track()
        self.has_sender[0] = False
        wait.begin()
        for _ in range(12):
            await self.tick(5)
        self.assertEqual(self.sent, [])
        wait.resumed()
        self.has_sender[0] = True
        wait.begin()
        for _ in range(12):
            await self.tick(5)
        self.assertEqual(len(self.sent), 1)

    async def test_nudge_waits_longer_when_processes_cannot_be_seen(self):
        wait = self.make(FakeProbe(bw.ProcessSample()))              # psutil 不可用 / CLI 进程拿不到
        wait.observe(background_tool_result())
        wait.begin()
        for _ in range(59):
            await self.tick(5, wait)
        self.assertEqual(self.sent, [])                              # 五分钟才提醒
        await self.tick(5, wait)
        self.assertEqual(len(self.sent), 1)
        self.assertIn('已经 05:00 没有任何活动（没有新输出）', self.sent[0])
        self.assertNotIn('进程', self.lines('system:waiting')[-1])   # 拿不到进程信息就不乱说

    async def test_sender_failure_is_reported_and_retried_after_a_backoff(self):
        attempts = []

        async def flaky(text):
            attempts.append(text)
            if len(attempts) == 1:
                raise RuntimeError('stdin closed')

        wait = self.make(sender=lambda: flaky)
        wait.observe(background_tool_result())
        wait.begin()
        for _ in range(12):
            await self.tick(5, wait)
        self.assertEqual(len(attempts), 1)
        self.assertTrue(any('续跑提醒没有发出去：stdin closed' in text for text in self.lines('system:info')))
        self.assertTrue(wait.has_pending())
        for _ in range(11):
            await self.tick(5, wait)                                # 下一分钟才重试
        self.assertEqual(len(attempts), 1)
        await self.tick(5, wait)
        self.assertEqual(len(attempts), 2)
        self.assertFalse(wait.has_pending())

    async def test_settle_runs_before_sending(self):
        order = []

        async def settle():
            order.append('settle')

        async def send(text):
            order.append('send')

        wait = self.make(sender=lambda: send, settle=settle)
        wait.observe(background_tool_result())
        wait.begin()
        for _ in range(12):
            await self.tick(5, wait)
        self.assertEqual(order, ['settle', 'send'])

    def test_idle_notice_tells_what_happens_next(self):
        notice = self.wait.idle_notice(600)
        self.assertIn('已经 10:00 没有任何活动', notice)
        self.assertIn('本次运行结束', notice)
        self.assertIn('重新发送即可让 AI 查看它的结果', notice)


# ---------------------------------------------------------------- 宿主路由（离屏，零 WebEngine）


class HostRoutingTests(unittest.TestCase):
    """``system:waiting`` → 正文里原地刷新的进度块；``system:status`` → 分组表头状态字；都不持久化。"""

    def test_waiting_block_is_routed_in_place_and_never_persisted(self):
        from ui.main_window import MainWindow
        blocks, statuses, written, observed = [], [], [], []
        target = SimpleNamespace(update_run_status=lambda *v: statuses.append(v),
                                 update_wait_status=lambda *v: blocks.append(v),
                                 set_active_run=lambda *v: statuses.append('active'))
        run = SimpleNamespace(output_observer=lambda *v: observed.append(v), last_system_line='', last_system_ts={})
        ctx = SimpleNamespace(display_target=lambda _: target)
        host = SimpleNamespace(_take_run=lambda *_: run, _display_ai=lambda *v: written.append(v),
                              _set_output_phase=lambda *v: None)
        MainWindow._handle_ai_output(host, ctx, 'run-a', '⏳ 等待后台任务 · 已等待 00:05\x1b[36m · 进程 2 个\n> Task :x',
                                     'system:waiting')
        self.assertEqual(blocks, [('run-a', '⏳ 等待后台任务 · 已等待 00:05 · 进程 2 个', '> Task :x')])   # 入口净化 ANSI
        MainWindow._handle_ai_output(host, ctx, 'run-a', '', 'system:waiting')                          # 收起
        self.assertEqual(blocks[-1], ('run-a', '', ''))
        MainWindow._handle_ai_output(host, ctx, 'run-a', '⏳ 等待后台任务 · 00:05', 'system:status')
        self.assertEqual(statuses[-1], ('run-a', '⏳ 等待后台任务 · 00:05'))
        self.assertEqual((written, observed), ([], []))                     # 不落 ai_out、不进观察者
        # 没有这个能力的输出目标（验证假件、别的控件）安静跳过
        plain = SimpleNamespace(display_target=lambda _: SimpleNamespace())
        MainWindow._handle_ai_output(host, plain, 'run-a', '⏳ …', 'system:waiting')

    def test_preview_builds_one_replaceable_block_per_run(self):
        import json
        from ui.widgets.markdown_preview import MarkdownPreview
        scripts = []
        preview = SimpleNamespace(_page_ready=True, _active_run_id='run-a',
                                 web=SimpleNamespace(page=lambda: SimpleNamespace(runJavaScript=scripts.append)))
        preview.remove_transient = MarkdownPreview.remove_transient.__get__(preview)
        preview._inject_transient = MarkdownPreview._inject_transient.__get__(preview)
        MarkdownPreview.update_wait_status(preview, 'run-a', '⏳ 等待 <build>', 'a < b\n> Task :x')
        html = json.loads(scripts[-1].split('el.outerHTML = ', 1)[1].split(';\n', 1)[0].rstrip(';'))
        self.assertIn('<div class="wb-wait" data-transient-key="run-a:system:waiting">', html)
        self.assertIn('<div class="wb-wait-head">⏳ 等待 &lt;build&gt;</div>', html)
        self.assertIn('<pre class="wb-wait-tail">a &lt; b\n&gt; Task :x</pre>', html)
        MarkdownPreview.update_wait_status(preview, 'run-a', '⏳ 第二次')        # 没有输出就不带 tail
        self.assertNotIn('wb-wait-tail', scripts[-1])
        self.assertIn('run-a', scripts[-1])                                  # 追加目标 = 这条 run 的分组
        MarkdownPreview.update_wait_status(preview, 'run-a', '')
        self.assertIn('el.remove()', scripts[-1])
        preview._page_ready = False
        count = len(scripts)
        MarkdownPreview.update_wait_status(preview, 'run-a', '⏳ …')
        MarkdownPreview.update_wait_status(preview, 'run-a', '')
        self.assertEqual(len(scripts), count)                                # 页面没就绪：什么都不做


# ---------------------------------------------------------------- _run_query 接线


class FakeSDK:
    """假的 SDK 客户端：先吐 ``first``；``later(续跑提醒文本)`` 给出的后续消息要等收到提醒才吐。"""

    def __init__(self, first, later=None, hang=False, delay=0.0):
        self.first, self.later, self.hang, self.delay = first, later, hang, delay
        self.prompts = []
        self.nudged = asyncio.Event()

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False

    async def query(self, prompt):
        self.prompts.append(prompt)
        self.nudged.set()

    async def interrupt(self):
        pass

    async def receive_messages(self):
        for message in self.first:
            yield message
        if self.later is not None:
            await self.nudged.wait()
            for message in self.later(self.prompts[-1]):
                yield message
        else:
            if self.delay:
                await asyncio.sleep(self.delay)
                for message in self.follow_up:
                    yield message
            elif self.hang:
                await asyncio.Event().wait()

    follow_up = ()


class RunQueryTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.client = client_mod.ClaudeAIClient()
        self.client._live_prompts = LivePrompts()
        self.client._live_enabled = True
        self.client._STREAM_IDLE_POLL = 0.01
        self.client._STREAM_IDLE_GRACE = 0.3
        self.outputs, self.errors = [], []
        slow = patch.multiple(bw, REPORT_SECONDS=0.05, NUDGE_AFTER=0.2, NUDGE_AFTER_BLIND=0.2,
                              TRACE_SECONDS=99, SUMMARY_AFTER=99, QUIET_HINT_AFTER=99)
        slow.start()
        self.addCleanup(slow.stop)
        # 拿得到 CLI 进程号，也看得到进程树（只是没有任务进程）
        probe = patch.object(bw, 'ProcessProbe', lambda pid: FakeProbe(processes()))
        probe.start()
        self.addCleanup(probe.stop)

    async def run(self, sdk):
        sdk._transport = SimpleNamespace(_process=SimpleNamespace(pid=4242))
        with patch.object(client_mod, 'ClaudeSDKClient', lambda options: sdk):
            await self.client._run_query.__wrapped__(
                self.client, 'hello', ClaudeAgentOptions(setting_sources=[]),
                emit_output=lambda text, subtype='': self.outputs.append((subtype, text)),
                emit_error=self.errors.append)
        return self.outputs

    def lines(self, subtype):
        return [text for kind, text in self.outputs if kind == subtype]

    @staticmethod
    def started():
        """模型把构建放到后台、说完「预计几分钟」、回合干净地结束——CLI 却不再出声。"""
        return [SystemMessage('init', {'session_id': 'ses-1'}), background_tool_call(), background_tool_result(),
                AssistantMessage(content=[TextBlock('构建已在后台运行（预计几分钟）。完成后我将核验 APK 产物。')], model='test'),
                result()]

    @staticmethod
    def completion():
        return [TaskNotificationMessage('task_notification', {'task_id': 'bg123', 'status': 'completed'}, status='completed'),
                AssistantMessage(content=[TextBlock('构建失败：Android v1 embedding。')], model='test'),
                result('已核对：构建失败，原因见上。')]

    async def test_silent_finished_task_is_reported_and_nudged_then_the_run_completes(self):
        def later(nudge):
            return [UserMessage(content=nudge), *RunQueryTests.completion()]

        sdk = FakeSDK(self.started(), later)
        await self.run(sdk)
        self.assertEqual(self.errors, [''])
        self.assertEqual(len(sdk.prompts), 1)
        self.assertTrue(sdk.prompts[0].startswith(
            '【WorkNode 续跑提醒】后台任务（./gradlew assembleDebug）已经 00:00 没有任何活动（没有新输出，相关进程也已退出）'),
            sdk.prompts)
        self.assertEqual(self.lines('system:status')[0], '⏳ 等待后台任务（./gradlew assembleDebug） · 00:00')
        self.assertIn('⏳ 等待后台任务（./gradlew assembleDebug） · 已等待 00:00 · 没有相关进程在跑 · 后台还没有输出',
                      self.lines('system:waiting')[0])
        self.assertEqual(len([text for text in self.lines('system:info') if '已代为发送续跑提醒' in text]), 1)
        self.assertIn('⏳ 等待后台任务（./gradlew assembleDebug） · 已等待', self.lines('system:waiting')[-1])
        self.assertIn('已提醒 AI 继续', self.lines('system:waiting')[-1])
        self.assertEqual(self.lines('system:waiting')[-2], '')        # 等到了消息：进度块收起
        self.assertIn(('assistant', '构建失败：Android v1 embedding。'), self.outputs)
        self.assertIn(('success', '已核对：构建失败，原因见上。'), self.outputs)
        self.assertIsNone(self.client._background_wait)

    async def test_cli_that_continues_by_itself_gets_progress_but_no_nudge(self):
        sdk = FakeSDK(self.started(), delay=0.16)
        sdk.follow_up = RunQueryTests.completion()
        await self.run(sdk)
        self.assertEqual((sdk.prompts, self.errors), ([], ['']))
        self.assertGreaterEqual(len(self.lines('system:waiting')), 2)   # 期间一直在报进度
        self.assertEqual(self.lines('system:waiting')[-1], '')
        self.assertFalse([text for text in self.lines('system:info') if '续跑提醒' in text])
        self.assertIn(('success', '已核对：构建失败，原因见上。'), self.outputs)

    async def test_active_background_work_keeps_the_run_alive_past_the_idle_grace(self):
        activity = [True]

        class Scripted(bw.BackgroundWait):
            def _collect(self):
                from dataclasses import replace
                return replace(super()._collect(), progressed=activity[0])

        async def stop_working():
            await asyncio.sleep(0.5)
            activity[0] = False

        with patch.object(client_mod, 'BackgroundWait', Scripted), patch.dict(os.environ, {'WORKNODE_BACKGROUND_NUDGE': '0'}):
            began = time.monotonic()
            await self.run(FakeSDK(self.started(), hang=True))
            took = time.monotonic() - began
        self.assertGreater(took, 0.75)                                # 活动期间没被 0.3 秒的兜底掐掉
        self.assertLess(took, 1.6)
        self.assertEqual(self.errors, [''])
        notice = [text for text in self.lines('system:info') if text.startswith('⏹ 后台任务')]
        self.assertTrue(notice and '本次运行结束' in notice[0], self.lines('system:info'))
        self.assertEqual(self.lines('system:waiting')[-1], '')
        self.assertIsNone(self.client._background_wait)

    async def test_stalled_background_ends_with_an_explanation_when_nudges_are_off(self):
        with patch.dict(os.environ, {'WORKNODE_BACKGROUND_NUDGE': '0'}):
            began = time.monotonic()
            await self.run(FakeSDK(self.started(), hang=True))
            took = time.monotonic() - began
        self.assertGreaterEqual(took, 0.28)                           # 没有活动：照旧到点就结束
        self.assertLess(took, 0.8)
        self.assertEqual(self.errors, [''])
        self.assertTrue(any(text.startswith('⏹ 后台任务（./gradlew assembleDebug）已经 00:00 没有任何活动')
                            for text in self.lines('system:info')), self.lines('system:info'))

    async def test_without_a_channel_to_message_the_session_the_wait_falls_back_to_the_idle_notice(self):
        self.client._live_enabled = False
        await self.run(FakeSDK(self.started(), hang=True))
        self.assertEqual(self.errors, [''])
        self.assertTrue(any('本次运行不支持中途发送消息' in text for text in self.lines('system:info')), self.lines('system:info'))
        self.assertTrue(any('本次运行结束' in text for text in self.lines('system:info')))
        self.assertEqual(len([text for text in self.lines('system:info') if '已代为发送' in text]), 1)

    async def test_ordinary_turns_do_not_show_a_wait_block(self):
        await self.run(FakeSDK([SystemMessage('init', {'session_id': 'ses-1'}), result('普通完成')]))
        self.assertEqual(self.errors, [''])
        self.assertEqual((self.lines('system:waiting'), self.lines('system:status')), ([], []))
        self.assertIn(('success', '普通完成'), self.outputs)


if __name__ == '__main__':
    unittest.main()
