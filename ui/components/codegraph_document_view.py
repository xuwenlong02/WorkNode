"""Themed, read-only Markdown with a raw view, without a browser process."""
from ui.i18n import tr
from pathlib import Path
import weakref
from PyQt6 import sip
from PyQt6.QtCore import Qt, QUrl, QVariant
from PyQt6.QtGui import QDesktopServices, QTextDocument, QTextCursor
from ui.widgets.qt import QApplication, QWidget, QVBoxLayout, QTabWidget, QTextBrowser, QPlainTextEdit, QDialog, QDialogButtonBox, QStyle
from ui.widgets.theme import THEMES, on_theme_apply, markdown_document_css
from .codegraph_documents import code, evidence_markdown


class _MarkdownBrowser(QTextBrowser):
    def loadResource(self, kind, url):
        # Reading a document never triggers network or local image retrieval.
        if kind == QTextDocument.ResourceType.ImageResource:
            return QVariant()
        return super().loadResource(kind, url)


class GraphDocumentView(QWidget):
    def __init__(self, placeholder='', parent=None):
        super().__init__(parent)
        self._markdown = ''
        self._base = Path.cwd()
        self._base_url = QUrl.fromLocalFile(str(self._base) + '/')
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.tabs = QTabWidget()
        self.browser = _MarkdownBrowser()
        self.browser.setObjectName('graphMarkdownDocument')
        self.browser.setReadOnly(True)
        self.browser.setOpenLinks(False)
        self.browser.setOpenExternalLinks(False)
        self.browser.setPlaceholderText(placeholder)
        self.browser.document().setDocumentMargin(14)
        self.browser.anchorClicked.connect(self._open_link)
        self.raw = QPlainTextEdit()
        self.raw.setObjectName('graphCodeBlock')
        self.raw.setReadOnly(True)
        self.raw.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.raw.setPlaceholderText(placeholder)
        self.tabs.addTab(self.browser, tr('阅读'))
        self.tabs.addTab(self.raw, tr('原文'))
        layout.addWidget(self.tabs)
        reference = weakref.ref(self)
        def apply(theme):
            widget = reference()
            if widget is not None and not sip.isdeleted(widget):
                widget._apply_theme(theme)
        on_theme_apply(apply)
        self._apply_theme()

    def _apply_theme(self, theme=None):
        theme = theme or THEMES['dark' if QApplication.palette().window().color().lightness() < 128 else 'light']
        self.browser.document().setDefaultStyleSheet(markdown_document_css(theme))
        if self._markdown:
            scroll = self.browser.verticalScrollBar().value()
            self._render()
            self.browser.verticalScrollBar().setValue(scroll)

    def _render(self):
        document = self.browser.document()
        document.setMarkdown(self._markdown, QTextDocument.MarkdownFeature.MarkdownDialectGitHub | QTextDocument.MarkdownFeature.MarkdownNoHTML)
        # Qt's Markdown importer sets formats directly. Reapply the shared HTML
        # typography so code blocks, tables and links use the active theme.
        self.browser.setHtml(document.toHtml())
        self.browser.moveCursor(QTextCursor.MoveOperation.Start)
        self.browser.verticalScrollBar().setValue(0)

    def set_document(self, markdown, raw=None, base=None):
        self._markdown = markdown or ''
        if base:
            if str(base).startswith(('http://', 'https://')):
                self._base_url = QUrl(str(base))
            else:
                self._base = Path(base).resolve()
                self._base_url = QUrl.fromLocalFile(str(self._base) + '/')
        self.browser.document().setBaseUrl(self._base_url)
        self._render()
        self.raw.setPlainText(markdown if raw is None else raw)

    def setPlainText(self, text):
        self.set_document(text, raw=text)

    def setText(self, text):
        self.set_document(text)

    def toPlainText(self):
        return self.raw.toPlainText()

    def clear(self):
        self.set_document('')

    def show_evidence(self, evidence, base=None):
        details = evidence.get('details') or {}
        documents = details.get('documentation')
        if base and isinstance(documents, list) and documents:
            path = Path(documents[0]['file'])
            base = (path if path.is_absolute() else Path(base) / path).parent
        self.set_document(evidence_markdown(evidence), raw=evidence.get('status', '') + '\n\n' + evidence.get('source', ''), base=base)

    def _open_link(self, url):
        if url.toString().startswith('#'):
            self.browser.scrollToAnchor(url.fragment())
            return
        if not url.scheme():
            url = self._base_url.resolved(url)
        if url.scheme() in ('http', 'https'):
            QDesktopServices.openUrl(url)
            return
        if url.scheme() not in ('', 'file'):
            return
        path = Path(url.toLocalFile()) if url.isLocalFile() else self._base / url.path()
        path = path.resolve()
        if not path.is_file():
            self.browser.setToolTip('文件不存在：' + str(path))
            return
        # Explicit clicks open text inside the app, including source scripts.
        try:
            with path.open('r', encoding='utf-8', errors='replace') as stream:
                text = stream.read(128 * 1024)
        except OSError as error:
            self.browser.setToolTip(str(error))
            return
        dialog = QDialog(self)
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        dialog.setWindowTitle(path.name)
        dialog.resize(850, 650)
        layout = QVBoxLayout(dialog)
        view = GraphDocumentView(parent=dialog)
        view.set_document(text if path.suffix.lower() == '.md' else code(text), raw=text, base=path.parent)
        layout.addWidget(view, 1)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        button = buttons.button(QDialogButtonBox.StandardButton.Close)
        button.setText(tr('关闭'))
        button.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_DialogCloseButton))
        buttons.rejected.connect(dialog.close)
        layout.addWidget(buttons)
        dialog.show()
