"""Standard Markdown documents with presentational HTML and remote asset context.

External READMEs use the same browser renderer as local documents, but do not
expand WorkNode commands, plugins or local-file references.
"""
import re
from html import escape
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit, urlunsplit

from .rendering import markdown_to_html

from .linkify import auto_link_urls

_TAGS = frozenset([
    'p', 'br', 'hr', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'div', 'span',
    'section', 'article', 'header', 'footer', 'a', 'img', 'picture', 'source',
    'kbd', 'samp', 'tt', 'pre', 'code', 'b', 'strong', 'i', 'em', 'del', 's',
    'strike', 'u', 'ins', 'sub', 'sup', 'abbr', 'blockquote', 'q', 'ul', 'ol',
    'li', 'dl', 'dt', 'dd', 'table', 'thead', 'tbody', 'tfoot', 'tr', 'th', 'td',
    'caption', 'colgroup', 'col', 'details', 'summary', 'figure', 'figcaption',
    'video', 'audio',
])
_VOID = frozenset(['br', 'hr', 'img', 'source', 'col'])
_DROP = frozenset(['script', 'style', 'iframe', 'object', 'embed', 'template', 'textarea', 'form', 'button', 'svg', 'math', 'head'])
_DROP_VOID = frozenset(['base', 'meta', 'link', 'input', 'embed'])
_RESERVED_IDS = frozenset(('content-container', 'bridge', 'qt', 'QWebChannel'))


def document_url(value, source_url='', *, image=False):
    """Repository links use blob pages; images use their raw file URLs."""
    value = re.sub(r'[\x00-\x1f\x7f]', '', str(value or '').strip())
    if not value:
        return ''
    if value.startswith('#') and not image:
        return value
    if image and re.fullmatch(r'data:image/(?:png|gif|jpe?g|webp);base64,[A-Za-z0-9+/=]+', value):
        return value
    try:
        parts = urlsplit(value)
        if parts.scheme and parts.scheme.lower() not in ('http', 'https'):
            return ''
        base = source_url
        if image:
            parsed = urlsplit(base)
            if parsed.hostname == 'github.com' and '/blob/' in parsed.path:
                base = urlunsplit(('https', 'raw.githubusercontent.com', parsed.path.replace('/blob/', '/', 1), '', ''))
            elif parsed.hostname == 'gitee.com' and '/blob/' in parsed.path:
                base = urlunsplit(('https', 'gitee.com', parsed.path.replace('/blob/', '/raw/', 1), '', ''))
        resolved = urljoin(base, value)
        parsed = urlsplit(resolved)
        return resolved if parsed.scheme.lower() in ('http', 'https') and parsed.netloc else ''
    except ValueError:
        return ''


class _DocumentHTML(HTMLParser):
    def __init__(self, source_url):
        super().__init__(convert_charrefs=False)
        self.source_url, self.parts, self.suppressed = source_url, [], []

    def handle_starttag(self, tag, attrs):
        if tag in _DROP_VOID:
            return
        if self.suppressed or tag in _DROP:
            if tag not in _VOID:
                self.suppressed.append(tag)
            return
        if tag not in _TAGS:
            return
        clean = []
        for key, value in attrs:
            if key in ('href', 'src', 'poster') and value:
                if (key == 'href' and tag != 'a') or (key != 'href' and tag not in ('img', 'source', 'video', 'audio')):
                    continue
                value = document_url(value, self.source_url, image=key != 'href')
                if not value:
                    continue
            elif key in ('title', 'alt', 'aria-label', 'lang'):
                value = value or ''
            elif key in ('width', 'height', 'colspan', 'rowspan', 'span', 'start'):
                if not re.fullmatch(r'\d{1,5}%?', value or ''):
                    continue
            elif key in ('align', 'valign', 'dir'):
                if value not in ('left', 'right', 'center', 'justify', 'top', 'middle', 'bottom', 'baseline', 'ltr', 'rtl', 'auto'):
                    continue
            elif key == 'id':
                if (not value or not re.fullmatch(r'[\w:.-]+', value) or value in _RESERVED_IDS
                        or value.startswith(('wb-', 'ask-', 'perm-', 'chg-', 'flow-', 'task-', 'run-'))):
                    continue
            elif key == 'class' and tag == 'code':
                value = ' '.join(item for item in (value or '').split() if re.fullmatch(r'language-[\w+.-]+', item))
                if not value:
                    continue
            elif key in ('open', 'controls', 'muted', 'loop'):
                value = ''
            else:
                continue
            clean.append(f' {key}="{escape(value, quote=True)}"')
        self.parts.append('<' + tag + ''.join(clean) + '>')

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in _VOID and tag not in _DROP_VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if self.suppressed:
            if tag in self.suppressed:
                index = len(self.suppressed) - 1 - self.suppressed[::-1].index(tag)
                del self.suppressed[index:]
        elif tag in _TAGS and tag not in _VOID:
            self.parts.append('</' + tag + '>')

    def handle_data(self, value):
        if not self.suppressed:
            self.parts.append(escape(value, quote=False))

    def handle_entityref(self, name):
        if not self.suppressed:
            self.parts.append('&' + name + ';')

    def handle_charref(self, name):
        if not self.suppressed:
            self.parts.append('&#' + name + ';')


def render_document_markdown(source, source_url=''):
    html = markdown_to_html(auto_link_urls(source), extensions=[
        'extra', 'tables', 'fenced_code', 'toc', 'sane_lists', 'nl2br'])
    document = _DocumentHTML(source_url)
    document.feed(html)
    document.close()
    return ''.join(document.parts)
