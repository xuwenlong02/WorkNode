"""Generate review diffs from verified source spans, never model-provided offsets."""
import difflib
import re
from html import escape


def comparison_rows(source, updated, context=3):
    """Aligned old/new lines; unchanged gaps can be expanded independently."""
    old, new = source.splitlines(keepends=True), updated.splitlines(keepends=True)
    rows = []
    added = removed = 0
    ops = difflib.SequenceMatcher(None, old, new, autojunk=False).get_opcodes()
    for pos, (tag, a, b, c, d) in enumerate(ops):
        if tag == 'equal':
            count = b - a
            before = min(context, count) if pos > 0 else 0
            after = min(context, count - before) if pos < len(ops) - 1 else 0
            for i in range(before):
                rows.append(('equal', a+i+1, old[a+i], c+i+1, new[c+i]))
            if count > before + after:
                hidden = [('equal', a+i+1, old[a+i], c+i+1, new[c+i])
                          for i in range(before, count-after)]
                rows.append(('gap', f'{a}:{b}', hidden))
            for i in range(count-after, count):
                rows.append(('equal', a+i+1, old[a+i], c+i+1, new[c+i]))
        else:
            removed += b-a
            added += d-c
            for i in range(max(b-a, d-c)):
                rows.append((tag, a+i+1 if a+i < b else None,
                             old[a+i] if a+i < b else '',
                             c+i+1 if c+i < d else None,
                             new[c+i] if c+i < d else ''))
    return rows, added, removed


def comparison_html(rows, expanded):
    """One table keeps wrapped lines and both sides vertically synchronized."""
    body = []
    def line(row):
        tag, left_no, left, right_no, right = row
        cells = []
        for number, value, sign, color in ((left_no, left, '-', '#ffebe9'),
                                           (right_no, right, '+', '#dafbe1')):
            changed = tag != 'equal' and number is not None
            bg = color if changed else ('#f6f8fa' if number is None else '#ffffff')
            text = escape(value.rstrip('\r\n')).replace('\t', '    ')
            # Preserve spaces while allowing long lines to wrap inside each half.
            text = re.sub(r' {2,}|^ +', lambda m: '&nbsp;' * len(m.group()), text)
            if number is not None and not value.endswith(('\n', '\r')):
                text += '<br><span style="color:#687080">\\ 文件末尾无换行</span>'
            cells.append(f'<td width="5%" bgcolor="{bg}" style="color:#8c959f">{number or ""}</td>'
                         f'<td width="45%" bgcolor="{bg}">{sign if changed else ""}{text}</td>')
        body.append('<tr>' + ''.join(cells) + '</tr>')
    for row in rows:
        if row[0] != 'gap':
            line(row)
            continue
        _, key, hidden = row
        opened = key in expanded
        label = f'收起 {len(hidden)} 行未修改原文' if opened else f'展开 {len(hidden)} 行未修改原文'
        body.append(f'<tr><td colspan="4" bgcolor="#eef3fa"><a href="gap:{key}">{label}</a></td></tr>')
        if opened:
            for item in hidden:
                line(item)
    return ('<html><body style="color:#24292f;font-family:Consolas,monospace;">'
            '<table width="100%" cellspacing="0" cellpadding="5">'
            '<tr><th colspan="2" width="50%" bgcolor="#f6f8fa">修改前</th>'
            '<th colspan="2" width="50%" bgcolor="#f6f8fa">修改后</th></tr>'
            + ''.join(body) + '</table></body></html>')


def location(source, span):
    if span is None:
        return '未定位'
    start, end = span
    def point(offset):
        return source.count('\n', 0, offset) + 1, offset - source.rfind('\n', 0, offset)
    line, column = point(start)
    last_line, last_column = point(end)
    return f'第 {line} 行第 {column} 列 → 第 {last_line} 行第 {last_column} 列（结束位置不含）'


def diff_html(source, span, replacement, filename):
    if span is None:
        return '<p>原文未唯一定位，无法生成可应用的差异。</p>'
    start, end = span
    updated = source[:start] + replacement + source[end:]
    lines = list(difflib.unified_diff(source.splitlines(keepends=True), updated.splitlines(keepends=True),
                                    fromfile=filename, tofile=filename, n=3))
    if not lines:
        return '<p>与原文相同，没有修改。</p>'
    rows = []
    for line in lines:
        color = '#dafbe1' if line.startswith('+') and not line.startswith('+++') else (
            '#ffebe9' if line.startswith('-') and not line.startswith('---') else '#f6f8fa')
        rows.append(f'<tr><td bgcolor="{color}"><pre style="margin:0;color:#24292f">{escape(line.rstrip(chr(10)))}</pre></td></tr>')
        if not line.endswith('\n'):
            rows.append('<tr><td>\\ 文件末尾无换行</td></tr>')
    return '<table cellspacing="0" cellpadding="3" width="100%">' + ''.join(rows) + '</table>'
