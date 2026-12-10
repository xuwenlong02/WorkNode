"""自动交接：失败后按退避等待，不在同一个会话里每次发送都重新生成摘要；
摘要超出篇幅上限时压缩 / 截断，而不是整份丢弃。

零网络、零模型调用：会话估算与摘要生成打桩，模型请求用假 query。
"""
import asyncio
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import time
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from core.ai_module import context_preflight
from core.ai_module.config import ClaudeConfig
from core.ai_module.constants import estimate_tokens
from core.ai_module.context_preflight import RETRY_COOLDOWNS, prepare_context, retry_pause, wait_text
from core.ai_module.claude.session_handoff import SUMMARY_TOKEN_LIMIT, SUMMARY_TRUNCATION_NOTE

#: 真机事故的量级：ohos_ijkplayer 主会话上次请求 676,102 token，阈值 600,000。
OVER = {'last_request_tokens': 676102, 'tokens': 607454, 'messages': 1203, 'partial': False, 'note': '估算说明'}
STATE = '.worknode/handoffs/auto-retry.json'


def failing(message):
    return AsyncMock(side_effect=TimeoutError(message))


class BackoffTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.project = self.tmp.name
        (Path(self.project) / '.worknode').mkdir()
        self.clock = [1764218316.0]
        clock = patch('core.ai_module.context_preflight.time.time', side_effect=lambda: self.clock[0])
        clock.start()
        self.addCleanup(clock.stop)

    def config(self, **overrides):
        return ClaudeConfig(cwd=overrides.pop('cwd', self.project), session_id='source', resume=True,
                            auto_handoff_tokens=600000, **overrides)

    def state(self):
        return json.loads((Path(self.project) / STATE).read_text(encoding='utf-8'))

    async def test_failure_pauses_following_sends_until_the_cooldown_passes(self):
        summary = failing('正在生成摘要第 3/4 段超过 180 秒未完成；请检查项目模型服务是否响应。原会话保留。')
        config = self.config()
        output = []
        emit = lambda text, _: output.append(text)
        with patch.object(context_preflight, 'session_estimate', return_value=OVER), \
             patch.object(context_preflight, 'generate_handoff_summary_async', summary):
            fresh, prompt = await prepare_context(config, 'goal', emit)
            self.assertIs(fresh, config)
            self.assertEqual(prompt, 'goal')
            self.assertIn('会调用模型', output[0])
            self.assertIn('继续执行当前请求', output[-1])
            self.assertIn('同一会话 30 分钟 内不再自动重试', output[-1])
            self.assertEqual(summary.await_count, 1)
            self.assertEqual(self.state()['source']['failures'], 1)
            self.assertIn('第 3/4 段', self.state()['source']['reason'])
            self.assertFalse(list(Path(self.project).glob('.worknode/handoffs/*.md')))

            # 等待期内再发送：不再调模型，只提示一行，沿用原会话——真机上每次都重来就是这里。
            self.clock[0] += RETRY_COOLDOWNS[0] - 60
            output.clear()
            fresh, prompt = await prepare_context(config, 'next', emit)
            self.assertIs(fresh, config)
            self.assertEqual(prompt, 'next')
            self.assertEqual(summary.await_count, 1)
            self.assertEqual(len(output), 1)
            self.assertIn('自动交接此前未完成', output[0])
            self.assertIn('第 3/4 段', output[0])
            self.assertIn('不再自动重试，本次沿用原会话', output[0])
            self.assertNotIn('会调用模型', output[0])

            # 等待期过后再试一次；这次成功：开新会话、交接文件落盘、失败记录清掉。
            summary.side_effect = None
            summary.return_value = '## 当前目标\n修复 crash；验证未完成'
            self.clock[0] += 61
            output.clear()
            fresh, prompt = await prepare_context(config, 'third', emit)
            self.assertEqual(summary.await_count, 2)
            self.assertFalse(fresh.resume)
            self.assertIsNone(fresh.session_id)
            self.assertIn('自动交接完成', output[-1])
            self.assertTrue(prompt.endswith('third'))
            self.assertEqual(len(list(Path(self.project).glob('.worknode/handoffs/auto-*.md'))), 1)
            self.assertIsNone(retry_pause(self.project, 'source'))
            self.assertNotIn('source', self.state())

    async def test_repeated_failures_wait_longer_each_time(self):
        summary = failing('摘要模型未返回结果')
        config = self.config()
        output = []
        emit = lambda text, _: output.append(text)
        with patch.object(context_preflight, 'session_estimate', return_value=OVER), \
             patch.object(context_preflight, 'generate_handoff_summary_async', summary):
            for index, (cooldown, text) in enumerate(zip(RETRY_COOLDOWNS, ('30 分钟', '2 小时', '8 小时', '24 小时'))):
                output.clear()
                await prepare_context(config, f'goal{index}', emit)
                self.assertEqual(summary.await_count, index + 1)
                self.assertIn(f'同一会话 {text} 内不再自动重试', output[-1])
                await prepare_context(config, f'again{index}', emit)   # 等待期内：不再调模型
                self.assertEqual(summary.await_count, index + 1)
                self.clock[0] += cooldown + 1
            output.clear()
            await prepare_context(config, 'goal5', emit)
            self.assertEqual(summary.await_count, 5)
            self.assertIn('同一会话 24 小时 内不再自动重试', output[-1])
            self.assertEqual(self.state()['source']['failures'], 5)

    async def test_stopping_the_run_is_not_a_failure(self):
        stopped = []
        async def stalled(*args, **kwargs):
            stopped.append(True)
            await asyncio.Event().wait()
        config = self.config()
        # 打桩的是带轮询的外层包装里面的内层函数：包装负责检查取消并关闭查询。
        with patch.object(context_preflight, 'session_estimate', return_value=OVER), \
             patch('core.ai_module.session_handoff._generate_handoff_summary_async', stalled), \
             patch('core.ai_module.session_handoff.HANDOFF_POLL_SECONDS', .005):
            with self.assertRaises(asyncio.CancelledError):
                await prepare_context(config, 'goal', lambda *_: None, is_cancelled=lambda: bool(stopped))
        self.assertTrue(stopped)
        self.assertFalse((Path(self.project) / STATE).exists())
        self.assertIsNone(retry_pause(self.project, 'source'))

    async def test_uninitialized_project_directory_is_left_alone(self):
        summary = failing('failed')
        config = self.config(cwd='project')
        output = []
        original = os.getcwd()
        os.chdir(self.project)
        self.addCleanup(os.chdir, original)
        with patch.object(context_preflight, 'session_estimate', return_value=OVER), \
             patch.object(context_preflight, 'generate_handoff_summary_async', summary):
            fresh, _ = await prepare_context(config, 'goal', lambda text, _: output.append(text))
        self.assertIs(fresh, config)
        self.assertIn('不再自动重试', output[-1])
        self.assertEqual(sorted(os.listdir(self.project)), ['.worknode'])

    def test_broken_or_expired_state_never_blocks_the_handoff(self):
        path = Path(self.project) / STATE
        path.parent.mkdir(parents=True)
        expired = {'failures': 1, 'last_failed_at': self.clock[0] - 8 * 86400}
        for content in ('not json', '[]', '{"source": {"failures": 0, "last_failed_at": 1}}',
                        '{"source": {"failures": "x", "last_failed_at": 1}}',
                        '{"source": {"failures": 1, "last_failed_at": "soon"}}',
                        json.dumps({'source': expired})):
            path.write_text(content, encoding='utf-8')
            with self.subTest(content=content):
                self.assertIsNone(retry_pause(self.project, 'source'))
        path.write_text(json.dumps({'source': {'failures': 2, 'last_failed_at': self.clock[0], 'reason': 'r'}}), encoding='utf-8')
        pause = retry_pause(self.project, 'source')
        self.assertEqual((pause['failures'], pause['until'], pause['reason']),
                         (2, self.clock[0] + RETRY_COOLDOWNS[1], 'r'))

    def test_state_keeps_only_the_most_recent_sessions(self):
        for number in range(25):
            self.clock[0] += 1
            context_preflight._record_failure(self.project, f's{number}', 'x')
        state = self.state()
        self.assertEqual(len(state), context_preflight._STATE_KEEP)
        self.assertNotIn('s0', state)
        self.assertIn('s24', state)

    def test_wait_text(self):
        now = self.clock[0]
        self.assertEqual(wait_text(now - 500, now=now), '1 分钟')
        self.assertEqual(wait_text(now + 30 * 60, now=now), '30 分钟')
        self.assertEqual(wait_text(now + 90 * 60, now=now), '1.5 小时')
        self.assertEqual(wait_text(now + 8 * 3600, now=now), '8 小时')


class CondenseTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.project = self.tmp.name

    async def summarize(self, replies, text='历史内容'):
        """按顺序用 replies 回复每次模型请求；返回 (交接摘要, 各次请求的提示词, 进度)。"""
        from claude_agent_sdk import ResultMessage
        from core.ai_module.claude import session_handoff as claude_handoff
        history = ([{'type': 'user', 'uuid': 'u', 'message': {'content': text}},
                    {'type': 'assistant', 'uuid': 'a', 'message': {'content': '已做一部分，验证未完成'}}],
                   Path(self.project) / 'history.jsonl', False)
        prompts, progress, index = [], [], [0]
        async def query(*, prompt, options):
            prompts.append(prompt)
            assert options.tools == []
            reply = replies[index[0]]
            index[0] += 1
            yield ResultMessage(subtype='success', duration_ms=0, duration_api_ms=0, is_error=False,
                                num_turns=1, session_id='summary', result=reply)
        config = SimpleNamespace(model='fixture-model', env_vars=[])
        with patch.object(claude_handoff, 'read_active_session', return_value=history), \
             patch('core.ai_module.ai_config.load_config', return_value=config), \
             patch('claude_agent_sdk.query', query):
            result = await claude_handoff._generate_handoff_summary_async(self.project, 'prior', on_progress=progress.append)
        return result, prompts, progress

    async def test_over_long_summary_is_condensed_instead_of_discarded(self):
        # 真机现象：每段输出 6 千到 1 万 token，第二、三段后超过 5,000 上限，整份摘要被丢弃。
        result, prompts, progress = await self.summarize(['目标' * 6000, '## 当前目标\n修复 crash（u）；验证未完成'])
        self.assertIn('修复 crash（u）', result)
        self.assertNotIn('目标目标', result)
        self.assertEqual(len(prompts), 2)
        self.assertIn(str(SUMMARY_TOKEN_LIMIT), prompts[1])
        self.assertIn('请压缩成 2500 中文字以内', prompts[1])
        self.assertIn('摘要超出篇幅上限，正在压缩', progress)
        self.assertLessEqual(estimate_tokens(result), 6000)

    async def test_condense_that_does_not_shrink_is_clipped_not_lost(self):
        result, prompts, _ = await self.summarize(['长' * 9000, '更长' * 9000])
        self.assertEqual(len(prompts), 2)
        self.assertTrue(result.startswith('长长长'))
        self.assertIn(SUMMARY_TRUNCATION_NOTE, result)
        # 截断后的正文不超上限；加上标记与历史索引页脚仍在宿主的 6,000 以内
        self.assertLessEqual(estimate_tokens(result.split(SUMMARY_TRUNCATION_NOTE)[0]), SUMMARY_TOKEN_LIMIT)
        self.assertLessEqual(estimate_tokens(result), 6000)

    async def test_each_segment_is_checked_on_its_own(self):
        result, prompts, _ = await self.summarize(
            ['超' * 5200, '短摘要一', '长' * 5200, '短摘要二'], text='史' * 30000)
        self.assertEqual(len(prompts), 4)
        self.assertIn('历史第 1/2 段', prompts[0])
        self.assertIn('历史第 2/2 段', prompts[2])
        self.assertIn('短摘要一', prompts[2])   # 压缩后的第一段结果带入第二段
        self.assertIn('短摘要二', result)

    async def test_summary_within_budget_costs_no_extra_request(self):
        result, prompts, progress = await self.summarize(['合格的摘要'])
        self.assertIn('合格的摘要', result)
        self.assertEqual(len(prompts), 1)
        self.assertFalse(any('压缩' in step for step in progress))

    async def test_empty_summary_is_still_an_error(self):
        with self.assertRaisesRegex(ValueError, '摘要为空'):
            await self.summarize([''])


def claude_handoff_limit():
    from core.ai_module.claude.session_handoff import SUMMARY_TOKEN_LIMIT
    return SUMMARY_TOKEN_LIMIT


class AssistantTipTests(unittest.TestCase):
    """AI 悬浮窗的会话用量提示：等待期内不能再写「下次发送将自动交接」。"""

    def usage(self, paused):
        from ui.start_work import StartWorkPanel
        project = tempfile.mkdtemp(prefix='handoff tip ')
        self.addCleanup(shutil.rmtree, project, ignore_errors=True)
        (Path(project) / '.worknode/handoffs').mkdir(parents=True)
        if paused:
            (Path(project) / STATE).write_text(
                json.dumps({'test': {'failures': 1, 'last_failed_at': time.time(), 'reason': '超时'}}), encoding='utf-8')
        output = []
        fake = SimpleNamespace(_project=SimpleNamespace(local_path=project, session_id='test'),
                               _fork_source_session_id=None, _force_new_session=False,
                               _any_run_alive=lambda: False,
                               ai_assistant=SimpleNamespace(get_run_options=lambda: {},
                                                            set_session_usage=lambda *args: output.append(args)))
        fake._assistant_session_key = lambda: StartWorkPanel._assistant_session_key(fake)
        def immediate(fn, ready, failed):
            ready(fn())
        with patch('utils.async_worker.run_cpu', immediate), \
             patch('core.ai_module.session_handoff.session_estimate', return_value=OVER), \
             patch('ui.start_work.ai_config.load_config', return_value=SimpleNamespace(auto_handoff_tokens=600000)):
            StartWorkPanel._refresh_assistant_session_usage(fake)
        return output[-1]

    def test_waiting_period_is_shown_instead_of_a_false_promise(self):
        text, tip, _ = self.usage(paused=True)
        self.assertIn('自动交接此前未完成', text)
        self.assertIn('内不再自动重试', text)
        self.assertNotIn('下次发送将自动交接', text)
        self.assertIn('压缩会话', tip)

    def test_without_a_failure_the_automatic_handoff_is_announced(self):
        text, tip, _ = self.usage(paused=False)
        self.assertIn('下次发送将自动交接新会话', text)
        self.assertIn('额外模型用量', tip)


if __name__ == '__main__':
    unittest.main()
