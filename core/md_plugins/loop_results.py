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


def _conclusion(record):
    from .loop_completion import task_conclusion
    from .node_parameters import value_text

    # Older checkpoints only include the raw response and its acceptance receipt.
    acceptance = record.get('acceptance') or {}
    report = record.get('report') or task_conclusion(record['result']) or acceptance.get('summary', '')
    parts = ['<h3>' + escape(record['node']) + '</h3>']
    for label, values in [('输入参数', record.get('inputs')),
                          ('输出参数', record.get('outputs', acceptance.get('outputs')))]:
        if isinstance(values, dict) and values:
            parts.append('<h4>' + label + '</h4><pre>' + escape(value_text(values)) + '</pre>')
    if report:
        parts.append('<h4>结论报告</h4>')
        parts.append(markdown_to_html(report, extensions=['fenced_code', 'tables', 'sane_lists']))
    return ''.join(parts)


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
        parts.append(_conclusion(record))
    # 提示词或流程改过：本项还没有按新要求得出的结论时，把修改前的结论留作参考（不算进度）
    saved = row.get('earlier')
    if not row.get('results') and isinstance(saved, list):
        earlier = [r for r in saved if isinstance(r, dict) and isinstance(r.get('node'), str)
                   and isinstance(r.get('result'), str) and r['node'] not in records]
        if earlier:
            # 引用块 = 这套预览里「说明行」的惯用形态；结论区要过白名单净化（class 会被剥掉），样式只能靠标签本身
            parts.append(markdown_to_html(
                '> **提示词或流程改过**：下面是按修改前的要求得出的结论，仅作参考；本项需要重新执行。',
                extensions=['fenced_code', 'tables', 'sane_lists']))
            for record in earlier:
                parts.append(_conclusion(record))
    if row.get('error'):
        parts.append('<p>'+escape(row['error'])+'</p>')
        if row.get('last_attempt'):
            parts.append('<h3>未通过验收的答复</h3>'+markdown_to_html(task_conclusion(row['last_attempt']['result']), extensions=['fenced_code','tables']))
    sanitizer = SafeResults()
    sanitizer.feed(''.join(parts))
    return ''.join(sanitizer.parts)
