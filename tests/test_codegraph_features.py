"""Regression suggestions, cached maps, bounded graph evidence and edit feedback."""
import asyncio
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from core.context_mirror.codegraph import GraphStore
from core.context_mirror.codegraph_enrich import enrich_graph
from core.context_mirror.codegraph_evidence import confidence
from core.context_mirror.codegraph_incremental import save_state, snapshot, synchronize
from core.context_mirror.codegraph_overview import code_overview
from core.context_mirror.codegraph_regression import is_test_file
from core.context_mirror.codegraph_scope import normalize_scope, save_scope
from core.context_mirror.codegraph_signatures import signature_check
from core.context_mirror.codegraph_traversal import impact_analysis, symbol_relations, symbol_trace
from core.ai_module.mcp.code_analysis.signature_hooks import SignatureGuard, attach_signature_hooks


class GraphFeatureTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='graph features ')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        (self.root / 'app').mkdir()
        (self.root / 'tests').mkdir()
        self.scope = normalize_scope(self.root, dict(mode='focus', focus_directories=['app', 'tests']))
        save_scope(self.root, self.scope)
        self.database = self.root / '.worknode/codegraph/graph.db'
        self.database.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.database)) as conn, conn:
            conn.executescript('''CREATE TABLE nodes(id INTEGER PRIMARY KEY,type TEXT,name TEXT,qualified_name TEXT,
                file_path TEXT,start_line INTEGER,end_line INTEGER,metadata TEXT);
                CREATE TABLE edges(id INTEGER PRIMARY KEY,source_id INTEGER,target_id INTEGER,type TEXT,metadata TEXT,
                UNIQUE(source_id,target_id,type));
                CREATE TABLE type_registry(type TEXT,kind TEXT,extractor TEXT,description TEXT,PRIMARY KEY(type,kind));''')
            conn.execute('INSERT INTO nodes(type,name,qualified_name,file_path) VALUES(?,?,?,?)',
                         ('Project', self.root.name, 'project::' + self.root.name, str(self.root)))
        patcher = patch('core.context_mirror.codegraph_dependencies.available_skills', return_value=([], []))
        patcher.start()
        self.addCleanup(patcher.stop)

    def write(self, relative, text):
        file = self.root / relative
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text, encoding='utf-8')
        return file

    def index(self):
        enrich_graph(self.root, self.database, self.scope)
        save_state(self.database, snapshot(self.root, self.scope))

    def name(self, name):
        return next(row['qualified_name'] for row in GraphStore(self.database).search(name, 'Function')['nodes'] if row['name'] == name)

    def fixture(self):
        self.write('app/main.py', 'def leaf(value: int):\n    """Format a value."""\n    return value\ndef helper():\n    return leaf(1)\ndef main():\n    helper()\n    helper()\n')
        self.write('tests/test_main.py', 'from app.main import main\ndef test_main():\n    main()\n')
        self.write('tests/test_other.py', 'from app.other import other\n')
        self.write('app/other.py', 'def other(): pass\n')
        self.index()

    def test_regression_files_come_from_indexed_imports_and_affected_root(self):
        self.fixture()
        result = impact_analysis(self.database, self.name('leaf'), direction='inbound')
        self.assertEqual([Path(row['file']).name for row in result['regression_tests']], ['test_main.py'])
        self.assertEqual(result['regression_tests'][0]['basis'], 'file_import_heuristic')
        self.assertEqual(result['regression_tests'][0]['confidence'], 'inferred')
        self.assertIn(str(self.root / 'app/main.py'), result['affected_files'])
        direct = impact_analysis(self.database, self.name('test_main'))
        self.assertEqual(direct['regression_tests'][0]['basis'], 'affected_test_file')

    def test_test_naming_is_boundary_aware_and_multilanguage(self):
        for file in ('tests/foo.py', '__tests__/screen.tsx', 'test_foo.py', 'foo_test.go', 'foo.test.ts', 'foo.spec.js'):
            self.assertTrue(is_test_file(file), file)
        for file in ('contest/main.py', 'app/testimony.py', 'app/specification.ts', 'app/latest.dart'):
            self.assertFalse(is_test_file(file), file)

    def test_deleted_test_import_is_removed_after_incremental_refresh(self):
        self.fixture()
        self.write('tests/test_main.py', 'def test_main(): pass\n')
        synchronize(self.root, self.database)
        self.assertEqual(impact_analysis(self.database, self.name('leaf'))['regression_tests'], [])

    def test_overview_uses_cached_degrees_docs_and_entry_candidates_without_parsing(self):
        self.fixture()
        with patch('core.context_mirror.graph.preparse_ast_cache', side_effect=AssertionError('must not parse')), \
             patch.object(Path, 'read_text', side_effect=AssertionError('must not read source')):
            result = code_overview(self.database, 'app')
        module = result['modules'][0]
        self.assertEqual(module['path'], 'app')
        self.assertEqual(module['files'], 2)
        self.assertEqual(module['summary'], 'Format a value.')
        self.assertGreater(module['inbound'], 0)
        self.assertIn('main', {row['name'] for row in result['entry_symbols']})
        self.assertEqual(code_overview(self.database, 'app2')['indexed_files'], 0)
        with self.assertRaises(ValueError):
            code_overview(self.database, '../outside')

    def test_overview_incremental_update_and_output_truncation(self):
        self.fixture()
        self.write('app/other.py', 'def bootstrap():\n    """Other module summary."""\n    pass\n')
        synchronize(self.root, self.database)
        result = code_overview(self.database, limit=1)
        self.assertTrue(result['truncated'])
        self.assertEqual(result['modules_total'], 2)
        self.assertGreaterEqual(result['entry_symbols_total'], 2)

    def test_trace_depth_budget_and_compact_call_lines(self):
        self.fixture()
        flat = symbol_trace(self.database, self.name('main'), direction='outbound', edge_type='CALLS', depth=1)
        self.assertEqual([row['name'] for row in flat], ['helper'])
        self.assertEqual(flat[0]['confidence'], 'confirmed')
        compact = symbol_trace(self.database, self.name('main'), direction='outbound', edge_type='CALLS', depth=2, compact=True)
        calls = compact['groups'][0]['relations'][0]['calls'][0]
        self.assertEqual(calls['count'], 2)
        self.assertEqual(calls['lines'], [7, 8])
        self.assertEqual(compact['returned'], 2)
        limited = symbol_trace(self.database, self.name('main'), direction='outbound', edge_type='CALLS', depth=2, compact=True, limit=1)
        self.assertTrue(limited['truncated'])
        self.assertTrue(impact_analysis(self.database, self.name('main'), limit=1)['truncated'])
        relations = symbol_relations(self.database, self.name('helper'), 'inbound', edge_type='CALLS', compact=True)
        self.assertEqual(relations['total'], 1)

    def test_confidence_does_not_promote_inferred_or_same_name_candidates(self):
        self.assertEqual(confidence('CALLS', {'resolved': True}), 'confirmed')
        self.assertEqual(confidence('CALLS', {'resolved': True}, target={'inferred': True}), 'inferred')
        self.assertEqual(confidence('CALLS', {'resolved': False}), 'candidate')
        self.assertEqual(confidence('CALLS', {}), 'inferred')
        self.assertEqual(confidence('IMPORTS', {}), 'confirmed')
        self.fixture()
        with GraphStore(self.database).connect() as conn:
            labels = [json.loads(row[0])['confidence'] for row in conn.execute("SELECT metadata FROM edges WHERE type='CALLS'")]
        self.assertTrue(labels)
        self.assertEqual(set(labels), {'confirmed'})

    def test_laravel_table_mappings_remain_available_for_a_model_method(self):
        self.fixture()
        with closing(sqlite3.connect(self.database)) as conn, conn:
            def node(kind, name, qn, facts):
                return conn.execute('INSERT INTO nodes(type,name,qualified_name,file_path,metadata) VALUES(?,?,?,?,?)',
                    (kind, name, qn, '', json.dumps(facts))).lastrowid
            model = node('Class', 'Model', 'Demo\\Model', {})
            method = node('Method', 'save', 'Demo\\Model::save', {})
            table = node('Table', 'records', 'table::records', {'inferred': True})
            conn.executemany('INSERT INTO edges(source_id,target_id,type,metadata) VALUES(?,?,?,?)',
                             [(model, method, 'HAS_METHOD', '{}'), (model, table, 'MAPS_TO_TABLE', '{"table":"records"}')])
        result = impact_analysis(self.database, 'Demo\\Model::save')
        mapping = result['downstream']['by_edge_type']['MAPS_TO_TABLE'][0]
        self.assertEqual(mapping['qualified_name'], 'table::records')
        self.assertEqual(mapping['confidence'], 'inferred')

    def test_signature_binding_checks_keywords_positional_only_and_required_arguments(self):
        self.write('app/main.py', 'def send(value, /, *, retry):\n    pass\ndef entry():\n    send(1, retry=2)\n    send(1)\n    send(value=1, retry=2)\n    send(1, 2, retry=3)\n')
        self.index()
        result = signature_check(self.database, self.name('send'))
        self.assertEqual(result['checked_calls'], 4)
        self.assertEqual([row['line'] for row in result['findings']], [5, 6, 7])
        self.assertEqual({row['confidence'] for row in result['findings']}, {'confirmed'})

    def test_signature_checker_skips_dynamic_expansion_and_unknown_decorators(self):
        self.write('app/main.py', 'def send(value): pass\ndef entry(args):\n    send(*args)\n')
        self.index()
        result = signature_check(self.database, self.name('send'))
        self.assertEqual(result['findings'], [])
        self.assertEqual(result['status'], 'unverified')
        self.assertIn('*args', result['skipped'][0]['reason'])
        self.write('app/main.py', '@decorator\ndef send(value): pass\ndef entry():\n    send()\n')
        synchronize(self.root, self.database)
        result = signature_check(self.database, self.name('send'))
        self.assertEqual(result['findings'], [])
        self.assertIn('装饰器', result['skipped'][0]['reason'])

    def test_method_receiver_is_not_counted_as_an_explicit_argument(self):
        self.write('app/main.py', 'class Client:\n    def send(self, value): pass\n    def entry(self):\n        self.send(1)\n        self.send()\n')
        self.index()
        qn = GraphStore(self.database).search('send', 'Method')['nodes'][0]['qualified_name']
        result = signature_check(self.database, qn)
        self.assertEqual(result['checked_calls'], 2)
        self.assertEqual([row['line'] for row in result['findings']], [5])

    def test_class_and_static_methods_respect_unbound_instance_calls(self):
        self.write('app/main.py', 'class Client:\n    @classmethod\n    def send(cls, value): pass\n    @staticmethod\n    def static(value): pass\n    def instance(self, value): pass\n    @classmethod\n    def entry(cls):\n        cls.send(1)\n        cls.static()\n        cls.instance(None, 1)\n        cls.instance(1)\n')
        self.index()
        def checked(name):
            qn = next(row['qualified_name'] for row in GraphStore(self.database).search(name, 'Method')['nodes'] if row['name'] == name)
            return signature_check(self.database, qn)
        self.assertEqual(checked('send')['findings'], [])
        self.assertEqual(checked('static')['findings'][0]['line'], 10)
        instance = checked('instance')
        self.assertEqual(instance['checked_calls'], 2)
        self.assertEqual(instance['findings'][0]['line'], 12)

    def test_current_source_shadowing_invalidates_an_old_call_edge(self):
        self.write('app/main.py', 'def send(value): pass\ndef entry():\n    send(1)\n')
        self.index()
        self.write('app/main.py', 'def send(value, extra): pass\ndef entry(send):\n    send(1)\n')
        result = signature_check(self.database, self.name('send'))
        self.assertEqual(result['findings'], [])
        self.assertIn('遮蔽', result['skipped'][0]['reason'])

    def test_edit_hook_only_runs_after_a_signature_change_and_never_rebuilds(self):
        self.write('app/main.py', 'def send(value): pass\ndef entry():\n    send(1)\n')
        self.index()
        guard = SignatureGuard(self.root)
        async def edit():
            await guard.before(dict(tool_use_id='one', tool_input=dict(file_path='app/main.py')))
            self.write('app/main.py', 'def send(value, required): pass\ndef entry():\n    send(1)\n')
            return await guard.after(dict(tool_use_id='one', hook_event_name='PostToolUse', tool_response='ok'))
        with patch('core.ai_module.mcp.code_analysis.ensure_runtime', side_effect=AssertionError('must not launch')), \
             patch('core.context_mirror.codegraph_incremental.synchronize', side_effect=AssertionError('must not rebuild')):
            result = asyncio.run(edit())
        text = result['hookSpecificOutput']['additionalContext']
        report = json.loads(text.split('\n', 1)[1])
        self.assertEqual(report['reports'][0]['findings'][0]['line'], 3)
        self.assertEqual(guard.pending, {})

    def test_disabled_edit_hooks_and_missing_or_stale_index_do_not_do_work(self):
        options = SimpleNamespace(hooks={})
        self.assertIsNone(attach_signature_hooks(options, SimpleNamespace(cwd=str(self.root), enable_code_analysis=False)))
        self.assertEqual(options.hooks, {})
        guard = SignatureGuard(self.root)
        self.assertIsNone(guard.snapshot('app/main.py'))
        self.fixture()
        self.write('app/main.py', 'def changed(): pass\n')
        self.assertIsNone(guard.snapshot('app/main.py'))

    def test_body_only_edits_and_failed_tools_do_not_emit_signature_diagnostics(self):
        self.write('app/main.py', 'def send(value): return value\ndef entry():\n    send(1)\n')
        self.index()
        guard = SignatureGuard(self.root)
        async def body_edit():
            await guard.before(dict(tool_use_id='body', tool_input=dict(file_path='app/main.py')))
            self.write('app/main.py', 'def send(value): return str(value)\ndef entry():\n    send(1)\n')
            return await guard.after(dict(tool_use_id='body', hook_event_name='PostToolUse'))
        self.assertEqual(asyncio.run(body_edit()), {})
        synchronize(self.root, self.database)
        async def failed_edit():
            await guard.before(dict(tool_use_id='failed', tool_input=dict(file_path='app/main.py')))
            self.write('app/main.py', 'def send(value, extra): pass\ndef entry():\n    send(1)\n')
            return await guard.after(dict(tool_use_id='failed', hook_event_name='PostToolUseFailure'))
        self.assertEqual(asyncio.run(failed_edit()), {})
        self.assertEqual(guard.pending, {})

    def test_hook_reinstallation_and_disable_preserve_unrelated_callbacks(self):
        from claude_agent_sdk import HookMatcher
        async def other(*args):
            return {}
        options = SimpleNamespace(hooks={'PostToolUse': [HookMatcher(matcher='.*', hooks=[other])]})
        cfg = SimpleNamespace(cwd=str(self.root), enable_code_analysis=True)
        attach_signature_hooks(options, cfg)
        attach_signature_hooks(options, cfg)
        self.assertEqual(len(options.hooks['PostToolUse']), 2)
        cfg.enable_code_analysis = False
        attach_signature_hooks(options, cfg)
        self.assertEqual(list(options.hooks), ['PostToolUse'])
        self.assertEqual(options.hooks['PostToolUse'][0].hooks, [other])

    def test_real_mcp_tools_include_overview_impact_compact_and_signature_feedback(self):
        from core.ai_module.mcp.code_analysis.client import run_server
        from core.context_mirror.codegraph import configured_server
        runtime = Path(__file__).resolve().parents[1] / 'core/ai_module/mcp/code_analysis/codegraph-mcp'
        if not (runtime / 'node_modules/better-sqlite3').is_dir():
            self.skipTest('upstream runtime not installed')
        self.fixture()
        entry = configured_server(str(self.root))
        overview = run_server(entry, str(self.root), tool_name='code_overview')['result']
        self.assertEqual(overview['indexed_files'], 4)
        impact = run_server(entry, str(self.root), tool_name='impact_analysis', arguments=dict(qualified_name=self.name('leaf'), compact=True))
        self.assertIn('signature_check', impact['tools'])
        self.assertEqual(len(impact['result']['regression_tests']), 1)
        checked = run_server(entry, str(self.root), tool_name='signature_check', arguments=dict(qualified_name=self.name('leaf')))['result']
        self.assertEqual(checked['checked_calls'], 1)
        self.assertEqual(checked['findings'], [])


if __name__ == '__main__':
    unittest.main()
