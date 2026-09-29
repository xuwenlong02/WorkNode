"""Handoff timeouts/cancellation release queries and never strand the request."""
import asyncio
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch, AsyncMock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.ai_module import session_handoff as handoff
from core.ai_module.context_preflight import prepare_context
from core.ai_module.config import ClaudeConfig


class HandoffWaitTests(unittest.IsolatedAsyncioTestCase):
    async def test_completed_segments_do_not_share_one_timeout_budget(self):
        async def segmented(project, sid, goal, usage, progress):
            for i in range(4):
                progress(f'正在生成摘要第 {i+1}/4 段')
                await asyncio.sleep(.08)
            return 'complete summary'
        updates = []
        with patch.object(handoff, '_generate_handoff_summary_async', segmented), \
             patch.object(handoff, 'HANDOFF_TIMEOUT_SECONDS', .2), \
             patch.object(handoff, 'HANDOFF_POLL_SECONDS', .005):
            result = await handoff.generate_handoff_summary_async('project', 'source', on_progress=updates.append)
        self.assertEqual(result, 'complete summary')
        self.assertEqual(len(updates), 4)

    async def test_timeout_reports_progress_closes_query_and_resumes_original(self):
        with tempfile.TemporaryDirectory() as directory:
            transcript = Path(directory) / '.worknode/sessions/p/source.jsonl'
            transcript.parent.mkdir(parents=True)
            transcript.write_text(json.dumps(dict(uuid='u', type='user', message={'content':'goal'})), encoding='utf-8')
            closed = []
            async def stalled_query(**kwargs):
                try:
                    await asyncio.Event().wait()
                    yield None
                finally:
                    closed.append(True)
            config = ClaudeConfig(cwd=directory, session_id='source', resume=True, auto_handoff_tokens=60000)
            output = []
            with patch('claude_agent_sdk.query', stalled_query), \
                 patch.object(handoff, 'HANDOFF_TIMEOUT_SECONDS', .08), \
                 patch.object(handoff, 'HANDOFF_PROGRESS_SECONDS', .01), \
                 patch.object(handoff, 'HANDOFF_POLL_SECONDS', .005), \
                 patch('core.ai_module.context_preflight.session_estimate', return_value={'last_request_tokens':81180}):
                fresh, prompt = await prepare_context(config, 'continue', lambda s, _: output.append(s))
            self.assertIs(fresh, config)
            self.assertEqual(prompt, 'continue')
            self.assertTrue(closed)
            self.assertTrue(any('第 1/1 段' in s for s in output))
            self.assertTrue(any('已等待' in s for s in output))
            self.assertIn('第 1/1 段超过', output[-1])
            self.assertIn('继续执行当前请求', output[-1])
            self.assertFalse(list(Path(directory).glob('.worknode/handoffs/*.md')))
            self.assertTrue(transcript.exists())

    async def test_stop_cancels_summary_instead_of_sending_request(self):
        stopped, closed = [], []
        async def stalled(*args):
            try:
                stopped.append(True)
                await asyncio.Event().wait()
            finally:
                closed.append(True)
        config = ClaudeConfig(cwd='project', session_id='source', resume=True, auto_handoff_tokens=60000)
        with patch.object(handoff, '_generate_handoff_summary_async', stalled), \
             patch.object(handoff, 'HANDOFF_POLL_SECONDS', .005), \
             patch('core.ai_module.context_preflight.session_estimate', return_value={'last_request_tokens':81180}):
            with self.assertRaises(asyncio.CancelledError):
                await prepare_context(config, 'continue', lambda *_: None, is_cancelled=lambda: bool(stopped))
        self.assertTrue(closed)
        self.assertEqual(config.session_id, 'source')

    async def test_client_stops_before_main_query_when_handoff_cancelled(self):
        from core.ai_module.client import ClaudeAIClient
        client = ClaudeAIClient()
        output, errors = [], []
        with patch('core.ai_module.context_preflight.prepare_context', AsyncMock(side_effect=asyncio.CancelledError)), \
             patch.object(client, '_run_query', AsyncMock()) as query:
            await client._run_with_sdk('goal', ClaudeConfig(), lambda s, _: output.append(s), errors.append)
        query.assert_not_awaited()
        self.assertFalse(errors)
        self.assertIn('本次请求未发送', output[-1])


if __name__ == '__main__':
    unittest.main()
