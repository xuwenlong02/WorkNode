"""Verify stream closing and worker-loop cleanup without contacting a model."""
import asyncio
import sys
import unittest
import tempfile
from claude_agent_sdk import ClaudeAgentOptions
from pathlib import Path
from unittest.mock import Mock, patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.ai_module.client import ClaudeAIClient
from core.ai_module.config import ClaudeConfig


class CleanupTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.options = ClaudeAgentOptions(cwd=folder.name)

    def sdk(self, events, *, wait=False):
        class SDK:
            async def __aenter__(self):
                return self
            async def __aexit__(self, *args):
                events.append('disconnect')
            async def query(self, prompt):
                pass
            async def receive_messages(self):
                try:
                    if wait:
                        await asyncio.Event().wait()
                    yield type('ResultMessage', (), {'deferred_tool_use': None})()
                finally:
                    await asyncio.sleep(0)
                    events.append('stream closed')
        return SDK()

    def test_final_result_closes_stream_before_disconnect(self):
        events = []
        client = ClaudeAIClient()
        with patch('core.ai_module.claude.client.ClaudeSDKClient', return_value=self.sdk(events)), \
             patch('core.ai_module.claude.client.handle_result_message'):
            asyncio.run(client._run_query.__wrapped__(client, 'test', self.options, Mock(), Mock()))
        self.assertEqual(events, ['stream closed', 'disconnect'])

    def test_idle_timeout_closes_stream_before_disconnect(self):
        events = []
        client = ClaudeAIClient()
        client._STREAM_IDLE_GRACE = .01
        with patch('core.ai_module.claude.client.ClaudeSDKClient', return_value=self.sdk(events, wait=True)):
            asyncio.run(client._run_query.__wrapped__(client, 'test', self.options, Mock(), Mock()))
        self.assertEqual(events, ['stream closed', 'disconnect'])

    def test_cancel_waiting_stream_closes_before_disconnect(self):
        events = []
        client = ClaudeAIClient()
        async def run():
            task = asyncio.create_task(client._run_query.__wrapped__(client, 'test', self.options, Mock(), Mock()))
            await asyncio.sleep(.01)
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await task
        with patch('core.ai_module.claude.client.ClaudeSDKClient', return_value=self.sdk(events, wait=True)):
            asyncio.run(run())
        self.assertEqual(events, ['stream closed', 'disconnect'])

    def test_worker_drains_tasks_and_generators_before_exit(self):
        client = ClaudeAIClient()
        events, errors, held = [], [], []
        async def background():
            try:
                await asyncio.Event().wait()
            finally:
                await asyncio.sleep(0)
                events.append('task closed')
        async def stream():
            try:
                yield 'message'
            finally:
                await asyncio.sleep(0)
                events.append('generator closed')
        async def fake_run(**kwargs):
            asyncio.get_running_loop().set_exception_handler(lambda loop, context: errors.append(context))
            asyncio.create_task(background())
            held.append(stream())
            await anext(held[0])
            await asyncio.sleep(0)
        client._run_with_sdk = fake_run
        client.run('test', ClaudeConfig())
        client._thread.join(timeout=5)
        self.assertFalse(client._thread.is_alive())
        self.assertCountEqual(events, ['task closed', 'generator closed'])
        self.assertEqual(errors, [])


if __name__ == '__main__':
    unittest.main()
