"""Selected sessions are cleared/deleted durably without restoring old context."""
import asyncio
from dataclasses import replace
import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock,Mock,patch
from uuid import uuid4

from core.ai_module import AIConfig
from core.ai_module import session_maintenance as maintenance
from core.ai_module.local_transcripts import append_message,messages,transcript_path
from core.ai_module.main_sessions import remember_main_session,main_session
from core.ai_module.session_providers import record_session_provider, session_provider


class SessionMaintenanceTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='worknode-session-maintenance-')
        self.addCleanup(self.temp.cleanup)
        self.project=Path(self.temp.name)/'project'
        self.project.mkdir()
        self.sid=str(uuid4())
        self.other=str(uuid4())
        self.config=AIConfig(provider='chatgpt',cwd=str(self.project))
        record_session_provider(self.project,self.sid,'chatgpt')
        for sid in [self.sid,self.other]:
            append_message(self.project,sid,'user','private text '+sid,'chatgpt')
        self.adapter=patch('core.ai_module.chatgpt.maintenance.delete_history',new_callable=AsyncMock)
        self.delete=self.adapter.start()
        self.addCleanup(self.adapter.stop)

    def maintain(self,operation,sid=None):
        return asyncio.run(maintenance.maintain_session(self.config,sid or self.sid,operation,title='保留这个标题'))

    def test_clear_keeps_one_empty_row_and_removes_only_its_history(self):
        self.maintain('clear')
        self.delete.assert_awaited_once()
        self.assertFalse(transcript_path(self.project,self.sid,'chatgpt').exists())
        self.assertTrue(messages(self.project,self.other,'chatgpt'))
        rows=maintenance.visible_sessions(str(self.project),'chatgpt',[])
        self.assertEqual([(row.session_id,row.summary) for row in rows],[(self.sid,'保留这个标题')])
        from core.ai_module.session_services import messages as read
        self.assertEqual(read(str(self.project),self.sid),[])
        # A stale or delayed native read cannot restore cleared messages.
        stale=SimpleNamespace(session_id=self.sid,summary='Old title',last_modified=1)
        self.assertEqual(maintenance.visible_sessions(str(self.project),'chatgpt',[stale])[0].file_size,0)
        self.maintain('clear')
        self.delete.assert_awaited_once()

    def test_delete_current_session_clears_only_matching_pointers(self):
        remember_main_session(str(self.project),self.sid,'chatgpt')
        remember_main_session(str(self.project),self.other,'claude')
        pointer=self.project/'.worknode/session_id.txt'
        pointer.write_text(self.sid,encoding='utf-8')
        self.maintain('delete')
        self.assertEqual(pointer.read_text(encoding='utf-8'),'')
        self.assertEqual(main_session(str(self.project),'','chatgpt'),'')
        entries=json.loads((self.project/'.worknode/sessions/.main-providers.json').read_text())
        self.assertEqual(entries,{'claude':self.other})
        stale=SimpleNamespace(session_id=self.sid,summary='Deleted',last_modified=1)
        self.assertEqual(maintenance.visible_sessions(str(self.project),'chatgpt',[stale]),[])

    def test_delete_noncurrent_session_preserves_the_current_pointer(self):
        pointer=self.project/'.worknode/session_id.txt'
        pointer.write_text(self.other,encoding='utf-8')
        self.maintain('delete')
        self.assertEqual(pointer.read_text(encoding='utf-8'),self.other)

    def test_clear_then_delete_does_not_repeat_native_deletion(self):
        self.maintain('clear')
        self.maintain('delete')
        self.delete.assert_awaited_once()
        self.assertFalse(maintenance.visible_sessions(str(self.project),'chatgpt',[]))

    def test_clearing_an_unindexed_native_session_retains_its_provider_identity(self):
        self.assertFalse(session_provider(self.project,self.other))
        self.maintain('clear',self.other)
        self.assertEqual(session_provider(self.project,self.other),'chatgpt')
        self.assertEqual(main_session(str(self.project),self.other,'chatgpt'),self.other)

    def test_running_session_blocks_mutations_until_the_run_finishes(self):
        token,_=maintenance.begin_run(str(self.project),'chatgpt',self.sid)
        try:
            with self.assertRaisesRegex(RuntimeError,'正在运行'):
                self.maintain('delete')
        finally:
            maintenance.finish_run(token)
        self.delete.assert_not_awaited()
        self.maintain('delete')

    def test_provider_failure_preserves_local_history_and_selection_state(self):
        self.delete.side_effect=RuntimeError('native delete refused')
        with self.assertRaisesRegex(RuntimeError,'native delete refused'):
            self.maintain('clear')
        self.assertTrue(messages(self.project,self.sid,'chatgpt'))
        self.assertEqual(maintenance.session_state(str(self.project),'chatgpt',self.sid),'')

    def test_invalid_ids_and_wrong_provider_are_rejected_before_deletion(self):
        with self.assertRaises(ValueError):
            self.maintain('delete','../../escape')
        record_session_provider(self.project,self.sid,'claude')
        with self.assertRaisesRegex(ValueError,'其他 AI 服务'):
            self.maintain('delete')
        self.delete.assert_not_awaited()

    def test_cleared_session_starts_fresh_and_deleted_session_cannot_resume(self):
        from core.ai_module.client import run_ai
        self.maintain('clear')
        config=replace(self.config,session_id=self.sid,resume=True)
        received=[]
        def run(**kwargs):
            received.append(kwargs['config'])
            kwargs['on_session_id'](self.other)
            kwargs['on_finished'](0)
        client=SimpleNamespace(run=run)
        with patch('core.ai_module.client._get_client',return_value=client):
            run_ai('new prompt',config)
        self.assertTrue(received[0].clear)
        self.assertFalse(received[0].resume)
        self.assertIsNone(received[0].session_id)
        self.assertTrue(config.resume,'The caller config must not be mutated')
        errors=[]
        with patch('core.ai_module.client._get_client') as factory:
            run_ai('must not resume',config,on_error=errors.append)
        factory.assert_not_called()
        self.assertIn('已删除',errors[0])

    def test_claude_native_and_store_transcripts_and_subagents_are_deleted_together(self):
        from core.ai_module.claude.session_store import build_session_store
        from claude_agent_sdk._internal.sessions import project_key_for_directory
        home=Path(self.temp.name)/'claude'
        key=project_key_for_directory(str(self.project))
        native=home/'projects'/key/(self.sid+'.jsonl')
        native.parent.mkdir(parents=True)
        record={'type':'user','sessionId':self.sid,'uuid':str(uuid4()),'cwd':str(self.project),
            'message':{'role':'user','content':'delete me'},'timestamp':'2026-10-24T00:00:00.000Z'}
        native.write_text(json.dumps(record)+'\n',encoding='utf-8')
        child=native.with_suffix('')/'subagents'
        child.mkdir(parents=True)
        (child/'agent.jsonl').write_text('private subagent',encoding='utf-8')
        store=build_session_store(str(self.project))
        asyncio.run(store.append({'project_key':key,'session_id':self.sid},[record]))
        mirror=self.project/'.worknode/sessions'/key/(self.sid+'.jsonl')
        self.assertTrue(mirror.exists())
        record_session_provider(self.project,self.sid,'claude')
        with patch.dict(os.environ,{'CLAUDE_CONFIG_DIR':str(home)}):
            asyncio.run(maintenance.maintain_session(replace(self.config,provider='claude'),self.sid,'delete'))
        self.assertFalse(native.exists())
        self.assertFalse(native.with_suffix('').exists())
        self.assertFalse(mirror.exists())


if __name__=='__main__':
    unittest.main()
