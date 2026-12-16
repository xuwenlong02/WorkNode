// Native document controls and selection take precedence over prose editing.
function wbNativeEditControl(target) {
    return target && target.closest && target.closest('summary, textarea, input, button, select, .wb-edit-preview, [data-plugin-instance]');
}

var wbProseSelection = null;

function wbHasTextSelection() {
    var selection = window.getSelection();
    return !!(selection && !selection.isCollapsed && selection.toString());
}

function wbProseSelectionInside(el, selection) {
    return selection && selection.rangeCount && el.contains(selection.anchorNode) && el.contains(selection.focusNode);
}

// A drag in a resting preview selects rendered nodes without opening an editor.
// Promote the selection only on deletion, so copying never changes focus or DOM.
function wbDeleteProseSelection(event) {
    if ((event.key !== 'Delete' && event.key !== 'Backspace') || event.defaultPrevented ||
            event.isComposing || event.keyCode === 229 || event.altKey || event.ctrlKey || event.metaKey ||
            !wbInlineEditingAllowed() || wbNativeEditControl(event.target)) return;
    var selection = window.getSelection();
    if (!selection || !selection.rangeCount || selection.isCollapsed) return;
    var range = selection.getRangeAt(0).cloneRange();
    var node = range.endContainer;
    var parent = node.nodeType === Node.ELEMENT_NODE ? node : node.parentElement;
    var el = parent && parent.closest('[data-wb-prose], [data-wb-prose-heading], [data-wb-prose-gap]');
    if (!el || wbNativeEditControl(parent)) return;
    if (!el.contains(range.startContainer)) {
        wbJoinProse(el, event, range);
        return;
    }
    if (el.isContentEditable && el.contains(document.activeElement)) return;
    wbEndProseSelection(false);
    wbOpenProse(el);
    if (!el._wbProse || !el.isContentEditable || !el.contains(range.commonAncestorContainer) || range.collapsed) return;
    event.preventDefault();
    el.focus({preventScroll: true});
    selection.removeAllRanges();
    selection.addRange(range);
    document.execCommand('delete', false);
}

function wbProseSelectionPoint(event) {
    var point = document.caretPositionFromPoint && document.caretPositionFromPoint(event.clientX, event.clientY);
    if (point) return {node: point.offsetNode, offset: point.offset};
    var range = document.caretRangeFromPoint && document.caretRangeFromPoint(event.clientX, event.clientY);
    return range && {node: range.startContainer, offset: range.startOffset};
}

function wbEndProseSelection(focus) {
    var state = wbProseSelection;
    if (!state) return;
    wbProseSelection = null;
    var el = state.el;
    delete el._wbProseSelecting;
    if (!el.isConnected) return;
    var selection = window.getSelection();
    var inside = wbProseSelectionInside(el, selection);
    var anchor = inside && [selection.anchorNode, selection.anchorOffset, selection.focusNode, selection.focusOffset];
    if (state.suspended) el.setAttribute('contenteditable', state.editable);
    if (focus && anchor && state.suspended) {
        el.focus({preventScroll: true});
        selection.setBaseAndExtent.apply(selection, anchor);
    }
}

document.addEventListener('mousedown', function(event) {
    if (event.button !== 0) return;
    var target = event.target;
    var el = document.querySelector('.wb-prose-editing');
    if (!el || el.dataset.composing === 'true') return;
    if (wbNativeEditControl(target) ||
        !target.closest('[data-wb-prose], [data-wb-prose-heading], [data-wb-prose-gap]')) {
        wbEndProseSelection(false);
        return;
    }
    if (!wbProseSelection || wbProseSelection.el !== el) {
        wbEndProseSelection(false);
        wbProseSelection = {el: el, editable: el.getAttribute('contenteditable'), suspended: false};
    }
    wbProseSelection.down = true;
    wbProseSelection.start = {x: event.clientX, y: event.clientY};
    wbProseSelection.moved = false;
    wbProseSelection.shift = event.shiftKey;
    var selection = window.getSelection();
    wbProseSelection.anchor = event.shiftKey && selection && selection.anchorNode ?
        {node: selection.anchorNode, offset: selection.anchorOffset} : wbProseSelectionPoint(event);
    el._wbProseSelecting = true;
}, true);

document.addEventListener('mousemove', function(event) {
    var state = wbProseSelection;
    if (!state || !state.down || !state.anchor || !(event.buttons & 1)) return;
    if (Math.abs(event.clientX-state.start.x)+Math.abs(event.clientY-state.start.y) > 4) state.moved = true;
    if (!state.moved) return;
    var point = wbProseSelectionPoint(event);
    if (!point) return;
    var el = state.el;
    if (!state.suspended) {
        if (el.contains(state.anchor.node) && el.contains(point.node)) return;
        var range = document.createRange();
        range.setStart(state.anchor.node,state.anchor.offset); range.collapse(true);
        if (range.comparePoint(point.node,point.offset) < 0) range.setStart(point.node,point.offset);
        else range.setEnd(point.node,point.offset);
        if (!range.intersectsNode(el)) return;
        // Only a cross-block drag leaves editing mode. Ordinary caret clicks,
        // word selection and in-block drags retain the native undo history.
        state.suspended = true;
        el.setAttribute('contenteditable','false');
    }
    window.getSelection().setBaseAndExtent(state.anchor.node,state.anchor.offset,point.node,point.offset);
    event.preventDefault();
}, true);

document.addEventListener('mouseup', function(event) {
    if (event.button !== 0 || !wbProseSelection) return;
    wbProseSelection.down = false;
    var selection = window.getSelection();
    if (wbProseSelection.suspended && !wbProseSelection.moved && !wbProseSelection.shift && wbProseSelection.anchor) {
        selection.collapse(wbProseSelection.anchor.node,wbProseSelection.anchor.offset);
    }
    if (!wbProseSelection.suspended || !selection || selection.isCollapsed || wbProseSelectionInside(wbProseSelection.el, selection))
        wbEndProseSelection(true);
    // Cross-block selection keeps its root noneditable until the selection is
    // cleared. Restoring contenteditable immediately would truncate the range.
}, true);

document.addEventListener('selectionchange', function() {
    if (!wbProseSelection || wbProseSelection.down) return;
    var selection = window.getSelection();
    if (!selection || selection.isCollapsed || wbProseSelectionInside(wbProseSelection.el, selection))
        wbEndProseSelection(true);
});

document.addEventListener('keydown', function(event) {
    wbDeleteProseSelection(event);
    if (!wbProseSelection) return;
    if (event.key === 'Tab') wbEndProseSelection(false);
    else if (event.key === 'Escape') {
        var idx = wbProseSelection.el.dataset.wbEdit;
        wbEndProseSelection(false);
        event.preventDefault();
        wbRestoreEdit(idx);
    }
}, true);
