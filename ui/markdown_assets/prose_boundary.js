// Adjacent text islands share a native editing surface only after the host has
// validated their exact source ranges. Plugins and task boundaries stay intact.
function wbProseAtStart(el, range) {
    function hasContent(node, parent) {
        // Ignore renderer whitespace between blocks, but keep indentation and
        // actual line breaks inside paragraphs. Stop at the nearest content;
        // never clone a long document prefix for each repeated Backspace.
        if (node.nodeType === Node.TEXT_NODE)
            return parent === el && !el.hasAttribute('data-wb-prose-plain') ? !!node.nodeValue.trim() : !!node.nodeValue;
        return node.nodeType === Node.ELEMENT_NODE &&
            (!!node.textContent || node.matches('br,img,hr,table') || !!node.querySelector('br,img,hr,table'));
    }
    var node = range.startContainer;
    if (node.nodeType === Node.TEXT_NODE) {
        var prefix = node.nodeValue.slice(0, range.startOffset);
        if (node.parentNode === el && !el.hasAttribute('data-wb-prose-plain') ? prefix.trim() : prefix.length) return false;
    } else {
        for (var i = 0; i < range.startOffset; i++) if (hasContent(node.childNodes[i], node)) return false;
    }
    while (node !== el) {
        for (var previous = node.previousSibling; previous; previous = previous.previousSibling)
            if (hasContent(previous, node.parentNode)) return false;
        node = node.parentNode;
    }
    return true;
}

function wbProseJoinPrevious(el, ev, range) {
    if (ev.key !== 'Backspace' || ev.ctrlKey || ev.metaKey || ev.altKey || ev.shiftKey ||
            !wbProseAtStart(el, range)) return false;
    var leaf = range.startContainer.nodeType === Node.ELEMENT_NODE ? range.startContainer : range.startContainer.parentElement;
    if (leaf.closest('li,td,th,blockquote,dt,dd')) return false;
    return wbJoinProse(el, ev);
}

function wbJoinProse(el, ev, selected) {
    if (!bridge || !bridge.onProseJoin) return false;
    var previous = el.previousSibling, between = [];
    while (previous && ((previous.nodeType === Node.TEXT_NODE && !previous.nodeValue.trim()) ||
            previous.nodeType === Node.COMMENT_NODE ||
            (previous.nodeType === Node.ELEMENT_NODE && previous.hasAttribute('data-wb-prose-gap')))) {
        between.unshift(previous); previous = previous.previousSibling;
    }
    if (!previous || previous.nodeType !== Node.ELEMENT_NODE ||
            !previous.matches('[data-wb-prose], [data-wb-prose-heading]')) return false;
    if (selected) {
        // Only the document title is split off from ordinary prose. Never
        // absorb a plugin, another task or a protected gap into a deletion.
        if (!previous.hasAttribute('data-wb-prose-heading') || !previous.contains(selected.startContainer) ||
                !el.hasAttribute('data-wb-prose')) return false;
        var titleIndex = previous.dataset.wbEdit, titleOffset = wbProseFocusTarget(previous, {}).offset;
        var endNode = selected.endContainer, endOffset = selected.endOffset;
        wbEndProseSelection(false);
        wbOpenProse(el);
        previous = wbEditEl(titleIndex);  // An unchanged active heading may have been restored.
        if (!previous || !el._wbProse || !el.contains(endNode)) return false;
        el.focus({preventScroll: true});
        window.getSelection().collapse(endNode, endOffset);
    }
    ev.preventDefault();
    if (el._wbProseJoining || el.dataset.committing === 'true') return true;
    el._wbProseJoining = true;
    var idx = el.dataset.wbEdit;
    bridge.onProseJoin(idx, previous.dataset.wbEdit, function(response) {
        function finish(abort) {
            if (abort && bridge.onProseJoinAbort) bridge.onProseJoinAbort(idx);
            el._wbProseJoining = false;
            if (el._wbProseCommitAfterJoin) {
                delete el._wbProseCommitAfterJoin;
                wbCommitEdit(idx);
            }
        }
        var plan;
        try { plan = response && JSON.parse(response); } catch (_) {
            finish(true); return;
        }
        if (!plan) { finish(false); return; }
        var selection = window.getSelection();
        var caret = selection && selection.rangeCount ? selection.getRangeAt(0).cloneRange() : null;
        if (!el.isConnected || !previous.isConnected || !caret || !selection.isCollapsed ||
                (document.activeElement !== el && !el.contains(document.activeElement)) ||
                !el.contains(caret.startContainer) || (selected ?
                    caret.startContainer !== endNode || caret.startOffset !== endOffset : !wbProseAtStart(el, caret)) ||
                el.dataset.committing === 'true' || el.dataset.composing === 'true') {
            finish(true); return;
        }
        var draft = wbEditValue(el), saved = __wbEditBackup[idx];
        var original = Array.from(el.childNodes);
        var empty = !draft && !original.some(function(node) {
            return node.nodeType === Node.ELEMENT_NODE && (node.matches('img,table') || node.querySelector('img,table'));
        });
        // Validate on a detached copy first. Unsupported Markdown must leave
        // the user's current draft and its live undo model untouched.
        var probe = document.createElement('div');
        var heading = previous.hasAttribute('data-wb-prose-heading');
        var prior = heading ? [previous] : Array.from(previous.childNodes);
        prior.concat(empty ? [] : original).forEach(function(node) { probe.appendChild(node.cloneNode(true)); });
        var probeModel = wbProseModel(probe, plan.prefix + draft);
        if (!probeModel) {
            finish(true); return;
        }
        if (probeModel.dispose) probeModel.dispose();
        if (el._wbProse.dispose) el._wbProse.dispose();
        var backup = previous.outerHTML + between.map(function(node) {
            return node.nodeType === Node.ELEMENT_NODE ? node.outerHTML :
                node.nodeType === Node.COMMENT_NODE ? '<!--' + node.nodeValue + '-->' : node.nodeValue;
        }).join('') + saved;
        var added;
        if (heading) {
            previous.removeAttribute('data-wb-edit'); previous.removeAttribute('data-wb-prose-heading');
            previous.removeAttribute('data-wb-prose-source'); previous.removeAttribute('title');
            added = [previous];
        } else {
            added = Array.from(previous.childNodes);
        }
        var first = el.firstChild;
        added.forEach(function(node) { el.insertBefore(node, first); });
        if (previous.parentNode !== el) previous.remove();
        between.forEach(function(node) { node.remove(); });
        el.removeAttribute('data-wb-prose-gap'); el.removeAttribute('data-wb-prose-plain');
        el.setAttribute('data-wb-prose', '');
        el.classList.remove('wb-prose-gap', 'wb-prose-tail');
        if (empty) original.forEach(function(node) { node.remove(); });
        el._wbProse = wbProseModel(el, plan.prefix + draft);
        if (!el._wbProse) {
            __wbEditBackup[idx] = backup; wbRestoreEdit(idx);
            finish(false); return;
        }
        if (empty) {
            var paragraph = document.createElement('p'); paragraph.innerHTML = '<br>';
            el.appendChild(paragraph); caret.selectNodeContents(paragraph); caret.collapse(true);
        }
        __wbEditBackup[idx] = backup;
        __wbEditRaw[idx] = plan.raw;
        el.dataset.wbProseSource = btoa(Array.from(new TextEncoder().encode(plan.raw), function(byte) {
            return String.fromCharCode(byte);
        }).join(''));
        if (selected) {
            wbProseSelectOffset(previous, titleOffset);
            caret.setStart(selection.anchorNode, selection.anchorOffset);
        }
        selection.removeAllRanges(); selection.addRange(caret);
        // The actual merge is one native command, retaining browser undo and
        // positioning the caret at the end of the preceding line.
        document.execCommand('delete', false);
        if (el._wbProseNext && el._wbProseNext.self) {
            el._wbProseNext = wbProseFocusTarget(el, {});
            el._wbProseNext.self = true;
            el._wbProseNext.source = btoa(Array.from(new TextEncoder().encode(wbEditValue(el)), function(byte) {
                return String.fromCharCode(byte);
            }).join(''));
        }
        el._wbProseDraft();
        finish(false);
    });
    return true;
}
