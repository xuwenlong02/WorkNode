// Copy from the current source snapshot, including after an inline source patch.
function wbPluginRaw(plugin) {
    return new TextDecoder().decode(Uint8Array.from(atob(plugin.dataset.wbPluginSource), function(c) {
        return c.charCodeAt(0);
    }));
}

function wbCopyPluginContent(ev, button) {
    ev.preventDefault();
    ev.stopPropagation();
    var plugin = button.closest('[data-wb-plugin-source]');
    if (!plugin || button.disabled) return;
    function finish(ok) {
        button.disabled = false;
        button.dataset.copyState = ok ? 'copied' : 'failed';
        button.title = ok ? '已复制' : '复制失败，请重试';
        button.setAttribute('aria-label', button.title);
        clearTimeout(button.__copyFeedback);
        button.__copyFeedback = setTimeout(function() {
            delete button.dataset.copyState;
            button.title = '复制内容';
            button.setAttribute('aria-label', button.title);
        }, 1800);
    }
    try {
        if (!bridge || !bridge.onPluginCopyContent) return finish(false);
        button.disabled = true;
        bridge.onPluginCopyContent(wbPluginRaw(plugin), finish);
    } catch (_) {
        finish(false);
    }
}
