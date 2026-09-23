"""Code MCP boundary, cache, source pagination and actual MCP protocol checks."""
import asyncio
import json
import sys
import tempfile
import subprocess
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.ai_module.mcp.code_analysis.index import CodeIndex
from core.ai_module.mcp.code_analysis import build_code_analysis_server
from mcp.types import ListToolsRequest, CallToolRequest, CallToolRequestParams


class CodeTests(unittest.TestCase):
    def test_ets_text_operations_without_parser(self):
        from unittest.mock import patch
        source = "import router from '@ohos.router';\n@Component\nstruct Page {\n  build() { Column() { Text('hello') } }\n}\n"
        (self.root/'Page.ets').write_text(source, encoding='utf-8')
        index = CodeIndex(self.root)
        with patch.object(index, 'parse', side_effect=AssertionError('text operation must not parse')):
            page = index.query('get_source_for_range', {'file': 'Page.ets', 'start_line': 2, 'end_line': 4, 'limit': 50})
            self.assertEqual(page['source'], '\n'.join(source.splitlines()[1:4]))
            self.assertFalse(page['parser_required'])
            self.assertEqual(page['total_lines'], 5)
            imports = index.query('list_imports', {'file': 'Page.ets'})
            self.assertEqual(imports['items'][0]['module'], '@ohos.router')
            with self.assertRaises(ValueError):
                index.query('get_source_for_range', {'file': '../outside.ets', 'start_line': 1})

    def test_long_coordinates_gc_and_cache_stress(self):
        # Values above CPython's small-integer cache exposed the borrowed-reference bug.
        (self.root/'longcoords.py').write_text(
            'def callee():\n    return 1\n' + '\n'*300 +
            'def caller():\n' + ' '*300 + 'return callee()\n', encoding='utf-8')
        (self.root/'longcoords.js').write_text('\n'*300 +
            'function callee() { return 1; }\nfunction caller() { ' + ' '*300 + 'return callee(); }\n', encoding='utf-8')
        script = '''
import gc, sys
from core.ai_module.mcp.code_analysis.index import CodeIndex
assert gc.isenabled()
for iteration in range(40):
    index = CodeIndex(sys.argv[1])
    for filename in ('longcoords.py', 'longcoords.js'):
        result = index.query('code_symbol_overview', {'path': filename})
        assert not result['incomplete'], result
        definition = index.query('find_definition', {'symbol':'caller', 'scope_dir':filename})
        assert definition['items'][0]['start_line'] > 256
        calls = index.query('find_references', {'symbol':'callee', 'scope_dir':filename})
        assert calls['items'][0]['column'] > 256, calls
        graph = index.query('call_graph', {'symbol':'caller','scope_dir':filename})
        assert graph['items'][0]['callee'] == 'callee'
        source = index.query('get_symbol_source', {'file':filename,'symbol':'caller'})
        assert 'callee()' in source['source']
        index.query('list_imports', {'file':filename})
        index.query('get_source_for_range', {'file':filename,'start_line':301,'end_line':305})
    del index
    gc.collect()
print('80 file parses, 560 queries, 40 explicit collections; normal exit')
'''
        child = subprocess.run([sys.executable, '-X', 'faulthandler', '-c', script, str(self.root)],
            capture_output=True, text=True, cwd=Path(__file__).resolve().parents[1], timeout=60,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        self.assertEqual(child.returncode, 0, child.stderr)
        self.assertIn('normal exit', child.stdout)

    def test_repeated_real_worker_normal_shutdown(self):
        root = Path(__file__).resolve().parents[1]
        for iteration in range(20):
            request = {'root': str(root), 'operation': 'code_symbol_overview' if iteration % 2 else 'get_symbol_source',
                       'arguments': {'path':'ui/floating_ai_window.py'} if iteration % 2 else
                       {'file':'ui/floating_ai_window.py','symbol':'FloatingAIWindow.get_text'}}
            child = subprocess.run([sys.executable, '-X', 'faulthandler', '-m', 'core.ai_module.mcp.code_analysis.worker'],
                input=json.dumps(request), capture_output=True, text=True, cwd=root, timeout=45,
                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            self.assertEqual(child.returncode, 0, f'iteration={iteration}: {child.stderr}')
            result = json.loads(child.stdout)
            self.assertNotIn('error', result)
            self.assertTrue(result.get('items') or result.get('source'))

    def test_source_gate_and_fallback(self):
        from claude_agent_sdk import ClaudeAgentOptions
        from core.ai_module.config import ClaudeConfig
        from core.ai_module.mcp.code_analysis.routing import install_code_analysis
        options = ClaudeAgentOptions(setting_sources=[])
        install_code_analysis(options, ClaudeConfig(cwd=str(self.root)))
        before = options.hooks['PreToolUse'][-1].hooks[0]
        after = options.hooks['PostToolUseFailure'][-1].hooks[0]
        async def verify():
            read = {'tool_name': 'Read', 'tool_input': {'file_path': str(self.root/'a.py')}}
            self.assertEqual((await before(read))['hookSpecificOutput']['permissionDecision'], 'deny')
            self.assertEqual(await before({'tool_name': 'Bash', 'tool_input': {'command': 'git diff'}}), {})
            self.assertEqual(await before({'tool_name': 'Read', 'tool_input': {'file_path': 'README.md'}}), {})
            self.assertIn('hookSpecificOutput', await before({'tool_name': 'Bash', 'tool_input': {'command': 'cat a.py'}}))
            await after({'tool_name': 'mcp__code_analysis__call'})
            self.assertEqual(await before(read), {})
        asyncio.run(verify())

    def test_runtime_routing_enabled_disabled_and_preset(self):
        from claude_agent_sdk import ClaudeAgentOptions
        from core.ai_module.config import ClaudeConfig
        from core.ai_module.mcp.code_analysis.routing import install_code_analysis, CODE_ANALYSIS_POLICY
        from core.ai_module.lazy_mcp import configure_lazy_servers
        cfg = ClaudeConfig(cwd=str(self.root))
        for prompt in ('existing', {'type': 'preset', 'preset': 'claude_code', 'append': 'existing'}):
            options = ClaudeAgentOptions(system_prompt=prompt, setting_sources=[])
            self.assertTrue(install_code_analysis(options, cfg))
            configure_lazy_servers(options)
            self.assertIn('code_analysis', options.mcp_servers)
            self.assertIn('mcp__code_analysis__call', options.allowed_tools)
            install_code_analysis(options, cfg)
            text = options.system_prompt if isinstance(options.system_prompt, str) else options.system_prompt['append']
            self.assertEqual(text.count(CODE_ANALYSIS_POLICY), 1)
            self.assertIn('existing', text)
        cfg.enable_code_analysis = False
        options = ClaudeAgentOptions(system_prompt='unchanged')
        self.assertFalse(install_code_analysis(options, cfg))
        self.assertEqual(options.system_prompt, 'unchanged')
        self.assertFalse(options.mcp_servers)

    def test_real_project_worker_source(self):
        root = Path(__file__).resolve().parents[1]
        request = {'root': str(root), 'operation': 'get_symbol_source', 'arguments':
                   {'file': 'ui/floating_ai_window.py', 'symbol': 'FloatingAIWindow.get_text'}}
        child = subprocess.run([sys.executable, '-m', 'core.ai_module.mcp.code_analysis.worker'],
            input=json.dumps(request), capture_output=True, text=True, cwd=root, timeout=45,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        self.assertEqual(child.returncode, 0, child.stderr)
        self.assertIn('def get_text', json.loads(child.stdout)['source'])

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root/'a.py').write_text('import os\n\ndef greet(name):\n    return "你好 " + name\n\ndef run():\n    return greet("world")\n', encoding='utf-8')
        self.index = CodeIndex(self.root)

    def test_symbols_source_calls_and_invalidation(self):
        result = self.index.query('code_symbol_overview', {'path': 'a.py'})
        self.assertEqual([r['name'] for r in result['items']], ['greet', 'run'])
        self.assertNotIn('source', result['items'][0])
        source = self.index.query('get_symbol_source', {'file': 'a.py', 'symbol': 'greet'})
        self.assertIn('你好', source['source'])
        self.assertNotIn('def run', source['source'])
        calls = self.index.query('find_references', {'symbol': 'greet'})
        self.assertEqual(calls['items'][0]['caller'], 'run')
        self.assertFalse(calls['items'][0]['resolved'])
        (self.root/'a.py').write_text('def fresh():\n    pass\n', encoding='utf-8')
        self.assertEqual(self.index.query('find_definition', {'symbol': 'fresh'})['items'][0]['name'], 'fresh')

    def test_ignores_traversal_and_pagination(self):
        (self.root/'.claudeignore').write_text('secret.py\n')
        (self.root/'secret.py').write_text('def secret(): pass')
        with self.assertRaises(ValueError):
            self.index.query('code_symbol_overview', {'path': '../escape'})
        with self.assertRaises(ValueError):
            self.index.query('code_symbol_overview', {'path': 'secret.py'})
        first = self.index.query('code_symbol_overview', {'path': '.', 'limit': 1})
        self.assertEqual(len(first['items']), 1)
        self.assertEqual(first['next_offset'], 1)
        second = self.index.query('code_symbol_overview', {'path': '.', 'limit': 1, 'offset': 1})
        self.assertNotEqual(first['items'], second['items'])
        (self.root/'long.py').write_text('def big():\n    return "' + 'x'*15000 + '"\n')
        piece = self.index.query('get_symbol_source', {'file': 'long.py', 'symbol': 'big', 'limit': 50})
        self.assertEqual(len(piece['source']), 6000)
        self.assertTrue(piece['truncated'])
        self.assertEqual(piece['next_offset'], 6000)

    def test_actual_lazy_protocol(self):
        async def check():
            server = build_code_analysis_server(self.root)['instance']
            listed = await server.request_handlers[ListToolsRequest](ListToolsRequest(method='tools/list'))
            self.assertEqual([t.name for t in listed.root.tools], ['describe', 'call'])
            async def invoke(name, args):
                return (await server.request_handlers[CallToolRequest](CallToolRequest(method='tools/call', params=CallToolRequestParams(name=name, arguments=args)))).root
            await invoke('describe', {'name': 'find_definition'})
            response = await invoke('call', {'name': 'find_definition', 'arguments': {'symbol': 'greet'}})
            self.assertFalse(response.isError)
            self.assertEqual(json.loads(response.content[0].text)['items'][0]['name'], 'greet')
            bad = await invoke('call', {'name': 'find_definition', 'arguments': {'symbol': 'greet', 'scope_dir': '../'}})
            self.assertTrue(bad.isError)
        asyncio.run(check())


if __name__ == '__main__':
    unittest.main()
