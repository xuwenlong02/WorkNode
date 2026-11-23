"""Native copy contracts use fork operations only, with independent local evidence."""
import asyncio
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import AsyncMock, Mock, patch

from core.ai_module.ai_config import AIProjectConfig, save_config
from core.ai_module.local_transcripts import append_message, messages
from core.ai_module.session_copy import copy_session
from core.ai_module.session_providers import record_session_provider, session_provider


class SessionCopyTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='worknode-session-copy-')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.source, self.child = self.root / 'source', self.root / 'child'
        self.source.mkdir(); self.child.mkdir()
        self.sid = 'source-session'

    def codex_config(self):
        trace = self.root / 'protocol.jsonl'
        save_config(str(self.source), AIProjectConfig(service_profiles={'chatgpt': {'env_vars': [
            {'key': 'WORKNODE_CODEX_FIXTURE_TRACE', 'value': str(trace)},
            {'key': 'WORKNODE_CODEX_FIXTURE_MODE', 'value': 'paginated'},
            {'key': 'WORKNODE_CODEX_FIXTURE_SOURCE_CWD', 'value': str(self.source)}]}}))
        record_session_provider(str(self.source), self.sid, 'chatgpt')
        return trace

    def test_codex_two_real_subprocesses_copy_rollout_and_fork_without_a_model_turn(self):
        trace = self.codex_config()
        append_message(str(self.source), self.sid, 'user', '完整用户消息', 'chatgpt')
        append_message(str(self.source), self.sid, 'assistant', '完整助手结论', 'chatgpt')
        original = self.source / '.worknode/chatgpt/sessions' / (self.sid + '.jsonl')
        before = original.read_bytes()
        fixture = Path(__file__).parent / 'fixtures/codex_app_server.py'
        with patch('core.ai_module.chatgpt.executable.codex_command', return_value=[sys.executable, '-X', 'utf8', str(fixture.resolve())]):
            copied_id = asyncio.run(copy_session(self.source, self.child, self.sid))
        self.assertEqual(copied_id, 'codex-fixture')
        self.assertEqual(session_provider(str(self.child), copied_id), 'chatgpt')
        copied_messages = messages(str(self.child), copied_id, 'chatgpt')
        self.assertEqual([row.message['content'][0]['text'] for row in copied_messages], ['完整用户消息', '完整助手结论'])
        self.assertTrue(all(row.sessionId == copied_id for row in copied_messages))
        self.assertEqual(original.read_bytes(), before)
        requests = [json.loads(line) for line in trace.read_text(encoding='utf-8').splitlines()]
        self.assertNotIn('turn/start', [r.get('method') for r in requests])
        fork = next(r['params'] for r in requests if r.get('method') == 'thread/fork')
        self.assertEqual(fork['cwd'], str(self.child))
        self.assertEqual(fork['threadId'], self.sid)
        self.assertNotIn('path', fork)  # A backup is evidence, not Codex's registered thread path.
        archive = self.child / '.worknode/session_copies' / self.sid / 'rollout.jsonl'
        self.assertIn('Previous analysis', archive.read_text(encoding='utf-8'))
        self.assertEqual(archive.read_bytes(), (self.source / ('native-' + self.sid + '.jsonl')).read_bytes())

    def test_codex_without_a_local_mirror_still_has_viewable_copied_history(self):
        self.codex_config()
        fixture = Path(__file__).parent / 'fixtures/codex_app_server.py'
        with patch('core.ai_module.chatgpt.executable.codex_command', return_value=[sys.executable, '-X', 'utf8', str(fixture.resolve())]):
            copied_id = asyncio.run(copy_session(self.source, self.child, self.sid))
        self.assertEqual(len(messages(str(self.child), copied_id, 'chatgpt')), 2)

    def test_codex_copy_reads_compressed_history_and_preserves_the_original(self):
        try:
            from compression import zstd
        except ImportError:
            from backports import zstd
        trace = self.codex_config()
        native = self.source / ('native-' + self.sid + '.jsonl.zst')
        rows = [{'type': 'session_meta', 'payload': {'dynamic_tools': []}},
                {'type': 'response_item', 'payload': {'type': 'message', 'role': 'user',
                    'content': [{'text': '保留原始用户要求'}]}},
                {'type': 'response_item', 'payload': {'type': 'function_call_output',
                    'output': '完整工具证据'}}]
        content = '\n'.join(json.dumps(row, ensure_ascii=False) for row in rows).encode('utf-8')
        native.write_bytes(zstd.compress(content))
        original = native.read_bytes()
        fixture = Path(__file__).parent / 'fixtures/codex_app_server.py'
        with patch('core.ai_module.chatgpt.executable.codex_command', return_value=[sys.executable, '-X', 'utf8', str(fixture.resolve())]):
            copied_id = asyncio.run(copy_session(self.source, self.child, self.sid))
        archive = self.child / '.worknode/session_copies' / self.sid / 'rollout.jsonl'
        self.assertEqual(archive.read_bytes(), content)
        self.assertEqual(native.read_bytes(), original)
        self.assertFalse(native.with_suffix('').exists())
        self.assertEqual(messages(str(self.child), copied_id, 'chatgpt')[0].message['content'][0]['text'], '保留原始用户要求')
        requests = [json.loads(line) for line in trace.read_text(encoding='utf-8').splitlines()]
        self.assertNotIn('turn/start', [row.get('method') for row in requests])

    def test_opencode_forks_in_child_scope_and_retains_native_tool_history(self):
        save_config(str(self.source), AIProjectConfig())
        sid = 'ses_source'
        record_session_provider(str(self.source), sid, 'opencode')
        runtime = Mock()
        server, transport = AsyncMock(), AsyncMock()
        transport.__aenter__.return_value = transport
        native = [dict(info=dict(id='msg_user', role='user'), parts=[dict(type='text', text='原始要求')]),
                  dict(info=dict(id='msg_assistant', role='assistant'), parts=[dict(type='text', text='原始结论'),
                      dict(type='tool', tool='read', state=dict(status='completed', output='完整工具证据'))])]
        transport.request.side_effect = [dict(id=sid, directory=str(self.source)),
            dict(id='ses_copied', directory=str(self.child)), native]
        with patch('core.ai_module.opencode_protocol.runtime.runtime_for', return_value=runtime), \
             patch('core.ai_module.opencode_protocol.server.OpenCodeServer', return_value=server) as opened, \
             patch('core.ai_module.opencode_protocol.transport.Transport', return_value=transport):
            copied_id = asyncio.run(copy_session(self.source, self.child, sid))
        self.assertEqual(copied_id, 'ses_copied')
        self.assertEqual(opened.call_args.args[0].cwd, str(self.child))
        self.assertEqual([call.args for call in transport.request.await_args_list], [
            ('GET', '/session/ses_source'), ('POST', '/session/ses_source/fork', {}),
            ('GET', '/session/ses_copied/message')])
        self.assertEqual(len(messages(str(self.child), copied_id, 'opencode')), 2)
        archive = self.child / '.worknode/session_copies/ses_copied/native.json'
        self.assertIn('完整工具证据', archive.read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
