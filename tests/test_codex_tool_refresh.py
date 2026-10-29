"""Tool changes are reconciled before a turn, with the source history preserved."""
import json
from pathlib import Path
import tempfile
import unittest

from core.ai_module.chatgpt.thread_tools import catalog_key, history_excerpt, reconcile_tools, rollout_tools, HISTORY_CHARS


def write_rollout(path, specs):
    rows = [{'type': 'session_meta', 'payload': {'dynamic_tools': specs}},
            {'type': 'response_item', 'payload': {'type': 'message', 'role': 'user',
                'content': [{'type': 'input_text', 'text': 'Keep the existing requirement.'}]}},
            {'type': 'response_item', 'payload': {'type': 'message', 'role': 'assistant',
                'content': [{'type': 'output_text', 'text': 'Previous conclusion, not verified.'}]}}]
    path.write_text('\n'.join(json.dumps(row) for row in rows), encoding='utf-8')


class RefreshTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'rollout.jsonl'
        self.spec = {'name': 'worknode_fixture_describe', 'description': 'Read capabilities',
                     'inputSchema': {'type': 'object'}}
        self.requests = []
        owner = self
        class Server:
            async def request(self, method, params):
                owner.requests.append((method, params))
                return {'thread': {'id': params['threadId'], 'path': str(owner.path)}}
        self.server = Server()
        self.params = {'threadId': 'original', 'excludeTurns': True, 'cwd': self.temp.name,
                       'developerInstructions': 'Current instructions', 'config': {'web_search': 'disabled'}}

    async def test_added_removed_or_changed_tools_start_with_fresh_catalog_and_recent_history(self):
        for old, new in [([], [self.spec]), ([self.spec], []),
                         ([self.spec], [{**self.spec, 'description': 'Updated capability'}]),
                         ([self.spec], [{**self.spec, 'inputSchema': {'type': 'object', 'required': ['name']}}])]:
            for mode in ('thread/resume', 'thread/fork'):
                with self.subTest(mode=mode, old=old, new=new):
                    write_rollout(self.path, old)
                    original = self.path.read_bytes()
                    method, params, prompt, migrated = await reconcile_tools(self.server, mode, self.params, new, 'Current question')
                    self.assertTrue(migrated)
                    self.assertEqual(method, 'thread/start')
                    self.assertEqual(params['dynamicTools'], new)
                    self.assertNotIn('threadId', params)
                    self.assertNotIn('excludeTurns', params)
                    self.assertEqual(params['developerInstructions'], self.params['developerInstructions'])
                    self.assertIn('Keep the existing requirement.', prompt)
                    self.assertIn('Previous conclusion, not verified.', prompt)
                    self.assertTrue(prompt.endswith('Current question'))
                    self.assertEqual(self.path.read_bytes(), original)

    async def test_same_catalog_preserves_resume_and_fork_and_ignores_registration_order(self):
        second = {**self.spec, 'name': 'other'}
        write_rollout(self.path, [second, {**self.spec, 'type': 'function'}])
        for mode in ('thread/resume', 'thread/fork'):
            method, params, prompt, migrated = await reconcile_tools(self.server, mode, self.params, [self.spec, second], 'Continue')
            self.assertFalse(migrated)
            self.assertEqual(method, mode)
            self.assertEqual(params, self.params)
            self.assertEqual(prompt, 'Continue')

    async def test_new_session_does_not_read_or_inherit_an_old_thread(self):
        method, params, prompt, migrated = await reconcile_tools(self.server, 'thread/start', {}, [self.spec], 'Start')
        self.assertFalse(migrated)
        self.assertEqual(self.requests, [])
        self.assertEqual(params['dynamicTools'], [self.spec])
        self.assertEqual(prompt, 'Start')

    async def test_unreadable_metadata_does_not_silently_drop_existing_history(self):
        self.path.write_text('broken', encoding='utf-8')
        with self.assertRaisesRegex(RuntimeError, '原会话保留'):
            await reconcile_tools(self.server, 'thread/resume', self.params, [], 'Continue')

    def test_excerpt_is_bounded_and_retains_latest_messages_and_source(self):
        write_rollout(self.path, [])
        with self.path.open('a', encoding='utf-8') as stream:
            for i in range(20):
                stream.write('\n' + json.dumps({'type': 'response_item', 'payload': {'type': 'message',
                    'role': 'user', 'content': [{'text': str(i) + 'x' * 8000}]}}))
            stream.write('\n' + json.dumps({'type': 'response_item', 'payload': {'type': 'message',
                'role': 'user', 'content': [{'text': 'LATEST REQUIREMENT'}]}}))
        excerpt = history_excerpt(self.path, 'source')
        self.assertLess(len(excerpt), HISTORY_CHARS + 1000)
        self.assertIn('LATEST REQUIREMENT', excerpt)
        self.assertIn(str(self.path), excerpt)
        self.assertIn('近期摘录', excerpt)
        self.assertEqual(rollout_tools(self.path), [])
        self.assertEqual(catalog_key([]), '[]')


class ToolDescriptionTests(unittest.TestCase):
    def test_extension_can_supply_a_capability_summary_and_unknown_service_has_neutral_fallback(self):
        from core.ai_module.lazy_mcp import entry_specs
        self.assertIn('Analysis and SDK tools', entry_specs('custom', 'Analysis and SDK tools')[0]['description'])
        self.assertIn('custom', entry_specs('custom')[0]['description'])
        self.assertNotIn('向用户提问', entry_specs('custom')[0]['description'])
        self.assertIn('向用户提问', entry_specs('worknode')[0]['description'])
