"""Authoritative LSP facts, hierarchy projection, configured scope and cache freshness."""
import json
import tempfile
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from core.code_map.languages import coverage_rows
from core.code_map.model import CodeMap, add_file
from core.code_map.service import (
    _run,
    add_arkts,
    cache_path,
    code_roots,
    discover,
    fingerprint,
    load_map,
)
from core.code_map.worker import analyze


def sample():
    return {'nodes': [{'id': 'project','label': 'app','kind': 'project'},
        {'id': 'core','label': 'core','kind': 'directory','parent': 'project'},
        {'id': 'ui','label': 'ui','kind': 'directory','parent': 'project'},
        {'id': 'model.py','label': 'model.py','kind': 'file','parent': 'core'},
        {'id': 'class','label': 'Model','kind': 'class','parent': 'model.py'},
        {'id': 'method','label': 'calculate','kind': 'method','parent': 'class'},
        {'id': 'view.py','label': 'view.py','kind': 'file','parent': 'ui'},
        {'id': 'render','label': 'render','kind': 'function','parent': 'view.py'}],
        'edges': [{'src': 'render','dst': 'method','kind': '引用','count': 3}]}


class CodeMapTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.root = Path(self.folder.name)

    def test_zoom_reveals_detail_without_removing_other_architectural_regions(self):
        graph = CodeMap(sample())
        overview = graph.project()
        self.assertEqual({node['id'] for node in overview['nodes']},{'ui','core'})
        self.assertEqual([(edge['source'],edge['target'],edge['count']) for edge in overview['edges']],[('ui','core',3)])
        for focus, detail in [('core','model.py'),('model.py','class'),('class','method')]:
            previous = {node['id'] for node in graph.project()['nodes']}
            graph.expanded.add(focus)
            projection = graph.project(focus)
            visible = {node['id'] for node in projection['nodes']}
            self.assertTrue(previous <= visible)
            self.assertIn(detail, visible)
        self.assertEqual(graph.ancestors('method'),['project','core','model.py','class','method'])
        self.assertEqual(graph.search('calculate')[0]['id'],'method')

    def test_wide_regions_keep_all_nodes_without_replacing_them_with_pages(self):
        snapshot = {'nodes': [{'id': 'project','label': 'project','kind': 'project'}]+
            [{'id': str(i),'label': f'file{i:03}','kind': 'file','parent': 'project'} for i in range(205)],'edges': []}
        graph = CodeMap(snapshot)
        projection = graph.project()
        self.assertEqual(len(projection['nodes']),205)

    def test_overview_keeps_root_instead_of_promoting_a_directory_to_architecture(self):
        data = sample()
        data['nodes'].append({'id':'src','label':'src','kind':'directory','parent':'project'})
        for node in data['nodes']:
            if node['id'] in ('ui','core'):
                node['parent'] = 'src'
        self.assertEqual(CodeMap(data).overview(),'project')

    def test_scope_uses_project_settings_and_external_directories_without_legacy_graph(self):
        (self.root/'app').mkdir()
        (self.root/'other').mkdir()
        (self.root/'app/a.py').write_text('class A: pass',encoding='utf-8')
        (self.root/'other/b.py').write_text('class B: pass',encoding='utf-8')
        external = self.root.parent/(self.root.name+'-external')
        external.mkdir()
        self.addCleanup(lambda:external.rmdir())
        cfg = SimpleNamespace(project_context={'code_roots': ['app',str(external)]})
        with patch('core.ai_module.ai_config.load_config',return_value=cfg):
            roots = code_roots(self.root)
        files,_ = discover(self.root,roots)
        self.assertEqual(set(files),{str(self.root/'app/a.py')})
        nodes = {}
        key = add_file(nodes,external/'a.py',self.root,roots)
        self.assertEqual(nodes[key]['file'],str(external/'a.py'))

    def test_ignored_directories_unsupported_swift_and_cache_invalidation(self):
        (self.root/'app').mkdir()
        (self.root/'node_modules').mkdir()
        (self.root/'app/a.py').write_text('def first(): pass',encoding='utf-8')
        (self.root/'app/view.swift').write_text('struct Page {}',encoding='utf-8')
        (self.root/'node_modules/skip.js').write_text('ignored',encoding='utf-8')
        files,unsupported = discover(self.root,[self.root])
        self.assertEqual(len(files),1)
        self.assertEqual(unsupported,[str(self.root/'app/view.swift')])
        from core.code_map.architecture import inventory
        with patch('core.code_map.service.code_roots', return_value=[self.root]):
            with patch('core.code_map.architecture.code_roots', return_value=[self.root]):
                signature = inventory(self.root)['fingerprint']
        snapshot = dict(sample(),version=3,fingerprint=signature,unsupported=unsupported)
        target = cache_path(self.root)
        target.parent.mkdir(parents=True)
        target.write_text(json.dumps(snapshot),encoding='utf-8')
        with patch('core.code_map.service.code_roots',return_value=[self.root]):
            self.assertFalse(load_map(self.root)['stale'])
            (self.root/'app/a.py').write_text('def other(): pass',encoding='utf-8')
            self.assertTrue(load_map(self.root)['stale'])

    def test_cancel_terminates_analysis_process(self):
        import sys
        cancel = threading.Event()
        timer = threading.Timer(.2,cancel.set)
        timer.start()
        self.addCleanup(timer.cancel)
        with self.assertRaisesRegex(ValueError,'停止'):
            _run([sys.executable,'-c','import time; time.sleep(30)'],self.root,cancel,5)

    def test_adapter_uses_server_ranges_and_references_without_matching_bare_names(self):
        paths = [self.root/'model.py',self.root/'app.py']
        for path in paths:
            path.write_text('class Same: pass\n',encoding='utf-8')
        def range_(start,end):
            return {'start': {'line': start,'character': 0},'end': {'line': end,'character': 0}}
        class Server:
            def start_server(self): return self
            def __enter__(self): return self
            def __exit__(self,*args): pass
            def request_document_symbols(self,file):
                return [{'name': 'Same','kind': 5,'range': range_(0,5),'selectionRange': range_(0,1)},
                        {'name': 'run','kind': 6,'range': range_(1,4),'selectionRange': range_(1,2)}],None
            def request_references(self,file,line,column):
                return [{'absolutePath': str(paths[1]),'range': range_(2,3)}] if file=='model.py' and line==0 else []
        with patch('core.code_map.worker.create_server',return_value=Server()):
            result = analyze({'project': str(self.root),'roots': [str(self.root)],'files': {str(path):{'workspace': str(self.root),'language': 'python'} for path in paths},'unsupported': []})
        self.assertEqual(result['symbols'],4)
        self.assertEqual(len(result['edges']),1)
        edge = result['edges'][0]
        self.assertIn('app.py:1:0:run',edge['src'])
        self.assertIn('model.py:0:0:Same',edge['dst'])

    def test_mixed_languages_and_arkts_are_detected_in_the_same_project(self):
        for name in ('model.py','main.cpp','main.c','View.ets','component.tsx','server.mjs','App.java','App.cs','app.go','lib.rs'):
            (self.root/name).write_text('',encoding='utf-8')
        files,unsupported = discover(self.root,[self.root])
        self.assertEqual(len(files),10)
        self.assertEqual({info['language'] for info in files.values()},
                         {'python','cpp','arkts','typescript','java','csharp','go','rust'})
        self.assertEqual(unsupported,[])

    def test_language_coverage_aggregates_roots_and_preserves_failures(self):
        rows = coverage_rows({'coverage': [
            {'language': 'python','files': 3,'indexed_files': 3,'symbols': 8,'status': 'indexed'},
            {'language': 'python','files': 2,'indexed_files': 1,'symbols': 2,'failed_queries': 1,'status': 'partial'},
            {'language': 'java','files': 4,'indexed_files': 0,'symbols': 0,'status': 'failed','error': '需要 JDK'}],
            'unsupported': ['page.swift']})
        rows = {row['language']:row for row in rows}
        self.assertEqual((rows['python']['files'],rows['python']['symbols'],rows['python']['status']),(5,10,'有缺口'))
        self.assertEqual(rows['java']['status'],'服务失败')
        self.assertIn('需要 JDK',rows['java']['messages'])
        self.assertEqual(rows['unsupported:.swift']['status'],'未支持')

    def test_multiple_roots_and_one_failed_language_do_not_overwrite_other_results(self):
        first,second = self.root/'one',self.root/'two'
        first.mkdir()
        second.mkdir()
        files = {}
        for root in (first,second):
            file = root/'same.py'
            file.write_text('def same(): pass',encoding='utf-8')
            files[str(file)] = {'workspace': str(root),'language': 'python'}
        java = self.root/'Main.java'
        java.write_text('class Main {}',encoding='utf-8')
        files[str(java)] = {'workspace': str(self.root),'language': 'java'}
        class Server:
            def start_server(self): return self
            def __enter__(self): return self
            def __exit__(self,*args): pass
            def request_document_symbols(self,file):
                return [{'name': 'same','kind': 12,'range': {'start': {'line': 0,'character': 0},'end': {'line': 1,'character': 0}}}],None
            def request_references(self,*args): return []
        def create(workspace,language):
            if language=='java':
                raise ValueError('JDK 不可用')
            return Server()
        with patch('core.code_map.worker.create_server',side_effect=create):
            result = analyze({'project': str(self.root),'roots': [str(self.root)],'files': files,'unsupported': []})
        self.assertEqual(result['languages']['python'],2)
        self.assertEqual(result['symbols'],2)
        rows = {row['language']:row for row in coverage_rows(result)}
        self.assertEqual((rows['python']['files'],rows['python']['status']),(2,'已分析'))
        self.assertEqual(rows['java']['status'],'服务失败')

    def test_missing_arkts_runtime_retains_other_languages(self):
        value = dict(sample(),coverage=[],diagnostics=[],symbols=3,languages={'python':3})
        file = str(self.root/'Page.ets')
        with patch('core.code_map.service.ensure_ark_runtime',side_effect=ValueError('需要 Node.js')):
            add_arkts(value,{file:{'workspace': str(self.root),'language': 'arkts'}},str(self.root),threading.Event(),lambda message:None)
        self.assertEqual(value['symbols'],3)
        self.assertEqual(value['languages'],{'python':3})
        self.assertEqual(value['coverage'][0]['status'],'failed')
        self.assertIn('需要 Node.js',value['diagnostics'][0])


if __name__=='__main__':
    unittest.main()
