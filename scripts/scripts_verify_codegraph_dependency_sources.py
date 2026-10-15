"""SDK/build provenance, opaque artifacts, multi-select UI and real MCP storage."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PyQt6.QtCore import QItemSelectionModel
from PyQt6.QtWidgets import QApplication, QDialog, QPushButton, QAbstractItemView
from core.context_mirror.codegraph_dependency_sources import normalize_sources, configured_evidence
from core.context_mirror.codegraph_scope import normalize_scope, save_scope, load_scope, scope_path, is_focused
from core.context_mirror.codegraph_enrich import enrich_graph
from core.context_mirror.codegraph_dependencies import analyze_dependencies, refresh_evidence
from core.context_mirror.codegraph import GraphStore, configured_server, default_database
from core.ai_module.mcp.code_analysis.client import run_server
from ui.components.directory_multi_select import DirectoryMultiSelectDialog
from ui.components.codegraph_dependency_sources_dialog import DependencySourceDialog
import ui.components.codegraph_scope_dialog as scope_ui
from scripts.scripts_verify_codegraph_scope import synchronous
from scripts import scripts_verify_codegraph_dependencies as dependency_tests


class SourceTests(unittest.TestCase):
    make_store = dependency_tests.DependencyTests.make_store

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='wb_dependency_sources_')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / 'project'
        self.root.mkdir()
        self.write('app/main.py', 'import ctypes\ndef run():\n    return ctypes.CDLL("libengine.so")\n')
        self.write('app/generated/generated.py', 'def generated_internal():\n    return "GENERATED_BODY_SECRET"\n')
        self.write('native/include/engine.h', 'int engine_send(const char *message);\n', external=True)
        binary = self.root / 'app/libs/arm64-v8a/libengine.so'
        binary.parent.mkdir(parents=True)
        binary.write_bytes(b'\x7fELF NOT A LOADABLE LIBRARY')
        self.rules = [dict(name='engine', kind='shared_library', matches=['engine.h', 'libengine.so', 'engine'],
                           artifacts=['app/libs/**/libengine.so'], source_directories=['../native'],
                           interface_directories=['../native/include'], documents=[], note='arm64-v8a'),
                      dict(name='generated bindings', kind='generated', matches=[], artifacts=['app/generated/**'],
                           source_directories=['../native'], interface_directories=[], documents=[])]
        self.scope = normalize_scope(self.root, dict(mode='focus', focus_directories=['app'], dependency_sources=self.rules))
        from models.data_models import AppSettings
        settings = patch('config.settings.load_settings', return_value=AppSettings())
        settings.start()
        self.addCleanup(settings.stop)

    def write(self, rel, text, external=False):
        path = (Path(self.temp.name) if external else self.root) / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')
        return path

    def test_configuration_persists_external_sources_and_remains_project_local(self):
        save_scope(self.root, self.scope)
        saved = load_scope(self.root)
        self.assertEqual(saved, self.scope)
        self.assertEqual(saved['dependency_sources'][0]['interface_directories'], [(Path(self.temp.name) / 'native/include').as_posix()])
        self.assertTrue(scope_path(self.root).is_file())

    def test_names_alone_cannot_silence_unknown_dependencies(self):
        with self.assertRaises(ValueError):
            normalize_sources(self.root, [dict(name='ignore unknown', kind='sdk', matches=['*'])])
        with self.assertRaises(ValueError):
            normalize_sources(self.root, self.rules + [self.rules[0]])

    def test_library_and_generated_outputs_have_real_provenance_without_loading_binaries(self):
        database = self.make_store()
        original = Path.open
        def guard(path, *args, **kwargs):
            if path.suffix == '.so':
                raise AssertionError('binary must never be opened')
            return original(path, *args, **kwargs)
        with patch.object(Path, 'open', guard):
            report = enrich_graph(self.root, database, self.scope)
        store = GraphStore(str(database))
        rows = store.diagnostics('boundary_dependency')['rows']
        library = next(row for row in rows if row['target'] == 'libengine.so')
        self.assertFalse(library['has_gap'])
        self.assertEqual(library['knowledge_status'], 'configured_source')
        self.assertIn('engine_send', library['evidence'][0]['api_names'])
        self.assertEqual(library['evidence'][0]['coverage_level'], 'interface')
        self.assertEqual(report['focused_source_files'], 1)
        self.assertFalse(store.search('generated_internal', 'Function')['nodes'])
        self.assertTrue(any(row['import_kind'] == 'configured_artifact' for row in rows))
        self.assertTrue(store.validate()['ok'])

    def test_generated_exclusions_apply_even_when_full_mode_is_selected(self):
        full = normalize_scope(self.root, dict(mode='full', dependency_sources=self.rules))
        self.assertFalse(is_focused(self.root, 'app/generated/generated.py', full))
        self.assertTrue(is_focused(self.root, 'app/main.py', full))

    def test_missing_sources_remain_gaps_and_restored_sources_can_be_rechecked(self):
        rules = [dict(self.rules[0], source_directories=['../missing'], interface_directories=[])]
        scope = normalize_scope(self.root, dict(mode='focus', focus_directories=['app'], dependency_sources=rules))
        database = self.make_store()
        enrich_graph(self.root, database, scope)
        store = GraphStore(str(database))
        row = next(row for row in store.diagnostics('boundary_dependency')['rows'] if row['target'] == 'libengine.so')
        self.assertTrue(row['has_gap'])
        self.write('missing/engine.h', 'int engine_send(int message);', external=True)
        refresh_evidence(str(self.root), str(database))
        row = next(row for row in store.diagnostics('boundary_dependency')['rows'] if row['target'] == 'libengine.so')
        self.assertFalse(row['has_gap'])

    def test_source_only_mapping_states_its_limit_and_ambiguous_rules_are_not_silenced(self):
        self.write('unsupported/source.rs', 'pub fn engine_send() {}', external=True)
        rules = normalize_sources(self.root, [dict(name='source only', kind='sdk', matches=['rust_engine'], source_directories=['../unsupported'])])
        proof = configured_evidence(self.root, dict(target='rust_engine', file='app/main.py'), {'dependency_sources': rules}, {})
        self.assertTrue(proof['available'])
        self.assertEqual(proof['coverage_level'], 'source')
        self.assertFalse(proof['api_names'])
        other = dict(rules[0], name='other')
        proof = configured_evidence(self.root, dict(target='rust_engine', file='app/main.py'), {'dependency_sources': rules + [other]}, {})
        self.assertFalse(proof['available'])

    def test_unbuilt_artifact_is_known_by_its_existing_source(self):
        rules = [dict(self.rules[0], artifacts=['app/libs/libfuture.so'])]
        scope = normalize_scope(self.root, dict(mode='focus', focus_directories=['app'], dependency_sources=rules))
        rows, _ = analyze_dependencies(self.root, ['app/main.py'], ['app/main.py'], scope, {}, skills=[])
        future = next(row for row in rows if row.get('import_kind') == 'configured_artifact')
        self.assertFalse(future['artifact_available'])
        self.assertFalse(future['has_gap'])

    def test_generator_functions_are_not_mistaken_for_generated_interfaces(self):
        self.write('generator/build.py', 'def generator_internal():\n    return 42\n', external=True)
        rules = normalize_sources(self.root, [dict(name='bindings', kind='generated', matches=['bindings'],
                                                 source_directories=['../generator'])])
        proof = configured_evidence(self.root, dict(target='bindings', file='app/main.py'), {'dependency_sources': rules}, {})
        self.assertTrue(proof['available'])
        self.assertEqual(proof['coverage_level'], 'source')
        self.assertNotIn('generator_internal', proof['api_names'])

    def test_binary_documents_cannot_silence_missing_interfaces(self):
        rules = normalize_sources(self.root, [dict(name='binary only', kind='shared_library', matches=['engine'],
                                                 documents=['app/libs/arm64-v8a/libengine.so'])])
        proof = configured_evidence(self.root, dict(target='engine', file='app/main.py'), {'dependency_sources': rules}, {})
        self.assertFalse(proof['available'])
        self.assertEqual(proof['coverage_level'], 'unavailable')

    def test_multiple_directories_are_selected_in_one_picker(self):
        (self.root / 'other').mkdir()
        picker = DirectoryMultiSelectDialog(str(self.root))
        self.addCleanup(picker.close)
        self.assertEqual(picker.tree.selectionMode(), QAbstractItemView.SelectionMode.ExtendedSelection)
        for name in ('app', 'other'):
            index = picker.model.index(str(self.root / name))
            self.assertTrue(index.isValid())
            picker.tree.selectionModel().select(index, QItemSelectionModel.SelectionFlag.Select | QItemSelectionModel.SelectionFlag.Rows)
        picker._choose()
        self.assertEqual(set(picker.paths()), {str(self.root / 'app'), str(self.root / 'other')})

    def test_scope_batch_add_is_atomic_and_cancel_does_not_save_source_rules(self):
        (self.root / 'other').mkdir()
        save_scope(self.root, self.scope)
        before = scope_path(self.root).read_bytes()
        with patch.object(scope_ui, 'run_cpu', synchronous):
            dialog = scope_ui.CodeGraphScopeDialog(str(self.root))
            self.addCleanup(dialog.close)
            dialog._add_focus_paths([str(self.root / 'other'), str(self.root / 'app/generated')])
            self.assertEqual(set(dialog.value()['focus_directories']), {'app', 'other'})
            count = dialog.directories.count()
            dialog._add_focus_paths([str(Path(self.temp.name) / 'native')])
            self.assertEqual(dialog.directories.count(), count)
            dialog.sources_panel.set_rules([])
            dialog.reject()
        self.assertEqual(scope_path(self.root).read_bytes(), before)

    def test_source_editor_uses_icons_global_styles_and_multiple_path_lists(self):
        dialog = DependencySourceDialog(str(self.root), rule=self.scope['dependency_sources'][0])
        self.addCleanup(dialog.close)
        self.assertEqual(dialog.value(), self.scope['dependency_sources'][0])
        self.assertTrue(all(not button.icon().isNull() and not button.styleSheet() for button in dialog.findChildren(QPushButton)))

    def test_real_mcp_preserves_source_configuration_for_subsequent_rebuild(self):
        repository = Path(__file__).resolve().parents[1] / 'core/ai_module/mcp/code_analysis/codegraph-mcp'
        if not (repository / 'node_modules/better-sqlite3').is_dir():
            self.skipTest('upstream is not installed')
        entry = configured_server(str(self.root))
        result = run_server(entry, str(self.root), rebuild=True, arguments=dict(scope_mode='focus', focus_directories=['app'], dependency_sources=self.rules))
        self.assertIn('dependency_sources', result['tools']['index_rebuild']['properties'])
        self.assertEqual(len(load_scope(self.root)['dependency_sources']), 2)
        store = GraphStore(default_database(self.root))
        self.assertEqual(store.stats()['extraction']['dependency_knowledge']['gaps'], 0)
        run_server(entry, str(self.root), rebuild=True)
        self.assertFalse(store.search('generated_internal', 'Function')['nodes'])
        self.assertEqual(len(load_scope(self.root)['dependency_sources']), 2)


if __name__ == '__main__':
    unittest.main()
