// Rendered prose input, focus and save acknowledgements.
function wbBeginProseEdit(el, raw, event) {
    if (!wbInlineEditingAllowed() || document.querySelector('.wb-editing')) return;
    var idx = el.dataset.wbEdit;
    var gap = el.hasAttribute('data-wb-prose-gap');
    var model = wbProseModel(el, raw);
    // A parser/DOM mismatch must leave the rendered document intact. Only an
    // explicit code/plugin edit may replace preview content with source.
    if (!model && !gap) return;
    __wbEditBackup[idx] = el.outerHTML;
    __wbEditRaw[idx] = raw;
    if (gap && model) {
        var richModel = model;
        model = {dispose: richModel.dispose, value: function() {
            return el._wbProseStructured || el.querySelector('h1,h2,h3,h4,h5,h6,ul,ol,blockquote,table,strong,em,del,code,a,img') ?
                richModel.value() : el.innerText;   // 图、链接没有文字：必须走结构序列化，innerText 会把它们丢掉
        }};
    }
    if (!model) el.textContent = raw;
    el._wbProse = model || {value: function() {
        var value = el.innerText.replace(/\r\n/g, '\n');
        return raw.includes('\r\n') ? value.replace(/\n/g, '\r\n') : value;
    }};
    el._wbProseEol = raw.includes('\r\n') || el.dataset.wbProseEol === 'crlf' ? '\r\n' : '\n';
    el.classList.add('wb-editing', 'wb-prose-editing');
    el.toggleAttribute('data-wb-prose-plain', !model);
    el.setAttribute('data-wb-prose-input', '');
    el.setAttribute('contenteditable', model ? 'true' : 'plaintext-only');
    el.setAttribute('role', 'textbox');
    el.setAttribute('aria-multiline', 'true');
    el.removeAttribute('title');
    el.spellcheck = false;
    var lastDraft = raw;
    function edited() {
        if (!el.isConnected || el.dataset.committing === 'true' || el.dataset.composing === 'true') return;
        var value = wbEditValue(el);
        if (value === lastDraft) return;
        lastDraft = value;
        if (bridge) bridge.onEditBlockDraft(String(idx), value, wbScrollAnchor(el));
    }
    el._wbProseDraft = edited;
    el.addEventListener('input', function(event) {
        if (!event.isComposing && el.dataset.composing !== 'true' && event.inputType !== 'historyUndo' && event.inputType !== 'historyRedo')
            wbProseInlineRule(el);
        edited();
    });
    el.addEventListener('compositionstart', function() { el.dataset.composing = 'true'; });
    el.addEventListener('compositionend', function() {
        delete el.dataset.composing;
        edited();
        if (el.dataset.commitAfterComposition === 'true') {
            delete el.dataset.commitAfterComposition;
            wbCommitEdit(idx);
        }
    });
    el.addEventListener('keydown', function(ev) {
        ev.stopPropagation();
        if (ev.isComposing || el.dataset.composing === 'true' || ev.keyCode === 229) return;
        if (wbProseHandleKey(el, ev)) return;
        if (ev.key === 'Escape') { ev.preventDefault(); wbRestoreEdit(idx); }
        if ((ev.ctrlKey || ev.metaKey) && (ev.key === 'Enter' || ev.key.toLowerCase() === 's')) {
            ev.preventDefault();
            var target = wbProseFocusTarget(el, {});
            var value = wbEditValue(el).replace(/^(?:[ \t]*\r?\n)+|(?:\r?\n[ \t]*)+$/g, '');
            target.source = btoa(Array.from(new TextEncoder().encode(value), function(byte) { return String.fromCharCode(byte); }).join(''));
            target.gap = false;
            target.self = true;
            el._wbProseNext = target;
            wbCommitEdit(idx);
        }
    });
    el.addEventListener('paste', function(ev) {
        ev.preventDefault();
        var text = ev.clipboardData.getData('text/plain');
        if (!model) { document.execCommand('insertText', false, text); return; }
        var escaped = document.createElement('div'); escaped.textContent = text;
        document.execCommand('insertHTML', false, escaped.innerHTML.replace(/\r?\n/g, '<br>'));
    });
    el.addEventListener('drop', function(ev) { ev.preventDefault(); });
    el.addEventListener('blur', function() {
        setTimeout(function() {
            if (el.isConnected && !el._wbContextMenu && !el.contains(document.activeElement)) wbCommitEdit(idx);
        }, 0);
    });
    // Retain the browser's text-node caret: no source textarea replaces the DOM.
    var selection = window.getSelection();
    var range = selection && selection.rangeCount && el.contains(selection.focusNode) ? selection.getRangeAt(0).cloneRange() : null;
    if (event && typeof event.clientX === 'number' && model) {
        var point = document.caretPositionFromPoint && document.caretPositionFromPoint(event.clientX, event.clientY);
        if (point && el.contains(point.offsetNode)) {
            range = document.createRange(); range.setStart(point.offsetNode, point.offset); range.collapse(true);
        } else if (document.caretRangeFromPoint) {
            var fallback = document.caretRangeFromPoint(event.clientX, event.clientY);
            if (fallback && el.contains(fallback.startContainer)) range = fallback;
        }
    }
    el.focus({preventScroll: true});
    if (!range) { range = document.createRange(); range.selectNodeContents(el); range.collapse(!raw); }
    selection.removeAllRanges(); selection.addRange(range);
}

function wbProseFocusTarget(el, event) {
    var selector = el.hasAttribute('data-wb-prose-gap') ? '[data-wb-prose-gap]' : '[data-wb-prose], [data-wb-prose-heading]';
    var source = el.dataset.wbProseSource || '';
    var peers = Array.from(document.querySelectorAll(selector)).filter(function(node) { return (node.dataset.wbProseSource || '') === source; });
    var offset = 0;
    var selection = window.getSelection();
    var point = typeof event.clientX === 'number' && document.caretRangeFromPoint ?
        document.caretRangeFromPoint(event.clientX, event.clientY) : selection && selection.rangeCount ? selection.getRangeAt(0) : null;
    if (point && el.contains(point.startContainer)) {
        var range = document.createRange(); range.selectNodeContents(el); range.setEnd(point.startContainer, point.startOffset);
        offset = range.toString().length;
    }
    return {source: source, gap: el.hasAttribute('data-wb-prose-gap'), idx: el.dataset.wbEdit, occurrence: peers.indexOf(el), offset: offset};
}

function wbProseScrollAnchor(el) {
    var anchor = JSON.parse(wbScrollAnchor(el));
    anchor.proseCommit = {idx: el.dataset.wbEdit, value: wbEditValue(el)};
    if (el._wbProseNext) anchor.proseFocus = el._wbProseNext;
    return JSON.stringify(anchor);
}

function wbApplyProseCommit(patch) {
    var el = wbEditEl(patch.idx);
    if (!el || !el._wbProse || !__wbEditBackup[patch.idx]) return false;
    var template = document.createElement('template');
    template.innerHTML = patch.html;
    var rendered = template.content.firstElementChild;
    if (!rendered || rendered.dataset.wbEdit !== patch.idx) return false;
    var ids = [rendered].concat(Array.from(rendered.querySelectorAll('[id]')));
    if (ids.some(function(node) {
        var existing = node.id && document.getElementById(node.id);
        return existing && existing !== el && !el.contains(existing);
    })) return false;  // Heading IDs may need document-wide disambiguation.
    var next = el._wbProseNext;
    var again = el.dataset.commitAgain === 'true';
    var keep = el._wbProseSelecting || (next && next.self) || el.contains(document.activeElement) ||
        el.dataset.composing === 'true' || wbEditValue(el) !== patch.value;
    delete el._wbProseNext;
    delete el.dataset.commitAgain;
    if (keep) {
        // Keep the model and text nodes: the browser's undo history, selection
        // and any input arriving while the host saved remain intact.
        __wbEditBackup[patch.idx] = rendered.outerHTML;
        __wbEditRaw[patch.idx] = patch.value;
        el.dataset.wbProseSource = patch.source;
        if (el.hasAttribute('data-wb-prose-gap')) {
            el.removeAttribute('data-wb-prose-gap'); el.setAttribute('data-wb-prose', '');
            el.classList.remove('wb-prose-gap', 'wb-prose-tail');
        }
        delete el.dataset.committing;
        el._wbProseDraft();
        if (again) {
            if (next) el._wbProseNext = next;
            wbCommitEdit(patch.idx);
        }
    } else {
        if (el._wbProse.dispose) el._wbProse.dispose();
        wbPreserveDisclosures(el, rendered);
        el.replaceWith(rendered);
        delete __wbEditBackup[patch.idx];
        delete __wbEditRaw[patch.idx];
    }
    if (patch.gaps) {
        var current = wbEditEl(patch.idx);
        current.insertAdjacentHTML('beforebegin', patch.gaps[0]);
        current.insertAdjacentHTML('afterend', patch.gaps[1]);
    }
    (patch.pluginSources || []).forEach(function(update) {
        var parent = wbEditEl(update[0]);
        if (!parent) return;
        [parent].concat(Array.from(parent.querySelectorAll('[data-wb-plugin-source]'))).forEach(function(node) {
            var source = node.dataset.wbPluginSource;
            var changed = update[1].find(function(pair) { return pair[0] === source; });
            if (changed) node.dataset.wbPluginSource = changed[1];
        });
    });
    if (!keep && next) wbResumeProseEdit(next);
    return true;
}

function wbResumeProseEdit(target) {
    var selector = target.gap ? '[data-wb-prose-gap]' : '[data-wb-prose], [data-wb-prose-heading]';
    var candidates = Array.from(document.querySelectorAll(selector)).filter(function(node) { return (node.dataset.wbProseSource || '') === target.source; });
    var el = candidates.find(function(node) { return node.dataset.wbEdit === target.idx; });
    if (!el) el = target.self ? candidates.length === 1 ? candidates[0] : null : candidates[target.occurrence];
    if (!el) return;
    wbOpenProse(el);
    wbProseSelectOffset(el, target.offset);
}
