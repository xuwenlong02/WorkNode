"""Native Qt/Monaco and ONLYOFFICE API-bridge check; Office service is a named fixture."""
import json
import os
from pathlib import Path
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
os.environ.setdefault('QTWEBENGINE_CHROMIUM_FLAGS', '--disable-gpu --disable-gpu-compositing --no-sandbox')
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PyQt6.QtCore import QCoreApplication, QObject, Qt, QTimer, pyqtSignal
QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
from PyQt6.QtWidgets import QApplication, QPushButton
from PyQt6.QtGui import QFont, QFontDatabase
from docx import Document
from io import BytesIO
import jwt
import requests

from core.documents.file_templates import inspect_template
from core.documents.template_outputs import default_output_dir
from core.file_editors.registry import EditorRegistry
from ui.file_editors.host import FileEditorHost
from ui.file_editors.manager import EditorPluginManager
from ui.work_products.template_page import TemplateFilesPage
from ui.theme import apply_theme

ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = ROOT / '.worknode/validation/template-editors'
ARTIFACTS.mkdir(parents=True, exist_ok=True)
PROJECT = ARTIFACTS / 'project'
default_output_dir(PROJECT).mkdir(parents=True, exist_ok=True)
SECRET = 'native-test-fixture-' + 'x' * 32
document = Document()
document.add_paragraph('office-edited')
stream = BytesIO()
document.save(stream)
EDITED_OFFICE = stream.getvalue()


class FixtureHandler(BaseHTTPRequestHandler):
    def log_message(self, *_args): pass
    def do_GET(self):
        if self.path == '/healthcheck':
            data, content_type = b'true', 'text/plain'
        elif self.path.endswith('/api.js'):
            data = b'''window.DocsAPI={DocEditor:function(id,config){this.config=config;
document.getElementById(id).innerHTML='<h2>ONLYOFFICE API test fixture (not the Office engine)</h2>';
this.markChanged=()=>config.events.onDocumentStateChange({data:true});
this.markSynced=()=>config.events.onDocumentStateChange({data:false});
setTimeout(()=>config.events.onDocumentReady({}),20);}};'''
            content_type = 'application/javascript'
        else:
            data, content_type = EDITED_OFFICE, 'application/octet-stream'
        self.send_response(200)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        signed = jwt.decode(body['token'], SECRET, algorithms=['HS256'])
        assert signed['c'] == 'forcesave' and signed['key'] == body['key']
        value = dict(key=body['key'], status=6, url=SERVER_URL + '/edited.docx')
        token = jwt.encode({'payload': value}, SECRET, algorithm='HS256')
        response = requests.post(page.editor.current_editor.session.config()['editorConfig']['callbackUrl'],
            json=value, headers={'Authorization': 'Bearer ' + token}, timeout=5)
        assert response.json() == {'error': 0}
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'{"error":0}')


class Runner(QObject):
    state_changed = pyqtSignal(bool)
    is_running = False
    cancelled = False
    def run(self, **request): self.request = request; return True
    def owns_output(self, _output): return False
    def stop(self): self.cancelled = True


app = QApplication(['template-editor-validation'])
font = Path('C:/Windows/Fonts/msyh.ttc')
if font.is_file():
    QFontDatabase.addApplicationFont(str(font))
app.setFont(QFont('Microsoft YaHei', 10))
apply_theme(app, 'light', persist=False)
registry = EditorRegistry(ARTIFACTS / 'installed', ROOT / 'externals/plugins/file-editors')
if (registry.root / 'onlyoffice').exists():
    registry.remove('onlyoffice')
runner = Runner()
page = TemplateFilesPage(ai_runner=runner, editor_factory=lambda: FileEditorHost(registry=registry))
page.resize(1480, 920)
page.set_project(str(PROJECT))
source = PROJECT / 'report-template.md'
source.write_text('# 项目进展报告\n\n请填写项目进展。\n', encoding='utf-8')
page._loaded(inspect_template(source))
page.instructions.setPlainText('根据当前项目资料生成本周进展报告，保留标题；没有依据的数据标为待补充。')
output = default_output_dir(PROJECT) / 'report.md'
output.write_text('# 本周进展报告\n\n## 已完成\n\n- 新增文件编辑器插件机制。\n- 模板页采用左右布局。\n', encoding='utf-8')
page.refresh_files(keep=str(output))
page.show()
server = ThreadingHTTPServer(('127.0.0.1', 0), FixtureHandler)
SERVER_URL = f'http://127.0.0.1:{server.server_port}'
thread = threading.Thread(target=server.serve_forever, kwargs={'poll_interval': 0.1}, daemon=True)
thread.start()
exit_code = 1


def finish(success, error=''):
    global exit_code
    if error:
        print(error, flush=True)
    exit_code = 0 if success else 1
    page.editor.dispose()
    if page.ai_assistant._ai_window:
        page.ai_assistant._ai_window.close()
    page.close()
    app.quit()


def guarded(function):
    def run():
        try:
            function()
        except Exception:
            import traceback
            finish(False, traceback.format_exc())
    return run


def until(predicate, done, attempt=0):
    if predicate():
        done()
    elif attempt < 90:
        QTimer.singleShot(150, guarded(lambda: until(predicate, done, attempt + 1)))
    else:
        finish(False, 'Native verification timed out: ' + done.__name__)


def check_monaco():
    editor = page.editor.current_editor
    if not editor.editor._monaco.bridge_initialized:
        QTimer.singleShot(150, guarded(check_monaco))
        return
    def loaded(ready):
        if ready:
            QTimer.singleShot(200, guarded(lambda: edit_monaco(editor)))
        else:
            QTimer.singleShot(150, guarded(check_monaco))
    editor.editor._monaco.page().runJavaScript('!!(window.qtmonaco && window.qtmonaco.editor)', loaded)


def edit_monaco(editor):
    editor.editor._monaco.page().runJavaScript("window.qtmonaco.editor.setValue('# Saved in Monaco\\n')")
    until(lambda: editor.modified, save_monaco)


def save_monaco():
    assert page.editor.save()
    assert output.read_text(encoding='utf-8') == '# Saved in Monaco\n'
    page.editor.open_file(str(source), read_only=True)
    page.editor.open_file(str(output))
    assert page.editor.tab_widget.count() >= 2
    assert not page.editor.findChildren(QPushButton)
    page.grab().save(str(ARTIFACTS / 'template-monaco.png'))
    page.left_tabs.setCurrentIndex(1)
    app.processEvents()
    page.grab().save(str(ARTIFACTS / 'template-generation-settings.png'))
    page.left_tabs.setCurrentIndex(0)
    app.processEvents()
    menu = page.editor._tab_menu.build_menu(page.editor.tab_widget.currentIndex())
    menu.popup(page.editor.tab_widget.mapToGlobal(page.editor.tab_widget.rect().topLeft()))
    app.processEvents()
    menu.grab().save(str(ARTIFACTS / 'file-tab-menu.png'))
    menu.close()
    menu.deleteLater()
    manager = EditorPluginManager(registry, page)
    manager.show()
    app.processEvents()
    manager.grab().save(str(ARTIFACTS / 'editor-plugin-manager.png'))
    manager.detail_tabs.setCurrentIndex(2)
    manager.grab().save(str(ARTIFACTS / 'editor-plugin-effects.png'))
    manager.close()
    manager.deleteLater()
    with patch('ui.components.ai_model_catalog.AIModelCatalog.refresh'):
        page.generate()
    window = page.ai_assistant._ai_window
    assert window is not None
    window.grab().save(str(ARTIFACTS / 'original-ai-assistant.png'))
    page.ai_assistant._on_execute_requested('保留标题')
    assert '根据当前项目资料' in runner.request['prompt']
    assert runner.request['readonly_task']
    window._on_close()
    item = registry.install(ROOT / 'externals/plugins/file-editors/onlyoffice')
    (item['directory'] / 'settings.json').write_text(json.dumps(dict(server_url=SERVER_URL, secret=SECRET,
        public_url='http://127.0.0.1:{port}', listen_host='127.0.0.1')), encoding='utf-8')
    office = default_output_dir(PROJECT) / 'report.docx'
    document = Document()
    document.add_paragraph('original')
    document.save(office)
    page.refresh_files(keep=str(office))
    until(lambda: '已就绪' in page.editor.current_editor.status.text(), office_ready)


def office_ready():
    page.editor.current_editor.web.page().runJavaScript('window.officeEditor.markChanged();window.officeEditor.markSynced();')
    until(lambda: page.editor.current_editor.modified, office_save)


def office_save():
    page.editor.save()
    until(lambda: not page.editor.current_editor.modified, office_saved)


def office_saved():
    office = Path(page.editor.current_path)
    assert Document(office).paragraphs[0].text == 'office-edited'
    assert page.editor.before_plugin_change('onlyoffice')
    registry.enable('onlyoffice', False)
    page.editor._plugins_changed()
    assert page.editor.current_editor is None
    registry.remove('onlyoffice')
    page.editor._plugins_changed()
    page.tabs.setCurrentWidget(page.editor)
    page.grab().save(str(ARTIFACTS / 'plugin-removed.png'))
    page.refresh_files(keep=str(output))
    assert page.editor.current_editor is not None
    print('OK: native multi-tab layout, shared tab menu, plugin manager details, real Monaco save, unchanged AI composer, signed Office API fixture, disable/remove and text fallback.', flush=True)
    finish(True)


QTimer.singleShot(300, guarded(check_monaco))
QTimer.singleShot(30000, lambda: finish(False, 'Validation exceeded 30 seconds.'))
app.exec()
server.shutdown()
server.server_close()
thread.join(1)
from utils.qt_shutdown import dispose_windows
dispose_windows(app)
raise SystemExit(exit_code)
