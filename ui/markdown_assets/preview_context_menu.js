function wbPluginSourceOwner(plugin, block) {
    // A lesson/output may render plugins loaded from another file. Its
    // contents belong to the referencing plugin, not to this document.
    var parent = plugin && plugin.parentElement;
    while (parent && (!block || parent !== block.parentElement)) {
        if (parent.dataset.wbPluginContainer === 'false') plugin = parent;
        if (parent === block) break;
        parent = parent.parentElement;
    }
    return plugin;
}
function wbDocumentMenuTarget(ev, doc) {
    var prose = ev.target.closest('[data-wb-prose], [data-wb-prose-heading], [data-wb-prose-gap]');
    if (prose) return prose;
    // Padding and margins belong to the closest real source gap, not EOF.
    var target = null, distance = Infinity;
    doc.querySelectorAll('[data-wb-prose-gap]').forEach(function(gap) {
        var rect = gap.getBoundingClientRect();
        var delta = Math.max(rect.top - ev.clientY, ev.clientY - rect.bottom, 0);
        if (delta < distance) { target = gap; distance = delta; }
    });
    return target || doc;
}

var wbInsertionRevision = 0;
function wbProseInsertionPoint(el, ev) {
    var editing = !!el._wbProse;
    if (!editing && el.hasAttribute('data-wb-prose-gap')) return {before: '', after: '', editing: false};
    var raw = el.hasAttribute('data-wb-prose-gap') ? '' :
        new TextDecoder().decode(Uint8Array.from(atob(el.dataset.wbProseSource || ''), function(c) { return c.charCodeAt(0); }));
    var model = el._wbProse || wbProseModel(el, raw);
    var value = editing ? wbEditValue(el) : raw;
    var point = wbProseSelectionPoint(ev);
    if (!point || !el.contains(point.node)) {
        var selection = window.getSelection();
        if (editing && selection && selection.rangeCount && el.contains(selection.focusNode))
            point = {node: selection.focusNode, offset: selection.focusOffset};
    }
    if (!model || !point || !el.contains(point.node)) {
        if (!editing && model && model.dispose) model.dispose();
        return {before: value, after: '', editing: editing};
    }
    // Serialize a temporary caret marker through the existing Markdown
    // model. DOM text offsets alone cannot account for **, links or emoji.
    var range = document.createRange();
    range.setStart(point.node, point.offset); range.collapse(true);
    var markerText;
    do { markerText = '\ue000wb-insert-' + Date.now() + '-' + (++wbInsertionRevision) + '\ue001'; }
    while (value.includes(markerText));
    var marker = document.createTextNode(markerText), serialized;
    try {
        range.insertNode(marker);
        serialized = editing ? wbEditValue(el) : model.value();
    } finally {
        range.setStartBefore(marker); range.collapse(true);
        marker.remove();
        model.value(); // Remove the temporary mutation from the cached source.
        if (!editing && model.dispose) model.dispose();
        if (editing) {
            var selection = window.getSelection();
            selection.removeAllRanges(); selection.addRange(range);
        }
    }
    var at = serialized.indexOf(markerText);
    if (at < 0) return null;
    return {before: serialized.slice(0, at), after: serialized.slice(at + markerText.length), editing: editing};
}

function wbRequestDocumentMenu(ev, doc) {
    var target = wbDocumentMenuTarget(ev, doc);
    if (target.dataset.composing === 'true') return;
    var anchor = JSON.parse(wbScrollAnchor(target));
    if (target !== doc) {
        anchor.insertion = wbProseInsertionPoint(target, ev);
        if (!anchor.insertion) return;
    }
    ev.preventDefault();
    ev.stopPropagation();
    // QMenu temporarily blurs WebEngine; keep the draft/source registry
    // stable until its source-bound operation has completed or cancelled.
    target._wbContextMenu = true;
    bridge.onTaskContext(target.dataset.wbEdit, -1, JSON.stringify(anchor), function() {
        delete target._wbContextMenu;
        if (target.isConnected && target._wbProse) target.focus({preventScroll: true});
    });
}

document.addEventListener('contextmenu', function(ev) {
    if (wbHasTextSelection()) return; // Use the browser's native Copy menu for selected text.
    if (!bridge || ev.target.closest('textarea, input, select, .wb-edit-preview')) return;
    var nearest = ev.target.closest('[data-wb-plugin-source]');
    var doc = document.querySelector('[data-wb-document]');
    if (!nearest && doc) {
        wbRequestDocumentMenu(ev, doc);
        return;
    }
    if (ev.target.closest('[contenteditable="true"], .wb-editing')) return;
    var block = nearest ? nearest.closest('[data-wb-edit]') : ev.target.closest('[data-wb-edit]');
    var plugin = wbPluginSourceOwner(nearest, block);
    var instance = ev.target.closest('[data-plugin-instance]');
    if (instance) plugin = block || wbPluginSourceOwner(instance.closest('[data-wb-plugin-source]'), null);
    if (plugin && !block) {
        ev.preventDefault();
        ev.stopPropagation();
        var readonlyRaw = new TextDecoder().decode(Uint8Array.from(atob(plugin.dataset.wbPluginSource), function(c) { return c.charCodeAt(0); }));
        bridge.onPluginContext('', readonlyRaw, -1, wbScrollAnchor(plugin), 0, wbPluginRaw(nearest || plugin));
        return;
    }
    if (!plugin || !block) {
        // 文档标记仅在可编辑预览中存在，也覆盖空任务和页面外围留白。
        if (doc) wbRequestDocumentMenu(ev, doc);
        return;
    }
    if (block.closest('.wb-editing, .wb-edit-preview')) return;
    var body = plugin.querySelector('.task-list-body');
    var item = ev.target.closest('.task-item');
    var rows = body ? Array.from(body.children).filter(function(el) { return el.classList.contains('task-item'); }) : [];
    ev.preventDefault();
    ev.stopPropagation();
    var raw = new TextDecoder().decode(Uint8Array.from(atob(plugin.dataset.wbPluginSource), function(c) { return c.charCodeAt(0); }));
    var matches = [block].concat(Array.from(block.querySelectorAll('[data-wb-plugin-source]'))).filter(function(el) {
        return el.dataset.wbPluginSource === plugin.dataset.wbPluginSource && wbPluginSourceOwner(el, block) === el;
    });
    bridge.onPluginContext(block.dataset.wbEdit, raw, rows.indexOf(item), wbScrollAnchor(block), matches.indexOf(plugin), wbPluginRaw(nearest || plugin));
}, true);

