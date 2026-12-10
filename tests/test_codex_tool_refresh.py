"""Tool changes are reconciled before a turn, with the source history preserved."""
import json
from pathlib import Path
import tempfile
import unittest

try:
    from compression import zstd
except ImportError:
    from backports import zstd

from core.ai_module.chatgpt.thread_state import catalog_key, history_excerpt, reconcile_thread, rollout_tools, HISTORY_BYTES, HISTORY_CHARS
from core.ai_module.project_context import build_project_context


def write_rollout(path, specs, instructions=''):
    rows = [{'type': 'session_meta', 'payload': {'dynamic_tools': specs}},
            {'type': 'response_item', 'payload': {'type': 'message', 'role': 'user',
                'content': [{'type': 'input_text', 'text': 'Keep the existing requirement.'}]}},
            {'type': 'response_item', 'payload': {'type': 'message', 'role': 'assistant',
                'content': [{'type': 'output_text', 'text': 'Previous conclusion, not verified.'}]}}]
    if instructions:
        rows.insert(1, {'type': 'response_item', 'payload': {'type': 'message', 'role': 'developer',
            'content': [{'type': 'input_text', 'text': instructions}]}})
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
                    method, params, prompt, migrated = await reconcile_thread(self.server, mode, self.params, new, 'Current question')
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
            method, params, prompt, migrated = await reconcile_thread(self.server, mode, self.params, [self.spec, second], 'Continue')
            self.assertFalse(migrated)
            self.assertEqual(method, mode)
            self.assertEqual(params, self.params)
            self.assertEqual(prompt, 'Continue')

    async def test_new_session_does_not_read_or_inherit_an_old_thread(self):
        method, params, prompt, migrated = await reconcile_thread(self.server, 'thread/start', {}, [self.spec], 'Start')
        self.assertFalse(migrated)
        self.assertEqual(self.requests, [])
        self.assertEqual(params['dynamicTools'], [self.spec])
        self.assertEqual(prompt, 'Start')

    async def test_updated_or_legacy_project_constraints_migrate_without_changing_source_history(self):
        previous = build_project_context(self.temp.name, {'code_roots': ['.']}, 'Previous project requirement')
        current = build_project_context(self.temp.name, {'code_roots': ['.']}, 'Current project requirement')
        params = {**self.params, 'developerInstructions': current['text']}
        for instructions in (previous['text'], 'Legacy fixed constraints without a version'):
            for mode in ('thread/resume', 'thread/fork'):
                with self.subTest(mode=mode, instructions=instructions[:50]):
                    write_rollout(self.path, [self.spec], instructions)
                    original = self.path.read_bytes()
                    method, options, prompt, migrated = await reconcile_thread(
                        self.server, mode, params, [self.spec], 'Retry the current node')
                    self.assertTrue(migrated)
                    self.assertEqual(method, 'thread/start')
                    self.assertEqual(options['developerInstructions'], current['text'])
                    self.assertIn('Keep the existing requirement.', prompt)
                    self.assertTrue(prompt.endswith('Retry the current node'))
                    self.assertNotIn('threadId', options)
                    self.assertEqual(self.path.read_bytes(), original)

    async def test_unchanged_project_contract_keeps_native_resume_and_fork(self):
        context = build_project_context(self.temp.name, {'code_roots': ['.']}, 'Current project requirement')
        write_rollout(self.path, [self.spec], context['text'])
        params = {**self.params, 'developerInstructions': context['text']}
        for mode in ('thread/resume', 'thread/fork'):
            method, options, prompt, migrated = await reconcile_thread(self.server, mode, params, [self.spec], 'Continue')
            self.assertFalse(migrated)
            self.assertEqual(method, mode)
            self.assertEqual(options, params)
            self.assertEqual(prompt, 'Continue')

    async def test_unreadable_metadata_does_not_silently_drop_existing_history(self):
        self.path.write_text('broken', encoding='utf-8')
        with self.assertRaisesRegex(RuntimeError, '原会话保留'):
            await reconcile_thread(self.server, 'thread/resume', self.params, [], 'Continue')

    async def test_compressed_history_reconciles_tools_and_contracts_without_materializing_source(self):
        context = build_project_context(self.temp.name, {'code_roots': ['.']}, 'Current requirement')
        params = {**self.params, 'developerInstructions': context['text']}
        plain = self.path
        compressed = plain.with_suffix('.jsonl.zst')
        for advertised in (plain, compressed):
            for mode in ('thread/resume', 'thread/fork'):
                for changed in ('none', 'tools', 'context'):
                    with self.subTest(path=advertised.name, mode=mode, changed=changed):
                        write_rollout(plain, [self.spec], '' if changed == 'context' else context['text'])
                        compressed.write_bytes(zstd.compress(plain.read_bytes()))
                        plain.unlink()
                        original = compressed.read_bytes()
                        self.path = advertised
                        specs = [] if changed == 'tools' else [self.spec]
                        method, options, prompt, migrated = await reconcile_thread(
                            self.server, mode, params, specs, 'Continue')
                        self.assertEqual(migrated, changed != 'none')
                        if migrated:
                            self.assertEqual(method, 'thread/start')
                            self.assertEqual(options['dynamicTools'], specs)
                            self.assertEqual(options['developerInstructions'], context['text'])
                            self.assertNotIn('threadId', options)
                            self.assertIn('Keep the existing requirement.', prompt)
                            self.assertIn('Previous conclusion, not verified.', prompt)
                            self.assertIn(str(compressed), prompt)
                            self.assertTrue(prompt.endswith('Continue'))
                        else:
                            self.assertEqual((method, options, prompt), (mode, params, 'Continue'))
                        self.assertFalse(plain.exists())
                        self.assertEqual(compressed.read_bytes(), original)

    async def test_missing_or_corrupt_compressed_history_does_not_start_an_empty_thread(self):
        compressed = self.path.with_suffix('.jsonl.zst')
        for content in (None, b'not a zstd stream', zstd.compress(b'broken json'), zstd.compress(b'broken json')[:-2]):
            with self.subTest(content=content):
                if content is not None:
                    compressed.write_bytes(content)
                with self.assertRaisesRegex(RuntimeError, '原会话保留'):
                    await reconcile_thread(self.server, 'thread/resume', self.params, [], 'Continue')

    def test_existing_plain_history_takes_priority_over_compressed_sibling(self):
        write_rollout(self.path, [self.spec])
        self.path.with_suffix('.jsonl.zst').write_bytes(b'invalid stale compressed sibling')
        self.assertEqual(rollout_tools(self.path), [self.spec])

    def test_compressed_excerpt_seeks_to_bounded_tail_across_multiple_frames(self):
        write_rollout(self.path, [])
        compressed = self.path.with_suffix('.jsonl.zst')
        padding = json.dumps({'type': 'event_msg', 'payload': {'text': 'x' * 8192}}).encode() + b'\n'
        latest = json.dumps({'type': 'response_item', 'payload': {'type': 'message', 'role': 'user',
            'content': [{'text': 'LATEST REQUIREMENT 最新要求'}]}}, ensure_ascii=False).encode()
        compressed.write_bytes(zstd.compress(self.path.read_bytes() + b'\n')
            + zstd.compress(padding * (HISTORY_BYTES // len(padding) + 1))
            + zstd.compress(latest + b'\n'))
        self.path.unlink()
        excerpt = history_excerpt(self.path, 'source')
        self.assertIn('LATEST REQUIREMENT 最新要求', excerpt)
        self.assertIn(str(compressed), excerpt)
        self.assertIn('近期摘录', excerpt)
        self.assertNotIn('Keep the existing requirement.', excerpt)
        self.assertLess(len(excerpt), HISTORY_CHARS + 1000)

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
