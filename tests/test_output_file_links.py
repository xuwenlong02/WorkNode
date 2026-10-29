"""File links retain their origin workspace and use its code editor."""
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PyQt6.QtCore import QUrl, pyqtSignal
from PyQt6.QtTest import QSignalSpy
from PyQt6.QtWidgets import QApplication, QMainWindow, QTabWidget, QWidget

from core.documents.source_links import (
    SourceLocation,
    parse_source_link,
    resolve_source_link,
)
from tests.test_document_links import FakeLinkPage, FakePreview
from ui.components.ai_output_tabs import AIOutputTabs
from ui.components.project_work_tab import VIEW_CODE, VIEW_TASK, ProjectWorkTab
from ui.document_links import resolve_document_link
from ui.main_window import MainWindow
from ui.terminal_widget import _TerminalJsBridge


class SourceLinkTests(unittest.TestCase):
    def test_common_source_positions_and_literal_encoded_characters(self):
        cases = (
            ('src/main.py:12:3', 'src/main.py', 12, 3),
            ('main.py:12', 'main.py', 12, 1),
            ('Makefile:8', 'Makefile', 8, 1),
            ('src/main.cpp(18,4)', 'src/main.cpp', 18, 4),
            ('src/main.ts#L12C3-L14C8', 'src/main.ts', 12, 3),
            ('src/main.ts#L12-L14', 'src/main.ts', 12, 1),
            ('"C:/My Project/main.py":7:2', 'C:/My Project/main.py', 7, 2),
            ('File "C:/My Project/main.py", line 7', 'C:/My Project/main.py', 7, 1),
            ('main.py:0:0', 'main.py', 1, 1),
        )
        for reference, path, line, column in cases:
            with self.subTest(reference=reference):
                self.assertEqual(parse_source_link(reference), SourceLocation(path, line, column))
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / '中文 空格#L42.py'
            url = QUrl.fromLocalFile(str(source))
            self.assertEqual(Path(parse_source_link(url.toString()).path), source)
            url.setFragment('L9C2')
            position = parse_source_link(url.toString())
            self.assertEqual((Path(position.path), position.line, position.column), (source, 9, 2))
            self.assertEqual(resolve_source_link('src/main.py:8', folder),
                             SourceLocation(os.path.join(folder, 'src', 'main.py'), 8, 1))

    def test_urls_commands_and_malformed_references_are_not_source_files(self):
        for value in ('', 'javascript:alert(1)', 'command:delete', 'data:text/html,x',
                      'https://example.test/file.py:8', 'ftp://host/file.py', 'bad\x00name', 'bad\nname'):
            with self.subTest(value=value):
                self.assertIsNone(parse_source_link(value))
        self.assertEqual(parse_source_link('main.py:' + '9' * 5000).line, 2**31 - 1)

    def test_markdown_basename_and_drive_links_reach_the_source_parser(self):
        with tempfile.TemporaryDirectory() as folder:
            for reference in ('main.py:12:4', './main.py#L12C4', 'main.py(12,4)'):
                url = resolve_document_link(reference, project_path=folder)
                location = parse_source_link(url.toString(QUrl.ComponentFormattingOption.FullyEncoded))
                self.assertEqual(Path(location.path), Path(folder) / 'main.py')
                self.assertEqual((location.line, location.column), (12, 4))


class TestConsole(QWidget):
    edit_requested = pyqtSignal(str)
    location_requested = pyqtSignal(str, int, int)
    environment_requested = pyqtSignal()


class TestEditor(QWidget):
    def __init__(self):
        super().__init__()
        self.open_location = Mock()


class TestTerminal(QWidget):
    link_activated = pyqtSignal(str)

    def __init__(self, *args, **kwargs):
        super().__init__()
        self.directory = ''
        self.client = None

    def set_working_directory(self, directory):
        self.directory = directory

    def get_link_directory(self):
        return self.directory


class NavigationHost(QMainWindow):
    _wire_workspace = MainWindow._wire_workspace
    _ws_alive = MainWindow._ws_alive
    _open_console_file = MainWindow._open_console_file
    _open_problem_location = MainWindow._open_problem_location
    _open_output_file_link = MainWindow._open_output_file_link
    _open_terminal_link = MainWindow._open_terminal_link
    _create_terminal = MainWindow._create_terminal

    def __init__(self):
        super().__init__()
        self._workspaces = {}
        self.project_tabs = QTabWidget(self)
        self.setCentralWidget(self.project_tabs)
        self.page_index = 0
        self._connect_target_answer_signals = Mock()
        self._configure_development_environment = Mock()

    def switch_page(self, index):
        self.page_index = index

    def _ensure_editor(self, ctx):
        return ctx.editor_panel

    def _ensure_terminal_tabs(self, ctx):
        return SimpleNamespace(add_terminal=Mock())


class OutputLinkRoutingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.host = NavigationHost()
        self.addCleanup(self.host.deleteLater)
        self.contexts = []
        for name in ('project-a', 'project-b'):
            directory = Path(self.temporary.name) / name
            (directory / 'src').mkdir(parents=True)
            (directory / 'src' / '中文 文件.py').write_text('pass\n', encoding='utf-8')
            tabs = AIOutputTabs(preview_factory=FakePreview, editor_file_links=True)
            tabs.load_sessions(str(directory))
            tab = ProjectWorkTab(QWidget())
            editor = TestEditor()
            tab.set_editor(editor)
            ctx = SimpleNamespace(key=name, panel=None, ai_output=tabs, log_output=TestConsole(),
                tab_view=tab, editor_panel=editor, ai_out_project_dir=str(directory),
                terminals={}, terminal_seq=0)
            self.host._workspaces[name] = ctx
            self.host.project_tabs.addTab(tab, name)
            self.host._wire_workspace(ctx)
            self.contexts.append(ctx)
            self.addCleanup(tabs.deleteLater)
            self.addCleanup(ctx.log_output.deleteLater)
        self.host.project_tabs.setCurrentWidget(self.contexts[1].tab_view)

    def test_ai_file_click_switches_to_its_project_code_view_and_does_not_open_a_preview(self):
        first, second = self.contexts
        source = first.ai_output.main_preview()
        target = resolve_document_link('src/中文%20文件.py#L8C3', project_path=first.ai_out_project_dir)
        source.link_activated.emit(target)
        first.editor_panel.open_location.assert_not_called()  # Escape the synchronous WebChannel callback.
        self.app.processEvents()
        self.assertIs(self.host.project_tabs.currentWidget(), first.tab_view)
        self.assertEqual(first.tab_view.view(), VIEW_CODE)
        self.assertEqual(self.host.page_index, 0)
        first.editor_panel.open_location.assert_called_once_with(
            str(Path(first.ai_out_project_dir) / 'src' / '中文 文件.py'), 8, 3)
        second.editor_panel.open_location.assert_not_called()
        self.assertEqual(first.ai_output.count(), 1)

    def test_web_links_keep_their_existing_document_page_navigation(self):
        ctx = self.contexts[0]
        source = ctx.ai_output.main_preview()
        source._document_link_receiver.page_factory = FakeLinkPage
        source.link_activated.emit(QUrl('https://example.test/doc'))
        self.app.processEvents()
        self.assertEqual(ctx.ai_output.count(), 2)
        self.assertEqual(ctx.tab_view.view(), VIEW_TASK)
        ctx.editor_panel.open_location.assert_not_called()

    def test_output_tabs_outside_start_work_keep_local_document_previews(self):
        tabs = AIOutputTabs(preview_factory=FakePreview)
        self.addCleanup(tabs.deleteLater)
        tabs.load_sessions(self.temporary.name)
        source = tabs.main_preview()
        source._document_link_receiver.page_factory = FakeLinkPage
        source.link_activated.emit(QUrl.fromLocalFile(str(Path(self.temporary.name) / 'readme.md')))
        self.assertEqual(tabs.count(), 2)
        self.assertIsNone(source._document_link_receiver.local_file_handler)

    def test_terminal_created_by_host_routes_relative_paths_using_its_own_directory(self):
        ctx = self.contexts[0]
        ctx.panel = SimpleNamespace(_project=SimpleNamespace(local_path=ctx.ai_out_project_dir))
        entry = SimpleNamespace(key='fixture', display_name='Fixture', program='fixture.exe',
                                args=(), family='generic', env={})
        with patch('ui.main_window.TerminalWidget', TestTerminal):
            terminal = self.host._create_terminal(ctx, entry)
        terminal.directory = str(Path(ctx.ai_out_project_dir) / 'src')
        terminal.link_activated.emit('"中文 文件.py":9:2')
        self.app.processEvents()
        ctx.editor_panel.open_location.assert_called_once_with(
            str(Path(ctx.ai_out_project_dir) / 'src' / '中文 文件.py'), 9, 2)
        self.assertEqual(ctx.tab_view.view(), VIEW_CODE)

    def test_closed_workspace_and_terminal_discard_queued_link_requests(self):
        first, second = self.contexts
        target = QUrl.fromLocalFile(str(Path(first.ai_out_project_dir) / 'src' / '中文 文件.py'))
        first.ai_output.main_preview().link_activated.emit(target)
        self.host._workspaces.pop(first.key)
        entry = SimpleNamespace(key='fixture', display_name='Fixture', program='fixture.exe',
                                args=(), family='generic', env={})
        with patch('ui.main_window.TerminalWidget', TestTerminal):
            terminal = self.host._create_terminal(second, entry)
        terminal.directory = second.ai_out_project_dir
        terminal.link_activated.emit('"src/中文 文件.py":8')
        second.terminals.clear()
        self.app.processEvents()
        first.editor_panel.open_location.assert_not_called()
        second.editor_panel.open_location.assert_not_called()

    def test_remote_terminal_paths_use_the_existing_remote_editor_provider(self):
        ctx = self.contexts[0]
        client = SimpleNamespace(closed=False, uri=lambda path: 'worknode-remote://fixture' + path)
        terminal = TestTerminal()
        terminal.client, terminal.directory = client, '/repository/src'
        ctx.remote_client, ctx.terminals['remote'] = client, terminal
        with patch.object(self.host, '_open_problem_location') as open_location:
            self.host._open_terminal_link(ctx, terminal, 'main.py:15:4')
            open_location.assert_called_once_with(ctx, 'worknode-remote://fixture/repository/src/main.py', 15, 4)
            open_location.reset_mock()
            client.closed = True
            self.host._open_terminal_link(ctx, terminal, 'main.py:15:4')
            open_location.assert_not_called()

    def test_missing_file_keeps_the_code_view_closed_and_reports_the_path(self):
        ctx = self.contexts[0]
        self.host._open_output_file_link(ctx, 'src/missing.py:8')
        self.assertEqual(ctx.tab_view.view(), VIEW_TASK)
        self.assertIn('missing.py', self.host.statusBar().currentMessage())
        ctx.editor_panel.open_location.assert_not_called()

    def test_terminal_http_links_do_not_become_source_locations(self):
        ctx = self.contexts[0]
        terminal = TestTerminal()
        ctx.terminals['fixture'] = terminal
        with patch('PyQt6.QtGui.QDesktopServices.openUrl') as open_url:
            self.host._open_terminal_link(ctx, terminal, 'https://example.test/doc')
        open_url.assert_called_once_with(QUrl('https://example.test/doc'))
        ctx.editor_panel.open_location.assert_not_called()

    def test_terminal_bridge_emits_file_links_and_directory_updates_without_executing_them(self):
        bridge = _TerminalJsBridge()
        links, directories = QSignalSpy(bridge.linkActivated), QSignalSpy(bridge.directoryChanged)
        bridge.onLinkActivated('src/main.py:9:2')
        bridge.onDirectoryChanged('file:///E:/project/src')
        self.assertEqual(list(links), [['src/main.py:9:2']])
        self.assertEqual(list(directories), [['file:///E:/project/src']])


if __name__ == '__main__':
    unittest.main()
