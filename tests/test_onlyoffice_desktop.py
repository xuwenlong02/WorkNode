"""Local Office adapter contracts; actual SDK round trips live in the native verifier."""
import importlib
import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PyQt6.QtCore import QByteArray
from PyQt6.QtWidgets import QApplication
from core.file_editors.registry import EditorRegistry
from tests.test_file_editor_plugins import SOURCE, office_bytes

NATIVE = SOURCE.parent / 'onlyoffice-desktop'


class DesktopOfficeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.registry = EditorRegistry(self.root / 'plugins', SOURCE.parent)
        self.item = self.registry.install(NATIVE)
        self.module = self.registry.load(self.item)
        self.editor_module = importlib.import_module(self.module.__name__ + '.editor')
        mocked = patch.object(self.editor_module, 'runtime_path', return_value=self.item['directory'])
        mocked.start()
        self.addCleanup(mocked.stop)

    def open(self, extension='.docx', *, read_only=False):
        path = self.root / ('report' + extension)
        path.write_bytes(office_bytes(extension, 'original'))
        runtime = SimpleNamespace(root=self.item['directory'], open=Mock(), release=Mock(), send=Mock())
        view = self.editor_module.DesktopEditor(None, runtime)
        self.addCleanup(view.close)
        self.addCleanup(view.dispose)
        view.open_file(str(path), read_only)
        return path, view, runtime

    def test_native_provider_has_priority_and_disabling_it_restores_server_provider(self):
        self.registry.install(SOURCE)
        self.assertEqual(self.registry.provider('report.docx')['id'], 'onlyoffice-desktop')
        self.registry.enable('onlyoffice-desktop', False)
        self.assertEqual(self.registry.provider('report.docx')['id'], 'onlyoffice')

    def test_updated_bridge_keeps_the_existing_runtime_executable_and_reuses_verified_cache(self):
        installation = importlib.import_module(self.module.__name__ + '.installation')
        runtime = self.root / 'runtime'
        runtime.mkdir()
        old = runtime / installation.HOST_NAME
        old.write_bytes(b'old host may still have open documents')
        host = installation.host_path(self.item['directory'], runtime)
        self.assertNotEqual(host, old)
        self.assertEqual(old.read_bytes(), b'old host may still have open documents')
        self.assertEqual(host.read_bytes(), (NATIVE / 'bin/win-x64' / installation.HOST_NAME).read_bytes())
        self.assertEqual(installation.host_path(self.item['directory'], runtime), host)
        host.write_bytes(b'corrupted cache')
        with self.assertRaisesRegex(ValueError, '缓存校验失败'):
            installation.host_path(self.item['directory'], runtime)

    def test_each_format_waits_for_a_receipt_and_commits_the_working_copy(self):
        for extension in ('.docx', '.xlsx', '.pptx'):
            with self.subTest(extension=extension):
                path, view, runtime = self.open(extension)
                original = path.read_bytes()
                view.native_event(dict(kind='modified', value=True))
                receipts = []
                view.saved.connect(receipts.append)
                self.assertFalse(view.save())
                self.assertEqual(path.read_bytes(), original)
                self.assertEqual(receipts, [])
                runtime.send.assert_called_with('save', view.token)
                edited = office_bytes(extension, 'edited in SDK')
                view.working_file.write_bytes(edited)
                view.native_event(dict(kind='modified', value=False))
                self.assertTrue(view.modified)
                view.native_event(dict(kind='saved'))
                self.assertEqual(path.read_bytes(), edited)
                self.assertFalse(view.modified)
                self.assertEqual(receipts, [str(path)])

    def test_external_changes_and_invalid_outputs_preserve_original_and_draft(self):
        path, view, _runtime = self.open()
        view.native_event(dict(kind='modified', value=True))
        external = office_bytes('.docx', 'external edit')
        path.write_bytes(external)
        view.working_file.write_bytes(office_bytes('.docx', 'draft'))
        messages = []
        receipts = []
        view.message.connect(messages.append)
        view.saved.connect(receipts.append)
        view.native_event(dict(kind='saved'))
        self.assertEqual(path.read_bytes(), external)
        self.assertTrue(view.modified)
        self.assertIn('保存失败', messages[-1])
        self.assertTrue(view.working_file.exists())
        view.working_file.write_bytes(b'not an office archive')
        view.native_event(dict(kind='saved'))
        self.assertEqual(path.read_bytes(), external)
        self.assertEqual(receipts, [])
        renamed = path.with_suffix('.txt')
        path.rename(renamed)
        view.rename_file(str(renamed))
        view.native_event(dict(kind='saved'))
        self.assertEqual(renamed.read_bytes(), external)
        self.assertIn('文件后缀已改变', messages[-1])

    def test_read_only_and_disposed_sessions_do_not_write_original(self):
        path, view, runtime = self.open(read_only=True)
        original = path.read_bytes()
        view.working_file.write_bytes(office_bytes('.docx', 'should not commit'))
        view.save()
        runtime.send.assert_not_called()
        view.native_event(dict(kind='saved'))
        self.assertEqual(path.read_bytes(), original)
        view.dispose()
        view.read_only = False
        view.native_event(dict(kind='saved'))
        self.assertEqual(path.read_bytes(), original)
        runtime.release.assert_called_once_with(view.token)

    def test_host_handshake_preserves_ids_when_flushing_queued_opens(self):
        runtime_module = importlib.import_module(self.module.__name__ + '.runtime')
        runtime = runtime_module.DesktopRuntime(self.item['directory'])
        self.addCleanup(runtime.deleteLater)
        payload = dict(command='open', id='session-id', path='native.docx', parent=123)
        runtime.pending.append(dict(payload))
        with patch.object(runtime.process, 'readAllStandardOutput', return_value=QByteArray(b'{"kind":"host_ready","protocol":1}\n')), \
                patch.object(runtime.process, 'write') as write:
            runtime._read()
            sent = json.loads(write.call_args.args[0])
            self.assertEqual(sent, payload)
            self.assertEqual(runtime.pending, [])
            self.assertTrue(runtime.ready)

    def test_native_image_picker_uses_the_original_file_directory_and_returns_selected_paths(self):
        path, view, runtime = self.open()
        image = str(self.root / 'selected.png')
        with patch.object(self.editor_module.QFileDialog, 'getOpenFileName', return_value=(image, '')) as picker:
            view.native_event(dict(kind='file_dialog', request_type=7010, multiple=False))
        self.assertEqual(picker.call_args.args[2], str(path.parent))
        runtime.send.assert_called_with('file_dialog_result', view.token, request_type=7010, files=[image])


if __name__ == '__main__':
    unittest.main()
