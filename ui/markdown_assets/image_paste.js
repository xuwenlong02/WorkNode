// 粘贴 / 拖入图片（对齐 Typora 的 insertImageFromURL，逆向结论见
// docs/research/typora-markdown/research.md §6）。页面只判断「这是一次图片粘贴」并记下插入点；
// 文件由宿主落盘（归档目录、命名、相对路径都在宿主，见 ui/preview_image_paste.py），
// 再回来把图片插进目标块。
// 文本偏移写成它 = 块末尾（wbProseSelectOffset 落到块尾）
var WB_IMAGE_END = 1e9;

function wbImageFiles(transfer) {
    // 拖入 / 粘贴的图片文件。Chromium 把剪贴板里的位图也暴露成一个 File（截图一般叫 image.png）。
    if (!transfer || !transfer.files) return [];
    return Array.from(transfer.files).filter(function(file) {
        return file && (/^image\//i.test(file.type) || /\.(png|jpe?g|jfif|svg|gif|bmp|webp|tiff)$/i.test(file.name));
    });
}
function wbHtmlHasText(html) {
    // 只解析不执行：template 里的内容不跑脚本、不加载图片。
    var template = document.createElement('template');
    template.innerHTML = html;
    return !!template.content.textContent.trim();
}
function wbIsImageTransfer(transfer) {
    // Typora 的顺序：HTML → 文件 → 位图 → 纯文本，文字排在最后。图文混排的网页内容不在这里接管——
    // 只把图挑出来会丢掉文字，照旧按文本粘贴。
    if (!transfer) return false;
    var html = transfer.getData('text/html') || '';
    if (html && wbHtmlHasText(html)) return false;
    // Some spreadsheets provide only tab-separated cells and a bitmap preview.
    if (transfer.files && transfer.files.length &&
            wbClipboardTableRows(transfer.getData('text/plain').replace(/\r\n?/g, '\n'), '')) return false;
    return !!(transfer.files && transfer.files.length) || /<img[\s>/]/i.test(html);
}
function wbFileTextControl(target) {
    // 这些控件自己会接住粘贴 / 拖进来的文字，不替它们做主。
    return !!(target && target.closest && target.closest('textarea, input, select, [contenteditable]:not([data-wb-prose-input])'));
}
function wbCaretTextOffset(el, range) {
    // 光标之前（块内）的文字长度：只数文本节点，和 wbProseSelectOffset 是同一套数法。
    // comparePoint 返回 -1 / 0 / 1（点在区间之前 / 处于区间 / 之后），不是位掩码。
    var walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT), node, offset = 0;
    while ((node = walker.nextNode())) {
        if (range.comparePoint(node, node.length) > 0) {          // 节点末尾在光标后面：光标在它里面，或它整个在光标后面
            if (range.startContainer === node && range.comparePoint(node, 0) < 0) offset += range.startOffset;
            break;
        }
        offset += node.length;                                    // 整个节点都在光标之前
    }
    return offset;
}
function wbMarkdownSourceEditor(ta) {
    // 源码编辑框里只有「装 Markdown 的容器」才适合插图（任务清单、经验、循环…）；命令、普通代码块照 Typora 按纯文本粘贴。
    return /^\s*`{3,}(?:tasklist|lesson|loop|inout|action)\b/.test(ta.value || '');
}
function wbImageSourceTarget(ta) {
    return {idx: ta.closest('.wb-editing').dataset.wbEdit, mode: 'source', start: ta.selectionStart, end: ta.selectionEnd};
}
function wbImageProseTarget(el, range) {
    // range = 块里的一个点。有选区时取选区起点（Typora 同款：插在前面，不替换选中的文字）。
    var caret = document.createRange();
    caret.setStart(range.startContainer, range.startOffset);
    caret.collapse(true);
    return {idx: el.dataset.wbEdit, mode: 'prose', offset: wbCaretTextOffset(el, caret), atStart: wbProseAtStart(el, caret)};
}
function wbImagePasteTarget(ev) {
    // 返回 {idx, mode, …} 插入点；不是插图的地方返回 null（交给默认的文本粘贴）。
    var dropped = ev.type === 'drop';
    var target = ev.target;
    if (!target || !target.closest || !wbInlineEditingAllowed()) return null;
    var editing = target.closest('.wb-editing');
    if (editing) {
        var ta = editing.querySelector('textarea.wb-edit-area');
        if (ta) return target === ta && wbMarkdownSourceEditor(ta) ? wbImageSourceTarget(ta) : null;
        if (!editing._wbProse) return null;
        // 插入点：拖入看鼠标位置，粘贴看光标。
        var range = null, point = dropped ? wbProseSelectionPoint(ev) : null;
        if (point && editing.contains(point.node)) {
            range = document.createRange();
            range.setStart(point.node, point.offset);
        } else {
            var selection = window.getSelection();
            if (selection && selection.rangeCount && editing.contains(selection.getRangeAt(0).startContainer)) range = selection.getRangeAt(0);
        }
        if (!range) return null;
        var leaf = range.startContainer.nodeType === Node.ELEMENT_NODE ? range.startContainer : range.startContainer.parentElement;
        var code = leaf.closest('code, pre');
        if (code) {
            if (!dropped || !editing.contains(code)) return null;   // 粘贴：代码里不插图（Typora 同款）
            range = document.createRange();
            range.setStartAfter(code);                              // 拖到代码上：插在代码后面
        }
        return wbImageProseTarget(editing, range);
    }
    if (wbFileTextControl(target)) return null;
    var el = null;
    if (dropped) {
        // 有源码框开着（任务清单、经验、循环…）：拖进来的图插到它的光标处
        var open = document.querySelector('.wb-editing textarea.wb-edit-area');
        if (open && wbMarkdownSourceEditor(open)) return wbImageSourceTarget(open);
        // 没在编辑：拖到哪一段就插进哪一段（离鼠标最近的那一块）
        var doc = document.querySelector('[data-wb-document]');
        el = doc ? wbDocumentMenuTarget(ev, doc) : null;
        if (el && !el.hasAttribute('data-wb-prose-gap')) {
            var hit = wbProseSelectionPoint(ev);
            el = hit && el.contains(hit.node) ? el : null;         // 没落在正文上：落到文末的插入区
        }
    }
    if (!el) el = document.querySelector('[data-wb-prose-gap].wb-prose-tail');   // 粘贴：文末的插入区
    if (!el || el.dataset.wbEdit === undefined) return null;
    if (dropped && !el.hasAttribute('data-wb-prose-gap')) {
        el._wbImagePoint = [ev.clientX, ev.clientY];               // 这一块打开时光标落在鼠标位置
        return {idx: el.dataset.wbEdit, mode: 'prose', offset: null, atStart: false, open: true};
    }
    return {idx: el.dataset.wbEdit, mode: 'prose', offset: 0, atStart: true, open: true};
}
function wbInsertImages(idx, bookmarkJson, items, attempt) {
    // items 可以是宿主 json.dumps 出来的数组字面量，也可以是它的字符串形式（页面内调用）
    attempt = attempt || 0;
    var el = wbEditEl(idx), bookmark;
    if (!el) return false;
    try { bookmark = JSON.parse(bookmarkJson) || {}; items = typeof items === 'string' ? JSON.parse(items) : items; } catch (_) { return false; }
    if (!items || !items.length) return false;
    var text = items.map(function(item) { return item.md; }).join('\n\n');
    if (bookmark.mode === 'source') {
        var ta = el.querySelector('textarea.wb-edit-area');
        if (!ta) return false;                                   // 源码编辑已经结束：不插到别处
        var start = Math.max(0, Math.min(bookmark.start, ta.value.length));
        var end = Math.max(start, Math.min(bookmark.end, ta.value.length));
        ta.value = ta.value.slice(0, start) + text + ta.value.slice(end);
        ta.selectionStart = ta.selectionEnd = start + text.length;
        ta.dispatchEvent(new Event('input', {bubbles: true}));
        return true;
    }
    // 宿主落盘的这一小会儿里用户可能已经点到别处：那个块还在编辑就插在记下的位置，
    // 不在了（或本来就没在编辑）就打开它插进去，插完直接保存。
    var live = !!el._wbProse;
    if (!live) {
        // 拖到某一段上：这一块打开时光标落在鼠标位置。别的块还在编辑时 wbOpenProse 先让那个块保存、
        // 再由页面接着打开这一块——等交接完（最多约 3 秒）再插到记下的位置。
        var point = el._wbImagePoint;
        wbOpenProse(el, point ? {clientX: point[0], clientY: point[1]} : undefined);
        if (!el._wbProse) {
            if (attempt < 40) setTimeout(function () { wbInsertImages(idx, bookmarkJson, items, attempt + 1); }, 80);
            return true;
        }
    }
    var selection = window.getSelection();
    var focused = false;
    if (!el.hasAttribute('data-wb-prose-plain') && selection && selection.rangeCount) {
        if (typeof bookmark.offset === 'number') wbProseSelectOffset(el, bookmark.offset);
        else if (!el.contains(selection.getRangeAt(0).startContainer)) wbProseSelectOffset(el, WB_IMAGE_END);
        var caret = selection.getRangeAt(0);
        var node = caret.startContainer.nodeType === Node.ELEMENT_NODE ? caret.startContainer : caret.startContainer.parentElement;
        var code = node.closest('code, pre');
        if (code && el.contains(code)) selection.collapse(code.parentNode, Array.from(code.parentNode.childNodes).indexOf(code) + 1);
        caret = selection.getRangeAt(0);
        var atStart = typeof bookmark.offset === 'number' ? bookmark.atStart : wbProseAtStart(el, caret);
        // 光标前面有字时先空一格（Typora 同款），图片和前面的文字才不会粘在一起。
        var html = (atStart ? '' : ' ') + items.map(function(item) { return item.html; }).join('<br><br>');
        // 页面此刻有焦点（正常情况）走原生命令，保留浏览器的撤销历史；焦点丢了（右键菜单还开着、
        // 窗口没激活）原生命令不生效，就直接改 DOM 并把草稿同步给宿主。
        var before = el.innerHTML;
        focused = document.hasFocus() && el.contains(document.activeElement);
        if (focused) {
            if (!atStart) document.execCommand('insertText', false, ' ');
            items.forEach(function(item, index) {
                if (index) document.execCommand('insertParagraph');  // 多张图各占一段（Typora 同款）
                document.execCommand('insertHTML', false, item.html);
            });
        }
        if (el.innerHTML === before) wbInsertNodes(el, html);
    } else {
        var plain = text;
        var was = el.innerText;
        document.execCommand('insertText', false, plain);
        if (el.innerText === was) wbInsertNodes(el, _plainHtml(plain));
    }
    if (!live) {
        if (focused) el.blur();                                   // 失焦即保存
        else wbCommitEdit(el.dataset.wbEdit);
    }
    return true;
}
function wbInsertNodes(el, html) {
    // 不靠焦点的插入：按当前选区直接放进 DOM，光标落到块尾，再让编辑模型把这次改动同步出去。
    var selection = window.getSelection();
    if (!selection || !selection.rangeCount) return false;
    var range = selection.getRangeAt(0);
    if (!el.contains(range.startContainer)) return false;
    var template = document.createElement('template');
    template.innerHTML = html;
    range.deleteContents();
    range.insertNode(template.content);
    var after = document.createRange();
    after.selectNodeContents(el);
    after.collapse(false);
    selection.removeAllRanges();
    selection.addRange(after);
    if (typeof el._wbProseDraft === 'function') el._wbProseDraft();
    return true;
}
function wbDroppedImageSource(transfer) {
    // 从别的程序里拖来的一张网络图片：没有文件，只有一段 <img>（或一个图片地址）。
    var html = transfer.getData('text/html') || '', match = /<img\b[^>]*\bsrc\s*=\s*["']?([^"'\s>]+)/i.exec(html);
    if (match && /^https?:\/\//i.test(match[1])) return match[1];
    var link = (transfer.getData('text/uri-list') || transfer.getData('text/plain') || '').split(/\r?\n/)[0].trim();
    return /^https?:\/\/\S+$/i.test(link) && /\.(png|jpe?g|jfif|svg|gif|bmp|webp|tiff)$/i.test(link.split(/[?#]/)[0]) ? link : '';
}
function wbHandleImageTransfer(ev, dropped) {
    if (typeof bridge === 'undefined' || !bridge || !bridge.onPasteImages) return;
    var transfer = dropped ? ev.dataTransfer : ev.clipboardData;
    if (!wbIsImageTransfer(transfer)) return;
    var target = wbImagePasteTarget(ev);
    if (!target) {
        // 可编辑的文档里拖入图片、却找不到能插的正文：也不让浏览器打开这个文件（页面会被换成那张图）
        if (dropped && wbInlineEditingAllowed() && !wbFileTextControl(ev.target)) ev.preventDefault();
        return;
    }
    ev.preventDefault();
    ev.stopPropagation();
    if (!dropped) {                                              // 粘贴：宿主自己读系统剪贴板（能拿到本地文件的真实路径）
        bridge.onPasteImages(String(target.idx), JSON.stringify(target), '');
        return;
    }
    var files = wbImageFiles(transfer), left = files.length, payload = new Array(files.length);  // 拖入：文件内容只能从页面交给宿主
    if (!left) {
        var url = wbDroppedImageSource(transfer);
        if (url) bridge.onPasteImages(String(target.idx), JSON.stringify(target), JSON.stringify([{url: url}]));
        return;
    }
    files.forEach(function(file, index) {
        var reader = new FileReader();
        function done() { payload[index] = file ? {name: file.name, type: file.type, data: String(reader.result)} : null; if (!--left) send(); }
        function send() { bridge.onPasteImages(String(target.idx), JSON.stringify(target), JSON.stringify(payload)); }
        reader.onload = function() { done(); };
        reader.onerror = function() { file = null; done(); };
        reader.readAsDataURL(file);
    });
}
document.addEventListener('paste', function(ev) { wbHandleImageTransfer(ev, false); }, true);
document.addEventListener('drop', function(ev) { wbHandleImageTransfer(ev, true); }, true);
// 拖着文件经过页面时先接住，否则松手会由浏览器打开这个文件（离开当前文档）。
document.addEventListener('dragover', function(ev) {
    if (wbInlineEditingAllowed() && ev.dataTransfer && Array.from(ev.dataTransfer.types || []).includes('Files') &&
            !wbFileTextControl(ev.target)) ev.preventDefault();
}, true);
