"""Native stand-in for WebEngine; uses the actual standard-document HTML renderer."""
from PyQt6.QtCore import QUrl, pyqtSignal
from PyQt6.QtWidgets import QTextBrowser

from core.markdown.documents import render_document_markdown
from ui.widgets.markdown_preview import MarkdownPreview


class NativeDocumentPreview(QTextBrowser):
    link_activated = pyqtSignal(QUrl)

    def __init__(self, parent=None, *, standard_document=False):
        super().__init__(parent)
        self._standard_document = standard_document
        self._document_url = self._document_path = self._project_path = self._buffer = ''
        self.render_count = 0
        self.setOpenLinks(False)
        self.anchorClicked.connect(self.activate)

    def set_document_url(self, url):
        self._document_url = url

    def set_markdown(self, text):
        self._buffer = text
        self.render_count += 1
        self.setHtml(render_document_markdown(text, self._document_url))

    def clear(self):
        self._buffer = ''
        super().clear()

    def loadResource(self, resource_type, url):
        return None

    def activate(self, url):
        MarkdownPreview._on_link_activated(self, url.toString() if isinstance(url, QUrl) else url)
