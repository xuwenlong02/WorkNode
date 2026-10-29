"""Native deletion contracts and directory/running-session guards."""
import asyncio
import tempfile
import unittest
from unittest.mock import AsyncMock, Mock, patch

from core.ai_module import AIConfig
from core.ai_module.chatgpt import maintenance as codex
from core.ai_module.opencode_protocol import maintenance as opencode


class NativeMaintenanceTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='worknode-session-adapter-')
        self.addCleanup(temp.cleanup)
        self.config = AIConfig(cwd=temp.name, provider='chatgpt')

    def codex_server(self, *, directory=None, status='idle'):
        server = AsyncMock()
        server.request.side_effect = [
            {'thread': {'cwd': directory or self.config.cwd, 'status': {'type': status}}}, {}]
        context = AsyncMock()
        context.__aenter__.return_value = server
        return context, server

    def test_codex_reads_metadata_and_deletes_exact_thread_without_a_model_turn(self):
        context, server = self.codex_server()
        with patch.object(codex, 'AppServer', return_value=context), \
                patch.object(codex, 'codex_command', return_value=['fixture']), \
                patch.object(codex, 'initialize', new_callable=AsyncMock):
            asyncio.run(codex.delete_history(self.config, 'selected-thread'))
        self.assertEqual(server.request.await_args_list[0].args,
            ('thread/read', {'threadId': 'selected-thread', 'includeTurns': False}))
        self.assertEqual(server.request.await_args_list[1].args,
            ('thread/delete', {'threadId': 'selected-thread'}))

    def test_codex_rejects_other_projects_and_active_sessions(self):
        for kwargs, error in (({'directory': tempfile.gettempdir()}, ValueError),
                              ({'status': 'active'}, RuntimeError)):
            with self.subTest(kwargs=kwargs):
                context, server = self.codex_server(**kwargs)
                with patch.object(codex, 'AppServer', return_value=context), \
                        patch.object(codex, 'codex_command', return_value=['fixture']), \
                        patch.object(codex, 'initialize', new_callable=AsyncMock):
                    with self.assertRaises(error):
                        asyncio.run(codex.delete_history(self.config, 'selected-thread'))
                self.assertEqual(server.request.await_count, 1)

    def opencode_transport(self, *, directory=None, status='idle', missing=False):
        runtime = Mock()
        server = AsyncMock()
        transport = AsyncMock()
        transport.__aenter__.return_value = transport
        transport.request.side_effect = (RuntimeError('OpenCode GET /session/ses_selected: 404 Missing')
            if missing else [{'directory': directory or self.config.cwd}, {'ses_selected': {'type': status}}, True])
        patches = (patch.object(opencode, 'runtime_for', return_value=runtime),
                   patch.object(opencode, 'OpenCodeServer', return_value=server),
                   patch.object(opencode, 'Transport', return_value=transport))
        return patches, transport

    def execute_opencode(self, patches):
        from contextlib import ExitStack
        with ExitStack() as stack:
            for item in patches:
                stack.enter_context(item)
            asyncio.run(opencode.delete_history(self.config, 'ses_selected'))

    def test_opencode_checks_idle_status_before_deleting_exact_session(self):
        patches, transport = self.opencode_transport()
        self.execute_opencode(patches)
        self.assertEqual([call.args for call in transport.request.await_args_list], [
            ('GET', '/session/ses_selected'), ('GET', '/session/status'), ('DELETE', '/session/ses_selected')])

    def test_opencode_blocks_busy_or_foreign_sessions_and_accepts_already_absent_history(self):
        for kwargs, error, count in (({'directory': tempfile.gettempdir()}, ValueError, 1),
                                    ({'status': 'busy'}, RuntimeError, 2),
                                    ({'missing': True}, None, 1)):
            with self.subTest(kwargs=kwargs):
                patches, transport = self.opencode_transport(**kwargs)
                if error:
                    with self.assertRaises(error):
                        self.execute_opencode(patches)
                else:
                    self.execute_opencode(patches)
                self.assertEqual(transport.request.await_count, count)


if __name__ == '__main__':
    unittest.main()
