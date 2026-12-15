"""Read-only standard documents, using the shared MarkdownPreview renderer."""
from ui.widgets.qt import QVBoxLayout, QWidget

from ui.document_links import bind_preview_links


class MarkdownDocument(QWidget):
    def __init__(self, parent=None, *, preview_factory=None, link_tabs=None):
        super().__init__(parent)
        if preview_factory is None:
            from ui.widgets.markdown_preview import MarkdownPreview
            preview_factory = MarkdownPreview
        self.preview = preview_factory(self, standard_document=True)
        self.source_url = ''
        self._displayed = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.preview)
        bind_preview_links(self.preview, link_tabs)

    def show_markdown(self, markdown, source_url):
        if self._displayed == (markdown, source_url):
            return
        self.source_url = source_url
        self.preview.set_document_url(source_url)
        self.preview.set_markdown(markdown)
        self._displayed = (markdown, source_url)

    def clear(self):
        self.source_url = ''
        self._displayed = None
        self.preview.set_document_url('')
        self.preview.clear()
