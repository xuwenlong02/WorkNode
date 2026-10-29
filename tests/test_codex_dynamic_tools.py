"""Codex wire names stay separate from shared MCP identities and policies."""
import json
from pathlib import Path
import re
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

from core.ai_module import AIConfig, remove_client, run_ai
from core.ai_module.chatgpt.events import EventMapper
from core.ai_module.chatgpt.tool_names import DynamicToolNames
from core.ai_module.chatgpt.tools import ToolHost
from core.bridge.ask_user import AskUserBridge
from tests.test_ai_providers import FIXTURE, fixture_config


class DynamicToolNameTests(unittest.TestCase):
    def test_stable_names_are_valid_unique_and_independent_of_registration_order(self):
        first, second = DynamicToolNames(), DynamicToolNames()
        originals = ['mcp__worknode__describe', 'mcp__foo-bar__call', 'mcp__foo_bar__call',
                     'mcp__' + 'long_server_' * 20 + '__describe', 'mcp__中文__call']
        aliases = [first.register(name) for name in originals]
        for original in reversed(originals):
            self.assertEqual(second.register(original), first.wire(original))
        self.assertEqual(len(aliases), len(set(aliases)))
        for original, alias in zip(originals, aliases):
            self.assertRegex(alias, re.compile(r'^[A-Za-z0-9_-]{1,64}$'))
            self.assertFalse(alias.startswith('mcp__'))
            self.assertEqual(first.canonical(alias), original)
            self.assertEqual(first.canonical(original), original)

    def test_registered_gateway_mapping_explains_legacy_prompt_references(self):
        names = DynamicToolNames()
        alias = names.register('mcp__worknode__describe')
        self.assertIn('mcp__worknode__describe -> ' + alias, names.instructions())
        self.assertEqual(DynamicToolNames().instructions(), '')

    def test_output_keeps_public_canonical_tool_names(self):
        names = DynamicToolNames()
        alias = names.register('mcp__worknode__call')
        output = []
        mapper = EventMapper(AIConfig(provider='chatgpt'), lambda text, kind: output.append((text, kind)), names.canonical)
        item = {'id': 'call-1', 'type': 'dynamicToolCall', 'tool': alias,
                'arguments': {}, 'status': 'completed', 'success': True}
        mapper.handle('item/started', {'item': item})
        mapper.handle('item/completed', {'item': item})
        self.assertIn('mcp__worknode__call', str(output))
        self.assertNotIn(alias, str(output))
        self.assertEqual(item['tool'], alias)  # Provider notifications are not mutated.


class DynamicToolHostTests(unittest.IsolatedAsyncioTestCase):
    async def test_user_question_and_docs_gateways_all_use_aliases(self):
        with tempfile.TemporaryDirectory() as folder:
            config = AIConfig(provider='chatgpt', cwd=folder, enable_hypium=False,
                              on_ask_user=lambda *_: None)
            async with ToolHost(config, AskUserBridge(), lambda *_: None) as host:
                for service in ('worknode', 'user', 'harmony_docs'):
                    for tool in ('describe', 'call'):
                        alias = host.names.wire(f'mcp__{service}__{tool}')
                        self.assertIn(alias, {spec['name'] for spec in host.specs})
                result = await host.call(host.names.wire('mcp__worknode__describe'), {})
                self.assertTrue(result['success'])
                self.assertIn('AskUserQuestion', str(result))
                self.assertTrue(all(not spec['name'].startswith('mcp__') for spec in host.specs))

    async def test_aliases_cannot_bypass_original_mcp_deny_rules(self):
        with tempfile.TemporaryDirectory() as folder:
            config = fixture_config(folder, disallowed_tools=['mcp__harmony_docs__list_sources'])
            config.enable_harmony_docs = True
            async with ToolHost(config, AskUserBridge(), lambda *_: None) as host:
                describe = host.names.wire('mcp__harmony_docs__describe')
                call = host.names.wire('mcp__harmony_docs__call')
                catalog = await host.call(describe, {})
                self.assertNotIn('list_sources', str(catalog))
                result = await host.call(call, {'name': 'list_sources', 'arguments': {}})
                self.assertFalse(result['success'])
                config.disallowed_tools = ['mcp__harmony_docs__*']
                with self.assertRaises(ValueError):
                    await host.call(call, {'name': 'list_sources', 'arguments': {}})

    async def test_unknown_wire_names_and_duplicate_host_names_do_not_overwrite_tools(self):
        from core.ai_module.toolkit import LocalServer, Tool
        config = fixture_config('.')
        host = ToolHost(config, AskUserBridge(), lambda *_: None)
        server = {'instance': LocalServer([Tool('describe', 'Read tools', {'type': 'object'}, None)])}
        host._add('fixture', server)
        with self.assertRaises(ValueError):
            host._add('fixture', server)
        with self.assertRaises(ValueError):
            await host.call('unknown_wire_tool', {})


class DynamicToolExecutionTests(unittest.TestCase):
    def test_registered_mcp_tools_execute_against_strict_offline_app_server(self):
        with tempfile.TemporaryDirectory() as folder:
            config = fixture_config(folder)
            config.enable_ask_user = config.enable_user_tool = config.enable_harmony_docs = True
            config.on_ask_user = lambda *_: None
            done, errors, exits = threading.Event(), [], []
            def finished(code):
                exits.append(code)
                done.set()
            try:
                with patch('core.ai_module.chatgpt.client.codex_command',
                           return_value=[sys.executable, '-X', 'utf8', str(FIXTURE)]):
                    run_ai('Check tools without user interaction.', config, client_key=folder,
                           on_error=errors.append, on_finished=finished)
                    self.assertTrue(done.wait(8), errors)
                self.assertEqual(exits, [0])
                self.assertEqual(errors, [''])
                trace = [json.loads(line) for line in (Path(folder) / 'rpc.jsonl').read_text(encoding='utf-8').splitlines()]
                start = next(item['params'] for item in trace if item.get('method') == 'thread/start')
                self.assertIn('worknode_worknode_describe_', str(start['dynamicTools']))
                self.assertIn('mcp__worknode__describe -> worknode_', start['developerInstructions'])
            finally:
                remove_client(folder)


if __name__ == '__main__':
    unittest.main()
