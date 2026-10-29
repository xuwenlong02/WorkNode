// A document link belongs to its host, including links inside editable prose.
var wbPendingLinks = [];
function wbFlushLinkRequests() {
    if (!bridge || !bridge.onLinkActivated) return;
    while (wbPendingLinks.length) {
        var link = wbPendingLinks.shift();
        bridge.onLinkActivated(link[0], link[1]);
    }
}
function wbOnDocumentLink(event) {
    if (event.type === 'click' ? event.button !== 0 : event.button !== 1) return;
    var anchor = event.target.closest && event.target.closest('a[href]');
    if (!anchor) return;
    var href = anchor.getAttribute('href');
    // Existing session-card actions use a placeholder link and their own bridge handler.
    if (href === '#' && anchor.hasAttribute('onclick')) return;
    event.preventDefault();
    event.stopImmediatePropagation();
    if (!href || /^\s*(?:javascript|data|vbscript):/i.test(href)) return;
    var card = anchor.closest('.ask-user-block');
    var request = [href, card ? card.id.replace(/^ask-/, '') : ''];
    var active = document.querySelector('.wb-prose-editing');
    if (active) wbCommitEdit(active.dataset.wbEdit);
    wbPendingLinks.push(request);
    wbFlushLinkRequests();
}
document.addEventListener('click', wbOnDocumentLink, true);
document.addEventListener('auxclick', wbOnDocumentLink, true);
