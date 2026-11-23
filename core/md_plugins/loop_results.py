"""Read-only Markdown conclusions, shared by web preview and native history."""
from html import escape
from html.parser import HTMLParser
from urllib.parse import urlsplit
from core.markdown.rendering import markdown_to_html


class SafeResults(HTMLParser):
    tags = set('p br hr h1 h2 h3 h4 h5 h6 ul ol li strong em b i del blockquote pre code table thead tbody tr th td a details summary'.split())

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag not in self.tags:
            self.parts.append(escape(self.get_starttag_text()))
            return
        attributes = ''
        for key, value in attrs:
            if tag == 'a' and key == 'href' and value:
                try:
                    safe = urlsplit(value).scheme.lower() in ('', 'http', 'https', 'file', 'mailto')
                except ValueError:
                    safe = False
                if safe:
                    attributes += ' href="' + escape(value, quote=True) + '"'
        self.parts.append('<'+tag+attributes+'>')

    def handle_endtag(self, tag):
        if tag in self.tags and tag not in ('br', 'hr'):
            self.parts.append('</'+tag+'>')
        elif tag not in self.tags:
            self.parts.append(escape('</'+tag+'>'))

    def handle_data(self, text):
        self.parts.append(escape(text))


def render_conclusions(row):
    from .loop_completion import task_conclusion
    parts = []
    records = {r['node']:r for r in row.get('results', [])}
    for node, change in row.get('node_overrides', {}).items():
        if change.get('reason'):
            records[node] = dict(node=node, result=change['reason'])
        elif change.get('completion'):
            records.setdefault(node, change['completion'])
    for record in records.values():
        parts.append('<h3>'+escape(record['node'])+'</h3>')
        parts.append(markdown_to_html(task_conclusion(record['result']), extensions=['fenced_code', 'tables', 'sane_lists']))
    if row.get('error'):
        parts.append('<p>'+escape(row['error'])+'</p>')
        if row.get('last_attempt'):
            parts.append('<h3>未通过验收的答复</h3>'+markdown_to_html(task_conclusion(row['last_attempt']['result']), extensions=['fenced_code','tables']))
    sanitizer = SafeResults()
    sanitizer.feed(''.join(parts))
    return ''.join(sanitizer.parts)
