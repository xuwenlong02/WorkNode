"""Host-owned pages for local documents and web links from Markdown previews."""
from ui.i18n import tr
import json
from pathlib import Path

from PyQt6.QtCore import QObject, Qt, QUrl
from ui.widgets.qt import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QTabBar,
    QTabWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from core.documents.text_files import read_text_file
from ui.document_links import bind_preview_links, resolve_document_link

_MARKDOWN = {'.md', '.markdown', '.mdown'}
_BROWSER = {'.html', '.htm', '.pdf', '.svg', '.png', '.jpg', '.jpeg', '.gif', '.webp', '.bmp'}
_TEXT = {'.txt', '.log', '.json', '.json5', '.yaml', '.yml', '.toml', '.xml', '.csv', '.ini',
         '.py', '.js', '.ts', '.tsx', '.jsx', '.css', '.dart', '.kt', '.java', '.c', '.cpp', '.h', '.sh', '.ps1'}


class LinkDocumentPage(QWidget):
    def __init__(self, target, source=None, tabs=None, parent=None, *, preview_factory=None, web_factory=None):
        super().__init__(parent)
        self.target, self.tabs = QUrl(target), tabs
        self._source_markdown = getattr(source, '_buffer', '')
        self._source_document_path = getattr(source, '_document_path', '')
        self._source_project_path = getattr(source, '_project_path', '')
        self._preview_factory, self._web_factory = preview_factory, web_factory
        self.content = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        bar = QHBoxLayout()
        self.address = QLineEdit(self.target.toDisplayString(QUrl.UrlFormattingOption.PreferLocalFile))
        self.address.setReadOnly(True)
        bar.addWidget(self.address, 1)
        refresh = QPushButton(tr('重新加载'))
        refresh.clicked.connect(self.reload)
        bar.addWidget(refresh)
        layout.addLayout(bar)
        self.error = QLabel()
        self.error.setWordWrap(True)
        self.error.hide()
        layout.addWidget(self.error)
        self.body = QVBoxLayout()
        layout.addLayout(self.body, 1)
        self.reload()

    def reload(self):
        if self.content is not None:
            self.body.removeWidget(self.content)
            self.content.deleteLater()
            self.content = None
        self.error.hide()
        try:
            if self.target.scheme() in ('http', 'https'):
                self._browser()
            elif self.target.isRelative() and self.target.fragment() and not self.target.path():
                self._markdown(self._source_markdown, self._source_document_path)
            elif self.target.isLocalFile():
                path = Path(self.target.toLocalFile())
                if not path.is_file():
                    raise OSError('文档不存在或链接指向目录：' + str(path))
                if path.suffix.lower() in _MARKDOWN:
                    self._markdown(read_text_file(path), str(path))
                elif path.suffix.lower() in _BROWSER:
                    self._browser()
                elif path.suffix.lower() in _TEXT or not path.suffix:
                    text = read_text_file(path)
                    self.content = QPlainTextEdit()
                    self.content.setReadOnly(True)
                    self.content.setPlainText(text)
                else:
                    raise ValueError('此类文件暂不支持在页面内预览：' + str(path))
            else:
                raise ValueError('不支持此链接：' + self.target.toDisplayString())
        except (OSError, UnicodeError, ValueError) as error:
            self.error.setText('无法打开链接：' + str(error))
            self.error.show()
        if self.content is not None:
            self.body.addWidget(self.content, 1)

    def _markdown(self, text, path):
        if self._preview_factory is None:
            from ui.widgets.markdown_preview import MarkdownPreview
            self._preview_factory = MarkdownPreview
        preview = self._preview_factory()
        self.content = preview
        project = self._source_project_path or (str(Path(path).parent) if path else '')
        preview.set_project_path(project)
        preview.set_document_path(path)
        bind_preview_links(preview, self.tabs)
        fragment = self.target.fragment()
        if fragment:
            def scroll(ok):
                if ok:
                    preview.web.page().runJavaScript(
                        '(function(id) { var el = document.getElementById(id) || '
                        'Array.from(document.getElementsByName(id))[0]; if (el) el.scrollIntoView(); })('
                        + json.dumps(fragment) + ')')
            preview.web.loadFinished.connect(scroll)
        preview.set_markdown(text)

    def _browser(self):
        from PyQt6.QtWebEngineCore import QWebEngineSettings
        from PyQt6.QtWebEngineWidgets import QWebEngineView

        from ui.preview_link_page import PreviewLinkPage
        view = self._web_factory() if self._web_factory else QWebEngineView()
        self.content = view
        page = PreviewLinkPage(view)
        self._web_receiver = PreviewLinkReceiver(self, self.tabs)
        page.link_activated.connect(self._web_receiver.open)
        view.setPage(page)
        view.settings().setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessFileUrls, True)
        view.settings().setAttribute(QWebEngineSettings.WebAttribute.PdfViewerEnabled, True)
        view.settings().setAttribute(QWebEngineSettings.WebAttribute.PluginsEnabled, True)
        view.setUrl(self.target)


class LinkPagesWindow(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent, Qt.WindowType.Window)
        self.setWindowTitle(tr('文档与链接'))
        self.resize(1000, 760)
        layout = QVBoxLayout(self)
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)


def _close_page(tabs, page):
    index = tabs.indexOf(page)
    if index < 0:
        return
    close = tabs.tabBar().tabButton(index, QTabBar.ButtonPosition.RightSide)
    if close:
        close.deleteLater()
    tabs.removeTab(index)
    page.deleteLater()


class PreviewLinkReceiver(QObject):
    """One consumer binding; child pages bind their own links recursively."""
    def __init__(self, preview, tabs=None, page_factory=None):
        super().__init__(preview)
        self.preview, self.page_factory = preview, page_factory or LinkDocumentPage
        self.set_destination(tabs)

    def set_destination(self, tabs):
        self.tabs = tabs
        self.local_file_handler = getattr(tabs, 'local_file_link_handler', None)

    def open(self, target):
        if not isinstance(target, QUrl):
            target = resolve_document_link(target, getattr(self.preview, '_document_path', ''),
                                           getattr(self.preview, '_project_path', ''))
        if target.isEmpty() or not target.isValid() or target.scheme() not in ('', 'file', 'http', 'https'):
            return None
        if target.isLocalFile() and self.local_file_handler is not None:
            # 返回 False = 处理器明确不接（如文档页只认 Office/PDF），落回默认链接页；
            # None/True = 已消费（AIOutputTabs 的信号 emit 等既有处理器都返回 None）。
            handled = self.local_file_handler(target)
            if handled is not False:
                return None
        tabs, window = self.tabs, None
        if tabs is None:
            owner = self.preview.window()
            window = getattr(owner, '_document_links_window', None)
            if window is None:
                window = LinkPagesWindow(owner)
                owner._document_links_window = window
            tabs = window.tabs
        page = self.page_factory(target, source=self.preview, tabs=tabs, parent=tabs)
        label = Path(target.toLocalFile()).name if target.isLocalFile() else target.host() or '文档'
        index = tabs.addTab(page, label[:32])
        tabs.setTabToolTip(index, target.toDisplayString(QUrl.UrlFormattingOption.PreferLocalFile))
        close = QToolButton(tabs)
        close.setText('×')
        close.setToolTip(tr('关闭链接页面'))
        close.setAccessibleName(tr('关闭链接页面'))
        close.clicked.connect(lambda: _close_page(tabs, page))
        tabs.tabBar().setTabButton(index, QTabBar.ButtonPosition.RightSide, close)
        tabs.setCurrentWidget(page)
        if window is not None:
            window.show()
            window.raise_()
            window.activateWindow()
        return page
