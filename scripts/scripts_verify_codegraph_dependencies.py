"""Dependency coverage requires evidence, not a missing static graph edge."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from pathlib import Path
import sys
import tempfile
import threading
import sqlite3
from contextlib import closing
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.context_mirror.codegraph_dependencies import (analyze_dependencies, available_skills, collect_dependencies,
                                                       standard_interface, skill_evidence, refresh_evidence)
from core.context_mirror.codegraph_scope import normalize_scope
from core.context_mirror.codegraph import GraphStore, default_database
from core.context_mirror.codegraph_enrich import enrich_graph


class DependencyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PyQt6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / 'app').mkdir()
        self.scope = normalize_scope(self.root, dict(mode='focus', focus_directories=['app']))
        from models.data_models import AppSettings
        settings = patch('config.settings.load_settings', return_value=AppSettings())
        settings.start()
        self.addCleanup(settings.stop)

    def write(self, file, text):
        path = self.root / file
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')
        return file

    def make_store(self):
        database = Path(default_database(self.root))
        database.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(database)) as conn, conn:
            conn.executescript('''CREATE TABLE nodes(id INTEGER PRIMARY KEY,type TEXT,name TEXT,qualified_name TEXT,
                file_path TEXT,start_line INTEGER,end_line INTEGER,metadata TEXT);
                CREATE TABLE edges(id INTEGER PRIMARY KEY,source_id INTEGER,target_id INTEGER,type TEXT,metadata TEXT,
                UNIQUE(source_id,target_id,type));
                CREATE TABLE type_registry(type TEXT,kind TEXT,extractor TEXT,description TEXT,PRIMARY KEY(type,kind));''')
            conn.execute('INSERT INTO nodes(type,name,qualified_name,file_path) VALUES(?,?,?,?)',
                         ('Project', self.root.name, 'project::' + self.root.name, str(self.root)))
        return database

    def test_cpp_standard_headers_local_interface_and_unknown_library(self):
        rel = self.write('app/main.cpp', '#include <vector>\n#include <algorithm>\n#include "gateway.h"\n#include <missing_sdk.h>\n')
        header = self.write('include/gateway.h', 'int send(int value);')
        description = {'include': {'interfaces': [dict(file=header, name='send')], 'interface_status': 'identified'}}
        rows, report = analyze_dependencies(self.root, [rel], [rel, header], self.scope, description, skills=[])
        statuses = {row['target']: row['knowledge_status'] for row in rows}
        self.assertEqual(statuses, {'vector': 'standard', 'algorithm': 'standard', 'gateway.h': 'project_interface', 'missing_sdk.h': 'gap'})
        self.assertEqual(report['covered'], 3)
        self.assertEqual(report['gaps'], 1)

    def test_quoted_or_unknown_headers_are_not_assumed_standard(self):
        rel = self.write('app/main.cpp', '#include "vector"\n#include <not_a_standard_header>\n// #include <map>\nconst char* x = "require(\'fake\')";')
        rows, _ = collect_dependencies(self.root, [rel])
        self.assertEqual(len(rows), 2)
        self.assertTrue(all(standard_interface(row) is None for row in rows))

    def test_unrelated_api_in_same_module_does_not_cover_unknown_file(self):
        rel = self.write('app/main.py', 'import sdk.unknown\n')
        target = self.write('sdk/unknown.py', '_private = 1\n')
        other = self.write('sdk/public.py', 'def send(): pass\n')
        descriptions = {'sdk': {'interfaces': [dict(file=other, name='send')], 'interface_status': 'identified'}}
        rows, report = analyze_dependencies(self.root, [rel], [rel, target, other], self.scope, descriptions, skills=[])
        self.assertTrue(rows[0]['has_gap'])
        self.assertEqual(report['gaps'], 1)

    def test_skill_document_covers_only_related_dependency(self):
        rel = self.write('app/main.py', 'import acme_sdk\nimport unknown_sdk\nimport math\n')
        source = self.write('.claude/skills/acme/SKILL.md', '# acme_sdk\n[API](references/api.md)\n')
        self.write('.claude/skills/acme/references/api.md', '# acme_sdk API\ndef send(message: str) -> bool:\n    ...\n')
        rows, report = analyze_dependencies(self.root, [rel], [rel], self.scope, {})
        statuses = {row['target']: row['knowledge_status'] for row in rows}
        self.assertEqual(statuses, {'acme_sdk': 'skill_document', 'unknown_sdk': 'gap', 'math': 'standard'})
        proof = rows[0]['evidence'][0]
        self.assertIn('references', proof['source'])
        self.assertIn('def send', proof['excerpt'])
        self.assertEqual(report['gaps'], 1)

    def test_skill_mention_or_missing_query_result_is_not_evidence(self):
        source = self.write('.claude/skills/acme/SKILL.md', '# acme_sdk\n使用 MCP 查询工具获取接口。\n')
        skill = dict(name='acme', source=str(self.root / source), text=(self.root / source).read_text(encoding='utf-8'))
        proof, notes = skill_evidence({'target': 'acme_sdk'}, [skill], {}, [8])
        self.assertEqual(proof['kind'], 'unconfirmed')
        self.assertIn('真实结果', notes[0])

    def test_arkts_api_lookup_searches_file_names_before_reading_bounded_candidates(self):
        rel = self.write('app/main.ets', "import http from '@ohos.net.http';\n")
        self.write('.claude/skills/sdk/SKILL.md', '# SDK API Lookup\n在本技能的 `api-references/` 目录按模块名查找，再读取接口签名。\n')
        for index in range(30):
            self.write(f'.claude/skills/sdk/api-references/unrelated-{index:02d}.md', 'class Unrelated {}')
        actual = self.write('.claude/skills/sdk/api-references/network/@ohos.net.http.md', '# HTTP\nfunction createHttp(): HttpRequest;\n')
        rows, summary = analyze_dependencies(self.root, [rel], [rel], self.scope, {})
        self.assertFalse(rows[0]['has_gap'])
        self.assertTrue(rows[0]['evidence'][0]['source'].endswith(str(Path(actual))))
        self.assertIn('createHttp', rows[0]['evidence'][0]['excerpt'])
        self.assertEqual(summary['local_documents_read'], 1)

    def test_lookup_instructions_are_not_confused_with_actual_type_definitions(self):
        text = '# @ohos.net.http 查询\n列出代码中用到的 interface / enum 定义摘要。\n'
        source = self.write('.claude/skills/sdk/SKILL.md', text)
        skill = dict(name='sdk', source=str(self.root / source), text=text)
        proof, _ = skill_evidence({'target': '@ohos.net.http'}, [skill], {}, [0])
        self.assertEqual(proof['kind'], 'unconfirmed')

    def test_http_query_must_retrieve_related_interface_content(self):
        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200)
                self.send_header('Content-Type', 'text/plain; charset=utf-8')
                self.end_headers()
                self.wfile.write(b'acme_sdk\ndef send(message: str) -> bool: ...' if self.path == '/api' else b'Welcome to the service')
            def log_message(self, *args):
                pass
        server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        url = f'http://127.0.0.1:{server.server_port}'
        skill = dict(name='acme', source=str(self.root / 'SKILL.md'), text=f'acme_sdk API 查询\n[查询]({url}/api)')
        proof, _ = skill_evidence({'target': 'acme_sdk'}, [skill], {}, [8])
        self.assertEqual(proof['kind'], 'skill_query')
        self.assertIn('send', proof['excerpt'])
        skill['text'] = f'acme_sdk API 查询\n[查询]({url}/welcome)'
        proof, notes = skill_evidence({'target': 'acme_sdk'}, [skill], {}, [8])
        self.assertEqual(proof['kind'], 'unconfirmed')
        self.assertIn('未取得', notes[0])

    def test_query_failure_and_budget_remain_gaps(self):
        skill = dict(name='acme', source=str(self.root / 'SKILL.md'), text='acme_sdk 查询 https://invalid.example/api')
        with patch('core.context_mirror.codegraph_dependencies.fetch_document', side_effect=OSError('offline')) as fetch:
            proof, notes = skill_evidence({'target': 'acme_sdk'}, [skill], {}, [8])
            self.assertEqual(proof['kind'], 'unconfirmed')
            self.assertIn('offline', notes[0])
            proof, notes = skill_evidence({'target': 'acme_sdk'}, [skill], {}, [0])
            self.assertIn('预算', notes[0])
            self.assertEqual(fetch.call_count, 1)

    def test_native_dart_and_go_dependencies_without_deep_symbols(self):
        dart = self.write('app/main.dart', "import 'dart:async';\nimport 'package:acme_sdk/client.dart';\n")
        go = self.write('app/main.go', 'package main\nimport (\n"fmt"\n"example.org/private"\n)\n')
        rows, _ = collect_dependencies(self.root, [dart, go])
        self.assertEqual({row['target'] for row in rows}, {'dart:async', 'package:acme_sdk/client.dart', 'fmt', 'example.org/private'})
        self.assertEqual(standard_interface(next(row for row in rows if row['target'] == 'fmt'))['name'], 'Go 标准库')

    def test_disabled_default_skills_only_use_explicitly_selected_entries(self):
        from models.data_models import AppSettings
        from core.ai_module.ai_config import load_config, save_config
        self.write('skills/acme/SKILL.md', '# acme_sdk API\ndef send(message: str) -> bool: ...\n')
        config = load_config(str(self.root))
        config.default_dirs_disabled = ['skill_path']
        config.skills = []
        save_config(str(self.root), config)
        with patch('config.settings.load_settings', return_value=AppSettings(skill_path=str(self.root / 'skills'))):
            self.assertEqual(available_skills(self.root)[0], [])
            config.skills = ['acme']
            save_config(str(self.root), config)
            self.assertEqual([skill['name'] for skill in available_skills(self.root)[0]], ['acme'])

    def test_call_gap_uses_actual_import_binding_and_api_name(self):
        self.write('app/main.py', '''from acme_sdk import send
import math
def work():
    send('message')
    math.sqrt(4)
    unknown_receiver.send()
def shadow(math):
    math.sqrt(9)
''')
        self.write('.claude/skills/acme/SKILL.md', '# acme_sdk API\ndef send(message: str) -> bool:\n    ...\n')
        database = self.make_store()
        report = enrich_graph(self.root, database, self.scope)
        store = GraphStore(str(database))
        self.assertEqual(report['call_interfaces_covered'], 2)
        gaps = store.diagnostics('call')['rows']
        self.assertEqual(len(gaps), 2)
        covered = [item for item in store.diagnostics('call_resolution')['rows'] if not item['has_gap']]
        self.assertEqual({item['interface_coverage']['expression'] for item in covered}, {'send', 'math.sqrt'})
        with store.connect() as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM edges WHERE type='CALLS'").fetchone()[0], 0)

    def test_recheck_responds_to_skill_evidence_changes_without_reindex(self):
        self.write('app/main.py', 'from acme_sdk import send\ndef work():\n    send("message")\n')
        database = self.make_store()
        enrich_graph(self.root, database, self.scope)
        store = GraphStore(str(database))
        self.assertEqual(store.diagnostics('dependency')['total'], 1)
        self.assertEqual(store.diagnostics('call')['total'], 1)
        self.write('.claude/skills/acme/SKILL.md', '# acme_sdk API\ndef send(message: str) -> bool:\n    ...\n')
        refresh_evidence(self.root, str(database))
        self.assertEqual(store.diagnostics('dependency')['total'], 0)
        self.assertEqual(store.diagnostics('call')['total'], 0)
        self.assertEqual(store.diagnostics('boundary_dependency')['rows'][0]['knowledge_status'], 'skill_document')
        (self.root / '.claude/skills/acme/SKILL.md').unlink()
        refresh_evidence(self.root, str(database))
        self.assertEqual(store.diagnostics('dependency')['total'], 1)
        self.assertEqual(store.diagnostics('call')['total'], 1)

    def test_dependency_ui_filters_gaps_colors_and_global_icons(self):
        from PyQt6.QtWidgets import QApplication, QPushButton
        from ui.widgets.theme import apply_theme, THEMES
        from ui.components.codegraph_browser import CodeGraphBrowser
        from scripts.scripts_verify_codegraph_scope import synchronous
        app = QApplication.instance() or QApplication([])
        self.write('app/main.cpp', '#include <vector>\n#include <private_unknown>\n')
        database = self.make_store()
        enrich_graph(self.root, database, self.scope)
        with patch('ui.components.codegraph_browser.run_cpu', synchronous):
            browser = CodeGraphBrowser(str(self.root))
            self.addCleanup(browser.close)
            browser._load()
            browser._navigation.setCurrentRow(4)
            self.assertEqual(browser._dependency_table.rowCount(), 2)
            self.assertIn('缺口 1', browser._dependency_summary.text())
            self.assertTrue(all(not button.icon().isNull() and not button.styleSheet() for button in browser.findChildren(QPushButton)))
            browser._dependency_filter.setCurrentIndex(browser._dependency_filter.findData('gap'))
            self.assertEqual(browser._dependency_table.rowCount(), 1)
            self.assertEqual(browser._dependency_table.item(0, 0).text(), 'private_unknown')
            self.assertIn('尚无', browser._dependency_detail.toPlainText())
            apply_theme(app, 'dark')
            self.assertEqual(browser._dependency_table.item(0, 0).foreground().color().name(), THEMES['dark'].badge_err_text)
            browser.set_project(str(self.root / 'another'))
            self.assertEqual(browser._dependency_table.rowCount(), 0)
            self.assertEqual(browser._dependency_detail.toPlainText(), '')
            apply_theme(app, 'light')


if __name__ == '__main__':
    unittest.main()
