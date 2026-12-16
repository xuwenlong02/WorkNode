// Keep the Windows output DOM in a persistent phone WebView across refreshes.
function wbSyncOutput(html, followTail, live) {
    var root = document.getElementById('content-container');
    if (!root || (root._companionHtml === html && root._companionLive === live)) return;
    var first = root._companionHtml === undefined;
    var top = window.scrollY;
    var height = Math.max(document.body.scrollHeight, document.documentElement.scrollHeight);
    var follow = followTail && (first || top + innerHeight >= height - 200);
    function detailsByKey() {
        var counts = new Map(), items = new Map();
        root.querySelectorAll('details').forEach(function(item) {
            var summary = item.querySelector('summary');
            var name = item.id || item.dataset.runId || (item.className + ':' + (summary ? summary.textContent.trim() : ''));
            var occurrence = counts.get(name) || 0;
            counts.set(name, occurrence + 1);
            items.set(name + ':' + occurrence, item);
        });
        return items;
    }
    var opened = new Map();
    detailsByKey().forEach(function(item, key) {
        opened.set(key, {open: item.open, automatic: item.dataset.companionAutoOpen === '1'});
    });
    if (typeof wbHlObserver !== 'undefined' && wbHlObserver) wbHlObserver.disconnect();
    root.innerHTML = html;
    root._companionHtml = html;
    root._companionLive = live;
    detailsByKey().forEach(function(item, key) {
        var previous = opened.get(key);
        if (previous && !previous.automatic) item.open = previous.open;
        var activeGroup = item.matches('.ai-run-group:not([data-state])');
        var group = item.closest('.ai-run-group');
        var activeThought = item.matches('.ai-phase-analysis') && item.parentElement.lastElementChild === item
            && (!group || !group.dataset.state);
        if (live && (!previous || previous.automatic) && (activeGroup || activeThought)) {
            item.open = true;
            item.dataset.companionAutoOpen = '1';
        }
    });
    if (!root._companionClickBound) {
        root._companionClickBound = true;
        root.addEventListener('click', function(event) {
            var summary = event.target.closest('summary');
            if (summary) delete summary.parentElement.dataset.companionAutoOpen;
        }, true);
    }
    if (typeof wbReveal === 'function') wbReveal();
    if (typeof wbDecorateCode === 'function') wbDecorateCode();
    if (typeof wbRenderMermaid === 'function') wbRenderMermaid();
    setTimeout(function() {
        window.scrollTo(0, follow ? document.body.scrollHeight : top);
    }, 0);
}
