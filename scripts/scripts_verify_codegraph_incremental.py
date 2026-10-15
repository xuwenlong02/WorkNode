"""Changes must be visible before queries; reuse parsing without stale relations."""
import asyncio
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch, AsyncMock
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core.context_mirror.codegraph import GraphStore, configured_server, default_database
from core.ai_module.mcp.code_analysis.client import run_server
from core.context_mirror.codegraph_scope import normalize_scope, save_scope
from core.context_mirror.codegraph_enrich import enrich_graph
from core.context_mirror.codegraph_incremental import snapshot, save_state, synchronize, PhpRefreshRequired
from scripts import scripts_verify_codegraph_dependencies as fixtures


class IncrementalTests(unittest.TestCase):
    make_store = fixtures.DependencyTests.make_store

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='wb_graph_incremental_')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.write('app/main.py', 'import json\nfrom app.future import helper\ndef leaf():\n    return 1\ndef entry():\n    leaf()\n    return json.dumps({})\n')
        self.write('app/stable.py', 'def stable():\n    return 3\n')
        self.write('sdk/index.py', 'def public_api(value: int) -> int:\n    return value\n')
        self.scope = normalize_scope(self.root, dict(mode='focus', focus_directories=['app']))
        save_scope(self.root, self.scope)
        from models.data_models import AppSettings
        settings = patch('config.settings.load_settings', return_value=AppSettings())
        settings.start()
        self.addCleanup(settings.stop)
        self.database = self.make_store()
        enrich_graph(self.root, self.database, self.scope)
        save_state(self.database, snapshot(self.root, self.scope))
        self.store = GraphStore(self.database)

    def write(self, rel, content):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding='utf-8')
        return path

    def test_unchanged_query_does_not_parse_or_write(self):
        stamp = self.database.stat().st_mtime_ns
        with patch('core.context_mirror.codegraph_enrich.enrich_graph', side_effect=AssertionError('no change')):
            result = synchronize(self.root, self.database)
        self.assertEqual(result['status'], 'current')
        self.assertEqual(stamp, self.database.stat().st_mtime_ns)

    def test_changed_file_reuses_other_files_and_removes_obsolete_calls(self):
        stable = self.store.search('stable', 'Function')['nodes'][0]['id']
        self.write('app/main.py', 'def replacement():\n    return 2\n')
        from core.context_mirror import graph
        original = graph.preparse_ast_cache
        parsed = []
        def track(*args, **kwargs):
            parsed.extend(kwargs['source_files'])
            return original(*args, **kwargs)
        with patch.object(graph, 'preparse_ast_cache', track):
            result = synchronize(self.root, self.database)
        self.assertEqual(parsed, [str(self.root / 'app/main.py')])
        self.assertEqual(result['parsed_files'], 1)
        self.assertFalse(self.store.search('leaf', 'Function')['nodes'])
        self.assertTrue(self.store.search('replacement', 'Function')['nodes'])
        self.assertEqual(stable, self.store.search('stable', 'Function')['nodes'][0]['id'])
        self.assertNotIn('CALLS', self.store.stats()['edges'])
        self.assertTrue(self.store.validate()['ok'])

    def test_content_change_detected_even_when_timestamp_and_size_are_preserved(self):
        path = self.root / 'app/stable.py'
        before = path.stat()
        self.write('app/stable.py', 'def latest():\n    return 3\n')
        os.utime(path, ns=(before.st_atime_ns, before.st_mtime_ns))
        result = synchronize(self.root, self.database)
        self.assertIn('app/stable.py', result['modified'])
        self.assertTrue(self.store.search('latest', 'Function')['nodes'])
        self.assertNotIn('stable', {node['name'] for node in self.store.search('', 'Function')['nodes']})

    def test_added_target_rebinds_unchanged_importer_and_deleted_target_clears_edges(self):
        self.write('app/future.py', 'def helper():\n    return 5\n')
        synchronize(self.root, self.database)
        rows = self.store.diagnostics('boundary_dependency')['rows']
        future = next(row for row in rows if row['target'] == 'app.future')
        self.assertEqual(future['resolved_file'], 'app/future.py')
        self.assertFalse(future['has_gap'])
        (self.root / 'app/future.py').unlink()
        synchronize(self.root, self.database)
        future = next(row for row in self.store.diagnostics('boundary_dependency')['rows'] if row['target'] == 'app.future')
        self.assertTrue(future['has_gap'])
        self.assertFalse(self.store.search('helper', 'Function')['nodes'])
        self.assertTrue(self.store.validate()['ok'])

    def test_unchanged_call_bindings_are_rechecked_when_blackbox_interface_changes(self):
        self.write('app/main.py', 'from sdk.index import public_api\ndef entry():\n    return public_api(2)\n')
        synchronize(self.root, self.database)
        row = next(row for row in self.store.diagnostics('call_resolution')['rows'] if row['target'] == 'public_api')
        self.assertFalse(row['has_gap'])
        self.write('sdk/index.py', 'def renamed_api(value: int) -> int:\n    return value\n')
        result = synchronize(self.root, self.database)
        self.assertEqual(result['parsed_files'], 0)
        row = next(row for row in self.store.diagnostics('call_resolution')['rows'] if row['target'] == 'public_api')
        self.assertTrue(row['has_gap'])
        self.assertFalse(self.store.search('public_api', 'API')['nodes'])
        self.assertTrue(self.store.search('renamed_api', 'API')['nodes'])

    def test_cached_standard_call_evidence_survives_unrelated_changes(self):
        self.write('app/stable.py', 'def stable():\n    return 4\n')
        synchronize(self.root, self.database)
        row = next(row for row in self.store.diagnostics('call_resolution')['rows'] if row['target'].endswith('dumps'))
        self.assertFalse(row['has_gap'])

    def test_failed_update_is_not_marked_current(self):
        self.write('app/main.py', 'def changed(): pass\n')
        with patch('core.context_mirror.codegraph_enrich.enrich_graph', side_effect=OSError('disk full')):
            with self.assertRaises(OSError):
                synchronize(self.root, self.database)
        with self.assertRaises(PhpRefreshRequired):
            synchronize(self.root, self.database)
        enrich_graph(self.root, self.database, self.scope)
        save_state(self.database, snapshot(self.root, self.scope))
        self.assertTrue(self.store.search('changed', 'Function')['nodes'])

    def test_deleting_entire_focus_directory_removes_its_symbols(self):
        import shutil
        shutil.rmtree(self.root / 'app')
        result = synchronize(self.root, self.database)
        self.assertIn('app/main.py', result['deleted'])
        self.assertFalse(self.store.search('', 'Function')['nodes'])
        self.assertTrue(self.store.validate()['ok'])

    def test_query_retries_when_source_changes_while_reading(self):
        from core.ai_module.mcp.code_analysis import server
        calls = []
        async def query(*args):
            calls.append(len(calls))
            if len(calls) == 1:
                self.write('app/stable.py', 'def changed_during_query(): pass\n')
                return 'old answer'
            return 'current answer'
        with patch.object(server, 'execute_query', query):
            result = asyncio.run(server.query_current(None, 'symbol_search', {}, self.root, str(self.database)))
        self.assertEqual(result, 'current answer')
        self.assertEqual(len(calls), 2)

    def test_failed_update_stops_query_before_backend_is_called(self):
        from core.ai_module.mcp.code_analysis import server
        self.write('app/main.py', 'def modified(): pass\n')
        query = AsyncMock()
        with patch.object(server, 'execute_query', query), patch('core.context_mirror.codegraph_enrich.enrich_graph', side_effect=OSError('cannot write')):
            with self.assertRaises(OSError):
                asyncio.run(server.query_current(None, 'symbol_search', {}, self.root, str(self.database)))
        query.assert_not_awaited()

    def test_local_ui_reader_synchronizes_before_reading(self):
        from core.context_mirror.codegraph_incremental import read_current
        self.write('app/stable.py', 'def ui_latest(): pass\n')
        result = read_current(self.root, self.database, lambda: self.store.search('ui_latest', 'Function'))
        self.assertTrue(result['nodes'])

    def test_external_sdk_interfaces_and_missing_sources_are_rechecked(self):
        with tempfile.TemporaryDirectory(prefix='wb_external_sdk_') as temporary:
            directory = Path(temporary)
            header = directory / 'engine.h'
            header.write_text('int engine_send(int value);', encoding='utf-8')
            self.write('app/main.py', 'import native_engine\n')
            self.scope = normalize_scope(self.root, dict(mode='focus', focus_directories=['app'], dependency_sources=[
                dict(name='native engine', kind='sdk', matches=['native_engine'], interface_directories=[str(directory)])]))
            save_scope(self.root, self.scope)
            enrich_graph(self.root, self.database, self.scope)
            save_state(self.database, snapshot(self.root, self.scope))
            header.write_text('int engine_receive(int value);', encoding='utf-8')
            synchronize(self.root, self.database)
            row = next(row for row in self.store.diagnostics('boundary_dependency')['rows'] if row['target'] == 'native_engine')
            self.assertIn('engine_receive', row['evidence'][0]['api_names'])
            self.assertNotIn('engine_send', row['evidence'][0]['api_names'])
            header.unlink()
            synchronize(self.root, self.database)
            row = next(row for row in self.store.diagnostics('boundary_dependency')['rows'] if row['target'] == 'native_engine')
            self.assertTrue(row['has_gap'])

    def test_two_mcp_sessions_update_same_database_safely(self):
        from concurrent.futures import ThreadPoolExecutor
        repository = Path(__file__).resolve().parents[1] / 'core/ai_module/mcp/code_analysis/codegraph-mcp'
        if not (repository / 'node_modules/better-sqlite3').is_dir():
            self.skipTest('upstream is not installed')
        entry = configured_server(str(self.root))
        run_server(entry, str(self.root), rebuild=True)
        self.write('app/stable.py', 'def concurrent_latest(): pass\n')
        def query():
            return run_server(entry, str(self.root), tool_name='symbol_search', arguments={'name': 'concurrent_latest'})['result']
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda _: query(), range(2)))
        self.assertTrue(all(result['total'] > 0 for result in results))
        self.assertTrue(self.store.validate()['ok'])

    def test_real_mcp_query_updates_without_manual_rebuild_and_survives_restart(self):
        repository = Path(__file__).resolve().parents[1] / 'core/ai_module/mcp/code_analysis/codegraph-mcp'
        if not (repository / 'node_modules/better-sqlite3').is_dir():
            self.skipTest('upstream is not installed')
        entry = configured_server(str(self.root))
        self.write('app/main.py', 'def before(): pass\n')
        run_server(entry, str(self.root), rebuild=True)
        self.write('app/main.py', 'def after(): pass\n')
        result = run_server(entry, str(self.root), tool_name='symbol_search', arguments={'name': 'after'})['result']
        self.assertGreater(result['total'], 0)
        self.assertFalse(self.store.search('before', 'Function')['nodes'])
        stats = run_server(entry, str(self.root), tool_name='graph_stats')['result']
        self.assertEqual(stats['synchronization']['status'], 'current')
        self.write('app/sample.php', '<?php function php_added() { return 1; }')
        result = run_server(entry, str(self.root), tool_name='symbol_search', arguments={'name': 'php_added'})['result']
        self.assertGreater(result['total'], 0)
        (self.root / 'app/sample.php').unlink()
        result = run_server(entry, str(self.root), tool_name='symbol_search', arguments={'name': 'php_added'})['result']
        self.assertEqual(result['total'], 0)


if __name__ == '__main__':
    unittest.main()
