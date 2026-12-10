"""Generic discovery and execution against actual MCP transports, no model calls."""
import asyncio
from contextlib import asynccontextmanager
from copy import deepcopy
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock

from core.mcp_testing.catalog import Target,configured_targets
from core.mcp_testing.transport import connect,memory_transport
from core.mcp_testing.discovery import discover,pages
from core.mcp_testing.runner import execute,TestSession
from core.mcp_testing.schema import suggested_arguments,check_arguments,assert_result
from core.mcp_testing.report import Redactor,markdown_report
from core.mcp_testing.store import load_cases,save_cases

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT/'tests/fixtures/mcp_testing_server.py'


def target(project):
    return Target('fixture',dict(type='stdio',command=sys.executable,args=['-X','utf8',str(FIXTURE)],
        env={'WORKNODE_MCP_QA':'actual-env'}),project)


def wait_for(fn,timeout=15):
    end = time.monotonic()+timeout
    while time.monotonic()<end:
        value = fn()
        if value:
            return value
        time.sleep(.02)
    raise AssertionError('Timed out waiting for owned MCP session')


class SchemaTests(unittest.TestCase):
    def test_defaults_local_refs_and_missing_business_arguments(self):
        schema = {'type':'object','$defs':{'limit':{'type':'integer','default':8}},
            'properties':{'query':{'type':'string','minLength':1},'limit':{'$ref':'#/$defs/limit'},'mode':{'enum':['sdk','official']}},'required':['query']}
        self.assertEqual(suggested_arguments(schema),{'limit':8,'mode':'sdk'})
        self.assertTrue(check_arguments(schema,suggested_arguments(schema)))
        self.assertFalse(check_arguments(schema,{'query':'Button','limit':8}))
        self.assertTrue(check_arguments({'$ref':'https://invalid.example/schema'},{}))

    def test_assertions_error_text_and_json_pointer(self):
        response = {'isError':False,'structuredContent':{'a/b':[{'~':'中文'}]}}
        self.assertEqual(assert_result(response,{'contains':'中文','json':[{'pointer':'/structuredContent/a~1b/0/~0','equals':'中文'}]}),[])
        self.assertTrue(assert_result(response,{'isError':True}))
        self.assertTrue(assert_result(response,{'json':[{'pointer':'/missing','equals':0}]}))
        text_result = {'content':[{'type':'text','text':'{"success":false}'}]}
        self.assertTrue(assert_result(text_result,{'json':[{'source':'text','pointer':'/success','equals':True}]}))
        self.assertFalse(assert_result(text_result,{'json':[{'source':'text','pointer':'/success','equals':False}]}))
        with self.assertRaises(ValueError):
            assert_result(response,{'unknown':True})

    def test_reports_are_inert_bounded_and_redact_secrets(self):
        redactor = Redactor({'headers':{'Authorization':'Bearer private-token'}})
        redactor.learn({'password':'hidden-password'})
        record = redactor.clean({'name':'<img src=x> | bad','status':'通过',
            'arguments':{'password':'hidden-password'},'result':{'content':[{'type':'text','text':'Bearer private-token\n```bash\nevil\n``` hidden-password'},
            {'type':'image','mimeType':'image/png','data':'a'*50000}]}})
        text = markdown_report('fixture',[],[record])
        self.assertNotIn('private-token',text)
        self.assertNotIn('hidden-password',text)
        import markdown
        rendered = markdown.markdown(text,extensions=['fenced_code','tables'])
        self.assertNotIn('<img',rendered)
        self.assertNotIn('\n```bash\n',text)
        self.assertLess(len(text),40000)
        response = redactor.clean({'content':[{'type':'text','text':'{"access_token":"newly-issued-token"}'}]})
        self.assertNotIn('newly-issued-token',str(response))

    def test_explicit_case_storage_and_corrupt_file_not_silently_overwritten(self):
        with tempfile.TemporaryDirectory() as folder:
            cases = {'operation':{'arguments':{'query':'中文'},'expect':{'contains':'ok'},'enabled':True}}
            path = save_cases(folder,cases)
            self.assertEqual(load_cases(folder),cases)
            self.assertFalse(list(path.parent.glob('.cases-*.tmp')))
            path.write_text('not JSON',encoding='utf-8')
            with self.assertRaises(ValueError):
                load_cases(folder)


class ProtocolTests(unittest.IsolatedAsyncioTestCase):
    async def test_real_http_and_sse_transports(self):
        import requests
        for transport,url_path in [('streamable-http','/mcp'),('sse','/sse')]:
            with self.subTest(transport=transport), tempfile.TemporaryDirectory() as folder:
                with socket.socket() as free:
                    free.bind(('127.0.0.1',0))
                    port = free.getsockname()[1]
                process = subprocess.Popen([sys.executable,'-X','utf8',str(FIXTURE),'--transport',transport,'--port',str(port)],
                    stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                    creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
                try:
                    url = f'http://127.0.0.1:{port}'+url_path
                    def ready():
                        if process.poll() is not None:
                            raise AssertionError('Fixture server exited')
                        try:
                            requests.get(f'http://127.0.0.1:{port}/qa-readiness',timeout=.15)
                            return True
                        except requests.RequestException:
                            return False
                    await asyncio.to_thread(wait_for,ready)
                    endpoint = Target('fixture',{'type':'sse' if transport=='sse' else 'http','url':url},folder)
                    async with connect(endpoint) as (session,gateway):
                        operations = await discover(session,await session.initialize(),gateway)
                        operation = next(operation for operation in operations if operation['name']=='add')
                        record = await execute(session,operation,{'arguments':{'a':4,'b':5},'expect':{'json':[{'pointer':'/structuredContent/sum','equals':9}]}})
                        self.assertEqual(record['status'],'通过',record)
                finally:
                    process.terminate()
                    process.wait(timeout=5)

    async def test_real_stdio_all_kinds_arguments_assertions_errors_and_timeout(self):
        with tempfile.TemporaryDirectory() as folder:
            async with connect(target(folder)) as (session,gateway):
                initialized = await session.initialize()
                operations = await discover(session,initialized,gateway)
                self.assertEqual({operation['kind'] for operation in operations},{'tool','resource','template','prompt'})
                by_name = {operation['name']:operation for operation in operations}
                definition = await execute(session,by_name['echo'],{},contract=True)
                self.assertEqual(definition['status'],'定义通过')
                self.assertEqual((await execute(session,by_name['add'],{'arguments':{}}))['status'],'待补参数')
                result = await execute(session,by_name['add'],{'arguments':{'a':2,'b':3},'expect':{'json':[{'pointer':'/structuredContent/sum','equals':5}]}})
                self.assertEqual(result['status'],'通过',result)
                self.assertEqual((await execute(session,by_name['failure'],{'arguments':{}}))['status'],'失败')
                self.assertEqual((await execute(session,by_name['failure'],{'arguments':{},'expect':{'isError':True}}))['status'],'通过')
                self.assertEqual((await execute(session,by_name['wait'],{'arguments':{'seconds':3}},timeout=.05))['status'],'超时')
                for name,arguments,text in [('fixture://status',{'uri':'fixture://status'},'ready'),
                    ('fixture://item/{name}',{'uri':'fixture://item/worknode'},'worknode'),('greeting',{'name':'QA'},'QA')]:
                    record = await execute(session,by_name[name],{'arguments':arguments,'expect':{'contains':text}})
                    self.assertEqual(record['status'],'通过',record)
                env = await execute(session,by_name['context'],{'arguments':{}})
                self.assertEqual(env['result']['structuredContent']['env'],'actual-env')
                self.assertEqual(Path(env['result']['structuredContent']['cwd']),Path(folder))

    async def test_real_builtin_lazy_gateway_discovery_and_call(self):
        from core.ai_module.ai_config import AIProjectConfig,resolve_mcp_prompt
        with tempfile.TemporaryDirectory() as folder:
            builtin = next(item for item in configured_targets(folder,AIProjectConfig()) if item.name=='harmony_docs')
            async with connect(builtin) as (session,gateway):
                self.assertTrue(gateway)
                operations = await discover(session,await session.initialize(),gateway)
                self.assertEqual({operation['name'] for operation in operations},{'search','read','list_sources'})
                self.assertTrue(all(operation['instructions']==resolve_mcp_prompt('harmony_docs') for operation in operations))
                operation = next(operation for operation in operations if operation['name']=='list_sources')
                result = await execute(session,operation,{'arguments':{}},gateway=True)
                self.assertEqual(result['status'],'通过',result)

    async def test_pagination_duplicate_cursor_and_duplicate_interfaces(self):
        method = AsyncMock(side_effect=[SimpleNamespace(tools=[1],nextCursor='same'),SimpleNamespace(tools=[2],nextCursor='same')])
        with self.assertRaisesRegex(ValueError,'重复'):
            await pages(method,'tools')
        session = SimpleNamespace(list_tools=AsyncMock(return_value=SimpleNamespace(tools=[
            {'name':'same','inputSchema':{}},{'name':'same','inputSchema':{}}],nextCursor=None)))
        init = SimpleNamespace(capabilities=SimpleNamespace(tools=True,resources=None,prompts=None))
        with self.assertRaisesRegex(ValueError,'重复'):
            await discover(session,init)

    async def test_invalid_output_and_assertion_do_not_pass(self):
        operation = dict(kind='tool',name='fixture',inputSchema={'type':'object'},outputSchema={'type':'object','required':['value']})
        session = SimpleNamespace(call_tool=AsyncMock(return_value={'content':[],'structuredContent':{}}))
        self.assertEqual((await execute(session,operation,{'arguments':{}}))['status'],'失败')
        session.call_tool.reset_mock()
        self.assertEqual((await execute(session,operation,{'arguments':{},'expect':{'bad':1}}))['status'],'失败')
        session.call_tool.assert_not_called()


class WorkerTests(unittest.TestCase):
    def test_real_builtin_interactive_callback_reply_without_real_pending_cards(self):
        with tempfile.TemporaryDirectory() as folder:
            events = []
            worker = TestSession(Target('worknode',{'type':'sdk'},folder,'worknode'),events.append)
            worker.start()
            try:
                catalog = wait_for(lambda:next((e for e in events if e['kind']=='catalog'),None))
                operation = catalog['operations'][0]
                worker.submit(dict(kind='run',cases=[(operation,{'arguments':{'blocking':True,'questions':[
                    {'question':'QA callback only','options':[{'label':'one'},{'label':'two'}]}]}})]))
                interaction = wait_for(lambda:next((e for e in events if e['kind']=='interaction'),None))
                self.assertTrue(interaction['reply']({'answer':'QA supplied answer'}))
                result = wait_for(lambda:next((e for e in events if e['kind']=='result'),None))
                self.assertEqual(result['record']['status'],'通过',result)
                self.assertIn('QA supplied answer',json.dumps(result))
            finally:
                worker.stop()
                self.assertTrue(worker.done.wait(10))

    def test_cancel_batch_retains_session_and_shutdown_releases_subprocess(self):
        with tempfile.TemporaryDirectory() as folder:
            events = []
            worker = TestSession(target(folder),events.append)
            worker.start()
            try:
                catalog = wait_for(lambda:next((e for e in events if e['kind']=='catalog'),None))
                wait = next(o for o in catalog['operations'] if o['name']=='wait')
                echo = next(o for o in catalog['operations'] if o['name']=='echo')
                worker.submit(dict(kind='run',cases=[(wait,{'arguments':{'seconds':10}}),(echo,{'arguments':{}})]))
                wait_for(lambda:worker._operation_task)
                worker.cancel()
                wait_for(lambda:len([e for e in events if e['kind']=='result'])==2)
                self.assertTrue(all(e['record']['status']=='已取消' for e in events if e['kind']=='result'))
                self.assertFalse(worker.done.is_set())
                events.clear()
                worker.submit(dict(kind='run',cases=[(echo,{'arguments':{'message':'after cancellation'}})]))
                result = wait_for(lambda:next((e for e in events if e['kind']=='result'),None))
                self.assertEqual(result['record']['status'],'通过',result)
                events.clear()
                worker.target.denied = ['mcp__fixture__echo']
                worker.submit(dict(kind='run',cases=[(echo,{'arguments':{'message':'blocked'}})]))
                denied = wait_for(lambda:next((e for e in events if e['kind']=='result'),None))
                self.assertEqual(denied['record']['status'],'已禁止')
            finally:
                worker.stop()
                self.assertTrue(worker.done.wait(10))

    def test_configured_new_external_server_needs_no_test_registration(self):
        from core.ai_module.ai_config import AIProjectConfig
        config = AIProjectConfig(mcp_servers=[dict(name='future_server',type='http',url='http://127.0.0.1/mcp')])
        config.enable_hypium = config.enable_user_tool = config.enable_ask_user = config.enable_history = config.enable_harmony_docs = config.enable_actions = config.enable_agent_memory = False
        self.assertEqual([item.name for item in configured_targets(str(ROOT),config)],['future_server'])


if __name__=='__main__':
    unittest.main()
