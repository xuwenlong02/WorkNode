"""Context handoff and streamed metrics; legacy code_analysis diagnostics retired."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import AsyncMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.ai_module.config import ClaudeConfig
from core.ai_module.context_preflight import prepare_context
from core.ai_module.run_metrics import RunMetrics
from claude_agent_sdk import AssistantMessage, ToolUseBlock


class PreflightTests(unittest.IsolatedAsyncioTestCase):
    async def test_default_keeps_81180_token_session(self):
        from core.ai_module.ai_config import AIProjectConfig
        from core.context_mirror.snapshot import AIContextSnapshot
        config = ClaudeConfig(cwd='project', session_id='source', resume=True)
        self.assertEqual(config.auto_handoff_tokens, 600000)
        self.assertEqual(AIProjectConfig().auto_handoff_tokens, 600000)
        with patch('core.ai_module.context_preflight.session_estimate', return_value={'last_request_tokens': 81180, 'tokens': 80000}), patch('core.ai_module.context_preflight.generate_handoff_summary_async', AsyncMock()) as summary:
            fresh, prompt = await prepare_context(config, 'continue', lambda *_: None)
        self.assertIs(fresh, config)
        self.assertEqual(prompt, 'continue')
        summary.assert_not_awaited()
        snapshot = AIContextSnapshot(resume=True, session_id='source', session_estimated_tokens=81180)
        self.assertNotIn('sess:auto_handoff', [r['key'] for r in snapshot.context_breakdown()])

    async def test_auto_summary_usage_is_reported(self):
        from core.ai_module.session_handoff import generate_handoff_summary_async
        from claude_agent_sdk import ResultMessage
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / '.worknode/sessions/p/source.jsonl'
            path.parent.mkdir(parents=True)
            path.write_text(json.dumps({'uuid': 'u', 'type': 'user', 'message': {'content': 'old goal'}}))
            async def fake_query(prompt, options):
                self.assertIn('new crash goal', prompt)
                self.assertEqual(options.tools, [])
                yield ResultMessage(subtype='success', duration_ms=1, duration_api_ms=1,
                                    is_error=False, num_turns=1, session_id='summary', result='new goal, verification pending',
                                    usage={'input_tokens': 100, 'output_tokens': 20})
            usage = []
            with patch('claude_agent_sdk.query', fake_query):
                await generate_handoff_summary_async(directory, 'source', 'new crash goal', usage.append)
            self.assertEqual(usage[0]['phase'], 'auto_handoff')
            self.assertEqual(usage[0]['input_tokens'], 100)

    async def test_new_context_preserves_source_and_current_goal(self):
        with tempfile.TemporaryDirectory() as directory:
            config = ClaudeConfig(cwd=directory, session_id='source', resume=True)
            summary = AsyncMock(return_value='目标：修复 crash；约束：保持兼容；验证未完成')
            with patch('core.ai_module.context_preflight.session_estimate', return_value={'last_request_tokens': 600000, 'tokens': 590000}), patch('core.ai_module.context_preflight.generate_handoff_summary_async', summary):
                fresh, prompt = await prepare_context(config, '分析 crash.txt', lambda *_: None)
            self.assertTrue(config.resume)
            self.assertEqual(config.session_id, 'source')
            self.assertFalse(fresh.resume)
            self.assertIsNone(fresh.session_id)
            self.assertIn('验证未完成', prompt)
            self.assertTrue(prompt.endswith('分析 crash.txt'))
            self.assertEqual(summary.await_args.args, (directory, 'source', '分析 crash.txt'))
            self.assertIsNone(summary.await_args.kwargs['on_usage'])
            self.assertEqual(len(list(Path(directory).glob('.worknode/handoffs/auto-*.md'))), 1)

    async def test_failure_does_not_mutate_source(self):
        config = ClaudeConfig(cwd='project', session_id='source', resume=True, auto_handoff_tokens=60000)
        with patch('core.ai_module.context_preflight.session_estimate', return_value={'last_request_tokens': 100000, 'tokens': 10}), patch('core.ai_module.context_preflight.generate_handoff_summary_async', AsyncMock(side_effect=ValueError('failed'))):
            output = []
            fresh, prompt = await prepare_context(config, 'goal', lambda text, _: output.append(text))
            self.assertIs(fresh, config)
            self.assertEqual(prompt, 'goal')
            self.assertIn('继续执行当前请求', output[-1])
        self.assertEqual(config.session_id, 'source')
        self.assertTrue(config.resume)

    async def test_disabled_fork_and_short_history(self):
        with patch('core.ai_module.context_preflight.generate_handoff_summary_async', AsyncMock()) as summary, patch('core.ai_module.context_preflight.session_estimate', return_value={'last_request_tokens': 100, 'tokens': 100}):
            for overrides in ({'auto_handoff_tokens': 0}, {'fork_session': True}, {}, {'compact': True}):
                config = ClaudeConfig(cwd='project', resume=True, session_id='source', **overrides)
                result, prompt = await prepare_context(config, 'goal', lambda *_: None)
                self.assertIs(result, config)
                self.assertEqual(prompt, 'goal')
            summary.assert_not_awaited()


class MetricsTests(unittest.TestCase):
    def test_next_context_budget_excludes_old_history(self):
        from core.context_mirror.snapshot import AIContextSnapshot
        snapshot = AIContextSnapshot(resume=True, session_id='source', session_estimated_tokens=100000,
                                     session_estimate_details={'last_request_tokens': 105193},
                                     config={'auto_handoff_tokens': 60000})
        rows = snapshot.context_breakdown()
        self.assertFalse(next(r for r in rows if r['key'] == 'sess:full')['included'])
        self.assertEqual(next(r for r in rows if r['key'] == 'sess:auto_handoff')['range_max'], 6000)
        snapshot.fork_session = True
        self.assertNotIn('sess:auto_handoff', [r['key'] for r in snapshot.context_breakdown()])

    def test_stream_fragments_are_not_requests(self):
        metrics = RunMetrics()
        first = AssistantMessage(model='test', message_id='one', content=[ToolUseBlock(id='t1', name='Read', input={})], usage={'input_tokens': 100, 'cache_read_input_tokens': 900})
        metrics.observe(first)
        metrics.observe(first)
        metrics.observe(AssistantMessage(model='test', message_id='two', content=[], usage={'input_tokens': 1200}))
        self.assertEqual(metrics.summary(), {'model_requests': 2, 'tool_calls': 1, 'first_request_tokens': 1000, 'last_request_tokens': 1200})
        metrics.observe(AssistantMessage(model='test', content=[]))
        self.assertNotIn('model_requests', metrics.summary())

    def test_output_speed_counts_only_time_waiting_on_the_model(self):
        from claude_agent_sdk import SystemMessage, TextBlock, UserMessage

        class ResultMessage:  # note() 只认类名：后台等待从这里起算、到下一条用户侧消息为止
            pass

        clock = [0.0]
        metrics = RunMetrics(clock=lambda: clock[0])            # 起跑 t=0
        clock[0] = 4.0
        metrics.note(SystemMessage(subtype='init', data={'session_id': 's'}))   # CLI 4 秒就绪：不算等模型
        clock[0] = 14.0                                         # 第一次模型回复 10 秒后到
        metrics.observe(AssistantMessage(model='test', message_id='one', content=[TextBlock(text='a')],
                                          usage={'output_tokens': 50}))
        clock[0] = 14.2                                         # 同一条回复的第二片：不重复计时、不重复计 token
        metrics.observe(AssistantMessage(model='test', message_id='one',
                                          content=[ToolUseBlock(id='t1', name='Read', input={})],
                                          usage={'output_tokens': 50}))
        clock[0] = 40.0                                         # 工具跑了 26 秒
        metrics.note(UserMessage(content=[{'type': 'tool_result', 'tool_use_id': 't1', 'content': 'ok'}]))
        metrics.note(SystemMessage(subtype='status', data={}))   # 生成途中的遥测：不重新起表
        clock[0] = 45.0                                         # 第二次模型回复 5 秒后到
        metrics.observe(AssistantMessage(model='test', message_id='two', content=[], usage={'output_tokens': 100}))
        self.assertEqual(metrics.summary(), {'tool_calls': 1, 'model_requests': 2,
                                             'model_seconds': 15.0, 'output_tps': 10.0})
        # 后台任务：ResultMessage 之后等了 5 分钟，任务通知到了模型才接着写——这 5 分钟不算
        clock[0] = 45.5
        metrics.note(ResultMessage())
        clock[0] = 345.5
        metrics.note(SystemMessage(subtype='task_notification', data={}))
        clock[0] = 350.5
        metrics.observe(AssistantMessage(model='test', message_id='three', content=[], usage={'output_tokens': 100}))
        # 子代理的回复不进主线的计时和 token
        clock[0] = 351.5
        metrics.observe(AssistantMessage(model='sub', message_id='sub-1', content=[], usage={'output_tokens': 5000},
                                          parent_tool_use_id='t1'))
        self.assertEqual(metrics.summary(), {'tool_calls': 1, 'model_requests': 3,
                                             'model_seconds': 20.0, 'output_tps': 12.5})
        self.assertEqual(metrics.summary()['output_tps'], round((50 + 100 + 100) / 20.0, 1))
        # 没有 message id 就去不了重（同一份 usage 每片带一次）：宁缺勿错，不报速度
        blind = RunMetrics(clock=lambda: clock[0])
        blind.observe(AssistantMessage(model='test', content=[], usage={'output_tokens': 300}))
        self.assertNotIn('output_tps', blind.summary())
        self.assertNotIn('model_requests', blind.summary())


if __name__ == '__main__':
    unittest.main()
