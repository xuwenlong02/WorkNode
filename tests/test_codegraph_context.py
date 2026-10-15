"""Declaration extraction, persisted facts and the real symbol_context MCP path."""
import asyncio
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import AsyncMock, patch

from core.context_mirror.codegraph import GraphStore, configured_server
from core.context_mirror.codegraph_context import symbol_context
from core.context_mirror.codegraph_enrich import enrich_graph
from core.context_mirror.codegraph_incremental import snapshot, save_state, synchronize
from core.context_mirror.codegraph_scope import normalize_scope, save_scope
from core.context_mirror.symbol_graph import build_symbol_graph


class CodegraphContextTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='symbol context ')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        (self.root / 'app').mkdir()
        self.scope = normalize_scope(self.root, dict(mode='focus', focus_directories=['app']))
        save_scope(self.root, self.scope)
        self.database = self.root / '.worknode/codegraph/graph.db'
        self.database.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.database)) as conn, conn:
            conn.executescript('''
                CREATE TABLE nodes(id INTEGER PRIMARY KEY,type TEXT,name TEXT,qualified_name TEXT,
                    file_path TEXT,start_line INTEGER,end_line INTEGER,metadata TEXT);
                CREATE TABLE edges(id INTEGER PRIMARY KEY,source_id INTEGER,target_id INTEGER,type TEXT,metadata TEXT,
                    UNIQUE(source_id,target_id,type));
                CREATE TABLE type_registry(type TEXT,kind TEXT,extractor TEXT,description TEXT,PRIMARY KEY(type,kind));
            ''')
            conn.execute('INSERT INTO nodes(type,name,qualified_name,file_path) VALUES(?,?,?,?)',
                         ('Project', self.root.name, 'project::' + self.root.name, str(self.root)))
        settings = patch('core.context_mirror.codegraph_dependencies.available_skills', return_value=([], []))
        settings.start()
        self.addCleanup(settings.stop)

    def write(self, rel, content):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding='utf-8')
        return path

    def symbols(self, extension, source):
        path = self.write('app/sample' + extension, source)
        return list(build_symbol_graph(str(self.root), source_files=[str(path)]).symbols.values())

    def index(self):
        enrich_graph(self.root, self.database, self.scope)
        save_state(self.database, snapshot(self.root, self.scope))

    def fixture(self):
        self.write('app/main.py', 'def leaf(value: int = 1) -> str:\n    """Format a value."""\n    return str(value)\n\ndef entry():\n    leaf(1)\n    leaf(2); leaf(3)\n')
        self.index()
        nodes = GraphStore(self.database).search('', 'Function')['nodes']
        return {node['name']: node['qualified_name'] for node in nodes}

    def test_python_multiline_signature_decorated_doc_and_leading_offsets(self):
        symbol = self.symbols('.py', '\n\n# Fallback comment.\n@decorate\ndef submit(\n    value: str, /, *, retries: int = 3, **options\n) -> bool:\n    # Body comment.\n    """Submit a value.\n\n    Second documentation line.\n    Third documentation line.\n    """\n    return True\n')[0]
        self.assertEqual(symbol.params, ['value: str', '/', '*', 'retries: int = 3', '**options'])
        self.assertEqual(symbol.returns, 'bool')
        self.assertEqual(symbol.doc, 'Submit a value.\nSecond documentation line.')
        self.assertEqual(symbol.metadata_truncated, ['doc'])
        self.assertTrue(symbol.signature.startswith('def submit('))
        self.assertNotIn('return True', symbol.signature)
        self.assertNotIn('@decorate', symbol.signature)

    def test_supported_languages_extract_docs_and_types(self):
        samples = [
            ('.ts', '/** Submit a value. */\nexport const submit = (value: string): boolean => value.length > 0;', ['value: string'], 'boolean'),
            ('.js', '// Submit a value.\nconst submit = value => value;', ['value'], ''),
            ('.tsx', '/** Submit a value. */\nexport function submit(value: string): boolean { return true; }', ['value: string'], 'boolean'),
            ('.java', 'class C {\n/** Submit a value. */\npublic boolean submit(String value) { return true; }\n}', ['String value'], 'boolean'),
            ('.go', '// Submit a value.\nfunc submit(value string) (bool, error) { return true,nil }', ['value string'], '(bool, error)'),
            ('.c', '/** Submit a value. */\nint submit(int value) { return value; }', ['int value'], 'int'),
            ('.cpp', '/** Submit a value. */\nstatic inline const char* submit(const char* value) { return value; }', ['const char* value'], 'const char*'),
        ]
        for extension, source, params, returns in samples:
            with self.subTest(extension=extension):
                symbol = next(s for s in self.symbols(extension, source) if s.name == 'submit')
                self.assertEqual(symbol.params, params)
                self.assertEqual(symbol.returns, returns)
                self.assertEqual(symbol.doc, 'Submit a value.')
                self.assertNotIn('return true', symbol.signature)

    def test_comments_do_not_attach_across_blank_lines_or_trailing_statements(self):
        for source in ('// Unrelated.\n\nfunction submit() {}', 'const value = 1; // Unrelated.\nfunction submit() {}'):
            self.assertEqual(self.symbols('.js', source)[0].doc, '')
        symbol = self.symbols('.py', '# Fallback summary.\ndef submit():\n    return 1\n')[0]
        self.assertEqual(symbol.doc, 'Fallback summary.')

    def test_overload_declarations_preserve_distinct_signatures_and_ranges(self):
        symbols = self.symbols('.java', 'class C {\n/** Integer. */\nint send(int value) { return value; }\n/** String. */\nString send(String value) { return value; }\n}')
        symbol = next(s for s in symbols if s.name == 'send')
        self.assertEqual(len(symbol.declarations), 2)
        self.assertEqual([d['returns'] for d in symbol.declarations], ['int', 'String'])
        self.assertEqual([d['line'] for d in symbol.declarations], [3, 5])

    def test_metadata_budget_marks_truncated_docs_parameters_and_signature(self):
        symbol = self.symbols('.py', 'def submit(value: str = "' + 'a' * 1800 + '") -> str:\n    """' + 'd' * 800 + '"""\n    return value\n')[0]
        self.assertEqual(len(symbol.doc), 600)
        self.assertEqual(len(symbol.signature), 1500)
        self.assertEqual(len(symbol.params[0]), 256)
        self.assertEqual(symbol.metadata_truncated, ['doc', 'params', 'signature'])

    def test_literal_defaults_retain_whitespace(self):
        symbol = self.symbols('.py', 'def submit(value: str = "hello  world"):\n    return value\n')[0]
        self.assertIn('"hello  world"', symbol.signature)
        self.assertIn('"hello  world"', symbol.params[0])

    def test_context_returns_persisted_metadata_source_and_all_call_sites(self):
        names = self.fixture()
        result = symbol_context(self.database, names['leaf'], edge_type='CALLS')
        self.assertEqual(result['status'], 'ok')
        self.assertEqual(result['symbol']['doc'], 'Format a value.')
        self.assertEqual(result['symbol']['params'], ['value: int = 1'])
        self.assertEqual(result['symbol']['returns'], 'str')
        self.assertEqual(result['symbol']['source']['start_line'], 1)
        self.assertEqual(result['symbol']['source']['end_line'], 3)
        self.assertEqual(result['symbol']['declarations'][0]['end_line'], 3)
        relation = result['inbound']['relations'][0]
        self.assertEqual(relation['symbol']['name'], 'entry')
        sites = relation['edge']['call_sites']
        self.assertEqual([site['line'] for site in sites], [6, 7, 7])
        self.assertEqual(len({(site['line'], site['col']) for site in sites}), 3)
        self.assertEqual(result['outbound']['total'], 0)
        outbound = symbol_context(self.database, names['entry'], edge_type=['CALLS'])
        self.assertEqual(outbound['outbound']['relations'][0]['symbol']['doc'], 'Format a value.')
        self.assertEqual(outbound['outbound']['relations'][0]['edge']['call_sites'], sites)

    def test_not_found_ambiguous_and_explicit_node_id(self):
        names = self.fixture()
        qn = names['leaf']
        self.assertEqual(symbol_context(self.database, 'leaf')['status'], 'not_found')
        with closing(sqlite3.connect(self.database)) as conn, conn:
            conn.execute('INSERT INTO nodes(type,name,qualified_name,file_path,metadata) VALUES(?,?,?,?,?)',
                         ('Function', 'leaf', qn, 'other.py', '{}'))
        result = symbol_context(self.database, qn)
        self.assertEqual(result['status'], 'ambiguous')
        self.assertEqual(result['total'], 2)
        selected = symbol_context(self.database, qn, node_id=result['candidates'][0]['id'])
        self.assertEqual(selected['status'], 'ok')
        self.assertEqual(symbol_context(self.database, qn, node_id=-1)['status'], 'not_found')

    def test_budgets_self_edges_and_edge_filters(self):
        names = self.fixture()
        with closing(sqlite3.connect(self.database)) as conn, conn:
            leaf = conn.execute('SELECT id FROM nodes WHERE qualified_name=?', (names['leaf'],)).fetchone()[0]
            conn.execute('INSERT INTO edges(source_id,target_id,type,metadata) VALUES(?,?,?,?)',
                         (leaf, leaf, 'CALLS', json.dumps(dict(call_sites=[dict(file='app/main.py', line=i) for i in range(60)]))))
        result = symbol_context(self.database, names['leaf'], limit=1, edge_type='CALLS')
        self.assertEqual(result['inbound']['total'], 2)
        self.assertTrue(result['inbound']['truncated'])
        edge = result['outbound']['relations'][0]['edge']
        self.assertEqual(edge['call_sites_total'], 60)
        self.assertTrue(edge['call_sites_truncated'])
        self.assertEqual(len(edge['call_sites']), 50)
        for arguments in (dict(limit=0), dict(limit=True), dict(edge_type=[]), dict(node_id=True), dict(qualified_name='')):
            with self.assertRaises(ValueError):
                symbol_context(self.database, **{'qualified_name': names['leaf'], **arguments})

    def test_edited_symbol_refreshes_signature_docs_and_call_sites(self):
        names = self.fixture()
        self.write('app/main.py', 'def leaf(value: float) -> bool:\n    """Updated summary."""\n    return True\n\ndef entry():\n    leaf(4)\n')
        synchronize(self.root, self.database)
        result = symbol_context(self.database, names['leaf'], edge_type='CALLS')
        self.assertEqual(result['symbol']['params'], ['value: float'])
        self.assertEqual(result['symbol']['doc'], 'Updated summary.')
        self.assertEqual(result['inbound']['relations'][0]['edge']['call_sites_total'], 1)
        self.write('app/other.py', 'def unrelated(): pass\n')
        report = synchronize(self.root, self.database)
        self.assertEqual(report['parsed_files'], 1)
        self.assertEqual(symbol_context(self.database, names['leaf'], edge_type='CALLS'), result)

    def test_bridge_rejects_stale_context_when_update_fails(self):
        from core.ai_module.mcp.code_analysis import server
        names = self.fixture()
        self.write('app/main.py', 'def changed(): pass\n')
        read = AsyncMock()
        with patch.object(server, 'execute_query', read), patch('core.context_mirror.codegraph_enrich.enrich_graph', side_effect=OSError('disk full')):
            with self.assertRaises(OSError):
                asyncio.run(server.query_current(None, 'symbol_context', dict(qualified_name=names['leaf']), self.root, str(self.database)))
        read.assert_not_awaited()

    def test_bridge_rechecks_source_after_context_read(self):
        from core.ai_module.mcp.code_analysis import server
        names = self.fixture()
        original = server.execute_query
        reads = []
        async def change_after_read(*args):
            result = await original(*args)
            reads.append(result)
            if len(reads) == 1:
                self.write('app/main.py', 'def leaf(value: float) -> float:\n    """Fresh summary."""\n    return value\n')
            return result
        with patch.object(server, 'execute_query', change_after_read):
            result = asyncio.run(server.query_current(None, 'symbol_context', dict(qualified_name=names['leaf']), self.root, str(self.database)))
        self.assertEqual(len(reads), 2)
        self.assertEqual(result.structuredContent['symbol']['doc'], 'Fresh summary.')

    def test_real_stdio_registration_metadata_and_old_cache_upgrade(self):
        from core.ai_module.mcp.code_analysis.client import run_server
        runtime = Path(__file__).resolve().parents[1] / 'core/ai_module/mcp/code_analysis/codegraph-mcp'
        if not (runtime / 'node_modules/better-sqlite3').is_dir():
            self.skipTest('upstream runtime not installed')
        self.fixture()
        entry = configured_server(str(self.root))
        first = run_server(entry, str(self.root), tool_name='symbol_search', arguments=dict(name='leaf'))
        self.assertIn('symbol_context', first['tools'])
        leaf = first['result']['results'][0]
        self.assertEqual(leaf['metadata']['doc'], 'Format a value.')
        qn = leaf['qualified_name']
        for tool in ('symbol_inbound', 'symbol_outbound'):
            target = qn if tool == 'symbol_inbound' else next(row['qualified_name'] for row in GraphStore(self.database).search('entry', 'Function')['nodes'])
            result = run_server(entry, str(self.root), tool_name=tool, arguments=dict(qualified_name=target, edge_type='CALLS'))['result']
            self.assertIn('signature', result[0]['metadata'])
            self.assertEqual(len(result[0]['edge_metadata']['call_sites']), 3)
        old = snapshot(self.root, self.scope)
        old['version'] = 1
        save_state(self.database, old)
        with closing(sqlite3.connect(self.database)) as conn, conn:
            conn.execute("UPDATE nodes SET metadata='{}' WHERE type='Function'")
        result = run_server(entry, str(self.root), tool_name='symbol_context', arguments=dict(qualified_name=qn, edge_type='CALLS'))['result']
        self.assertEqual(result['symbol']['doc'], 'Format a value.')
        self.assertEqual(result['synchronization']['status'], 'rebuilt')
        self.write('app/sample.php', '<?php\n// 中文说明。\nclass Client {\n/** 提交数据。 */\nprivate function send(string $message = "hello  world"): bool { return true; }\n}\n')
        php = run_server(entry, str(self.root), tool_name='symbol_context', arguments=dict(qualified_name='Client::send'))['result']
        self.assertEqual(php['status'], 'ok')
        self.assertEqual(php['symbol']['doc'], '提交数据。')
        self.assertEqual(php['symbol']['returns'], 'bool')
        self.assertEqual(php['symbol']['params'], ['string $message = "hello  world"'])
        self.assertIn('private function send', php['symbol']['signature'])
        self.assertEqual(php['symbol']['source']['start_line'], 5)


if __name__ == '__main__':
    unittest.main()
