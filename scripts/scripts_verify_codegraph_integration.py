"""SQLite evidence, project isolation, graph UI and an actual MCP stdio handshake."""
import os
import sys
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from contextlib import closing

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core.context_mirror.codegraph import (GraphStore, configure_project, configured_server,
                                         database_path, node_data, source_evidence)
from core.ai_module.mcp.code_analysis.client import index_arguments, run_server
from core.ai_module.mcp.code_analysis import builtin_server, effective_servers, install_codegraph
from types import SimpleNamespace
from core.ai_module import ai_config
from core.ai_module.external_mcp import normalize_servers
import ui.components.codegraph_browser as browser_module
from ui.components.code_graph_view import CodeGraphView
from PyQt6.QtWidgets import QApplication, QPushButton


def make_database(path):
    with closing(sqlite3.connect(path)) as conn, conn:
        conn.executescript('''
        CREATE TABLE nodes (id TEXT PRIMARY KEY, type TEXT, name TEXT, qualified_name TEXT,
                            file_path TEXT, line_start INTEGER, metadata TEXT, extractor TEXT);
        CREATE TABLE edges (id TEXT PRIMARY KEY, source_id TEXT, target_id TEXT, type TEXT, extractor TEXT);
        ''')
        conn.executemany('INSERT INTO nodes VALUES (?,?,?,?,?,?,?,?)', [
            ('a', 'Method', 'save', 'A::save', 'file.py', 2, '{}', 'plugin:test'),
            ('b', 'Method', 'save', 'B::save', 'file.py', 3, '{}', 'plugin:test'),
            ('c', 'Function', 'entry', 'entry', 'file.py', 1, '{}', 'core:symbol'),
            ('f', 'File', 'file.py', 'file.py', 'file.py', 1, '{}', 'core:file'),
        ])
        conn.executemany('INSERT INTO edges VALUES (?,?,?,?,?)', [
            ('one', 'c', 'a', 'CALLS', 'core:call'),
            ('two', 'a', 'b', 'CUSTOM_EDGE', 'plugin:test'),
            ('three', 'f', 'c', 'DEFINES', 'core:file'),
        ])


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='wb_codegraph_')
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.path = self.root / 'graph.db'
        make_database(self.path)
        (self.root / 'file.py').write_text('def entry(): pass\ndef save(): pass\n# third\n', encoding='utf-8')
        self.store = GraphStore(self.path)

    def test_stats_and_provenance_from_database(self):
        data = self.store.stats()
        self.assertEqual(data['nodes']['Method'], 2)
        self.assertEqual(data['edges']['CUSTOM_EDGE'], 1)
        self.assertEqual(data['provenance']['nodes']['plugin:test'], 2)
        self.assertTrue(self.store.validate()['ok'])

    def test_search_disambiguates_ids_and_preserves_raw_records(self):
        rows = self.store.search('save')['nodes']
        self.assertEqual({row['id'] for row in rows}, {'a', 'b'})
        self.assertEqual(rows[0]['raw']['qualified_name'], 'A::save')
        self.assertEqual(self.store.search('A::')['nodes'][0]['id'], 'a')
        self.assertFalse(self.store.search('%')['nodes'])
        self.assertTrue(self.store.search('', limit=1)['truncated'])

    def test_trace_direction_depth_and_custom_edge_types(self):
        data = self.store.neighborhood('c', 'out', depth=2)
        self.assertEqual(set(data['nodes']), {'a', 'b', 'c'})
        self.assertEqual({row['kind'] for row in data['edges']}, {'CALLS', 'CUSTOM_EDGE'})
        self.assertEqual(set(self.store.neighborhood('a', 'in')['nodes']), {'a', 'c'})
        self.assertEqual(set(self.store.neighborhood('c', 'both', 'DEFINES')['nodes']), {'c', 'f'})
        self.assertTrue(self.store.neighborhood('c', depth=3, node_limit=1)['truncated'])
        self.assertTrue(self.store.neighborhood('c', depth=3, edge_limit=1)['truncated'])

    def test_read_only_and_missing_database(self):
        with self.store.connect() as conn:
            with self.assertRaises(sqlite3.OperationalError):
                conn.execute('DELETE FROM nodes')
        missing = self.root / 'missing.db'
        with self.assertRaises(ValueError):
            GraphStore(missing).stats()
        self.assertFalse(missing.exists())

    def test_dangling_edge_and_unknown_schema_are_explicit(self):
        with closing(sqlite3.connect(self.path)) as conn, conn:
            conn.execute("INSERT INTO edges VALUES ('bad', 'a', 'missing', 'CALLS', 'broken')")
        self.assertEqual(self.store.validate()['dangling_edges'], 1)
        self.assertFalse(self.store.validate()['ok'])
        bad = self.root / 'bad.db'
        with closing(sqlite3.connect(bad)) as conn, conn:
            conn.execute('CREATE TABLE unknown (id TEXT)')
        with self.assertRaises(ValueError):
            GraphStore(bad).stats()

    def test_source_evidence_and_missing_paths(self):
        node = self.store.search('A::')['nodes'][0]
        evidence = source_evidence(self.root, node)
        self.assertIn('2: def save()', evidence['source'])
        self.assertIsNotNone(evidence['path'])
        self.assertIn('超出', source_evidence(self.root, dict(file='../other.py', line=1))['status'])
        self.assertIn('超出文件长度', source_evidence(self.root, dict(file='file.py', line=5))['status'])
        self.assertIn('未提供', source_evidence(self.root, dict(file='file.py'))['status'])
        self.assertIn('不存在', source_evidence(self.root, dict(file='missing.py', line=1))['status'])

    def test_metadata_aliases_without_fabricating_provenance(self):
        row = node_data(dict(id='custom', type='Custom', name='test',
                            properties=json.dumps(dict(path='file.py', start_line=2))))
        self.assertEqual(row['file'], 'file.py')
        self.assertEqual(row['line'], 2)
        self.assertIsNone(row['extractor'])

    def test_project_config_and_database_isolation(self):
        installation = self.root / 'installed'
        (installation / 'src').mkdir(parents=True)
        (installation / 'src' / 'index.js').write_text('', encoding='utf-8')
        (installation / 'package.json').write_text('{}', encoding='utf-8')
        ai_config.save_config(str(self.root), ai_config.AIProjectConfig(enable_code_analysis=True,
                             mcp_servers=[dict(name='other', command='node')]))
        first = configure_project(str(self.root), installation)
        second_project = self.root / 'second'
        second_project.mkdir()
        second = configure_project(str(second_project), installation)
        cfg = ai_config.load_config(str(self.root))
        self.assertTrue(cfg.enable_code_analysis)
        self.assertEqual({row['name'] for row in cfg.mcp_servers}, {'other', 'codegraph-mcp'})
        self.assertIn('mcp__codegraph-mcp__*', cfg.allowed_tools)
        self.assertNotEqual(first['env']['CODEGRAPH_DB'], second['env']['CODEGRAPH_DB'])
        self.assertEqual(database_path(str(self.root)), first['env']['CODEGRAPH_DB'])
        self.assertEqual(normalize_servers([first])['codegraph-mcp']['type'], 'stdio')
        configure_project(str(self.root), installation)
        self.assertEqual(len(ai_config.load_config(str(self.root)).mcp_servers), 2)

    def test_mcp_parameters_follow_advertised_schema(self):
        schema = dict(type='object', properties=dict(directory=dict(type='string')), required=['directory'])
        self.assertEqual(index_arguments(schema, str(self.root)), dict(directory=str(self.root)))
        with self.assertRaises(ValueError):
            index_arguments(dict(properties={}, required=[]), str(self.root))
        with self.assertRaises(ValueError):
            index_arguments(dict(properties=dict(path={}), required=['path', 'unknown']), str(self.root))

    def test_service_is_opt_in_without_installation_path_configuration(self):
        self.assertFalse((self.root / '.worknode' / 'settings.yaml').exists())
        entry = configured_server(str(self.root))
        self.assertEqual(entry, builtin_server(str(self.root)))
        self.assertNotIn('CODEGRAPH_UPSTREAM_SCRIPT', entry['env'])
        self.assertFalse((self.root / '.worknode').exists())
        servers = effective_servers(str(self.root), [dict(name='other', command='other'),
                                                    dict(name='codegraph-mcp', command='broken-old-path')])
        self.assertEqual([item['name'] for item in servers], ['other'])
        servers = effective_servers(str(self.root), [dict(name='other', command='other')], enabled=True)
        self.assertEqual([item['name'] for item in servers], ['other', 'codegraph-mcp'])
        options = SimpleNamespace(mcp_servers={'code_analysis': {}, 'other': {}}, system_prompt={'append': 'existing'},
                                  allowed_tools=['Read'], disallowed_tools=['mcp__codegraph-mcp__graph_query'])
        config = SimpleNamespace(cwd=str(self.root), enable_code_analysis=False)
        self.assertFalse(install_codegraph(options, config))
        self.assertEqual(set(options.mcp_servers), {'other'})
        self.assertEqual(options.system_prompt, {'append': 'existing'})
        config.enable_code_analysis = True
        self.assertTrue(install_codegraph(options, config))
        self.assertNotIn('code_analysis', options.mcp_servers)
        self.assertIn('other', options.mcp_servers)
        self.assertIn('codegraph-mcp', options.mcp_servers)
        self.assertIn('mcp__codegraph-mcp__graph_query', options.disallowed_tools)
        self.assertTrue(options.system_prompt['append'].startswith('existing'))
        install_codegraph(options, config)
        self.assertEqual(options.allowed_tools.count('mcp__codegraph-mcp__*'), 1)

    def test_actual_stdio_handshake_and_index_call(self):
        server = self.root / 'server.py'
        server.write_text('''from mcp.server.fastmcp import FastMCP
import os
import json
mcp = FastMCP('test-codegraph')
@mcp.tool()
def index_rebuild(directory: str) -> str:
    with open(os.environ['CODEGRAPH_TEST_RECEIPT'], 'w', encoding='utf-8') as stream:
        json.dump({'directory': directory, 'db': os.environ['CODEGRAPH_DB']}, stream)
    return 'indexed fixture'
@mcp.tool()
def graph_stats() -> str:
    return '{}'
if __name__ == '__main__':
    mcp.run(transport='stdio')
''', encoding='utf-8')
        receipt = self.root / 'receipt.json'
        entry = dict(name='codegraph-mcp', command=sys.executable, args=[str(server)],
                     env=dict(CODEGRAPH_DB=str(self.path), CODEGRAPH_TEST_RECEIPT=str(receipt)))
        data = run_server(entry, str(self.root), rebuild=True)
        self.assertIn('directory', data['tools']['index_rebuild']['properties'])
        self.assertIn('symbol_search', data['missing'])
        self.assertEqual(data['index_result'], {'result': 'indexed fixture'})
        received = json.loads(receipt.read_text(encoding='utf-8'))
        self.assertEqual(received, dict(directory=str(self.root), db=str(self.path)))


class BrowserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='wb_codegraph_ui_')
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.path = self.root / 'graph.db'
        make_database(self.path)
        (self.root / 'file.py').write_text('def entry(): pass\ndef save(): pass\n# third\n', encoding='utf-8')
        self.widget = browser_module.CodeGraphBrowser(str(self.root))
        self.addCleanup(self.widget.close)
        self.widget._database.setText(str(self.path))
        def synchronous(work, done, failed=None):
            try:
                result = work()
            except Exception as error:
                if failed:
                    failed(str(error))
                else:
                    raise
            else:
                done(result)
            return object()
        self.patch = patch.object(browser_module, 'run_cpu', synchronous)
        self.patch.start()
        self.addCleanup(self.patch.stop)

    def test_search_trace_arbitrary_types_and_evidence(self):
        self.widget._load()
        self.assertEqual(self.widget._symbols.rowCount(), 4)
        self.widget._query.setText('entry')
        self.widget._search()
        self.assertEqual(self.widget._symbols.rowCount(), 1)
        self.widget._symbols.setCurrentCell(0, 0)
        self.assertEqual(self.widget._selected, 'c')
        self.widget._direction.setCurrentIndex(2)
        self.widget._depth.setValue(2)
        self.widget._trace()
        self.assertEqual(self.widget._graph.node_count(), 3)
        self.assertEqual(self.widget._graph.edge_count(), 2)
        self.assertEqual(self.widget._relations.rowCount(), 2)
        self.widget._relations.setCurrentCell(1, 0)
        self.assertIn('CUSTOM_EDGE', self.widget._evidence.toPlainText())
        self.widget._validate()
        self.assertIn('通过', self.widget._status.text())

    def test_symbol_context_form_uses_selected_name_and_optional_integer_id(self):
        self.widget._load()
        self.widget._selected = 'c'
        self.widget._tool.setCurrentIndex(self.widget._tool.findData('symbol_context'))
        self.widget._tool_changed()
        values = self.widget._tool_parameters.values()
        self.assertEqual(values['qualified_name'], 'entry')
        self.assertEqual(values['limit'], 30)
        self.assertNotIn('node_id', values)
        self.widget._tool_parameters._inputs['node_id'].setText('123')
        self.assertEqual(self.widget._tool_parameters.values()['node_id'], 123)
        self.widget._tool_parameters._inputs['node_id'].clear()
        self.assertNotIn('node_id', self.widget._tool_parameters.values())
        self.widget._show_tool_results(dict(status='ok', symbol=dict(id='c', name='entry', qualified_name='entry',
                                           type='Function', source=dict(file='file.py', start_line=1, end_line=1))))
        row = next(i for i, value in enumerate(self.widget._tool_display_rows) if value.get('id') == 'c')
        self.widget._open_tool_node(row)
        self.assertIn('def entry', self.widget._source_view.toPlainText())

    def test_overview_directory_and_compact_symbol_rows_are_usable(self):
        self.widget._tool.setCurrentIndex(self.widget._tool.findData('code_overview'))
        directory = self.widget._tool_parameters._inputs['directory']
        self.assertFalse(directory.isReadOnly())
        directory.setText('app')
        self.assertEqual(self.widget._tool_parameters.values()['directory'], 'app')
        self.widget._load()
        self.widget._show_tool_results(dict(returned=1, truncated=False, groups=[dict(file='file.py', relations=[
            dict(id='c', name='entry', qualified_name='entry', type='Function', start_line=1, confidence='confirmed')])]))
        row = next(i for i, value in enumerate(self.widget._tool_display_rows) if value.get('id') == 'c')
        self.widget._open_tool_node(row)
        self.assertIn('def entry', self.widget._source_view.toPlainText())

    def test_no_automatic_indexing_and_project_switch_clears_old_data(self):
        self.assertEqual(self.widget._symbols.rowCount(), 0)
        self.assertFalse(self.widget._busy)
        self.widget._load()
        self.widget.set_project(str(self.root / 'second'))
        self.assertEqual(self.widget._symbols.rowCount(), 0)
        self.assertEqual(self.widget._graph.node_count(), 0)
        self.assertNotIn(str(self.path), self.widget._database.text())

    def test_global_style_icons_and_all_real_interface_actions(self):
        buttons = self.widget.findChildren(QPushButton)
        self.assertTrue(buttons)
        self.assertTrue(all(not button.icon().isNull() for button in buttons))
        self.assertTrue(all(not button.styleSheet() for button in buttons))
        self.assertFalse(any('安装目录' in button.text() for button in buttons))
        self.assertEqual([self.widget._navigation.item(i).text() for i in range(5)], ['项目概览', '关系探索', '解析缺口', '能力验证', '边界依赖'])
        self.assertEqual(self.widget._tool.count(), 13)
        self.widget._load()
        self.widget._query.setText('entry')
        self.widget._search()
        self.widget._symbols.setCurrentCell(0, 0)
        self.widget._tool.setCurrentIndex(self.widget._tool.findData('impact_analysis'))
        arguments = json.loads(self.widget._tool_arguments.toPlainText())
        self.assertEqual(arguments['qualified_name'], 'entry')
        response = dict(tools={'impact_analysis': dict(type='object')}, result={'upstream': {}},
                        query_ms=2.5, startup_ms=30.0, total_ms=32.5)
        with patch.object(browser_module, 'run_server', return_value=response) as call:
            self.widget._run_tool()
        self.assertEqual(call.call_args.kwargs['tool_name'], 'impact_analysis')
        self.assertIn('2.5 ms', self.widget._tool_timing.text())
        self.assertIn('upstream', self.widget._tool_result.toPlainText())
        self.assertIn('2.5', self.widget._metrics['latency'].text())

    def test_selecting_symbol_expands_graph_without_replacing_search_and_separates_source(self):
        self.widget._load()
        self.widget._query.setText('entry')
        self.widget._search()
        self.widget._symbols.setCurrentCell(0, 0)
        self.assertGreater(self.widget._graph.node_count(), 1)
        self.assertEqual(self.widget._symbols.rowCount(), 1)
        self.assertEqual(self.widget._symbols.item(0, 0).text(), 'entry')
        self.assertIn('def entry', self.widget._source_view.toPlainText())
        self.assertNotIn('def entry', self.widget._evidence.toPlainText())
        self.assertEqual(self.widget._selection_title.text(), 'entry')
        self.widget._graph.select_node('a')
        self.assertEqual(self.widget._selected, 'a')
        self.assertEqual(self.widget._symbols.rowCount(), 1)

    def test_readable_query_form_and_result_return_to_graph(self):
        self.widget._tool.setCurrentIndex(self.widget._tool.findData('symbol_search'))
        form = self.widget._tool_parameters
        form._inputs['name'].setText('save')
        form._inputs['limit'].setValue(20)
        parameters = json.loads(self.widget._tool_arguments.toPlainText())
        self.assertEqual(parameters['name'], 'save')
        self.assertEqual(parameters['limit'], 20)
        result = dict(tools={'symbol_search': dict(type='object')},
                      result={'total': 1, 'results': [dict(id='a', name='save', qualified_name='A::save', type='Method',
                                                         file_path='file.py', line_start=2, metadata={'extractor': 'plugin:test'})]},
                      query_ms=1, startup_ms=10, total_ms=11)
        with patch.object(browser_module, 'run_server', return_value=result) as call:
            self.widget._run_tool()
        self.assertEqual(call.call_args.kwargs['arguments']['name'], 'save')
        self.assertEqual(self.widget._tool_results_table.rowCount(), 2)
        self.widget._open_tool_node(1)
        self.assertEqual(self.widget._pages.currentIndex(), 1)
        self.assertEqual(self.widget._selected, 'a')
        self.assertIn('plugin:test', self.widget._selection_meta.text())
        self.assertIn('def save', self.widget._source_view.toPlainText())

    def test_late_project_query_cannot_repopulate_another_project(self):
        pending = []
        with patch.object(browser_module, 'run_cpu', side_effect=lambda work, done, failed: pending.append((work, done))):
            self.widget._search()
        work, done = pending[0]
        result = work()
        self.widget.set_project(str(self.root / 'second'))
        done(result)
        self.assertEqual(self.widget._symbols.rowCount(), 0)
        self.assertEqual(self.widget._graph.node_count(), 0)
        self.assertEqual(self.widget._tool_results_table.rowCount(), 0)

    def test_raw_graph_preserves_node_identity(self):
        graph = CodeGraphView()
        graph.set_graph_data({'a': dict(label='save', kind='method'), 'b': dict(label='save', kind='method')},
                             [dict(src='a', dst='b', kind='PLUGIN_CUSTOM')])
        self.assertEqual(graph.node_count(), 2)
        self.assertEqual(graph.edge_count(), 1)
        selected = []
        graph.node_selected.connect(selected.append)
        graph.select_node('b')
        self.assertEqual(selected, ['b'])
        before = graph._edges[0].path().boundingRect()
        graph._node_items['b'].setPos(300, 400)
        self.assertNotEqual(graph._edges[0].path().boundingRect(), before)
        graph.close()


class InstalledServerTests(unittest.TestCase):
    def test_real_upstream_and_worknode_language_extension(self):
        from core.ai_module.mcp.code_analysis import runtime_directory
        repository = runtime_directory()
        if not (repository / 'node_modules' / 'better-sqlite3').is_dir():
            self.skipTest('codegraph-mcp is not installed locally')
        with tempfile.TemporaryDirectory(prefix='wb_real_codegraph_') as temporary:
            root = Path(temporary)
            (root / 'sample.php').write_text('<?php\nnamespace Demo;\nfunction php_helper() { return 1; }\n'
                                             'function php_entry() { return php_helper(); }\n', encoding='utf-8')
            (root / 'sample.py').write_text('import math\ndef py_leaf():\n    return 1\n\ndef py_helper():\n    return py_leaf()\n\ndef py_entry():\n    return py_helper()\n', encoding='utf-8')
            (root / 'sample.dart').write_text('class Example {}', encoding='utf-8')
            (root / 'external.py').write_text('def call_external():\n    unknown_receiver.save()\n', encoding='utf-8')
            (root / '.worknode').mkdir()
            (root / '.worknode' / 'ignored.php').write_text('<?php function ignored_secret() {}', encoding='utf-8')
            entry = configure_project(str(root), repository)
            result = run_server(entry, str(root), rebuild=True, arguments={'scope_mode': 'full'})
            self.assertFalse(result['missing'])
            self.assertIn('graph_query', result['tools'])
            store = GraphStore(database_path(str(root)))
            stats = store.stats()
            self.assertEqual(stats['nodes']['File'], 4)
            self.assertIn('.py', stats['extraction']['semantic_extensions'])
            self.assertGreater(stats['provenance']['nodes']['worknode:symbol:python'], 0)
            self.assertTrue(store.validate()['ok'])
            self.assertFalse(store.search('ignored_secret')['nodes'])
            self.assertTrue(store.search('php_entry')['nodes'])
            python_node = store.search('py_entry')['nodes'][0]
            graph = store.neighborhood(python_node['id'], 'out', 'CALLS')
            self.assertEqual({node['name'] for node in graph['nodes'].values()}, {'py_entry', 'py_helper'})
            self.assertIn('def py_entry', source_evidence(root, python_node)['source'])
            self.assertFalse(list((root / '.worknode' / 'codegraph').glob('php_source_*')))
            files = store.diagnostics('file')
            dart = next(item for item in files['rows'] if item['file'] == 'sample.dart')
            self.assertEqual(dart['status'], 'file_only')
            self.assertEqual(dart['symbols'], 0)
            self.assertIn('尚未实现', dart['reason'])
            self.assertGreater(store.diagnostics('call')['total'], 0)
            dependency = next(item for item in store.diagnostics('boundary_dependency')['rows'] if item['target'] == 'math')
            self.assertEqual(dependency['status'], 'standard')
            self.assertFalse(dependency['has_gap'])
            self.assertEqual(dependency['line'], 1)
            self.assertIn('index_total_ms', stats['extraction'])
            self.assertGreater(stats['extraction']['languages']['.py']['ast_depth'], 0)
            self.assertEqual(store.coverage(str(root))['freshness']['changed'], [])
            (root / 'sample.dart').write_text('class ChangedExample {}', encoding='utf-8')
            self.assertIn('sample.dart', store.coverage(str(root))['freshness']['changed'])
            qualified = python_node['qualified_name']
            cases = {
                'symbol_search': dict(name='py_entry', limit=10),
                'symbol_inbound': dict(qualified_name=qualified, limit=10),
                'symbol_outbound': dict(qualified_name=qualified, limit=10),
                'symbol_trace': dict(qualified_name=qualified, direction='outbound', depth=1, limit=10),
                'symbol_unreferenced': dict(limit=10),
                'edge_search': dict(type='CALLS', limit=10),
                'graph_stats': {},
                'graph_query': dict(sql='SELECT COUNT(*) AS count FROM nodes', limit=10),
                'impact_analysis': dict(qualified_name=qualified, direction='both', depth=2),
            }
            for name, arguments in cases.items():
                with self.subTest(interface=name):
                    response = run_server(entry, str(root), tool_name=name, arguments=arguments)
                    self.assertIn('result', response)
                    self.assertGreater(response['startup_ms'], 0)
                    self.assertGreater(response['query_ms'], 0)
                    if name == 'graph_stats':
                        self.assertIn('extraction', response['result'])
                        self.assertIn('worknode:symbol:python', response['result']['provenance']['nodes'])
                    if name == 'symbol_trace':
                        self.assertTrue(response['result'])
                        self.assertTrue(all(item['hop'] <= 1 for item in response['result']))
                        self.assertNotIn('py_leaf', [item['name'] for item in response['result']])
                    if name == 'impact_analysis':
                        self.assertEqual(response['result']['downstream']['stats']['depth'], 2)
            second = run_server(entry, str(root), rebuild=True)
            self.assertFalse(second['missing'])
            self.assertEqual(store.stats()['nodes'], stats['nodes'])
            self.assertEqual(store.stats()['edges'], stats['edges'])


if __name__ == '__main__':
    unittest.main()
