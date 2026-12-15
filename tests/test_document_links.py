"""Resolve and route document links without navigating the source preview."""
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PyQt6 import sip
from PyQt6.QtCore import QCoreApplication, QEvent, QObject, QUrl, pyqtSignal
from PyQt6.QtTest import QSignalSpy
from PyQt6.QtWidgets import QApplication, QTabBar, QTabWidget, QWidget

from core.markdown.linkify import auto_link_urls
from ui.document_links import bind_preview_links, resolve_document_link
from ui.link_pages import LinkDocumentPage, PreviewLinkReceiver
from ui.widgets.markdown_preview import MarkdownPreview, _ask_md_html, _JsBridge
from ui.preview_link_page import PreviewLinkPage


class FakePreview(QWidget):
    link_activated = pyqtSignal(QUrl)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._buffer, self._document_path, self._project_path = '', '', ''
        self.web = FakeWeb()

    def set_project_path(self, path):
        self._project_path = path

    def set_document_path(self, path):
        self._document_path = path

    def set_markdown(self, text):
        self._buffer = text


class FakeWeb(QWidget):
    loadFinished = pyqtSignal(bool)

    def __init__(self):
        super().__init__()
        self._page = SimpleNamespace(runJavaScript=Mock())
        self.attributes = {}

    def page(self):
        return self._page

    def setPage(self, page):
        self._page = page

    def settings(self):
        return SimpleNamespace(setAttribute=lambda name, value: self.attributes.__setitem__(name, value))

    def setUrl(self, url):
        self.url = url


class FakeNativePage(QObject):
    link_activated = pyqtSignal(QUrl)


class FakeLinkPage(QWidget):
    def __init__(self, target, source=None, tabs=None, parent=None):
        super().__init__(parent)
        self.target, self.source = target, source


class DocumentLinkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.folder = self.root / '项目 目录'
        self.folder.mkdir()
        self.source = self.folder / '概要.md'
        self.source.write_text('# 原文', encoding='utf-8')

    def test_relative_encoded_and_absolute_local_paths_and_fragments(self):
        cases = [('../中文%20文件.md#章节', self.root / '中文 文件.md', '章节'),
                 ('子目录/带%23号.md', self.folder / '子目录/带#号.md', ''),
                 ('子目录\\说明.MD', self.folder / '子目录/说明.MD', ''),
                 (str(self.root / '绝对.md') + '#标题', self.root / '绝对.md', '标题'),
                 (QUrl.fromLocalFile(str(self.root / '带 # 号.md')).toString(), self.root / '带 # 号.md', ''),
                 ('#当前标题', self.source, '当前标题')]
        for href, expected, fragment in cases:
            with self.subTest(href=href):
                result = resolve_document_link(href, str(self.source), 'E:/wrong/project')
                self.assertEqual(Path(result.toLocalFile()), expected)
                self.assertEqual(result.fragment(), fragment)
                self.assertEqual(resolve_document_link(result), result)

    def test_windows_drive_unc_project_fallback_and_web_urls(self):
        drive = resolve_document_link('E:/目录/文档.md#标题')
        self.assertEqual(drive.toLocalFile().replace('\\', '/'), 'E:/目录/文档.md')
        unc = resolve_document_link('\\\\server\\share\\文档.md')
        self.assertTrue(unc.isLocalFile())
        self.assertEqual(unc.host(), 'server')
        self.assertEqual(resolve_document_link('a.md', project_path=str(self.folder)).toLocalFile().replace('\\', '/'),
                         str(self.folder / 'a.md').replace('\\', '/'))
        web = resolve_document_link('https://example.test/路径?q=a%20b&x=1#片段')
        self.assertEqual(web.scheme(), 'https')
        self.assertEqual(web.host(), 'example.test')
        self.assertEqual(web.fragment(), '片段')
        self.assertEqual(resolve_document_link('//example.test/doc').scheme(), 'https')
        self.assertTrue(resolve_document_link('#memory').isRelative())

    def test_invalid_schemes_cannot_navigate_or_emit(self):
        for href in ('', 'javascript:alert(1)', 'data:text/html,<script>bad</script>', 'vbscript:bad', 'custom:run'):
            self.assertTrue(resolve_document_link(href).isEmpty())
        html = _ask_md_html('[文档](../docs/a.md) [绝对](E:/docs/a.md) [危险](javascript:alert(1))')
        self.assertIn('href="../docs/a.md"', html)
        self.assertIn('href="E:/docs/a.md"', html)
        self.assertNotIn('href="javascript:', html)

    def test_link_rendering_preserves_reference_destinations_html_and_code(self):
        import markdown
        source = ('[参考][ref] [https://example.test/a](https://example.test/a)\n\n'
                  '[ref]: https://example.test/doc?q=1&x=2\n\n'
                  '<a href="https://example.test/raw">https://example.test/raw</a>\n\n'
                  '`https://example.test/code`\n\n```text\nhttps://example.test/fenced\n```\n\n'
                  '访问 https://example.test/wiki/Foo_(Bar)。')
        converted = auto_link_urls(source)
        self.assertIn('[ref]: https://example.test/doc?q=1&x=2', converted)
        self.assertIn('<a href="https://example.test/raw">https://example.test/raw</a>', converted)
        self.assertIn('`https://example.test/code`', converted)
        html = markdown.markdown(converted, extensions=['extra'])
        self.assertIn('href="https://example.test/doc?q=1&amp;x=2"', html)
        self.assertIn('href="https://example.test/wiki/Foo_(Bar)"', html)
        self.assertNotIn('[https://', html)

    def test_bridge_emits_and_preview_resolves_the_source_file_context(self):
        bridge = _JsBridge()
        raw = QSignalSpy(bridge.link_activated)
        bridge.onLinkActivated('../其它.md')
        bridge.onLinkActivated('报告.md', 'card-1')
        self.assertEqual(list(raw), [['../其它.md', ''], ['报告.md', 'card-1']])
        preview = MarkdownPreview.__new__(MarkdownPreview)
        QWidget.__init__(preview)
        preview._project_path, preview._document_path = str(self.root), str(self.source)
        spy = QSignalSpy(preview.link_activated)
        preview._on_link_activated('其它.md')
        self.assertEqual(Path(spy[0][0].toLocalFile()), self.folder / '其它.md')
        with patch('core.ai_module.pending_questions.card_project', return_value=str(self.root)):
            preview._on_link_activated('报告.md', 'card-1')
        self.assertEqual(Path(spy[1][0].toLocalFile()), self.root / '报告.md')
        preview._on_link_activated('javascript:alert(1)')
        self.assertEqual(len(spy), 2)
        preview.deleteLater()

    def test_native_link_navigation_emits_instead_of_replacing_the_document(self):
        signal = SimpleNamespace(emit=Mock())
        fake = SimpleNamespace(link_activated=signal)
        from PyQt6.QtWebEngineCore import QWebEnginePage
        target = QUrl('https://example.test/a')
        self.assertFalse(PreviewLinkPage.acceptNavigationRequest(
            fake, target, QWebEnginePage.NavigationType.NavigationTypeLinkClicked, True))
        signal.emit.assert_called_once_with(target)
        self.assertTrue(PreviewLinkPage.consume_rejected_link_load(fake))
        self.assertFalse(PreviewLinkPage.consume_rejected_link_load(fake))

    def test_console_errors_name_their_source_and_line(self):
        # 默认只打印 `js: <message>`：真机反复出现 "Unexpected token '.'" 却定位不到脚本
        from PyQt6.QtWebEngineCore import QWebEnginePage
        from ui.preview_link_page import console_error_text
        for source_id, expected in (('', 'about:blank'),
                                    ('data:text/html;charset=UTF-8,%3Chtml', 'page(setHtml)'),
                                    ('file:///C:/Temp/worknode_aiout_abc.html', 'worknode_aiout_abc.html')):
            with self.subTest(source_id=source_id):
                self.assertEqual(console_error_text("Uncaught SyntaxError: Unexpected token '.'", 3, source_id),
                                 "js: Uncaught SyntaxError: Unexpected token '.'  (@%s:3)" % expected)
        # 错误级经 qWarning 输出（与 Qt 默认实现同一通道，控制台里仍是 `js:` 开头）；
        # Chromium 把 runJavaScript 片段的错误记在页面名下，行号是片段内的行
        with patch('ui.preview_link_page.qWarning') as warn:
            PreviewLinkPage.javaScriptConsoleMessage(
                object(), QWebEnginePage.JavaScriptConsoleMessageLevel.ErrorMessageLevel, 'boom', 7,
                'data:text/html;charset=UTF-8,%3Chtml')
            warn.assert_called_once_with(b'js: boom  (@page(setHtml):7)')

    def test_console_unicode_survives_the_real_qt_logging_boundary(self):
        from PyQt6.QtCore import qInstallMessageHandler
        from PyQt6.QtWebEngineCore import QWebEnginePage

        messages = []
        previous = qInstallMessageHandler(lambda kind, context, message: messages.append(message))
        self.addCleanup(qInstallMessageHandler, previous)
        for text in ('[API CLI] post /api/v1/report → OK (22647ms) 中文 ✅',
                     'Failed: \\ud800 = ' + chr(0xd800)):
            PreviewLinkPage.javaScriptConsoleMessage(
                object(), QWebEnginePage.JavaScriptConsoleMessageLevel.ErrorMessageLevel,
                text, 8, 'file:///C:/报告/输出.html')
            expected = f'js: {text}  (@输出.html:8)'.encode('utf-8', errors='backslashreplace').decode('utf-8')
            self.assertEqual(messages[-1], expected)

    def test_console_resize_notices_are_deduplicated_without_hiding_other_errors(self):
        from PyQt6.QtWebEngineCore import QWebEnginePage

        page = SimpleNamespace(_reported_resize_notices=set())
        level = QWebEnginePage.JavaScriptConsoleMessageLevel.ErrorMessageLevel
        notices = ('ResizeObserver loop completed with undelivered notifications.',
                   'ResizeObserver loop limit exceeded')
        with patch('ui.preview_link_page.qWarning') as warn:
            for message in notices:
                for _ in range(3):
                    PreviewLinkPage.javaScriptConsoleMessage(page, level, message, 0, '1')
            self.assertEqual(warn.call_count, 2)
            # A real script error mentioning ResizeObserver must remain visible every time.
            for _ in range(2):
                PreviewLinkPage.javaScriptConsoleMessage(page, level, 'ResizeObserver is not defined', 9, '1')
            self.assertEqual(warn.call_count, 4)
            page._reported_resize_notices.clear()  # loadStarted resets the page's notices.
            PreviewLinkPage.javaScriptConsoleMessage(page, level, notices[0], 0, '1')
            self.assertEqual(warn.call_count, 5)

    def test_rejected_native_navigation_keeps_the_existing_renderer_ready(self):
        page = SimpleNamespace(consume_rejected_link_load=Mock(return_value=True), runJavaScript=Mock())
        view = SimpleNamespace(web=SimpleNamespace(page=lambda: page), _load_count=1, _page_ready=False,
                               _needs_render=False, _last_task_items=[], _run_statuses={},
                               _recover_render=Mock(), _repush_pipeline_states=Mock(), _apply_pending_scroll=Mock(),
                               _restore_exec_results=Mock())
        MarkdownPreview._on_web_load_finished(view, False)
        self.assertTrue(view._page_ready)
        self.assertEqual(view._load_count, 0)
        view._recover_render.assert_not_called()
        view._apply_pending_scroll.assert_called_once()
        page.consume_rejected_link_load.return_value = False
        MarkdownPreview._on_web_load_finished(view, False)
        view._recover_render.assert_called_once()

    def test_consumer_binding_is_idempotent_and_new_tabs_do_not_replace_source(self):
        tabs = QTabWidget()
        preview = FakePreview()
        preview._buffer = '保留原文'
        tabs.addTab(preview, '原页')
        bind_preview_links(preview, tabs)
        bind_preview_links(preview, tabs)
        preview._document_link_receiver.page_factory = FakeLinkPage
        target = QUrl('https://example.test/doc')
        preview.link_activated.emit(target)
        self.assertEqual(tabs.count(), 2)
        self.assertIs(tabs.widget(0), preview)
        self.assertEqual(preview._buffer, '保留原文')
        self.assertEqual(tabs.currentWidget().target, target)
        close = tabs.tabBar().tabButton(1, QTabBar.ButtonPosition.RightSide)
        close.click()
        self.assertEqual(tabs.count(), 1)
        self.assertIs(tabs.currentWidget(), preview)
        tabs.deleteLater()

    def test_consumers_without_tabs_open_a_shared_document_window(self):
        source = FakePreview()
        receiver = PreviewLinkReceiver(source, page_factory=FakeLinkPage)
        first = receiver.open(QUrl('https://example.test/one'))
        window = source._document_links_window
        second = receiver.open(QUrl('https://example.test/two'))
        self.assertEqual(window.tabs.count(), 2)
        self.assertIs(window.tabs.widget(0), first)
        self.assertIs(window.tabs.currentWidget(), second)
        window.close()
        source.deleteLater()

    def test_resetting_session_tabs_disposes_link_pages_and_old_previews(self):
        from ui.components.ai_output_tabs import AIOutputTabs
        tabs = AIOutputTabs(preview_factory=FakePreview)
        tabs.load_sessions(str(self.root))
        source = tabs.main_preview()
        source._document_link_receiver.page_factory = FakeLinkPage
        linked = source._document_link_receiver.open(QUrl('https://example.test/doc'))
        self.assertEqual(tabs.count(), 2)
        tabs.clear()
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        self.assertEqual(tabs.count(), 0)
        self.assertTrue(sip.isdeleted(source))
        self.assertTrue(sip.isdeleted(linked))
        tabs.deleteLater()

    def test_markdown_loads_in_its_own_context_and_follow_up_links_open_another_page(self):
        target = self.folder / '子目录' / '设计.md'
        target.parent.mkdir()
        target.write_text('\ufeff# 设计\n[下一页](../下一页.md)', encoding='utf-8')
        source, tabs = FakePreview(), QTabWidget()
        source._project_path = str(self.root)
        page = LinkDocumentPage(QUrl.fromLocalFile(str(target)), source, tabs, preview_factory=FakePreview)
        self.assertEqual(page.content._document_path, str(target))
        self.assertEqual(page.content._project_path, str(self.root))
        self.assertTrue(page.content._buffer.startswith('# 设计'))
        page.content._document_link_receiver.page_factory = FakeLinkPage
        page.content.link_activated.emit(resolve_document_link('../下一页.md', page.content._document_path))
        self.assertEqual(Path(tabs.currentWidget().target.toLocalFile()), self.folder / '下一页.md')
        page.deleteLater()
        tabs.deleteLater()
        source.deleteLater()

    def test_anchor_copy_and_text_files_and_missing_document_errors(self):
        source = FakePreview()
        source._buffer, source._project_path = '# 内存文档', str(self.root)
        page = LinkDocumentPage(QUrl('#内存文档'), source, preview_factory=FakePreview)
        self.assertEqual(page.content._buffer, source._buffer)
        page.content.web.loadFinished.emit(True)
        self.assertIn('scrollIntoView', page.content.web.page().runJavaScript.call_args.args[0])
        source._buffer = 'The source has since changed'
        page.reload()
        self.assertEqual(page.content._buffer, '# 内存文档')
        text = self.folder / '记录.txt'
        text.write_text('中文文本', encoding='utf-8')
        plain = LinkDocumentPage(QUrl.fromLocalFile(str(text)))
        self.assertEqual(plain.content.toPlainText(), '中文文本')
        bad = LinkDocumentPage(QUrl.fromLocalFile(str(self.root / '不存在.md')))
        self.assertIsNone(bad.content)
        self.assertFalse(bad.error.isHidden())
        for widget in (source, page, plain, bad):
            widget.deleteLater()

    def test_web_and_pdf_pages_load_urls_without_an_application_bridge(self):
        pdf = self.folder / '文档.pdf'
        pdf.write_bytes(b'%PDF fixture')
        for url in (QUrl('https://example.test/path?q=1'), QUrl.fromLocalFile(str(pdf))):
            with self.subTest(url=url), patch('ui.preview_link_page.PreviewLinkPage', FakeNativePage):
                page = LinkDocumentPage(url, web_factory=FakeWeb)
                self.assertEqual(page.content.url, url)
                self.assertFalse(hasattr(page.content.page(), 'setWebChannel'))
                page.deleteLater()

    def test_bom_encoded_markdown_and_text_links_load_without_changing_the_file(self):
        text = '# 中文文档\r\n链接内容与 emoji 🙂\r\n'
        for suffix in ('.md', '.txt'):
            for encoding in ('utf-8-sig', 'utf-16', 'utf-32'):
                with self.subTest(suffix=suffix, encoding=encoding):
                    path = self.folder / ('文档' + suffix)
                    original = text.encode(encoding)
                    path.write_bytes(original)
                    page = LinkDocumentPage(QUrl.fromLocalFile(str(path)), preview_factory=FakePreview)
                    self.assertTrue(page.error.isHidden(), page.error.text())
                    if suffix == '.md':
                        self.assertEqual(page.content._buffer, text)
                    else:
                        self.assertEqual(page.content.toPlainText(), text.replace('\r\n', '\n'))
                    self.assertEqual(path.read_bytes(), original)
                    page.deleteLater()

    def test_malformed_text_reports_error_and_can_be_reloaded_after_repair(self):
        path = self.folder / '记录.txt'
        path.write_bytes(b'\xff\xfe\x00')
        page = LinkDocumentPage(QUrl.fromLocalFile(str(path)))
        self.assertFalse(page.error.isHidden())
        self.assertIsNone(page.content)
        path.write_bytes('修复后的文本'.encode('utf-16'))
        page.reload()
        self.assertTrue(page.error.isHidden())
        self.assertEqual(page.content.toPlainText(), '修复后的文本')
        page.deleteLater()


if __name__ == '__main__':
    unittest.main()
