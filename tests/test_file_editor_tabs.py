"""The shared file/tab menus act on clicked tabs, with draft-safe async closing."""
import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PyQt6.QtWidgets import QApplication, QMessageBox, QPushButton
from PyQt6.QtCore import QUrl
from core.file_editors.registry import EditorRegistry
from ui.editor.file_tree_widget import FileTreeWidget
from ui.file_editors.api import FileEditor
from ui.file_editors.host import FileEditorHost, release_plugin_editors
from ui.file_editors.manager import EditorPluginManager
from ui.file_editors.text import TextFileEditor
from tests.test_file_editor_plugins import FakeMonaco, SOURCE
from tests.test_work_products_files import FakePreview


class AsyncEditor(FileEditor):
    def open_file(self, path, read_only=False): self.path, self.read_only = path, read_only
    def save(self): return False
    def commit(self):
        self.set_modified(False)
        self.saved.emit(self.path)


class FileEditorTabsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.registry = EditorRegistry(self.root / 'installed', SOURCE.parent)
        self.host = FileEditorHost(registry=self.registry,
            text_factory=lambda parent: TextFileEditor(parent, editor_factory=FakeMonaco), preview_factory=FakePreview)
        self.host.set_root_path(str(self.root))
        self.addCleanup(self.host.close)
        self.addCleanup(self.host.dispose)

    def open(self, name):
        path = self.root / name
        path.write_text('original\n', encoding='utf-8')
        return self.host.open_file(str(path))

    @staticmethod
    def action(menu, name):
        return next(action for action in menu.actions() if name in action.text())

    def menu(self, view):
        menu = self.host._tab_menu.build_menu(self.host.tab_widget.indexOf(view))
        self.addCleanup(menu.deleteLater)
        return menu

    def test_multiple_tabs_reuse_the_same_file_menu_without_an_editor_button_bar(self):
        first, second = self.open('first.md'), self.open('second.md')
        self.assertEqual(self.host.tab_widget.count(), 2)
        self.host.open_file(first.path)
        self.assertEqual(self.host.tab_widget.count(), 2)
        self.assertIs(self.host.current_editor, first)
        tree = FileTreeWidget()
        self.addCleanup(tree.close)
        reference = tree.build_file_menu(first.path)
        actual = self.host.build_file_menu(first.path)
        self.addCleanup(reference.deleteLater)
        self.addCleanup(actual.deleteLater)
        self.assertEqual([action.text() for action in actual.actions()], [action.text() for action in reference.actions()])
        self.assertFalse(self.host.findChildren(QPushButton))
        self.assertIsNot(first, second)

    def test_save_targets_clicked_background_tab_and_preview_uses_its_draft(self):
        first = self.open('first.md')
        first.editor.content_changed.emit(first.path, '# Latest draft\n')
        second = self.open('second.md')
        self.action(self.menu(first), '打开预览').trigger()
        self.assertEqual(self.host.current_editor.preview.text, '# Latest draft\n')
        self.host.tab_widget.setCurrentWidget(second)
        self.action(self.menu(first), '保存').trigger()
        self.assertEqual(Path(first.path).read_text(encoding='utf-8'), '# Latest draft\n')
        self.assertEqual(Path(second.path).read_text(encoding='utf-8'), 'original\n')
        self.assertIs(self.host.current_editor, second)

    def test_close_left_uses_current_visual_order_and_cancel_keeps_all_drafts(self):
        first, clicked, last = [self.open(name + '.md') for name in ('first', 'clicked', 'last')]
        menu = self.menu(clicked)
        self.host.tab_widget.tabBar().moveTab(2, 0)
        first.editor.content_changed.emit(first.path, 'draft')
        with patch('ui.file_editors.host.QMessageBox.question', return_value=QMessageBox.StandardButton.Cancel):
            self.action(menu, '关闭左侧').trigger()
        self.assertEqual(self.host.tab_widget.count(), 3)
        self.assertTrue(first.modified)
        with patch('ui.file_editors.host.QMessageBox.question', return_value=QMessageBox.StandardButton.Discard):
            self.action(menu, '关闭左侧').trigger()
        self.assertEqual(self.host.tab_widget.count(), 1)
        self.assertIs(self.host.current_editor, clicked)

    def test_rename_keeps_working_copy_and_dirty_content(self):
        view = self.open('original.md')
        view.editor.content_changed.emit(view.path, 'retained draft\n')
        old, new = view.path, str(self.root / 'renamed.md')
        os.rename(old, new)
        self.host.path_renamed(old, new)
        self.assertEqual(view.path, new)
        self.assertTrue(view.modified)
        self.assertTrue(self.host.save_file(new))
        self.assertEqual(Path(new).read_text(encoding='utf-8'), 'retained draft\n')

    def test_preview_file_links_open_managed_tabs_and_preserve_readonly_template(self):
        view = self.open('template.md')
        view = self.host.open_file(view.path, read_only=True)
        preview = self.host.preview_file(view.path)
        preview.preview.link_activated.emit(QUrl.fromLocalFile(view.path))
        self.assertIs(self.host.current_editor, view)
        self.assertTrue(view.read_only)
        other = self.root / 'linked.py'
        other.write_text('print(1)', encoding='utf-8')
        preview.preview.link_activated.emit(QUrl.fromLocalFile(str(other)))
        self.assertIsInstance(self.host.current_editor, TextFileEditor)
        self.assertEqual(self.host.current_path, str(other))

    def test_async_plugin_close_waits_for_commit_and_suffix_selects_provider(self):
        package = self.root / 'package'
        package.mkdir()
        (package / '__init__.py').write_text('', encoding='utf-8')
        (package / 'plugin.json').write_text(json.dumps(dict(api_version=1, id='async', name='Async', extensions=['.sample'])), encoding='utf-8')
        self.registry.install(package)
        with patch.object(self.registry, 'load', return_value=SimpleNamespace(create_editor=lambda parent, _folder: AsyncEditor(parent))):
            view = self.open('document.sample')
        self.assertIsInstance(view, AsyncEditor)
        view.set_modified(True)
        clean = self.open('clean.md')
        with patch('ui.file_editors.host.QMessageBox.question', return_value=QMessageBox.StandardButton.Save):
            self.assertFalse(self.host._close_tabs([view, clean]))
        self.assertEqual(self.host.tab_widget.count(), 2)
        view.commit()
        self.assertEqual(self.host.tab_widget.count(), 0)

    def test_plugin_manager_describes_builtin_and_office_features_usage_and_effects(self):
        manager = EditorPluginManager(self.registry)
        self.addCleanup(manager.close)
        self.assertIn('DOCX', manager.descriptions['description'].toPlainText())
        self.assertIn('docker compose', manager.descriptions['usage'].toPlainText())
        self.assertIn('幻灯片', manager.descriptions['effects'].toPlainText())
        manager.items.setCurrentRow(manager.items.count() - 1)
        self.assertIn('Monaco', manager.heading.text())
        self.assertFalse(manager.buttons['卸载'].isEnabled())

    def test_plugin_refresh_keeps_tab_order_current_preview_and_dirty_draft(self):
        first, draft, last = [self.open(name + '.md') for name in ('first', 'draft', 'last')]
        draft.editor.content_changed.emit(draft.path, 'retained')
        preview = self.host.preview_file(first.path)
        self.host._plugins_changed()
        self.assertEqual([Path(self.host.tab_widget.widget(i).path).name for i in range(4)],
                         ['first.md', 'draft.md', 'last.md', 'first.md'])
        self.assertIs(self.host.current_editor, preview)
        self.assertIs(self.host._editors[(draft.path, 'edit')], draft)
        self.assertTrue(draft.modified)
        draft.editor.content_changed.emit(draft.path, 'updated again')
        self.host.preview_file(draft.path)
        draft.editor.content_changed.emit(draft.path, 'latest')
        self.assertEqual(self.host.preview_file(draft.path).preview.text, 'latest')

    def test_ai_refresh_reloads_clean_files_and_preserves_open_drafts(self):
        clean, draft = self.open('clean.md'), self.open('draft.md')
        draft.editor.content_changed.emit(draft.path, 'unsaved draft')
        Path(clean.path).write_text('AI updated file\n', encoding='utf-8')
        self.host.reload_unmodified()
        self.assertIs(self.host.current_editor, draft)
        self.assertTrue(draft.modified)
        self.assertIs(self.host._editors[(draft.path, 'edit')], draft)
        self.assertEqual(self.host.preview_file(clean.path).preview.text, 'AI updated file\n')
        self.assertEqual(self.host.preview_file(draft.path).preview.text, 'unsaved draft')

    def test_provider_release_checks_all_drafts_then_disposes_all_before_waiting(self):
        events = []
        first = SimpleNamespace(modified=False, dispose=lambda: events.append('dispose first'),
                                wait_for_release=lambda: events.append('wait first'))
        second = SimpleNamespace(modified=True, dispose=lambda: events.append('dispose second'),
                                 wait_for_release=lambda: events.append('wait second'))
        hosts = [SimpleNamespace(plugin_editors=lambda _plugin: [first]), SimpleNamespace(plugin_editors=lambda _plugin: [second])]
        with self.assertRaises(ValueError):
            release_plugin_editors(hosts, 'native')
        self.assertEqual(events, [])
        second.modified = False
        release_plugin_editors(hosts, 'native')
        self.assertEqual(events, ['dispose first', 'dispose second', 'wait first', 'wait second'])

    def test_manager_waits_for_provider_release_before_mutation_and_restores_after_failure(self):
        events = []
        manager = EditorPluginManager(self.registry, release=lambda plugin: events.append('released ' + plugin))
        self.addCleanup(manager.close)
        manager.changed.connect(lambda plugin: events.append('restore ' + plugin))
        def mutate():
            events.append('mutation')
            raise OSError('cannot write')
        manager._act(mutate, 'onlyoffice')
        self.assertEqual(events, ['released onlyoffice', 'mutation', 'restore onlyoffice'])
        self.assertIn('cannot write', manager.status.text())
