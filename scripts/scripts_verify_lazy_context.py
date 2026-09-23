"""Real MCP request handlers and isolated summary generation, without paid requests."""
import asyncio
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from claude_agent_sdk import tool, ResultMessage
from mcp.types import ListToolsRequest, CallToolRequest, CallToolRequestParams
from core.ai_module.lazy_mcp import create_lazy_mcp_server, configure_lazy_servers


class LazyTests(unittest.IsolatedAsyncioTestCase):
    async def test_builtin_factories_only_publish_gateways(self):
        from core.ai_module.ask_user_tool import build_ask_user_mcp_server
        from core.ai_module.mcp.user_tool import build_user_mcp_server
        from core.ai_module.mcp.hypium_tool.server import build_hypium_mcp_server
        with patch('core.ai_module.mcp.hypium_tool.server.get_driver_manager', return_value=SimpleNamespace(available=True)):
            servers = [build_ask_user_mcp_server(), build_user_mcp_server(None), build_hypium_mcp_server()]
        for server in servers:
            listed = await server['instance'].request_handlers[ListToolsRequest](ListToolsRequest(method='tools/list'))
            self.assertEqual([t.name for t in listed.root.tools], ['describe', 'call'])
            self.assertLess(len(listed.model_dump_json()), 2200)

    async def test_discovery_validation_denial_and_execution(self):
        called = []
        @tool('operation', 'full-secret-definition', {'type': 'object', 'properties': {'n': {'type': 'integer'}}, 'required': ['n']})
        async def operation(args):
            called.append(args)
            return {'content': [{'type': 'text', 'text': str(args['n'])}]}
        server = create_lazy_mcp_server('sample', tools=[operation])
        instance = server['instance']
        listed = await instance.request_handlers[ListToolsRequest](ListToolsRequest(method='tools/list'))
        data = listed.model_dump_json()
        self.assertNotIn('full-secret-definition', data)
        self.assertEqual([t.name for t in listed.root.tools], ['describe', 'call'])
        async def call(name, arguments):
            return (await instance.request_handlers[CallToolRequest](CallToolRequest(method='tools/call', params=CallToolRequestParams(name=name, arguments=arguments)))).root
        self.assertTrue((await call('call', {'name': 'operation', 'arguments': {'n': 1}})).isError)
        self.assertIn('full-secret-definition', (await call('describe', {'name': 'operation'})).model_dump_json())
        self.assertTrue((await call('call', {'name': 'operation', 'arguments': {'n': 'bad'}})).isError)
        self.assertFalse((await call('call', {'name': 'operation', 'arguments': {'n': 1}})).isError)
        options = SimpleNamespace(mcp_servers={'sample': server}, allowed_tools=['mcp__sample__operation'], disallowed_tools=['mcp__sample__operation'])
        configure_lazy_servers(options)
        self.assertTrue((await call('call', {'name': 'operation', 'arguments': {'n': 1}})).isError)
        self.assertEqual(len(called), 1)
        self.assertEqual(options.allowed_tools, ['mcp__sample__describe', 'mcp__sample__call'])


class SummaryTests(unittest.TestCase):
    def test_summary_and_bounded_retrieval(self):
        from core.ai_module.session_handoff import generate_handoff_summary
        from core.ai_module.history_tool import search_history
        with tempfile.TemporaryDirectory() as project:
            path = Path(project) / '.worknode/sessions/p/session.jsonl'
            path.parent.mkdir(parents=True)
            records = [dict(uuid='u', parentUuid=None, type='user', message={'content': '目标：修复连接，保持兼容'}),
                       dict(uuid='a', parentUuid='u', type='assistant', message={'content': '已修改，测试未完成\n```\nLARGE_LOG\n```'})]
            path.write_text('\n'.join(json.dumps(r) for r in records), encoding='utf-8')
            async def fake_query(prompt, options):
                self.assertNotIn('LARGE_LOG', prompt)
                self.assertEqual(options.tools, [])
                self.assertEqual(options.mcp_servers, {})
                self.assertFalse(options.resume)
                yield ResultMessage(subtype='success', duration_ms=0, duration_api_ms=0, is_error=False, num_turns=1, session_id='summary-only', result='## 当前目标\n修复连接，保持兼容（u）\n## 未完成\n测试未执行（a）')
            with patch('claude_agent_sdk.query', fake_query):
                summary = generate_handoff_summary(project, 'session')
            self.assertIn('保持兼容', summary)
            self.assertNotIn('LARGE_LOG', summary)
            self.assertIn('context_history', summary)
            result = search_history(project, {'session_id': 'session', 'uuid': 'a'})
            self.assertIn('LARGE_LOG', result['matches'][0]['text'])
            with self.assertRaises(ValueError):
                search_history(project, {'session_id': '../escape'})


if __name__ == '__main__':
    unittest.main()
