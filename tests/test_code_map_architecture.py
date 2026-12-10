"""AI architectural boundaries, evidence-backed flows, and region cache reuse."""
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

from core.code_map.architecture import (accept_architecture, accept_region, architecture_prompt,
    inventory, prepare_region, region_path, region_prompt)
from core.code_map.model import CodeMap
from core.code_map.service import cache_path, load_map


def architecture_fixture(root):
    app, model = str(root / 'app.py'), str(root / 'core/model.py')
    def proof(file, reason):
        return [dict(file=file, line=1, reason=reason)]
    def node(key, label, parent, kind, paths, file):
        return dict(id=key, label=label, parent=parent, kind=kind, paths=paths,
                    detail=label + '的职责与输入输出边界', confidence='inferred', evidence=proof(file, '定义了此职责的入口'))
    value = dict(summary='用户输入经 UI 转为请求，核心模块处理后返回结果。', nodes=[
        node('application', '应用层', 'project', 'layer', [], app),
        node('ui', 'UI 与输入适配', 'application', 'module', [app], app),
        node('domain', '核心业务层', 'project', 'layer', [], model),
        node('business', '业务处理', 'domain', 'module', [str(root/'core')], model),
        node('libraries', '三方依赖与 SDK', 'project', 'layer', [], str(root/'package.json')),
        node('sdk', '外部 SDK', 'libraries', 'sdk', [], str(root/'package.json'))], edges=[
        dict(src='ui', dst='business', kind='数据流', label='请求 DTO → 业务输入',
             detail='UI 收集输入，构造请求对象并交给业务处理函数；同步返回结果。', confidence='inferred',
             evidence=proof(app, '输入适配调用处理函数') + proof(model, '处理请求并返回结果'))])
    return value


class ArchitectureTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        (self.root/'core').mkdir()
        (self.root/'app.py').write_text('from core.model import handle\nclass View:\n    def send(self): return handle(1)\n', encoding='utf-8')
        (self.root/'core/model.py').write_text('def handle(request):\n    return request + 1\n', encoding='utf-8')
        (self.root/'package.json').write_text('{"dependencies":{"example-sdk":"1.0"}}', encoding='utf-8')
        scoped = patch('core.code_map.architecture.code_roots', return_value=[self.root])
        scoped.start()
        self.addCleanup(scoped.stop)
        self.context = inventory(self.root)
        self.value = architecture_fixture(self.root)
        self.snapshot = accept_architecture(self.context, json.dumps(self.value))

    def facts(self):
        file = str(self.root/'app.py')
        return dict(nodes=[
            dict(id='file:'+file, label='app.py', kind='file', parent='project', file=file, line=1),
            dict(id='view', label='View', kind='class', parent='file:'+file, file=file, line=2),
            dict(id='send', label='send', kind='method', parent='view', file=file, line=3)],
            edges=[dict(src='send', dst='view', kind='引用', count=1)], coverage=[], diagnostics=[])

    def detail(self, prepared):
        return json.dumps(dict(summary='此区域从界面事件产生请求并返回处理结果。', groups=[],
            annotations=[dict(id=prepared['nodes'][0]['id'], detail='收集输入并提交请求。', confidence='inferred',
                              evidence=[dict(file=str(self.root/'app.py'), line=3, reason='send 调用处理函数')])], edges=[]))

    def test_architecture_has_layers_boundaries_external_dependencies_and_separate_data_roads(self):
        graph = CodeMap(self.snapshot)
        visible = graph.project()
        self.assertEqual({node['id'] for node in visible['nodes']},
                         {'application','ui','domain','business','libraries','sdk'})
        self.assertEqual(graph.nodes['ui']['source_files'], [str(self.root/'app.py')])
        self.assertFalse(graph.nodes['sdk']['expandable'])
        self.assertEqual(visible['edges'][0]['kind'], '数据流')
        self.assertIn('DTO', visible['edges'][0]['label'])
        self.assertEqual(len(visible['edges'][0]['evidence']), 2)
        self.assertEqual(cache_path(self.root).parent, self.root/'.worknode/map')
        self.assertIn('不能将 imports', architecture_prompt(self.context))

    def test_region_is_analyzed_only_on_demand_then_loaded_from_cache_without_ai_or_lsp(self):
        graph = CodeMap(self.snapshot)
        with patch('core.code_map.architecture.analyze_files', return_value=self.facts()) as analyze:
            prepared = prepare_region(graph.snapshot, graph.nodes['ui'], threading.Event())
        self.assertEqual(set(analyze.call_args.args[1]), {str(self.root/'app.py')})
        self.assertTrue(Path(prepared['catalog_path']).is_file())
        region = accept_region(graph.snapshot, graph.nodes['ui'], prepared, self.detail(prepared))
        graph.merge(region)
        self.assertIn('file:'+str(self.root/'app.py'), {node['id'] for node in graph.project()['nodes']})
        self.assertNotIn('view', {node['id'] for node in graph.project()['nodes']})
        with patch('core.code_map.architecture.analyze_files') as analyze:
            cached = prepare_region(self.snapshot, graph.nodes['ui'], threading.Event())
        analyze.assert_not_called()
        self.assertTrue(cached['cached'])
        self.assertEqual(cached['region'], region)
        self.assertTrue(region_path(self.snapshot, 'ui').is_file())
        self.assertEqual(region['edges'][0]['kind'], '引用')
        response = json.loads(self.detail(prepared))
        response['edges'] = [dict(src='send', dst='business', kind='数据流', label='请求值',
            detail='send 将请求交给核心模块，数据流出本区域。', confidence='inferred',
            evidence=[dict(file=str(self.root/'app.py'), line=3, reason='调用核心处理函数')])]
        crossing = accept_region(graph.snapshot, graph.nodes['ui'], prepared, json.dumps(response))
        self.assertEqual(crossing['edges'][-1]['dst'], 'business')
        # A finer grain reuses its ancestor's facts and reads a real, existing catalog.
        file = graph.nodes['file:'+str(self.root/'app.py')]
        with patch('core.code_map.architecture.analyze_files') as analyze:
            finer = prepare_region(graph.snapshot, file, threading.Event())
        analyze.assert_not_called()
        self.assertEqual({node['id'] for node in finer['nodes']}, {'view','send'})
        self.assertTrue(Path(finer['facts_path']).is_file())
        self.assertIn(finer['catalog_path'], region_prompt(self.snapshot, file, finer))

    def test_cache_is_invalidated_by_source_changes_and_manifests_invalidate_architecture(self):
        self.assertFalse(load_map(self.root)['stale'])
        (self.root/'package.json').write_text('{"dependencies":{}}', encoding='utf-8')
        self.assertTrue(load_map(self.root)['stale'])
        (self.root/'package.json').write_text('{"dependencies":{"example-sdk":"1.0"}}', encoding='utf-8')
        graph = CodeMap(self.snapshot)
        with patch('core.code_map.architecture.analyze_files', return_value=self.facts()):
            prepared = prepare_region(self.snapshot, graph.nodes['ui'], threading.Event())
        accept_region(self.snapshot, graph.nodes['ui'], prepared, self.detail(prepared))
        (self.root/'app.py').write_text('# changed\nclass View: pass\n', encoding='utf-8')
        with patch('core.code_map.architecture.analyze_files', return_value=self.facts()) as analyze:
            self.assertFalse(prepare_region(self.snapshot, graph.nodes['ui'], threading.Event())['cached'])
        analyze.assert_called_once()
        self.assertTrue(load_map(self.root)['stale'])
        with self.assertRaisesRegex(ValueError, '变化'):
            accept_region(self.snapshot, graph.nodes['ui'], prepared, self.detail(prepared))

    def test_invalid_evidence_cycles_and_unclassified_code_are_explicit(self):
        invalid = json.loads(json.dumps(self.value))
        invalid['edges'][0]['evidence'][0]['line'] = 10000
        with self.assertRaisesRegex(ValueError, '行号'):
            accept_architecture(self.context, json.dumps(invalid))
        invalid = json.loads(json.dumps(self.value))
        invalid['nodes'][1]['parent'] = 'ui'
        with self.assertRaisesRegex(ValueError, '环'):
            accept_architecture(self.context, json.dumps(invalid))
        invalid = json.loads(json.dumps(self.value))
        invalid['nodes'][1]['paths'] = []
        result = accept_architecture(self.context, json.dumps(invalid))
        unknown = next(node for node in result['nodes'] if node['label'] == '待归类代码')
        self.assertEqual(unknown['confidence'], 'unknown')
        self.assertIn(str(self.root/'app.py'), unknown['source_files'])

    def test_build_manifests_can_define_delivery_and_dependency_boundaries(self):
        manifest = self.root/'BUILD.gn'
        manifest.write_text('shared_library("sample") {\n  sources = [ "app.py" ]\n}\n', encoding='utf-8')
        context = inventory(self.root)
        self.assertIn(str(manifest), context['manifests'])
        self.assertNotIn(str(manifest), context['inventory'])
        value = json.loads(json.dumps(self.value))
        value['nodes'][0]['paths'].append(str(manifest))
        sdk = next(node for node in value['nodes'] if node['id'] == 'sdk')
        sdk['paths'] = [str(self.root/'package.json')]
        sdk['evidence'] = [dict(file=str(manifest), line=1, reason='定义原生库交付。')]
        snapshot = accept_architecture(context, json.dumps(value))
        self.assertEqual(snapshot['files'], len(self.context['inventory']))
        self.assertEqual(next(node for node in snapshot['nodes'] if node['id'] == 'sdk')['source_files'], [])
        saved = cache_path(self.root).read_bytes()
        value['nodes'][0]['paths'].append(str(self.root/'.env'))
        with self.assertRaisesRegex(ValueError, '模块路径'):
            accept_architecture(context, json.dumps(value))
        self.assertEqual(cache_path(self.root).read_bytes(), saved)

    def test_changed_sources_are_reported_before_stale_evidence_and_keep_the_old_map(self):
        saved = cache_path(self.root).read_bytes()
        invalid = json.loads(json.dumps(self.value))
        invalid['nodes'][0]['evidence'][0]['line'] = 10000
        (self.root/'app.py').write_text('# changed\n', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, '已改变'):
            accept_architecture(self.context, json.dumps(invalid))
        self.assertEqual(cache_path(self.root).read_bytes(), saved)

    def test_ai_cannot_invent_symbols_or_replace_lsp_boundaries(self):
        graph = CodeMap(self.snapshot)
        with patch('core.code_map.architecture.analyze_files', return_value=self.facts()):
            prepared = prepare_region(self.snapshot, graph.nodes['ui'], threading.Event())
        invalid = json.loads(self.detail(prepared))
        invalid['annotations'][0]['id'] = 'made-up-class'
        with self.assertRaisesRegex(ValueError, '未发现'):
            accept_region(self.snapshot, graph.nodes['ui'], prepared, json.dumps(invalid))
        region = accept_region(self.snapshot, graph.nodes['ui'], prepared, self.detail(prepared))
        self.assertEqual(next(node for node in region['nodes'] if node['id']=='send')['parent'], 'view')


if __name__ == '__main__':
    unittest.main()
