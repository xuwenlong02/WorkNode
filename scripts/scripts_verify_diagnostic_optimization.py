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


if __name__ == '__main__':
    unittest.main()
