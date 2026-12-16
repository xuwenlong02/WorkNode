// Prose uses the rendered document as its editor. Only changed Markdown blocks
// are serialized; untouched blocks, reference definitions and fences stay raw.
function wbProseModel(el, source) {
    var raw = source.replace(/\r\n/g, '\n');
    var newline = source.includes('\r\n') ? '\r\n' : '\n';
    var originalHTML = el.innerHTML;
    var originalNodes = new Set(el.childNodes);
    var records = [], byNode = new WeakMap(), preserved = new WeakMap();
    var children = Array.from(el.children), cursor = 0, childIndex = 0;
    var tags = {paragraph: 'P', heading: 'H', list: 'L', blockquote: 'BLOCKQUOTE', table: 'TABLE', hr: 'HR', html: 'HTML'};
    function recordHTML(record) {
        return (record.nodes || [record.node]).map(function(node) {
            return node.nodeType === Node.ELEMENT_NODE ? node.outerHTML : node.nodeValue;
        }).join('');
    }
    function recordAlive(record) {
        return (record.nodes || [record.node]).every(function(node) { return node.parentNode === el; });
    }
    var tokens = marked.lexer(raw, {gfm: true, breaks: true});
    function rememberInline(node, tokens) {
        var elements = Array.from(node.children), position = 0;
        var names = {strong: 'STRONG', em: 'EM', del: 'DEL', codespan: 'CODE', link: 'A', image: 'IMG'};
        tokens = tokens || [];
        for (var i = 0; i < tokens.length; i++) {
            var token = tokens[i];
            if (token.type === 'html') {
                var opening = /^<([a-z][\w-]*)\b[^>]*>/i.exec(token.raw);
                if (!opening) continue;
                var element = elements.slice(position).find(function(item) { return item.tagName.toLowerCase() === opening[1].toLowerCase(); });
                if (!element) continue;
                var depth = 1, last = i, closing = '';
                if (!/^(?:br|hr|img|input|wbr)$/i.test(opening[1]) && !/\/>$/.test(opening[0])) {
                    var sameTag = new RegExp('^<(\\/?)' + opening[1] + '(?:\\s|>)', 'i');
                    for (var j = i + 1; j < tokens.length; j++) {
                        var part = tokens[j].type === 'html' && sameTag.exec(tokens[j].raw);
                        if (part) depth += part[1] ? -1 : 1;
                        if (!depth) { last = j; closing = tokens[j].raw; break; }
                    }
                }
                if (!closing && depth && !/^(?:br|hr|img|input|wbr)$/i.test(opening[1])) return;
                preserved.set(element, {html: element.outerHTML,
                    raw: tokens.slice(i, last + 1).map(function(item) { return item.raw; }).join(''),
                    open: token.raw, close: closing});
                rememberInline(element, tokens.slice(i + 1, last));
                position = elements.indexOf(element) + 1; i = last;
                continue;
            }
            var tag = names[token.type];
            if (!tag) continue;
            var match = elements.slice(position).find(function(item) { return item.tagName === tag; });
            if (!match) continue;
            position = elements.indexOf(match) + 1;
            preserved.set(match, {html: match.outerHTML, raw: token.raw, text: token.text});
            rememberInline(match, token.tokens);
        }
    }
    if (el.hasAttribute('data-wb-prose-heading')) {
        var heading = tokens[0];
        if (!heading || heading.type !== 'heading') return null;
        rememberInline(el, heading.tokens);
        var prefix = raw.match(/^#{1,6}[ \t]+/)[0];
        return {value: function() {
            if (el.innerHTML === originalHTML) return source;
            var head = [], body = [], split = false;
            Array.from(el.childNodes).forEach(function(node) {
                if (node.nodeType === Node.ELEMENT_NODE && node.classList.contains('wb-prose-heading-body')) split = true;
                (split ? body : head).push(node);
            });
            return prefix + head.map(inline).join('') + (split ? '\n\n' + body.map(inline).join('').replace(/^\n+|\n+$/g, '') : '');
        }};
    }
    for (var tokenIndex = 0; tokenIndex < tokens.length; tokenIndex++) {
        var token = tokens[tokenIndex];
        var start = raw.indexOf(token.raw, cursor);
        if (start < 0) return null;
        cursor = start + token.raw.length;
        if (token.type === 'space' || token.type === 'def') continue;
        var node = children[childIndex++], tag = tags[token.type];
        if (!node || !tag || (tag === 'H' ? !/^H[1-6]$/.test(node.tagName) :
                tag === 'L' ? !/^[UO]L$/.test(node.tagName) : tag === 'HTML' ? false :
                node.tagName !== tag && !(tag === 'P' && node.tagName === 'DL'))) return null;
        if (node.tagName === 'DL' && tag === 'P') {
            var pending = '';
            for (var next = tokenIndex + 1; next < tokens.length; next++) {
                if (tokens[next].type === 'space') { pending += tokens[next].raw; continue; }
                if (tokens[next].type !== 'paragraph' || !/(?:^|\n) {0,3}:\s/.test(tokens[next].raw)) break;
                token = Object.assign({}, token, {raw: token.raw + pending + tokens[next].raw});
                cursor = start + token.raw.length; tokenIndex = next; pending = '';
            }
        }
        if (tag === 'HTML') {
            var template = document.createElement('template'); template.innerHTML = token.raw;
            var expected = Array.from(template.content.children);
            var group = children.slice(childIndex - 1, childIndex - 1 + expected.length);
            if (!expected.length || group.length !== expected.length || expected.some(function(item, i) { return item.tagName !== group[i].tagName; })) return null;
            childIndex += group.length - 1;
        }
        var record = {node: node, from: start, to: cursor, raw: token.raw, html: node.outerHTML, htmlBlock: tag === 'HTML'};
        if (tag === 'HTML' && group.length > 1) {
            var allNodes = Array.from(el.childNodes);
            record.nodes = allNodes.slice(allNodes.indexOf(group[0]), allNodes.indexOf(group[group.length - 1]) + 1);
            record.html = recordHTML(record);
        }
        records.push(record);
        (record.nodes || [node]).forEach(function(item) { byNode.set(item, record); });
        rememberInline(node, token.tokens);
    }
    if (childIndex !== children.length) return null;
    records.forEach(function(record, index) {
        record.gapEnd = index + 1 < records.length ? records[index + 1].from : raw.length;
    });

    function tableMarkdown(table) {
        var rows = Array.from(table.rows).map(function(row) {
            return '| ' + Array.from(row.cells).map(function(cell) {
                return Array.from(cell.childNodes).map(inline).join('')
                    .replace(/</g, '&lt;').replace(/\|/g, '\\|').replace(/\n/g, '<br>');
            }).join(' | ') + ' |';
        });
        if (rows.length) rows.splice(1, 0, '| ' + Array.from(table.rows[0].cells).map(function(cell) {
            var alignment = cell.style.textAlign || cell.getAttribute('align');
            return alignment === 'center' ? ':---:' : alignment === 'left' ? ':---' : alignment === 'right' ? '---:' : '---';
        }).join(' | ') + ' |');
        return rows.join('\n');
    }
    function inline(node) {
        if (node.nodeType === Node.TEXT_NODE) {
            var text = node.nodeValue.replace(/\u00a0/g, ' ');
            // Python's nl2br emits a literal newline after <br>, which is not
            // another visible line break in the rendered document.
            return node.previousSibling && node.previousSibling.nodeName === 'BR' ? text.replace(/^\n/, '') : text;
        }
        if (node.nodeType !== Node.ELEMENT_NODE) return '';
        var saved = preserved.get(node);
        if (saved && saved.html === node.outerHTML) return saved.raw;
        // After Enter, Chromium can place a pasted table inside the new line's
        // DIV (including the body split from a title) instead of at the root.
        if (node.tagName === 'TABLE')
            return (node.previousSibling ? '\n' : '') + tableMarkdown(node) + (node.nextSibling ? '\n' : '');
        var text = Array.from(node.childNodes).map(inline).join('');
        if (saved && saved.open) return saved.open + text + saved.close;
        switch (node.tagName) {
        case 'BR': return '\n';
        case 'B': case 'STRONG': return '**' + text + '**';
        case 'I': case 'EM': return '*' + text + '*';
        case 'S': case 'DEL': return '~~' + text + '~~';
        case 'CODE': {
            var runs = node.textContent.match(/`+/g) || [];
            var ticks = '`'.repeat(Math.max(0, ...runs.map(function(run) { return run.length; })) + 1);
            var value = node.textContent;
            var padding = /^`|`$|^ .* $/.test(value) ? ' ' : '';
            return ticks + padding + value + padding + ticks;
        }
        case 'A': {
            if (saved && saved.raw.startsWith('[') && saved.raw.slice(1, 1 + saved.text.length) === saved.text)
                return '[' + text + saved.raw.slice(1 + saved.text.length);
            var title = node.getAttribute('title');
            return '[' + text + '](' + (node.getAttribute('href') || '') + (title ? ' "' + title.replace(/"/g, '\\"') + '"' : '') + ')';
        }
        case 'IMG': return '![' + (node.getAttribute('alt') || '') + '](' + (node.getAttribute('src') || '') + ')';
        case 'DIV': case 'P': return (node.previousSibling && node.previousSibling.nodeName !== 'BR' ? '\n' : '') + text + '\n';
        default: return text;
        }
    }
    function block(node) {
        if (node.nodeType !== Node.ELEMENT_NODE) return inline(node);
        var record = byNode.get(node);
        if (record && record.html === recordHTML(record)) return record.raw.replace(/\n+$/, '');
        if (record && record.htmlBlock) return recordHTML(record);
        if (node.tagName === 'TABLE') return tableMarkdown(node);
        var text = Array.from(node.childNodes).map(inline).join('');
        if (/^H[1-6]$/.test(node.tagName)) return '#'.repeat(Number(node.tagName[1])) + ' ' + text;
        if (node.tagName === 'HR') return '---';
        if (node.tagName === 'BLOCKQUOTE') {
            return Array.from(node.childNodes).filter(function(child) { return child.nodeType !== Node.TEXT_NODE || child.nodeValue.trim(); })
                .map(block).join('\n\n').split('\n').map(function(line) { return '> ' + line; }).join('\n');
        }
        if (node.tagName === 'DL') return Array.from(node.children).map(function(item) {
            var content = Array.from(item.childNodes).map(inline).join('').replace(/\n+$/, '');
            return item.tagName === 'DT' ? content : ': ' + content.replace(/\n/g, '\n  ');
        }).join('\n');
        if (/^[UO]L$/.test(node.tagName)) {
            var start = Number(node.getAttribute('start') || 1);
            var bullet = record && record.raw.match(/^\s*([-+*]) /);
            return Array.from(node.children).map(function(item, index) {
                var marker = node.tagName === 'OL' ? (start + index) + '. ' : (bullet ? bullet[1] : '-') + ' ';
                var lines = Array.from(item.childNodes).map(function(child) {
                    return child.nodeType === Node.ELEMENT_NODE && /^(UL|OL)$/.test(child.tagName) ? '\n' + block(child) : inline(child);
                }).join('').replace(/\n+$/, '').split('\n');
                return marker + lines.shift() + lines.map(function(line) { return '\n' + ' '.repeat(marker.length) + line; }).join('');
            }).join('\n');
        }
        return text.replace(/\n+$/, '');
    }
    var dirty = new Set(), changes = new Map(), inserted = [], structural = false, cached = source;
    function mutations(items) {
        items.forEach(function(item) {
            if (item.target === el && item.type === 'attributes') return;
            // Disclosure expansion is view state, not a Markdown edit.
            if (item.type === 'attributes' && item.attributeName === 'open' && item.target.tagName === 'DETAILS') return;
            var node = item.target;
            while (node && node !== el && node.parentNode !== el) node = node.parentNode;
            var record = byNode.get(node);
            if (record) dirty.add(record); else structural = true;
            // Undo can reattach an entire deleted paragraph without changing
            // its descendants. Invalidate its deletion patch on re-insertion.
            function markBlock(child) {
                var original = byNode.get(child);
                if (original) dirty.add(original);
            }
            item.removedNodes.forEach(markBlock);
            item.addedNodes.forEach(markBlock);
        });
    }
    var observer = new MutationObserver(mutations);
    observer.observe(el, {childList: true, characterData: true, attributes: true, subtree: true});
    return {dispose: function() { observer.disconnect(); }, value: function() {
        mutations(observer.takeRecords());
        if (!dirty.size && !structural) return cached;
        dirty.forEach(function(record) {
            if (recordAlive(record) && record.html === recordHTML(record)) { changes.delete(record); return; }
            var trailing = (record.raw.match(/\n*$/) || [''])[0];
            var alive = recordAlive(record), end = record.to;
            // A removed block must also consume its following separator. Leaving
            // both surrounding gaps doubles blank lines after a native merge.
            if (!alive) while (end < record.gapEnd && /[ \t\n]/.test(raw[end])) end++;
            changes.set(record, {from: record.from, to: end,
                value: alive ? block(record.node) + trailing : '', order: -1});
        });
        dirty.clear();
        if (structural) {
            inserted = [];
            var previous = null, group = [], order = 0;
            function flush() {
                if (!group.length) return;
                var blocks = [], inlineNodes = [];
                function flushInline() { if (inlineNodes.length) { blocks.push(inlineNodes.map(inline).join('')); inlineNodes = []; } }
                group.forEach(function(node) {
                    if (node.nodeType === Node.ELEMENT_NODE && /^(P|DIV|H[1-6]|UL|OL|BLOCKQUOTE|TABLE|HR|DL)$/.test(node.tagName)) {
                        flushInline(); blocks.push(block(node));
                    } else inlineNodes.push(node);
                });
                flushInline();
                var at = previous ? previous.to : records.length ? records[0].from : 0;
                // Reuse the original separator following this insertion.
                var after = raw.slice(at, at + 2) === '\n\n' ? '' : '\n\n';
                inserted.push({from: at, to: at, value: '\n\n' + blocks.join('\n\n') + after, order: order++});
                group = [];
            }
            Array.from(el.childNodes).forEach(function(node) {
                var record = byNode.get(node);
                if (record) { flush(); previous = record; return; }
                if (node.nodeType === Node.TEXT_NODE && !node.nodeValue.trim()) return;
                if (originalNodes.has(node) && node.nodeType !== Node.TEXT_NODE) return;
                group.push(node);
            });
            flush(); structural = false;
        }
        var patches = Array.from(changes.values()).concat(inserted);
        patches.sort(function(a, b) { return b.from - a.from || b.to - a.to || b.order - a.order; });
        var value = raw;
        patches.forEach(function(patch) { value = value.slice(0, patch.from) + patch.value + value.slice(patch.to); });
        cached = value.replace(/\n/g, newline);
        return cached;
    }};
}

