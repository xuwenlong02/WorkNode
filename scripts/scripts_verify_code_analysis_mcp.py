"""Migration checks and real upstream codegraph-mcp stdio indexing."""
import asyncio
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.ai_module.mcp.code_analysis import runtime as codegraph


class RuntimeTests(unittest.TestCase):
    def test_source_is_the_nested_submodule(self):
        root = Path(__file__).resolve().parents[1]
        self.assertEqual(codegraph.runtime_directory(), root / 'core/ai_module/mcp/code_analysis/codegraph-mcp')
        self.assertIn('https://github.com/ourzeta/codegraph-mcp.git', (root / 'core/ai_module/.gitmodules').read_text())
        for obsolete in ('index.py', 'native.py', 'prefer.py', 'routing.py', 'server.py', 'worker.py', '__init__.py'):
            self.assertFalse((codegraph.runtime_directory() / obsolete).exists())

    def test_missing_submodule_fails_without_downloading_source(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(codegraph, 'runtime_directory', return_value=Path(directory)), patch.object(codegraph.subprocess, 'run') as run:
            with self.assertRaisesRegex(ValueError, 'git submodule update --init --recursive'):
                codegraph.ensure_runtime()
            run.assert_not_called()

    def test_dependency_install_reuses_lockfile_and_reinstalls_after_changes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'src').mkdir()
            (root / 'src/index.js').touch()
            lock = root / 'package-lock.json'
            lock.write_text('{}')
            installs = []
            def run(argv, **kwargs):
                if '--version' in argv:
                    return SimpleNamespace(returncode=0, stdout='v24.18.1', stderr='')
                if 'ci' in argv:
                    installs.append(argv)
                    (root / 'node_modules').mkdir(exist_ok=True)
                return SimpleNamespace(returncode=0, stdout='', stderr='')
            with patch.object(codegraph, 'runtime_directory', return_value=root), patch.object(codegraph.shutil, 'which', side_effect=lambda name: name), patch.object(codegraph.subprocess, 'run', side_effect=run):
                codegraph.ensure_runtime()
                codegraph.ensure_runtime()
                self.assertEqual(len(installs), 1)
                lock.write_text('{"updated":true}')
                codegraph.ensure_runtime()
                self.assertEqual(len(installs), 2)
                self.assertEqual(installs[0][1:], ['ci', '--no-audit', '--no-fund'])

    def test_standalone_registration_preserves_other_servers_and_denials(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(codegraph, '_host_runtime', return_value=None):
            options = SimpleNamespace(mcp_servers={'code_analysis': {}, 'other': {}}, system_prompt={'append': 'existing'}, allowed_tools=['Read'], disallowed_tools=['mcp__codegraph-mcp__graph_query'])
            config = SimpleNamespace(cwd=directory, enable_code_analysis=True)
            self.assertTrue(codegraph.install_codegraph(options, config))
            first = options.system_prompt.copy()
            self.assertTrue(codegraph.install_codegraph(options, config))
            self.assertEqual(options.system_prompt, first)
            self.assertEqual(set(options.mcp_servers), {'other', 'codegraph-mcp'})
            self.assertEqual(options.allowed_tools.count('mcp__codegraph-mcp__*'), 1)
            self.assertIn('mcp__codegraph-mcp__graph_query', options.disallowed_tools)
            entries = codegraph.effective_servers(directory, [{'name':'code_analysis'}, {'name':'other'}, {'name':'codegraph-mcp','command':'old-path'}], enabled=True)
            self.assertEqual([entry['name'] for entry in entries], ['other', 'codegraph-mcp'])
            self.assertEqual(Path(entries[-1]['env']['CODEGRAPH_DB']), Path(directory) / '.worknode/codegraph/graph.db')

    def test_host_and_standalone_share_the_same_upstream_source(self):
        from core.ai_module.mcp.code_analysis import worknode as codegraph_runtime
        self.assertIs(codegraph_runtime.ensure_runtime, codegraph.ensure_runtime)
        self.assertEqual(codegraph_runtime.runtime_directory(), codegraph.runtime_directory())

    def test_real_upstream_tools_and_php_indexing(self):
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client
        with tempfile.TemporaryDirectory(prefix='codegraph migration ') as directory:
            root = Path(directory)
            (root / 'sample.php').write_text('<?php function hello_graph() { return 1; } function caller_graph() { return hello_graph(); }')
            entry = codegraph.builtin_server(root)
            async def verify():
                async with asyncio.timeout(90):
                    async with stdio_client(StdioServerParameters(command=entry['command'], args=entry['args'], env={**os.environ, **entry['env']})) as streams:
                        async with ClientSession(*streams) as session:
                            await session.initialize()
                            tools = {tool.name for tool in (await session.list_tools()).tools}
                            self.assertTrue({'index_rebuild', 'symbol_search', 'symbol_inbound', 'symbol_outbound', 'symbol_trace', 'symbol_unreferenced', 'edge_search', 'graph_stats', 'graph_query', 'impact_analysis'} <= tools)
                            indexed = await session.call_tool('index_rebuild', {'directory': str(root)})
                            self.assertFalse(indexed.isError, indexed)
                            symbols = await session.call_tool('symbol_search', {'name':'hello_graph'})
                            self.assertFalse(symbols.isError, symbols)
                            rows = json.loads(symbols.content[0].text)
                            self.assertGreater(rows['total'], 0)
                            self.assertTrue(Path(entry['env']['CODEGRAPH_DB']).is_file())
            asyncio.run(verify())


if __name__ == '__main__':
    unittest.main()
