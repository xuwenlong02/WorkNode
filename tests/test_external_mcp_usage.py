"""Capability visibility and real-call accounting behind the lazy host gateway."""
from contextlib import asynccontextmanager
import asyncio
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, patch

from core.ai_module import AIConfig, ai_config
from core.ai_module.host_tools import HostTools
from core.ai_module.prompting import developer_instructions


class ExternalMcpUsageTests(unittest.IsolatedAsyncioTestCase):
    @asynccontextmanager
    async def connected(self, operations, *, denied=None):
        initialized = SimpleNamespace(instructions='Use inventory_lookup for inventory questions.',
            serverInfo=SimpleNamespace(name='A newly installed service',title='Inventory service'))
        response = SimpleNamespace(model_dump=lambda **_: {'content':[{'type':'text','text':'fixture result'}]})
        session = SimpleNamespace(initialize=AsyncMock(return_value=initialized),
            call_tool=AsyncMock(return_value=response), get_prompt=AsyncMock(return_value=response),
            read_resource=AsyncMock(return_value=response))
        @asynccontextmanager
        async def connect(*args):
            yield session, False
        config = AIConfig(mcp_servers=[dict(name='brand-new-service',type='stdio',command='fixture')],
            disallowed_tools=denied)
        with patch('core.ai_module.host_tools.connect_config',connect), \
                patch('core.ai_module.mcp.discovery.discover',AsyncMock(return_value=operations)), \
                patch.object(HostTools,'_builtins'):
            async with HostTools(config,None,lambda *_:None) as host:
                yield host, session

    @staticmethod
    async def describe(host, **arguments):
        response = await host.call('mcp__brand-new-service__describe',arguments)
        return json.loads(response['content'][0]['text'])

    async def test_discovery_explains_capabilities_preserves_instructions_and_counts_only_execution(self):
        operations = [dict(name=name, kind='tool', description=name, inputSchema={'type':'object'})
            for name in ('ctx_execute', 'ctx_search', 'ctx_index', 'ctx_stats')]
        session = SimpleNamespace(initialize=AsyncMock(return_value=SimpleNamespace(instructions='Use narrow queries')),
            call_tool=AsyncMock(return_value=SimpleNamespace(model_dump=lambda **_: {'content':[{'type':'text','text':'fixture stats'}]})))
        @asynccontextmanager
        async def connect(*args):
            yield session, False
        config = AIConfig(mcp_servers=[dict(name='context-mode', type='stdio', command='fixture')],
            mcp_prompts={'context-mode':'project guidance'})
        output = []
        with patch('core.ai_module.host_tools.connect_config', connect), \
                patch('core.ai_module.mcp.discovery.discover', AsyncMock(return_value=operations)), \
                patch.object(HostTools, '_builtins'):
            async with HostTools(config, None, lambda *args: output.append(args)) as host:
                self.assertIn('ctx_execute', host.specs[0]['description'])
                self.assertIn('Use narrow queries', host.instructions())
                spec = await host.call('mcp__context-mode__describe', {'name':'ctx_stats'})
                details = json.loads(spec['content'][0]['text'])
                self.assertIn('Use narrow queries', details['instructions'])
                self.assertIn('project guidance', details['instructions'])
                self.assertEqual(host.external_calls['context-mode'], 0)
                await host.call('mcp__context-mode__call', {'name':'ctx_stats','arguments':{}})
                self.assertEqual(host.external_calls['context-mode'], 1)
        session.call_tool.assert_awaited_once_with('ctx_stats', {})
        self.assertIn('本轮实际调用 1 次', output[-1][0])

    def test_generic_selection_guidance_works_for_an_unknown_service_without_a_profile(self):
        from core.ai_module.claude.options_builder import build_system_prompt_config
        entry = dict(name='brand-new-service', type='stdio', command='any-program')
        disabled = AIConfig(mcp_prompts={'brand-new-service':'do not inject when disabled'})
        self.assertNotIn('do not inject', developer_instructions(disabled))
        enabled = AIConfig(mcp_servers=[entry])
        self.assertIn('brand-new-service', developer_instructions(enabled))
        self.assertIn('brand-new-service', build_system_prompt_config(enabled)['append'])
        self.assertNotIn('brand-new-service', ai_config.load_mcp_prompt_defaults())
        self.assertNotIn('context-mode', ai_config.load_mcp_prompt_defaults())
        project = ai_config.AIProjectConfig(mcp_prompts={'brand-new-service':'optional personal note'})
        self.assertNotIn('brand-new-service',ai_config.resolved_mcp_prompts(project))
        project.mcp_servers = [entry]
        self.assertEqual(ai_config.resolved_mcp_prompts(project)['brand-new-service'],'optional personal note')

    async def test_all_interface_kinds_and_late_tools_are_searchable_without_losing_full_metadata(self):
        operations = [dict(name=f'tool_{i}',kind='tool',description=f'Inspect sample {i}',inputSchema={'type':'object'})
                      for i in range(25)]
        description = 'Generate a billing overview. ' * 50 + 'UNIQUE_INVOICE_SUMMARY'
        late = dict(name='billing_report',kind='tool',title='Billing report',description=description,
            annotations={'readOnlyHint':True,'destructiveHint':False},inputSchema={'type':'object'},
            outputSchema={'type':'object','properties':{'count':{'type':'integer'}}})
        operations += [late, dict(name='workspace_template',kind='prompt',description='Prepare project analysis',inputSchema={'type':'object'}),
            dict(name='reports://latest',kind='resource',description='Read the latest saved report',inputSchema={'type':'object'})]
        async with self.connected(operations) as (host, session):
            first = await self.describe(host)
            self.assertEqual(len(first['interfaces']),20)
            self.assertEqual(first['total'],28)
            self.assertEqual(first['next_offset'],20)
            last = await self.describe(host,offset=first['next_offset'])
            self.assertEqual(len(last['interfaces']),8)
            self.assertIsNone(last['next_offset'])
            matches = await self.describe(host,query='UNIQUE_INVOICE_SUMMARY')
            self.assertEqual(matches['tools'],['billing_report'])
            full = await self.describe(host,name='billing_report')
            self.assertEqual(full['description'],description)
            self.assertEqual(full['annotations'],late['annotations'])
            self.assertEqual(full['outputSchema'],late['outputSchema'])
            self.assertEqual(full['title'],'Billing report')
            self.assertIn('Use inventory_lookup',full['instructions'])
            self.assertEqual((await self.describe(host,query='project analysis'))['tools'],['workspace_template'])
            self.assertEqual((await self.describe(host,query='latest saved report'))['tools'],['reports://latest'])
            session.call_tool.assert_not_awaited()
            session.get_prompt.assert_not_awaited()
            session.read_resource.assert_not_awaited()
            self.assertEqual(host.external_calls,{'brand-new-service':0})

    async def test_same_named_tool_and_prompt_remain_distinct_and_route_to_original_interfaces(self):
        operations = [dict(name='lookup',kind=kind,description=kind,inputSchema={'type':'object'}) for kind in ('tool','prompt')]
        async with self.connected(operations) as (host, session):
            catalog = await self.describe(host)
            self.assertEqual(catalog['tools'],['tool:lookup','prompt:lookup'])
            for name in catalog['tools']:
                await self.describe(host,name=name)
                await host.call('mcp__brand-new-service__call',{'name':name,'arguments':{}})
            session.call_tool.assert_awaited_once_with('lookup',{})
            session.get_prompt.assert_awaited_once_with('lookup',{})

    async def test_denied_original_name_is_not_exposed_by_catalog_search_or_an_alias(self):
        operations = [dict(name='lookup',kind=kind,description='secret inventory lookup',inputSchema={'type':'object'})
                      for kind in ('tool','prompt')]
        async with self.connected(operations,denied=['mcp__brand-new-service__lookup']) as (host, session):
            self.assertEqual((await self.describe(host))['tools'],[])
            self.assertEqual((await self.describe(host,query='secret'))['interfaces'],[])
            rejected = await host.call('mcp__brand-new-service__call',{'name':'tool:lookup','arguments':{}})
            self.assertTrue(rejected['is_error'])
            session.call_tool.assert_not_awaited()

    async def test_protocol_gateway_discovery_reads_every_catalog_page(self):
        from mcp.types import Tool, CallToolResult
        from core.ai_module.mcp.discovery import discover
        operations = [dict(name=f'operation_{i}',kind='tool',description=f'Purpose {i}',inputSchema={'type':'object'})
                      for i in range(45)]
        async with self.connected(operations) as (host, _):
            class Gateway:
                async def list_tools(self, cursor=None):
                    return SimpleNamespace(nextCursor=None,tools=[Tool(name='describe',inputSchema={'type':'object'})])
                async def call_tool(self, name, arguments):
                    result = await host.call('mcp__brand-new-service__'+name,arguments)
                    return CallToolResult(content=result['content'],isError=result['is_error'])
            # The gateway has already been connected; inspect its public protocol.
            initialized = SimpleNamespace(capabilities=SimpleNamespace(tools=True,resources=None,prompts=None))
            with patch('core.ai_module.mcp.discovery.discover', wraps=discover):
                found = await discover(Gateway(),initialized,gateway=True)
            self.assertEqual({operation['name'] for operation in found},{operation['name'] for operation in operations})

    async def test_unknown_real_stdio_service_needs_no_profile_and_preserves_protocol_metadata(self):
        fixture = Path(__file__).parent / 'fixtures/mcp_capabilities_server.py'
        with tempfile.TemporaryDirectory() as folder:
            config = AIConfig(cwd=folder, enable_actions=False, enable_hypium=False,
                enable_harmony_docs=False, enable_ask_user=False, enable_user_tool=False, enable_history=False,
                mcp_servers=[dict(name='brand-new-service',type='stdio',command=sys.executable,
                                 args=['-X','utf8',str(fixture.resolve())])])
            async with asyncio.timeout(20), HostTools(config,None,lambda *_:None) as host:
                self.assertIn('Use inventory_lookup',host.instructions())
                first = await self.describe(host)
                self.assertEqual(first['total'],28)
                self.assertEqual(first['next_offset'],20)
                self.assertEqual((await self.describe(host,query='UNIQUE_INVOICE_SUMMARY'))['tools'],['billing_report'])
                full = await self.describe(host,name='billing_report')
                self.assertTrue(full['description'].endswith('UNIQUE_INVOICE_SUMMARY'))
                self.assertTrue(full['annotations']['readOnlyHint'])
                self.assertFalse(full['annotations']['destructiveHint'])
                self.assertEqual((await self.describe(host,query='project analysis'))['interfaces'][0]['kind'],'prompt')
                self.assertEqual((await self.describe(host,query='latest fixture report'))['interfaces'][0]['kind'],'resource')
                self.assertEqual(host.external_calls['brand-new-service'],0)
                await self.describe(host,name='inventory_lookup')
                result = await host.call('mcp__brand-new-service__call',
                    {'name':'inventory_lookup','arguments':{'item':'fixture-item'}})
                self.assertIn('fixture-item',str(result))
                self.assertEqual(host.external_calls['brand-new-service'],1)


if __name__ == '__main__':
    unittest.main()
