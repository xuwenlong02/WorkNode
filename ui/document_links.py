"""Document-link resolution and the consumer-side navigation binding."""
import os
import re
from urllib.parse import unquote

from PyQt6.QtCore import QUrl


def resolve_document_link(href, document_path='', project_path=''):
    """Resolve against the document, never WebEngine's temporary HTML file."""
    href = (href.toString(QUrl.ComponentFormattingOption.FullyEncoded) if isinstance(href, QUrl) else str(href)).strip()
    if not href:
        return QUrl()
    if re.match(r'^/?[a-zA-Z]:[/\\]', href) or href.startswith('\\\\'):
        path, _, fragment = href.partition('#')
        path, _, query = path.partition('?')
        if re.match(r'^/[a-zA-Z]:/', path):
            path = path[1:]
        result = QUrl.fromLocalFile(unquote(path.replace('\\', '/')))
        result.setQuery(query)
        result.setFragment(unquote(fragment))
        return result
    url = QUrl(href.replace('\\', '/'))
    if url.scheme() and url.scheme().lower() not in ('file', 'http', 'https'):
        from core.documents.source_links import parse_source_link
        # QUrl reads "main.py:20" as a URI scheme unless it has a relative
        # prefix. Source-location parsing distinguishes it from real schemes.
        if parse_source_link(href) is not None:
            url = QUrl('./' + href.replace('\\', '/'))
    if href.startswith('//'):
        url.setScheme('https')
    if not url.isValid() or url.scheme().lower() not in ('', 'file', 'http', 'https'):
        return QUrl()
    if not url.isRelative():
        return url
    if href.startswith('#') and not document_path:
        return url  # The receiver opens a copy of this in-memory document.
    base = (QUrl.fromLocalFile(os.path.abspath(document_path)) if document_path else
            QUrl.fromLocalFile(os.path.abspath(project_path or os.curdir) + os.sep))
    return base.resolved(url)


def bind_preview_links(preview, tabs=None):
    """Consumers share one receiver; binding again updates its destination."""
    signal = getattr(preview, 'link_activated', None)
    if signal is None:
        return  # Lightweight preview factories may implement display only.
    receiver = getattr(preview, '_document_link_receiver', None)
    if receiver is None:
        from ui.link_pages import PreviewLinkReceiver
        receiver = PreviewLinkReceiver(preview, tabs)
        preview._document_link_receiver = receiver
        signal.connect(receiver.open)
    else:
        receiver.set_destination(tabs)


def set_preview_document(preview, path):
    """Set source context on full previews and optional injected renderers."""
    setter = getattr(preview, 'set_document_path', None)
    if setter is not None:
        setter(path)
