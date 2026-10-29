// Native editing commands and movement between ordinary Markdown islands.
function wbProseSelectOffset(el, offset) {
    var walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT), node;
    while ((node = walker.nextNode())) {
        if (offset <= node.length) { window.getSelection().collapse(node, offset); return; }
        offset -= node.length;
    }
    var range = document.createRange(); range.selectNodeContents(el); range.collapse(false);
    window.getSelection().removeAllRanges(); window.getSelection().addRange(range);
}

function wbProsePeers() {
    return Array.from(document.querySelectorAll('[data-wb-prose], [data-wb-prose-heading], [data-wb-prose-gap]'))
        .filter(function(node) { return node.getClientRects().length && (!node.hasAttribute('data-wb-prose-gap') || node.classList.contains('wb-prose-tail')); });
}

function wbProseMoveTo(el, target) {
    if (wbEditValue(el) === __wbEditRaw[el.dataset.wbEdit]) {
        wbRestoreEdit(el.dataset.wbEdit); wbResumeProseEdit(target);
    } else {
        el._wbProseNext = target; wbCommitEdit(el.dataset.wbEdit);
    }
}

function wbProseEdgeRect(el, end) {
    var walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT), node, nodes = [];
    while ((node = walker.nextNode())) { if (node.nodeValue.trim()) nodes.push(node); }
    node = end ? nodes[nodes.length - 1] : nodes[0];
    if (!node) return null;
    var range = document.createRange(); range.setStart(node, end ? node.length : 0); range.collapse(true);
    return range.getBoundingClientRect();
}

function wbProseHandleKey(el, ev) {
    var selection = window.getSelection();
    if (!selection || !selection.rangeCount || !selection.isCollapsed) return false;
    var range = selection.getRangeAt(0);
    if (!el.contains(range.startContainer)) return false;
    if (wbProseJoinPrevious(el, ev, range)) return true;
    if ((ev.ctrlKey || ev.metaKey) && !ev.shiftKey && (ev.key === 'Home' || ev.key === 'End')) {
        var all = wbProsePeers().filter(function(node) { return !node.hasAttribute('data-wb-prose-gap') || node.classList.contains('wb-editing'); });
        var destination = ev.key === 'Home' ? all[0] : all[all.length - 1];
        if (!destination || destination === el) return false;
        ev.preventDefault();
        var focus = wbProseFocusTarget(destination, {});
        focus.offset = ev.key === 'Home' ? 0 : destination.textContent.length;
        wbProseMoveTo(el, focus);
        return true;
    }
    if (ev.key === 'Enter' && !ev.ctrlKey && !ev.metaKey && !ev.shiftKey) el._wbProseStructured = true;
    var currentElement = range.startContainer.nodeType === Node.ELEMENT_NODE ? range.startContainer : range.startContainer.parentElement;
    var heading = currentElement.closest('h1,h2,h3,h4,h5,h6');
    if (ev.key === 'Enter' && !ev.shiftKey && !ev.ctrlKey && !ev.metaKey && heading && heading !== el && el.contains(heading)) {
        ev.preventDefault();
        document.execCommand('insertParagraph', false);
        document.execCommand('formatBlock', false, 'p');
        return true;
    }
    if (ev.key === 'Enter' && !ev.shiftKey && !ev.ctrlKey && !ev.metaKey && el.hasAttribute('data-wb-prose-heading') &&
            !el.querySelector('.wb-prose-heading-body')) {
        // One native edit command keeps splitting a heading undoable.
        var before = range.cloneRange(); before.selectNodeContents(el); before.setEnd(range.startContainer, range.startOffset);
        var after = range.cloneRange(); after.selectNodeContents(el); after.setStart(range.endContainer, range.endOffset);
        var prefix = document.createElement('div'), suffix = document.createElement('div');
        prefix.appendChild(before.cloneContents()); suffix.appendChild(after.cloneContents());
        var whole = document.createRange(); whole.selectNodeContents(el);
        selection.removeAllRanges(); selection.addRange(whole);
        ev.preventDefault();
        document.execCommand('insertHTML', false, prefix.innerHTML + '<div class="wb-prose-heading-body">' + (suffix.innerHTML || '<br>') + '</div>');
        var body = el.querySelector('.wb-prose-heading-body');
        if (body) { var start = document.createRange(); start.selectNodeContents(body); start.collapse(true); selection.removeAllRanges(); selection.addRange(start); }
        return true;
    }
    var cell = range.startContainer.nodeType === Node.ELEMENT_NODE ? range.startContainer : range.startContainer.parentElement;
    cell = cell.closest('td, th');
    if (ev.key === 'Tab' && cell && el.contains(cell)) {
        var table = cell.closest('table'), cells = Array.from(table.querySelectorAll('th, td'));
        var nextCell = cells[cells.indexOf(cell) + (ev.shiftKey ? -1 : 1)];
        if (nextCell) { ev.preventDefault(); wbProseSelectOffset(nextCell, 0); return true; }
        if (!ev.shiftKey) {
            ev.preventDefault();
            var tables = Array.from(el.querySelectorAll('table')), tableIndex = tables.indexOf(table);
            var expanded = table.cloneNode(true), row = expanded.insertRow(-1);
            Array.from(table.rows[0].cells).forEach(function() { row.insertCell().innerHTML = '<br>'; });
            var tableRange = document.createRange(); tableRange.selectNode(table);
            selection.removeAllRanges(); selection.addRange(tableRange);
            document.execCommand('insertHTML', false, expanded.outerHTML);
            var inserted = el.querySelectorAll('table')[tableIndex];
            if (inserted) wbProseSelectOffset(inserted.rows[inserted.rows.length - 1].cells[0], 0);
            return true;
        }
    }
    if (ev.key === ' ' && !ev.ctrlKey && !ev.metaKey && !ev.altKey) {
        var leaf = range.startContainer.nodeType === Node.ELEMENT_NODE ? range.startContainer : range.startContainer.parentElement;
        leaf = leaf.closest('p, div');
        if (leaf && (leaf === el || el.contains(leaf)) && !leaf.querySelector('strong, em, a, code, img, ul, ol, table')) {
            var match = /^(#{1,6}|>|[-+*]|1\.)$/.exec(leaf.textContent);
            if (match) {
                ev.preventDefault();
                var content = document.createRange(); content.selectNodeContents(leaf);
                selection.removeAllRanges(); selection.addRange(content);
                document.execCommand('delete', false);
                if (match[1] === '>') document.execCommand('formatBlock', false, 'blockquote');
                else if (match[1][0] === '#') document.execCommand('formatBlock', false, 'h' + match[1].length);
                else document.execCommand(match[1] === '1.' ? 'insertOrderedList' : 'insertUnorderedList', false);
                return true;
            }
        }
    }
    if (ev.shiftKey || ev.ctrlKey || ev.metaKey || ev.altKey || !/^Arrow(Left|Right|Up|Down)$/.test(ev.key)) return false;
    var backwards = ev.key === 'ArrowLeft' || ev.key === 'ArrowUp';
    var edge = range.cloneRange(); edge.selectNodeContents(el);
    if (backwards) edge.setEnd(range.startContainer, range.startOffset);
    else edge.setStart(range.endContainer, range.endOffset);
    var caretRect = range.getBoundingClientRect();
    if (edge.toString().trim()) {
        if (ev.key !== 'ArrowUp' && ev.key !== 'ArrowDown') return false;
        var boundary = wbProseEdgeRect(el, !backwards);
        if (!boundary || Math.abs(caretRect.top - boundary.top) > 1) return false;
    }
    var peers = wbProsePeers();
    var next = peers[peers.indexOf(el) + (backwards ? -1 : 1)];
    if (!next) return false;
    ev.preventDefault();
    var target = wbProseFocusTarget(next, {});
    target.offset = backwards ? next.textContent.length : 0;
    if (ev.key === 'ArrowUp' || ev.key === 'ArrowDown') {
        var nextRect = wbProseEdgeRect(next, backwards);
        if (nextRect) target = wbProseFocusTarget(next, {clientX: caretRect.left, clientY: nextRect.top + nextRect.height / 2});
    }
    wbProseMoveTo(el, target);
    return true;
}

function wbProseInlineRule(el) {
    if (el._wbProseRule || el.hasAttribute('data-wb-prose-plain')) return;
    var selection = window.getSelection();
    if (!selection || !selection.isCollapsed || selection.focusNode.nodeType !== Node.TEXT_NODE) return;
    var node = selection.focusNode, end = selection.focusOffset;
    if (!el.contains(node) || node.parentElement.closest('code, pre, a')) return;
    var text = node.nodeValue.slice(0, end);
    var match = /(\*\*|__|\*)([^\n]+?)\1$/.exec(text);
    if (!match || (match.index && text[match.index - 1] === '\\')) return;
    if ((text.slice(0, match.index).match(/(?<!\\)`/g) || []).length % 2) return;
    var tags = {'**': 'strong', '__': 'strong', '*': 'em'};
    // Do not consume the opening half of a bold marker as empty emphasis.
    if (!match[2].trim() || /^\*|\*$/.test(match[2])) return;
    var tag = tags[match[1]], content = document.createElement(tag);
    content.textContent = match[2];
    var range = document.createRange(); range.setStart(node, match.index); range.setEnd(node, end);
    selection.removeAllRanges(); selection.addRange(range);
    el._wbProseRule = true;
    document.execCommand('insertHTML', false, content.outerHTML + '<span data-wb-prose-caret></span>');
    var caret = el.querySelector('[data-wb-prose-caret]');
    if (caret) { selection.collapse(caret, 0); caret.removeAttribute('data-wb-prose-caret'); }
    var command = {strong: 'bold', em: 'italic'}[tag];
    if (command && document.queryCommandState(command)) document.execCommand(command, false);
    el._wbProseRule = false;
}
