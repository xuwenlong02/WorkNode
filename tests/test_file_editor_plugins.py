"""Removable editor providers and real HTTP/JWT Office save contracts, offline."""
from contextlib import contextmanager
import importlib
from io import BytesIO
import json
import os
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import jwt
import requests
from docx import Document
from openpyxl import Workbook
from pptx import Presentation
from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QApplication, QWidget

from core.documents.working_copy import SaveConflict
from core.file_editors.registry import EditorRegistry
from ui.file_editors.api import FileEditor
from ui.file_editors.host import FileEditorHost
from ui.file_editors.manager import EditorPluginManager
from ui.file_editors.text import TextFileEditor

SOURCE = Path(__file__).resolve().parents[1] / 'externals/plugins/file-editors/onlyoffice'


def office_bytes(extension, text):
    stream = BytesIO()
    if extension == '.docx':
        document = Document()
        document.add_paragraph(text)
    elif extension == '.xlsx':
        document = Workbook()
        document.active['A1'] = text
    else:
        document = Presentation()
        document.slides.add_slide(document.slide_layouts[0]).shapes.title.text = text
    document.save(stream)
    return stream.getvalue()


@contextmanager
def document_server(data, *, status=200):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_args): pass
        def do_GET(self):
            self.send_response(status)
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)
    server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    thread = threading.Thread(target=server.serve_forever, kwargs={'poll_interval': 0.05}, daemon=True)
    thread.start()
    try:
        yield f'http://127.0.0.1:{server.server_port}'
    finally:
        server.shutdown()
        server.server_close()
        thread.join(1)


class EditorPluginTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.registry = EditorRegistry(self.root / 'plugins', SOURCE.parent)

    def test_install_disable_and_remove_do_not_import_office_into_the_host(self):
        self.assertIsNone(self.registry.provider('report.docx'))
        item = self.registry.install(SOURCE)
        self.assertEqual(self.registry.provider('report.pptx')['id'], 'onlyoffice')
        module = self.registry.load(item)
        self.assertFalse(hasattr(module, 'OfficeSession'))
        self.registry.enable('onlyoffice', False)
        self.assertIsNone(self.registry.provider('report.xlsx'))
        self.registry.enable('onlyoffice', True)
        self.assertIsNotNone(self.registry.provider('report.xlsx'))
        self.registry.remove('onlyoffice')
        self.assertIsNone(self.registry.provider('report.docx'))
        self.assertFalse(item['directory'].exists())
        with self.assertRaises(ValueError):
            self.registry.remove('../outside')

    def session(self, source, url, read_only=False):
        installed = self.registry.discover()
        item = installed[0] if installed else self.registry.install(SOURCE)
        module = self.registry.load(item)
        backend = importlib.import_module(module.__name__ + '.server')
        notices = []
        session = backend.OfficeSession(source,
            dict(server_url=url, secret='test-only-secret-' + 'x' * 32,
                 public_url='http://127.0.0.1:{port}', listen_host='127.0.0.1'),
            lambda *notice: notices.append(notice), read_only=read_only)
        self.addCleanup(session.close)
        return session, notices

    def test_manager_install_disable_remove_and_unsaved_guard(self):
        manager = EditorPluginManager(self.registry)
        self.addCleanup(manager.close)
        manager.install_selected()
        self.assertIsNotNone(self.registry.provider('report.docx'))
        manager.before_change = lambda _plugin: False
        manager.remove()
        self.assertIsNotNone(self.registry.provider('report.docx'))
        self.assertIn('未保存', manager.status.text())
        manager.before_change = lambda _plugin: True
        manager.toggle()
        self.assertIsNone(self.registry.provider('report.docx'))
        manager.remove()
        self.assertEqual(self.registry.discover(), [])

    def test_local_health_checks_bypass_a_proxy_that_returns_502(self):
        item = self.registry.install(SOURCE)
        module = self.registry.load(item)
        connection = importlib.import_module(module.__name__ + '.connection')
        proxies = dict(no_proxy='', NO_PROXY='')
        with document_server(b'true') as docs, document_server(b'bad gateway', status=502) as proxy:
            proxies.update({key: proxy for key in ('http_proxy', 'https_proxy', 'all_proxy', 'HTTP_PROXY', 'HTTPS_PROXY', 'ALL_PROXY')})
            with patch.dict(os.environ, proxies):
                self.assertEqual(requests.get(docs + '/healthcheck', timeout=3).status_code, 502)
                self.assertIn('通过', connection.check_service(docs))
                with connection.http_session('http://localhost:8080') as local:
                    self.assertFalse(local.trust_env)
                with connection.http_session('http://[::1]:8080') as local:
                    self.assertFalse(local.trust_env)
                with connection.http_session('https://office.example.com') as remote:
                    self.assertTrue(remote.trust_env)

    def test_health_check_reports_missing_service_gateway_and_wrong_port(self):
        item = self.registry.install(SOURCE)
        module = self.registry.load(item)
        connection = importlib.import_module(module.__name__ + '.connection')
        with patch.object(connection.requests.Session, 'get', side_effect=requests.ConnectionError()):
            with self.assertRaisesRegex(ValueError, '不会启动 ONLYOFFICE Docs'):
                connection.check_service('http://127.0.0.1:8080')
        with patch.object(connection.requests.Session, 'get') as get:
            get.return_value.status_code = 502
            with self.assertRaisesRegex(ValueError, 'HTTP 502'):
                connection.check_service('https://office.example.com')
        with document_server(b'wrong service') as url:
            with self.assertRaisesRegex(ValueError, '端口对应 ONLYOFFICE Docs'):
                connection.check_service(url)

    @staticmethod
    def callback(session, url, status=6, *, secret=None):
        payload = dict(key=session.key, status=status, url=url)
        token = jwt.encode({'payload': payload}, secret or session.settings['secret'], algorithm='HS256')
        return requests.post(session.browser_url.replace('/editor', '/callback'),
                             json=payload, headers={'Authorization': 'Bearer ' + token}, timeout=3).json()

    def test_all_three_formats_round_trip_through_signed_http_callback_and_capability(self):
        for extension, document_type in (('.docx', 'word'), ('.xlsx', 'cell'), ('.pptx', 'slide')):
            with self.subTest(extension=extension), document_server(office_bytes(extension, 'edited')) as url:
                source = self.root / ('report' + extension)
                original = office_bytes(extension, 'old')
                source.write_bytes(original)
                session, notices = self.session(source, url)
                config = session.config()
                self.assertEqual(config['documentType'], document_type)
                self.assertEqual(jwt.decode(config['token'], session.settings['secret'], algorithms=['HS256'])['document']['key'], session.key)
                self.assertEqual(requests.get(config['document']['url'], timeout=3).content, original)
                self.assertEqual(requests.get(f'http://127.0.0.1:{session.port}/file', timeout=3).status_code, 404)
                self.assertEqual(self.callback(session, url + '/edited'), {'error': 0})
                self.assertNotEqual(source.read_bytes(), original)
                self.assertEqual(notices[-1], ('saved', str(source)))

    def test_invalid_signature_read_only_external_origin_and_external_edit_never_overwrite(self):
        original = office_bytes('.docx', 'original')
        source = self.root / 'report.docx'
        source.write_bytes(original)
        with document_server(office_bytes('.docx', 'changed')) as url:
            session, _ = self.session(source, url)
            self.assertEqual(self.callback(session, url + '/edited', secret='wrong-signature-' * 3), {'error': 1})
            self.assertEqual(self.callback(session, 'http://127.0.0.1:1/private'), {'error': 1})
            self.assertEqual(source.read_bytes(), original)
            session.read_only = True
            self.assertEqual(self.callback(session, url + '/edited'), {'error': 1})
            session.read_only = False
            source.write_bytes(office_bytes('.docx', 'external edit'))
            external = source.read_bytes()
            self.assertEqual(self.callback(session, url + '/edited'), {'error': 1})
            self.assertEqual(source.read_bytes(), external)

    def test_closed_session_rejects_late_callback(self):
        source = self.root / 'report.docx'
        source.write_bytes(office_bytes('.docx', 'original'))
        with document_server(office_bytes('.docx', 'changed')) as url:
            session, _ = self.session(source, url)
            session.closed = True
            payload = dict(key=session.key, status=6, url=url + '/edited')
            payload['token'] = jwt.encode({'payload': dict(payload)}, session.settings['secret'], algorithm='HS256')
            with self.assertRaisesRegex(ValueError, 'closed|关闭'):
                session.callback(payload)


class FakeMonaco(QWidget):
    content_changed = pyqtSignal(str, str)
    save_requested = pyqtSignal()
    def __init__(self):
        super().__init__()
        self._monaco = self
    def open_file(self, path, text): self.path, self.text = path, text
    def set_readonly(self, value): self.read_only = value


class TextEditorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_text_editor_keeps_drafts_across_files_and_refuses_external_overwrite(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'report.md'
            path.write_bytes(b'old\r\n')
            host = FileEditorHost(registry=EditorRegistry(Path(folder) / 'plugins'),
                text_factory=lambda parent: TextFileEditor(parent, editor_factory=FakeMonaco))
            self.addCleanup(host.close)
            self.addCleanup(host.dispose)
            host.open_file(str(path))
            editor = host.current_editor
            editor.editor.content_changed.emit(str(path), 'changed\n')
            self.assertTrue(editor.modified)
            host.clear()
            self.assertIn(editor, host.modified_editors)
            host.open_file(str(path))
            self.assertIs(host.current_editor, editor)
            self.assertTrue(host.save())
            self.assertEqual(path.read_bytes(), b'changed\r\n')
            editor.editor.content_changed.emit(str(path), 'second edit\n')
            path.write_text('external', encoding='utf-8')
            self.assertFalse(host.save())
            self.assertTrue(editor.modified)
            self.assertEqual(path.read_text(encoding='utf-8'), 'external')
