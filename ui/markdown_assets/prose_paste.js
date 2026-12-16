// Keep paste synchronous: one browser edit replaces the selection, updates
// the Markdown draft through the usual input event and supports native undo.
function _plainHtml(text) {
    var escaped = document.createElement('div');
    escaped.textContent = text;
    return escaped.innerHTML.replace(/\r\n?|\n/g, '<br>');
}

function wbMarkdownTablePaste(text) {
    if (!text.includes('|') || !text.includes('\n')) return '';
    var tokens = marked.lexer(text, {gfm: true, breaks: true});
    if (!tokens.some(function(token) { return token.type === 'table'; })) return '';
    // Render only table tokens. Do not import arbitrary HTML or load resources
    // embedded in a cell. Other pasted paragraphs retain their literal text.
    var renderer = new marked.Renderer();
    renderer.html = function(token) {
        return /^<br\s*\/?>$/i.test(token.raw) ? '<br>' : _plainHtml(token.raw);
    };
    renderer.image = function(token) { return _plainHtml(token.raw); };
    var link = renderer.link;
    renderer.link = function(token) {
        return /^(?:https?:\/\/|mailto:)/i.test(token.href) ? link.call(this, token) : _plainHtml(token.text);
    };
    // The lexer omits reference definitions. Keep the source between tables
    // verbatim rather than rebuilding it from just the visible tokens.
    var parts = [], from = 0, cursor = 0;
    function plain(value) {
        if (value.trim()) parts.push('<p>' + _plainHtml(value.replace(/^\n+|\n+$/g, '')) + '</p>');
    }
    for (var token of tokens) {
        var at = text.indexOf(token.raw, cursor);
        if (at < 0) return '';
        cursor = at + token.raw.length;
        if (token.type !== 'table') continue;
        plain(text.slice(from, at));
        parts.push(marked.parser([token], {renderer: renderer, gfm: true}).trim());
        from = cursor;
    }
    plain(text.slice(from));
    return parts.join('');
}

function wbClipboardTableRows(text, html) {
    if (/<table[\s>]/i.test(html)) {
        // Parse in an inert template. Only cell text and breaks leave it.
        var template = document.createElement('template');
        template.innerHTML = html;
        var fragment = template.content;
        fragment.querySelectorAll('style,script,meta,title').forEach(function(el) { el.remove(); });
        var table = fragment.querySelector('table');
        if (table && table.rows.length && fragment.querySelectorAll('table').length === 1) {
            table.remove();
            if (!fragment.textContent.trim()) {
                table.querySelectorAll('br').forEach(function(br) { br.replaceWith('\n'); });
                return Array.from(table.rows, function(row) {
                    return Array.from(row.cells, function(cell) { return cell.textContent; });
                });
            }
        }
    }
    if (!text.includes('\t')) return null;
    var rows = text.replace(/\n+$/, '').split('\n').map(function(line) { return line.split('\t'); });
    if (rows.length > 1 && rows[0].length > 1 && rows.every(function(row) { return row.length === rows[0].length; }))
        return rows;
    return null;
}

function wbProseTableHtml(text, html) {
    var markdown = wbMarkdownTablePaste(text);
    if (markdown) return markdown;
    var rows = wbClipboardTableRows(text, html);
    if (!rows || !rows[0].length) return '';
    var width = rows.reduce(function(n, row) { return Math.max(n, row.length); }, 0);
    function line(row, tag) {
        while (row.length < width) row.push('');
        return '<tr>' + row.map(function(cell) {
            return '<' + tag + '>' + _plainHtml(cell) + '</' + tag + '>';
        }).join('') + '</tr>';
    }
    return '<table><thead>' + line(rows[0], 'th') + '</thead><tbody>' +
        rows.slice(1).map(function(row) { return line(row, 'td'); }).join('') + '</tbody></table>';
}

function wbProsePaste(ev) {
    var el = ev.currentTarget, data = ev.clipboardData;
    if (!data || ev.defaultPrevented) return;
    ev.preventDefault();
    var text = (data.getData('text/plain') || data.getData('text/markdown')).replace(/\r\n?/g, '\n');
    if (el.hasAttribute('data-wb-prose-plain')) {
        if (text) document.execCommand('insertText', false, text);
        return;
    }
    var selection = window.getSelection();
    if (!wbProseSelectionInside(el, selection)) return;
    var node = selection.getRangeAt(0).startContainer;
    var parent = node.nodeType === Node.ELEMENT_NODE ? node : node.parentElement;
    var inTitle = el.hasAttribute('data-wb-prose-heading') && !parent.closest('.wb-prose-heading-body');
    var table = !inTitle && !parent.closest('pre,code,td,th,li') &&
        wbProseTableHtml(text, data.getData('text/html'));
    if (table || text) document.execCommand('insertHTML', false, table || _plainHtml(text));
}
