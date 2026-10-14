"""Scope boundaries, black-box evidence, dialog behavior and the real managed MCP."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import json
from contextlib import closing
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.context_mirror.codegraph_scope import normalize_scope, save_scope, load_scope, resolve_scope, is_focused, scope_path, scoped_inventory
from core.context_mirror.codegraph_enrich import enrich_graph
from core.context_mirror.codegraph import GraphStore, default_database, source_evidence, configured_server
from core.ai_module.mcp.code_analysis.client import run_server
from PyQt6.QtWidgets import QApplication, QDialog, QPushButton
import ui.components.codegraph_scope_dialog as scope_ui
import ui.components.codegraph_browser as browser_ui


def synchronous(work, done, failed):
    try:
        result = work()
    except Exception as error:
        failed(str(error))
    else:
        done(result)
    return object()


class ScopeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='wb_graph_scope_')
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        for path in ('app', 'app/nested', 'app2', 'sdk', 'other'):
            (self.root / path).mkdir(parents=True, exist_ok=True)
        (self.root / 'app/main.py').write_text('from sdk.gateway import send\ndef entry():\n    return send()\n', encoding='utf-8')
        (self.root / 'sdk/gateway.py').write_text('def send():\n    return "INTERNAL_SECRET"\n', encoding='utf-8')
        (self.root / 'sdk/hidden.php').write_text('<?php function hidden_php() {}', encoding='utf-8')
        (self.root / 'sdk/README.md').write_text('Use send() to submit a message.', encoding='utf-8')
        (self.root / 'app2/other.py').write_text('def not_selected(): pass', encoding='utf-8')
        self.scope = normalize_scope(self.root, dict(mode='focus', focus_directories=['app'],
                                     blackbox_descriptions={'sdk': 'send() accepts a message and returns a receipt.'}))

    def make_store(self):
        path = Path(default_database(self.root))
        path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(path)) as conn, conn:
            conn.executescript('''CREATE TABLE nodes(id INTEGER PRIMARY KEY,type TEXT,name TEXT,qualified_name TEXT,
              file_path TEXT,start_line INTEGER,end_line INTEGER,metadata TEXT);
              CREATE TABLE edges(id INTEGER PRIMARY KEY,source_id INTEGER,target_id INTEGER,type TEXT,metadata TEXT,
              UNIQUE(source_id,target_id,type));
              CREATE TABLE type_registry(type TEXT,kind TEXT,extractor TEXT,description TEXT,PRIMARY KEY(type,kind));''')
            conn.execute('INSERT INTO nodes(type,name,qualified_name,file_path) VALUES(?,?,?,?)',
                         ('Project', self.root.name, 'project::' + self.root.name, str(self.root)))
        return path

    def test_scope_persists_and_matches_directory_boundaries(self):
        merged = normalize_scope(self.root, dict(self.scope, focus_directories=['app/nested', 'app', 'app']))
        self.assertEqual(merged['focus_directories'], ['app'])
        save_scope(self.root, merged)
        self.assertEqual(load_scope(self.root), merged)
        self.assertTrue(is_focused(self.root, 'app/nested/code.py', merged))
        self.assertFalse(is_focused(self.root, 'app2/other.py', merged))
        self.assertEqual(resolve_scope(self.root, {}), merged)

    def test_first_use_requires_choice_and_rejects_outside_or_empty_scope(self):
        with self.assertRaises(ValueError):
            resolve_scope(self.root, {})
        for paths in ([], ['..'], ['app/main.py'], ['missing']):
            with self.subTest(paths=paths), self.assertRaises(ValueError):
                normalize_scope(self.root, dict(mode='focus', focus_directories=paths))
        self.assertEqual(resolve_scope(self.root, {'scope_mode': 'full'})['mode'], 'full')
        with self.assertRaises(ValueError):
            normalize_scope(self.root, dict(self.scope, blackbox_descriptions={'../outside': 'escape'}))

    def test_black_box_public_apis_are_automatic_without_internal_graph(self):
        database = self.make_store()
        self.scope['blackbox_descriptions'] = {}
        report = enrich_graph(self.root, database, self.scope)
        attempted = []
        original = Path.open
        forbidden = {(self.root / 'sdk/gateway.py').resolve(), (self.root / 'sdk/hidden.php').resolve(),
                     (self.root / 'app2/other.py').resolve()}
        def guarded(path, *args, **kwargs):
            if path.resolve() in forbidden:
                attempted.append(str(path))
                raise AssertionError('black-box body read')
            return original(path, *args, **kwargs)
        with patch.object(Path, 'open', guarded):
            store = GraphStore(database)
            module = store.search('blackbox::sdk', 'Module')['nodes'][0]
            self.assertEqual(len(module['raw']['documentation']), 1)
            evidence = source_evidence(self.root, module)
            gateway = store.search('gateway.py', 'File')['nodes'][0]
            file_evidence = source_evidence(self.root, gateway)
            api = store.search('send', 'API')['nodes'][0]
            api_evidence = source_evidence(self.root, api)
        self.assertEqual(attempted, [])
        self.assertIn('def send()', evidence['source'])
        self.assertIn('send()', api_evidence['source'])
        self.assertIn('Use send()', file_evidence['source'])
        self.assertNotIn('INTERNAL_SECRET', file_evidence['source'])
        self.assertFalse(store.search('send', 'Function')['nodes'])
        self.assertFalse(store.search('hidden_php', 'Function')['nodes'])
        self.assertGreater(report['blackbox_api_count'], 0)
        self.assertEqual(module['raw']['usage_sites'][0]['confidence'], 'candidate')
        self.assertFalse(store.neighborhood(api['id'], 'both', 'CALLS')['edges'])
        with store.connect() as conn:
            self.assertFalse(conn.execute("SELECT id FROM nodes WHERE metadata LIKE '%INTERNAL_SECRET%'").fetchall())
        self.assertEqual(report['focused_source_files'], 1)
        self.assertEqual(report['blackbox_source_files'], 3)
        entry_file = store.search('main.py', 'File')['nodes'][0]
        graph = store.neighborhood(entry_file['id'], 'out', 'IMPORTS')
        self.assertTrue(any(node['name'] == 'gateway.py' for node in graph['nodes'].values()))
        self.assertFalse(store.diagnostics('dependency')['rows'])
        dependency = store.diagnostics('boundary_dependency')['rows'][0]
        self.assertEqual(dependency['knowledge_status'], 'project_interface')
        self.assertFalse(store.diagnostics('call')['rows'])
        call = store.diagnostics('call_resolution')['rows'][0]
        self.assertFalse(call['has_gap'])
        self.assertIn('sdk', call['blackbox_dependencies'])
        self.assertTrue(store.validate()['ok'])

    def test_focus_not_starved_by_blackbox_inventory_limit(self):
        import core.context_mirror.graph as graph_module
        (self.root / 'one.py').write_text('def outer_one(): pass', encoding='utf-8')
        (self.root / 'two.py').write_text('def outer_two(): pass', encoding='utf-8')
        with patch.object(graph_module, '_MAX_FILES', 2):
            files, truncated = scoped_inventory(self.root, self.scope)
            self.assertTrue(truncated)
            self.assertIn('app/main.py', files)
            database = self.make_store()
            report = enrich_graph(self.root, database, self.scope, inventory=files)
            self.assertTrue(report['truncated'])
            self.assertTrue(GraphStore(database).search('entry', 'Function')['nodes'])

    def test_expanding_scope_keeps_prior_focus_and_removes_stale_blackbox_classification(self):
        database = self.make_store()
        enrich_graph(self.root, database, self.scope)
        expanded = normalize_scope(self.root, dict(self.scope, focus_directories=['app', 'sdk']))
        report = enrich_graph(self.root, database, expanded)
        store = GraphStore(database)
        self.assertTrue(store.search('send', 'Function')['nodes'])
        self.assertFalse(store.search('blackbox::sdk', 'Module')['nodes'])
        self.assertTrue(store.search('entry', 'Function')['nodes'])
        self.assertEqual(report['scope']['focus_directories'], ['app', 'sdk'])
        self.assertEqual(report['blackbox_source_files'], 1)
        self.assertTrue(store.validate()['ok'])

    def test_dialog_cancel_does_not_save_and_expansion_preserves_roots(self):
        save_scope(self.root, self.scope)
        before = scope_path(self.root).read_bytes()
        with patch.object(scope_ui, 'run_cpu', synchronous):
            dialog = scope_ui.CodeGraphScopeDialog(str(self.root), extra_focus=['sdk'])
            self.addCleanup(dialog.close)
            self.assertEqual(dialog.value()['focus_directories'], ['app', 'sdk'])
            self.assertIn('黑盒保留', dialog.preview.text())
            self.assertFalse(any('添加黑盒约定' in button.text() for button in dialog.findChildren(QPushButton)))
            self.assertGreater(dialog.boundaries.count(), 0)
            self.assertTrue(all(not button.icon().isNull() for button in dialog.findChildren(QPushButton)))
            dialog.reject()
        self.assertEqual(scope_path(self.root).read_bytes(), before)

    def test_rebuild_and_lab_use_same_dialog_and_deepen_keeps_existing_roots(self):
        with patch.object(browser_ui, 'run_cpu', synchronous), patch.object(scope_ui, 'run_cpu', synchronous):
            browser = browser_ui.CodeGraphBrowser(str(self.root))
            self.addCleanup(browser.close)
            with patch.object(scope_ui.CodeGraphScopeDialog, 'exec', return_value=QDialog.DialogCode.Rejected), \
                 patch.object(browser, '_service') as service:
                browser._rebuild()
                service.assert_not_called()
            with patch.object(scope_ui.CodeGraphScopeDialog, 'exec', return_value=QDialog.DialogCode.Accepted), \
                 patch.object(scope_ui.CodeGraphScopeDialog, 'value', return_value=self.scope), \
                 patch.object(browser, '_service') as service:
                browser._rebuild()
                service.assert_called_once_with(True, self.scope)
            browser._tool.setCurrentIndex(browser._tool.findData('index_rebuild'))
            with patch.object(browser, '_rebuild') as rebuild:
                browser._run_tool()
                rebuild.assert_called_once()
            browser._selected = 'blackbox'
            browser._nodes['blackbox'] = {'raw': {'black_box': True, 'boundary_path': 'sdk'}}
            with patch.object(browser, '_rebuild') as rebuild:
                browser._deepen_selected()
                rebuild.assert_called_once_with(['sdk'])

    def test_real_mcp_focus_php_and_scope_reuse(self):
        repository = Path(__file__).resolve().parents[1] / 'core/ai_module/mcp/code_analysis/codegraph-mcp'
        if not (repository / 'node_modules/better-sqlite3').is_dir():
            self.skipTest('upstream is not installed')
        entry = configured_server(str(self.root))
        with self.assertRaises(ValueError):
            run_server(entry, str(self.root), rebuild=True)
        arguments = dict(scope_mode='focus', focus_directories=['app'])
        result = run_server(entry, str(self.root), rebuild=True, arguments=arguments)
        self.assertIn('focus_directories', result['tools']['index_rebuild']['properties'])
        store = GraphStore(default_database(self.root))
        self.assertFalse(store.search('hidden_php', 'Function')['nodes'])
        self.assertFalse(store.search('send', 'Function')['nodes'])
        self.assertTrue(store.search('blackbox::sdk', 'Module')['nodes'])
        api_result = run_server(entry, str(self.root), tool_name='symbol_search', arguments=dict(name='send', type='API'))
        self.assertIn('api::sdk/gateway.py::send', json.dumps(api_result['result']))
        api_edges = run_server(entry, str(self.root), tool_name='edge_search', arguments=dict(type='EXPOSES_API'))
        self.assertTrue(api_edges['result'])
        stats = run_server(entry, str(self.root), tool_name='graph_stats')['result']
        self.assertGreater(stats['extraction']['blackbox_api_count'], 0)
        self.assertEqual(stats['extraction']['dependency_knowledge']['gaps'], 0)
        evidence = run_server(entry, str(self.root), tool_name='graph_query', arguments=dict(
            sql="SELECT file, data FROM worknode_index_diagnostics WHERE category='boundary_dependency'", limit=10))
        self.assertIn('project_interface', json.dumps(evidence['result']))
        run_server(entry, str(self.root), rebuild=True)
        self.assertEqual(load_scope(self.root)['focus_directories'], ['app'])
        run_server(entry, str(self.root), rebuild=True, arguments=dict(scope_mode='focus', focus_directories=['app', 'sdk']))
        self.assertTrue(store.search('hidden_php', 'Function')['nodes'])
        self.assertTrue(store.search('send', 'Function')['nodes'])
        self.assertFalse(store.search('blackbox::sdk', 'Module')['nodes'])
        self.assertTrue(store.validate()['ok'])
        run_server(entry, str(self.root), rebuild=True, arguments=dict(scope_mode='focus', focus_directories=['app']))
        self.assertFalse(store.search('hidden_php', 'Function')['nodes'])
        self.assertFalse(store.search('send', 'Function')['nodes'])
        self.assertTrue(store.search('blackbox::sdk', 'Module')['nodes'])


if __name__ == '__main__':
    unittest.main()
