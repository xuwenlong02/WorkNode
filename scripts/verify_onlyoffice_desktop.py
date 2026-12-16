"""Real desktop-sdk editing/save verification; no Office protocol fixtures or server.

Requires the installed and prepared ONLYOFFICE local plugin on Windows x64.
Only verification mode opens a temporary loopback DevTools endpoint for automation.
"""
import base64
from concurrent.futures import ThreadPoolExecutor
import importlib
import json
import os
from pathlib import Path
import sys
import time
from urllib.parse import unquote
from unittest.mock import patch
from zipfile import ZipFile

os.environ['QT_QPA_PLATFORM'] = 'windows'
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from PyQt6.QtCore import QCoreApplication, Qt
QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QMainWindow, QMessageBox
from PyQt6.QtGui import QFont, QFontDatabase
from docx import Document
from openpyxl import Workbook, load_workbook
from pptx import Presentation
from PIL import Image
import requests
from websockets.sync.client import connect
from ui.file_editors.host import FileEditorHost, release_plugin_editors
from ui.widgets.theme import apply_theme


def wait_for(predicate, description, seconds=30):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        QApplication.processEvents()
        if predicate():
            return
        QTest.qWait(50)
    raise AssertionError('Timed out: ' + description)


def run_io(worker, function, *args, **kwargs):
    # Cross-process native windows need the Qt GUI thread to keep dispatching
    # messages during every DevTools operation, including connect and close.
    pending = worker.submit(function, *args, **kwargs)
    wait_for(pending.done, 'native verification I/O', seconds=15)
    return pending.result()


class Browser:
    def __init__(self, url):
        self.worker = ThreadPoolExecutor(max_workers=1)
        self.socket = run_io(self.worker, connect, url, proxy=None, open_timeout=5, max_size=30 * 1024 * 1024)
        self.sequence = 0
        self.events = []
        self.context = None
        def editor_context():
            self.events.clear()
            self.call('Runtime.disable')
            self.call('Runtime.enable')
            contexts = [event['params']['context'] for event in self.events if event.get('method') == 'Runtime.executionContextCreated']
            for context in contexts:
                if self.evaluate('!!(window.Asc && window.Asc.editor)', context['id']):
                    self.context = context['id']
                    return True
            return False
        wait_for(editor_context, 'Office JavaScript context')

    def call(self, method, **params):
        return run_io(self.worker, self._call, method, params)

    def _call(self, method, params):
        self.sequence += 1
        self.socket.send(json.dumps(dict(id=self.sequence, method=method, params=params)))
        while True:
            message = json.loads(self.socket.recv(timeout=5))
            if message.get('id') == self.sequence:
                if 'error' in message:
                    raise AssertionError(message['error'])
                return message.get('result', {})
            self.events.append(message)

    def evaluate(self, expression, context=None):
        result = self.call('Runtime.evaluate', expression=expression, contextId=context or self.context, returnByValue=True)
        if 'exceptionDetails' in result:
            raise AssertionError(result['exceptionDetails'])
        return result.get('result', {}).get('value')

    def capture(self, path):
        data = self.call('Page.captureScreenshot', format='png')['data']
        path.write_bytes(base64.b64decode(data))

    def close(self):
        run_io(self.worker, self.socket.close)
        self.worker.shutdown()


def main():
    output = ROOT / '.worknode/validation/onlyoffice-desktop'
    output.mkdir(parents=True, exist_ok=True)
    paths = {extension: output / ('native-roundtrip' + extension) for extension in ('.docx', '.xlsx', '.pptx')}
    document = Document()
    document.add_heading('本地 Office 编辑验证', 0)
    document.add_paragraph('Native desktop SDK, local file and version-checked save.')
    document.save(paths['.docx'])
    readonly_path = output / 'readonly-template.docx'
    readonly_path.write_bytes(paths['.docx'].read_bytes())
    image_path = output / 'insert-image.png'
    Image.new('RGB', (32, 32), '#22c55e').save(image_path)
    book = Workbook()
    book.active['A1'] = 'Original native spreadsheet'
    book.active['B2'] = 3
    book.active['C2'] = '=B2*2'
    book.save(paths['.xlsx'])
    presentation = Presentation()
    slide = presentation.slides.add_slide(presentation.slide_layouts[0])
    slide.shapes.title.text = '本地演示文稿验证'
    presentation.save(paths['.pptx'])
    app = QApplication([])
    QFontDatabase.addApplicationFont('C:/Windows/Fonts/msyh.ttc')
    app.setFont(QFont('Microsoft YaHei', 10))
    apply_theme(app, 'light', persist=False)
    window = QMainWindow()
    window.setWindowTitle('WorkNode desktop-sdk verification')
    window.resize(1280, 900)
    host = FileEditorHost()
    host.set_root_path(str(output))
    window.setCentralWidget(host)
    window.show()
    plugin = host.registry.provider(str(paths['.docx']))
    assert plugin['id'] == 'onlyoffice-desktop'
    module = host.registry.load(plugin)
    runtime_module = importlib.import_module(module.__name__ + '.runtime')
    module._runtime = runtime_module.DesktopRuntime(plugin['directory'], verify=True)
    runtime = module._runtime
    clients = []
    network_worker = ThreadPoolExecutor(max_workers=1)
    started = time.monotonic()
    report = dict(engine='ONLYOFFICE desktop-sdk 10.0.0', cases=[])
    try:
        views = {extension: host.open_file(str(path)) for extension, path in paths.items()}
        wait_for(lambda: runtime.ready, 'native host ready')
        pid = int(runtime.process.processId())
        network = requests.Session()
        network.trust_env = False
        pages = []
        def find_pages():
            nonlocal pages
            try:
                pages = run_io(network_worker, network.get, f'http://127.0.0.1:{runtime.verify_port}/json/list', timeout=3).json()
            except requests.RequestException:
                return False
            return len([page for page in pages if page.get('type') == 'page']) == len(runtime.views)
        wait_for(find_pages, 'three real Office views')
        QTest.qWait(2500)
        scripts = {
            '.docx': "Asc.editor.asc_AddText('NATIVE_WORD_ROUNDTRIP'); true",
            '.xlsx': "Asc.editor.asc_setCellBold(true); true",
            '.pptx': "Asc.editor.AddSlide(); true",
        }
        for extension, view in views.items():
            host.tab_widget.setCurrentWidget(view)
            QTest.qWait(200)
            wait_for(lambda: '已就绪' in view.status.text(), extension + ' native file ready')
            page = next(page for page in pages if paths[extension].name in unquote(page.get('url', '')))
            browser = Browser(page['webSocketDebuggerUrl'])
            clients.append(browser)
            assert browser.evaluate(scripts[extension]) is True
            wait_for(lambda: view.modified, extension + ' modified event')
            if extension == '.docx':
                with patch('PyQt6.QtWidgets.QFileDialog.getOpenFileName', return_value=(str(image_path), '')) as picker:
                    browser.evaluate('Asc.editor.AddImage(); true')
                    wait_for(lambda: picker.called, 'native image file picker request')
                    QTest.qWait(300)
            receipts = []
            view.saved.connect(receipts.append)
            view.save()
            wait_for(lambda: bool(receipts), extension + ' original-file save receipt')
            assert not view.modified
            if extension == '.docx':
                assert 'NATIVE_WORD_ROUNDTRIP' in '\n'.join(p.text for p in Document(paths[extension]).paragraphs)
                with ZipFile(paths[extension]) as package:
                    assert 'word/media/image1.png' in package.namelist()
                    assert b'<w:drawing>' in package.read('word/document.xml')
            elif extension == '.xlsx':
                sheet = load_workbook(paths[extension]).active
                assert sheet['A1'].font.bold is True and sheet['C2'].value == '=B2*2'
                assert load_workbook(paths[extension], data_only=True).active['C2'].value == 6
            else:
                assert len(Presentation(paths[extension]).slides) == 2
            browser.capture(output / ('native' + extension + '.png'))
            assert int(runtime.process.processId()) == pid
            report['cases'].append(extension + ': real edit, saved original, same native host')
            print('PASS', report['cases'][-1], flush=True)
        # The real renderer saves its working copy, but an external edit blocks committing the original.
        word = views['.docx']
        browser = clients[0]
        browser.evaluate("Asc.editor.asc_AddText('CONFLICTED_DRAFT'); true")
        wait_for(lambda: word.modified, 'conflict draft changed')
        external = Document()
        external.add_paragraph('EXTERNAL_EDIT_MUST_SURVIVE')
        external.save(paths['.docx'])
        expected = paths['.docx'].read_bytes()
        errors = []
        word.message.connect(errors.append)
        word.save()
        wait_for(lambda: any('保存失败' in error for error in errors), 'external-change protection')
        assert paths['.docx'].read_bytes() == expected and word.modified and word.working_file.exists()
        report['cases'].append('external edit preserved; native draft retained')
        # Open a real read-only template in the same host and verify both save guards.
        readonly = host.open_file(str(readonly_path), read_only=True)
        views['readonly'] = readonly
        original = readonly_path.read_bytes()
        wait_for(lambda: '只读预览' in readonly.status.text(), 'read-only native document')
        wait_for(find_pages, 'read-only browser view')
        page = next(page for page in pages if readonly_path.name in unquote(page.get('url', '')))
        viewer = Browser(page['webSocketDebuggerUrl'])
        clients.append(viewer)
        failures = []
        readonly.message.connect(failures.append)
        readonly.save()
        runtime.send('save', readonly.token)  # Exercise the native guard independently of the Python guard.
        wait_for(lambda: bool(failures), 'native read-only save guard')
        assert readonly_path.read_bytes() == original and not readonly.modified
        viewer.capture(output / 'native-readonly.png')
        assert int(runtime.process.processId()) == pid
        report['cases'].append('real read-only template; both save guards preserve original')
        with patch('ui.file_editors.host.QMessageBox.question', return_value=QMessageBox.StandardButton.Discard):
            assert host._close_tabs([word])  # Explicitly discard only this verifier's conflicted draft.
        assert host.before_plugin_change(plugin['id'])
        release_plugin_editors([host], plugin['id'])
        wait_for(lambda: runtime.process.state() == runtime.process.ProcessState.NotRunning, 'last tab releases native process', seconds=10)
        report['cases'].append('last tab closes shared host and its job-owned CEF children')
        report['cases'].append('provider resources fully released before plugin-file mutation')
        report['elapsed_seconds'] = round(time.monotonic() - started, 2)
        (output / 'verification.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
        print('PASS real native Office verification:', output / 'verification.json', flush=True)
    finally:
        network_worker.shutdown()
        for browser in clients:
            browser.close()
        host.dispose()
        window.close()
        runtime.stop()
        wait_for(lambda: runtime.process.state() == runtime.process.ProcessState.NotRunning, 'native cleanup', seconds=10)
        app.processEvents()


if __name__ == '__main__':
    main()
