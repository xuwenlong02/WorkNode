"""Real LSP + browser/Qt checks; AI responses are explicitly named protocol fixtures."""
import argparse
import base64
import json
import os
from pathlib import Path
import subprocess
import sys
import threading

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core.code_map.architecture import accept_architecture, accept_region, inventory, prepare_region
from core.code_map.model import CodeMap
from tests.test_code_map_architecture import architecture_fixture


def prepare(artifacts):
    project = artifacts/'ai-protocol-fixture'
    (project/'core').mkdir(parents=True, exist_ok=True)
    (project/'app.py').write_text('from core.model import handle\nclass View:\n    def send(self): return handle(1)\n', encoding='utf-8')
    (project/'core/model.py').write_text('def handle(request):\n    return request + 1\n', encoding='utf-8')
    (project/'package.json').write_text('{"dependencies":{"example-sdk":"1.0"}}', encoding='utf-8')
    context = inventory(project)
    snapshot = accept_architecture(context, json.dumps(architecture_fixture(project)))
    graph = CodeMap(snapshot)
    fixtures = dict(overview=graph.project(), views={}, ids={})
    for key, target, label in [('ui','file','app.py'), (None,'class','View'), (None,'method','send')]:
        if key is None:
            key = fixtures['ids']['file' if target=='class' else 'class']
        node = graph.nodes[key]
        prepared = prepare_region(graph.snapshot, node, threading.Event(), print)
        assert not prepared['cached']
        selected = next(item for item in prepared['nodes'] if item['label']==label)
        fixtures['ids'][target] = selected['id']
        proof = [dict(file=str(project/'app.py'), line=3, reason='send 将输入交给业务处理函数。')]
        response = dict(summary='UI 适配请求并交给业务处理，结果返回调用方（AI 协议夹具）。', groups=[],
            annotations=[dict(id=selected['id'], detail='请求适配与处理入口。', confidence='inferred', evidence=proof)],
            edges=[dict(src=selected['id'], dst='business', kind='数据流', label='请求参数 / 处理结果',
                        detail='此方向与文案用于验证 AI 数据流协议，不代表真实模型理解质量。', confidence='inferred', evidence=proof)])
        region = accept_region(graph.snapshot, node, prepared, json.dumps(response))
        graph.merge(region)
        fixtures['views'][key] = graph.project(key)
    for index, view in enumerate([fixtures['overview'],*fixtures['views'].values()]):
        view.update(revision=str(index), roads='flow', loading='', errors={}, busy=False)
    path = artifacts/'browser-fixtures-v3.json'
    path.write_text(json.dumps(fixtures, ensure_ascii=False), encoding='utf-8')
    return project, fixtures, path


def native(project, fixtures, artifacts):
    os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
    os.environ.setdefault('QTWEBENGINE_CHROMIUM_FLAGS', '--disable-gpu --disable-gpu-compositing --no-sandbox')
    from PyQt6.QtCore import QCoreApplication, Qt, QTimer
    QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
    from PyQt6.QtWidgets import QApplication
    from PyQt6.QtGui import QFont, QFontDatabase
    from ui.widgets.theme import apply_theme
    from ui.work_products.code_map_page import CodeMapPage
    app = QApplication(['verify-fixed-code-map'])
    font = Path('C:/Windows/Fonts/msyh.ttc')
    if font.is_file(): QFontDatabase.addApplicationFont(str(font))
    app.setFont(QFont('Microsoft YaHei',10))
    apply_theme(app,'light',persist=False)
    page = CodeMapPage()
    page.resize(1580,980)
    page.set_project(str(project))
    page.show()
    state = dict(step=0, ok=False, ticks=0)
    def poll():
        state['ticks'] += 1
        if state['ticks'] > 100:
            print('FAILED: native map timed out: '+page.status.text())
            app.quit(); return
        def checked(count):
            if page._busy or not count:
                return
            if state['step']==0:
                print('Native: overview ready', flush=True)
                state['step']=1
                QTimer.singleShot(300, overview)
            elif state['step']==1 and 'ui' in page._map.loaded_regions:
                print('Native: module cache loaded', flush=True)
                state['step']=2;page._expand(fixtures['ids']['file'])
            elif state['step']==2 and fixtures['ids']['file'] in page._map.loaded_regions:
                print('Native: file cache loaded', flush=True)
                state['step']=3;page._expand(fixtures['ids']['class'])
                page.canvas.focus(fixtures['ids']['class'])
            elif state['step']==3 and fixtures['ids']['class'] in page._map.loaded_regions:
                print('Native: class cache loaded', flush=True)
                state['step']=4
                page.canvas.focus(fixtures['ids']['class'])
                QTimer.singleShot(700, finish)
        page.canvas.web.page().runJavaScript('window.worknodeMap ? window.worknodeMap.graph.nodes().length : 0',checked)
    def overview():
        def saved(data):
            (artifacts/'code-map-native-overview.png').write_bytes(base64.b64decode(data.split(',',1)[1]))
            page._expand('ui')
        page.canvas.web.page().runJavaScript('window.worknodeMap.graph.png({bg:"#f8fafc",scale:1})',saved)
    def finish():
        def checked(value):
            print('Native viewport: '+str(value), flush=True)
            if not value or not value['visible'] or '方法' not in value['grain']:
                timer.stop();page.close();app.quit();return
            assert not page._region_errors, page._region_errors
            def saved(data):
                (artifacts/'code-map-native-methods.png').write_bytes(base64.b64decode(data.split(',',1)[1]))
                state['ok']=True;timer.stop();page.close();app.quit()
            page.canvas.web.page().runJavaScript('window.worknodeMap.graph.png({bg:"#f8fafc",scale:1})',saved)
        page.canvas.web.page().runJavaScript('({visible:window.worknodeMap.graph.getElementById('
            +json.dumps(fixtures['ids']['method'])+').visible(),grain:document.getElementById("grain").textContent})',checked)
    timer=QTimer();timer.timeout.connect(poll);timer.start(200)
    QTimer.singleShot(25000, lambda: (print('Native deadline: '+str(state)+' '+page.status.text(),flush=True), app.quit()))
    app.exec()
    from utils.qt_shutdown import dispose_windows
    dispose_windows(app)
    if not state['ok']: raise SystemExit(1)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--playwright', default=str(ROOT/'.worknode/validation/products-map/browser/node_modules/playwright'))
    parser.add_argument('--browser', default='C:/Program Files/Google/Chrome/Application/chrome.exe')
    args=parser.parse_args()
    artifacts=ROOT/'.worknode/validation/products-map'
    artifacts.mkdir(parents=True,exist_ok=True)
    project, fixtures, path=prepare(artifacts)
    subprocess.run(['node',str(ROOT/'tests/code_map_browser.cjs'),args.playwright,str(path),args.browser,
                    str(artifacts/'fixed-map')],check=True)
    native(project,fixtures,artifacts)
    print('OK: real scoped LSP, fixed-coordinate browser map, native Qt cache replay. AI responses are protocol fixtures, not a live AI-quality evaluation.')
