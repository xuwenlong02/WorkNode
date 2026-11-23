// Optional, local-only review UI. Source lines come from markdown-it source maps.
(function () {
    'use strict';
    var state = null, serial = 0, pending = new Map(), form = null, relocating = null, mapped = new Set();
    var style = document.createElement('style');
    style.textContent = `
      body.wb-review-mode [data-wb-review-start] {cursor:comment;cursor:crosshair;}
      body.wb-review-mode [data-wb-review-start]:hover:not(:has([data-wb-review-start]:hover)) {outline:1px dashed #a6b5ec;outline-offset:3px;}
      .wb-review-ui {box-sizing:border-box;background:#f6f8ff;border:1px solid #c5cfed;border-radius:7px;
        padding:12px;margin:8px 0 12px;font:14px/1.55 -apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;color:#27354b;cursor:auto;}
      .wb-review-ui:hover {outline:none!important;}
      .wb-review-ui p {margin:6px 0;white-space:pre-wrap;overflow-wrap:anywhere;}
      .wb-review-ui textarea {box-sizing:border-box;width:100%;min-height:105px;resize:vertical;border:1px solid #bac5e2;
        border-radius:5px;background:#fff;color:#202a3c;padding:9px;font:inherit;}
      .wb-review-ui button {border:1px solid #bdc7df;border-radius:5px;background:#fff;color:#334767;padding:5px 12px;cursor:pointer;}
      .wb-review-ui button.wb-review-primary {background:#5265cc;color:white;border-color:#5265cc;}
      .wb-review-ui button:disabled {opacity:.55;cursor:wait;}
      .wb-review-head,.wb-review-actions {display:flex;align-items:center;gap:8px;}
      .wb-review-head {font-size:12px;color:#60708c;justify-content:space-between;}
      .wb-review-actions {justify-content:flex-end;margin-top:8px;}
      .wb-review-error {color:#b13f35;font-size:12px;white-space:pre-wrap;}
      .wb-review-note .wb-review-body {white-space:pre-wrap;}
      .wb-review-status {font:inherit;color:inherit;background:transparent;border:1px solid #bdc7df;border-radius:5px;padding:4px;}
      .wb-review-conclusion {border-left:3px solid #779987;padding-left:10px;}
      .wb-review-orphans {margin-top:20px;border-top:1px solid #ddd;padding-top:8px;}
      .wb-review-row>td {padding:0!important;border:0!important;}
      .wb-review-extend-hint {font-size:12px;color:#60708c;margin:4px 0;}
      .wb-review-range {outline:2px solid #a6b5ec;outline-offset:2px;background:rgba(120,140,220,.09);}
    `;
    document.head.appendChild(style);
    function element(tag, cls, text) {
        var node = document.createElement(tag); if (cls) node.className = cls;
        if (text !== undefined) node.textContent = text; return node;
    }
    function button(text, fn, primary) {
        var b = element('button', primary ? 'wb-review-primary' : '', text);
        b.type = 'button'; b.addEventListener('click', fn); return b;
    }
    function panel(cls) {
        var node = element('div', 'wb-review-ui ' + cls);
        node.setAttribute('contenteditable', 'false');
        ['click', 'dblclick', 'mousedown', 'keydown', 'contextmenu'].forEach(function(type) {
            node.addEventListener(type, function(e) {e.stopPropagation();});
        });
        return node;
    }
    function insertAfter(target, card) {
        if (target.tagName === 'TR') {
            var row = element('tr', 'wb-review-row'), cell = document.createElement('td');
            cell.colSpan = target.cells.length || 1; cell.appendChild(card); row.appendChild(cell);
            target.after(row); return row;
        }
        if (target.tagName === 'LI') {target.appendChild(card); return card;}
        target.after(card); return card;
    }
    function send(action, fields, node, done) {
        var error = node.querySelector('.wb-review-error');
        if (!error) {error = element('div', 'wb-review-error'); node.appendChild(error);}
        if (!bridge || !bridge.onDocumentReview) {error.textContent = '文档尚未就绪，请稍后重试'; return;}
        var id = String(++serial);
        pending.set(id, {node:node,error:error,done:done});
        node.querySelectorAll('button,select').forEach(function(b) {b.disabled = true;});
        bridge.onDocumentReview(JSON.stringify(Object.assign({action:action,token:state.token,request:id},fields)));
    }
    // 范围扩展（2026-11-20 用户拍板「点击出框，继续点增加评审范围」）：
    // 表单开着时点击/框选其他正文 → 区间取并集，实时改标题并高亮覆盖块。
    var formLocation = null;
    function clearRangeHighlight() {
        document.querySelectorAll('.wb-review-range').forEach(function(n){n.classList.remove('wb-review-range');});
    }
    function refreshRangeHighlight() {
        clearRangeHighlight();
        if(!formLocation) return;
        mapped.forEach(function(node) {
            if(!node.isConnected) return;
            var from=Number(node.dataset.wbReviewStart),to=Number(node.dataset.wbReviewEnd);
            if(from<=formLocation[1] && to>=formLocation[0]) node.classList.add('wb-review-range');
        });
    }
    function removeForm() {
        if (form) {form.remove(); form = null;}
        formLocation = null;
        clearRangeHighlight();
    }
    function extendForm(target, location) {
        if(!form || !form.isConnected || !formLocation) return false;
        formLocation = [Math.min(formLocation[0], location[0]), Math.max(formLocation[1], location[1])];
        var caption = form.querySelector('.wb-review-caption');
        if (caption) caption.textContent = '第 '+formLocation[0]+(formLocation[1]!==formLocation[0]?'–'+formLocation[1]:'')+' 行';
        refreshRangeHighlight();
        form.scrollIntoView({block:'nearest'});
        focusForm();  // 草稿编辑不因扩展失焦
        return true;
    }
    function focusForm() {
        if(form && !form.isConnected) form=null;
        var input=form && form.querySelector('textarea');
        if(!input) return false;
        input.focus({preventScroll:true});form.scrollIntoView({block:'nearest'});
        return true;
    }
    function identify(node) {
        var copy=node.cloneNode(true);
        copy.querySelectorAll('.wb-review-ui,.wb-review-row').forEach(function(n){n.remove();});
        // Python-Markdown extra renders [^label] as a numbered link. Restore
        // its source identity instead of comparing the display number to text.
        copy.querySelectorAll('sup > a.footnote-ref[href^="#fn:"]').forEach(function(ref){
            ref.parentElement.replaceWith(document.createTextNode('[^'+ref.getAttribute('href').slice(4)+']'));
        });
        copy.querySelectorAll('.footnote-backref').forEach(function(ref){ref.remove();});
        var prefix='', note=node.closest('li[id^="fn:"]');
        if(node.tagName==='P' && note && note.querySelector('p')===node) prefix='[^'+note.id.slice(3)+']:';
        return (prefix+copy.textContent).replace(/\s+/g,'');
    }
    function mark(node,item) {
        node.dataset.wbReviewStart=item.start;node.dataset.wbReviewEnd=item.end;
        if(item.code) node.dataset.wbReviewCode=item.fence?'fence':'indented';
        mapped.add(node);
    }
    function mapBlocks() {
        mapped.clear();
        var root=document.getElementById('content-container');
        root.querySelectorAll('[data-wb-review-start]').forEach(function(node){
            delete node.dataset.wbReviewStart;delete node.dataset.wbReviewEnd;delete node.dataset.wbReviewCode;
        });
        Object.keys(state.blocks).forEach(function(idx) {
            var owner = root.querySelector('[data-wb-edit="' + idx + '"]');
            if (!owner) return;
            var spec = state.blocks[idx], sources = new Map(), rendered = new Map();
            spec.plan.forEach(function(item) {
                var key=JSON.stringify([item.tag,item.text]);
                if(!sources.has(key)) sources.set(key,[]);sources.get(key).push(item);
            });
            // Opaque plugins/converted diagrams can be reviewed as a whole.
            // Prose must have a verified match: its first line is not a fallback.
            if(spec.kind==='plugin' || spec.kind==='code') mark(owner,spec);
            var nodes = Array.from(owner.querySelectorAll('p,li,tr,blockquote,h1,h2,h3,h4,h5,h6,pre'));
            if (owner.matches('p,li,tr,blockquote,h1,h2,h3,h4,h5,h6,pre')) nodes.unshift(owner);
            nodes.forEach(function(node) {
                if(node.closest('.wb-review-ui') || node.classList.contains('wb-review-row') || node.closest('[data-wb-edit]')!==owner) return;
                var key=JSON.stringify([node.tagName.toLowerCase(),identify(node)]);
                if(!rendered.has(key)) rendered.set(key,[]);rendered.get(key).push(node);
            });
            sources.forEach(function(items,key) {
                var matches=rendered.get(key)||[];
                // Duplicate text is paired in source order only when all of its
                // occurrences agree. An extra generated node cannot steal a range.
                if(matches.length!==items.length) return;
                matches.forEach(function(node,index){mark(node,items[index]);});
            });
        });
    }
    function targetFor(location) {
        if (!location) return null;
        var best = null, span = Infinity;
        mapped.forEach(function(node) {
            if(!node.isConnected) return;
            var from=Number(node.dataset.wbReviewStart),to=Number(node.dataset.wbReviewEnd);
            if (from<=location[0] && to>=location[1] && (to-from<span || (to-from===span && best && best.contains(node)))) {best=node;span=to-from;}
        });
        return best;
    }
    function renderComments() {
        document.querySelectorAll('.wb-review-note,.wb-review-row:not(:has(.wb-review-form)),.wb-review-orphans').forEach(function(n) {n.remove();});
        if (!state.enabled) return;
        var orphans = null, fileNotes = null;
        state.comments.forEach(function(note) {
            var card=panel('wb-review-note');card.dataset.reviewId=note.id;
            var head=element('div','wb-review-head');
            var fileNote=note.anchor.kind==='file';
            head.appendChild(element('span','', fileNote ? '文件评审 · '+note.anchor.label : note.location ? '评审意见 · 第 '+note.location[0]+(note.location[1]!==note.location[0]?'–'+note.location[1]:'')+' 行' : '原文已变更 · 待复核'));
            var actions=element('div','wb-review-actions');actions.style.marginTop='0';
            var status=element('select','wb-review-status');status.setAttribute('aria-label','评审状态');
            Object.keys(state.status_labels||{}).forEach(function(value){
                var option=element('option','',state.status_labels[value]);option.value=value;status.appendChild(option);
            });
            status.value=note.status||'pending';
            status.addEventListener('change',function(){send('status',{id:note.id,status:status.value},card);});
            actions.appendChild(status);
            var move=button(relocating===note.id?'取消定位':'重新定位',function(){
                if(focusForm()) return;
                removeForm();
                relocating=relocating===note.id?null:note.id;renderComments();
            });move.dataset.reviewAction='move';actions.appendChild(move);
            var remove=button('删除',function(){send('delete',{id:note.id},card,function(){if(relocating===note.id)relocating=null;});});
            remove.dataset.reviewAction='delete';actions.appendChild(remove);head.appendChild(actions);
            card.appendChild(head);card.appendChild(element('p','wb-review-body',note.body));
            if(note.conclusion) card.appendChild(element('p','wb-review-conclusion','处理结论：\n'+note.conclusion));
            if(relocating===note.id) card.appendChild(element('p','','请点击这条意见应对应的正文行。'));
            var target=targetFor(note.location);
            if (target) insertAfter(target,card);
            else {
                var section=fileNote?fileNotes:orphans;
                if(!section) {
                    section=element('section','wb-review-orphans');
                    section.appendChild(element('h3','',fileNote?'文件评审':'需要重新定位的评审意见'));
                    document.getElementById('content-container').appendChild(section);
                    if(fileNote) fileNotes=section; else orphans=section;
                }
                if(note.anchor.exact) card.appendChild(element('p','', '原文：'+note.anchor.exact));
                section.appendChild(card);
            }
        });
    }
    function blockRange(target) {
        return [Number(target.dataset.wbReviewStart),Number(target.dataset.wbReviewEnd)];
    }
    // 光标位置 → 源码行号（代码块/正文各自按换行计数；null = 无法精确定位，
    // 调用方回落整块范围）。行号语义：光标前出现的换行数 + 块起始行。
    function lineAtCaret(target, node, offset) {
        var to=Number(target.dataset.wbReviewEnd);
        var code=target.dataset.wbReviewCode, container=code?(target.querySelector('code')||target):target;
        if (!container || !container.contains(node)) return null;
        var range=document.createRange();range.selectNodeContents(container);range.setEnd(node,offset);
        var fragment=range.cloneContents();
        fragment.querySelectorAll('.wb-review-ui').forEach(function(n){n.remove();});
        fragment.querySelectorAll('br').forEach(function(br){br.replaceWith(document.createTextNode('\n'));});
        var extra=(fragment.textContent.match(/\n/g)||[]).length;
        if(code) return Math.min(Number(target.dataset.wbReviewStart)+extra+(code==='fence'?1:0),to);
        if(target.matches('p,li,h1,h2,h3,h4,h5,h6')) return Math.min(Number(target.dataset.wbReviewStart)+extra,to);
        return null;
    }
    // 框选文字 → 精确源码行区间（2026-11-20 用户诉求：只能点击、无法框选）。
    // 要求选区完整落在同一个可评审块内（跨块不猜）；端点行号算不出回落整块。
    function selectedLocation(target) {
        var sel=window.getSelection();
        if(!sel || sel.isCollapsed || !sel.rangeCount) return null;
        var range=sel.getRangeAt(0);
        var nodeFor=function(n){return n.nodeType===1?n:n.parentElement;};
        var startT=nodeFor(range.startContainer).closest('[data-wb-review-start]');
        var endT=nodeFor(range.endContainer).closest('[data-wb-review-start]');
        if(!startT || startT!==target || endT!==target) return null;
        var s=lineAtCaret(target,range.startContainer,range.startOffset);
        var e=lineAtCaret(target,range.endContainer,range.endOffset);
        if(s===null||e===null) return blockRange(target);
        return [Math.min(s,e),Math.max(s,e)];
    }
    function openForm(target, location) {
        removeForm();
        formLocation = [location[0], location[1]];
        var card=panel('wb-review-form');
        var head=element('div','wb-review-head');
        var caption=element('span','wb-review-caption','第 '+location[0]+(location[1]!==location[0]?'–'+location[1]:'')+' 行');
        head.appendChild(element('span','','添加评审意见 · '));
        head.appendChild(caption);
        card.appendChild(head);
        card.appendChild(element('p','wb-review-extend-hint','继续点击正文（或框选）可扩大评审范围。'));
        var input=element('textarea');input.placeholder='说明此处的问题和期望的修改…';card.appendChild(input);
        var actions=element('div','wb-review-actions');
        actions.appendChild(button('取消',removeForm));
        actions.appendChild(button('确定',function(){
            if(!input.value.trim()){input.focus();return;}
            var save=[formLocation[0],formLocation[1]];
            send('add',{start:save[0],end:save[1],body:input.value},card,function(){
                if(form && form.contains(card)) removeForm();
            });
        },true));card.appendChild(actions);form=insertAfter(target,card);focusForm();
        refreshRangeHighlight();
    }
    // 框选路径：mouseup 时选区非空且两端落在同一可评审块 → 以首尾行号为精确
    // 锚点（2026-11-20 用户诉求「无法框选，只能点击」）。捕获后清空选区，
    // 防残留选区吞掉后续点击路径。
    document.addEventListener('mouseup',function(e) {
        if(!state || !state.enabled || e.button!==0) return;
        if(e.target && e.target.closest && e.target.closest('.wb-review-ui,.wb-editing,summary,button,a,input,select,textarea')) return;
        var sel=window.getSelection();
        if(!sel || sel.isCollapsed || !sel.rangeCount) return;
        var range=sel.getRangeAt(0);
        var nodeFor=function(n){return n.nodeType===1?n:n.parentElement;};
        var startNode=nodeFor(range.startContainer);
        if(!startNode || !startNode.closest) return;
        var target=startNode.closest('[data-wb-review-start]');
        if(!target || !mapped.has(target)) return;
        var endT=nodeFor(range.endContainer);
        if(!endT || !endT.closest || endT.closest('[data-wb-review-start]')!==target) return;
        var location=selectedLocation(target)||blockRange(target);
        sel.removeAllRanges();
        e.preventDefault();e.stopImmediatePropagation();
        if(extendForm(target, location)) return;
        openForm(target, location);
    },true);
    document.addEventListener('click',function(e) {
        if(!state || !state.enabled || e.button!==0 || e.target.closest('.wb-review-ui,.wb-editing')) return;
        var liveSelection=window.getSelection();
        if(liveSelection && !liveSelection.isCollapsed) return;  // 选区路径由 mouseup 处理
        var target=e.target.closest('[data-wb-review-start]');
        if(!target || !mapped.has(target)) {
            var owner=e.target.closest('[data-wb-edit]');
            if(!owner || e.target.closest('summary,button,a,input,select,textarea')) return;
            e.preventDefault();e.stopImmediatePropagation();
            if(!form || !form.isConnected) {
                removeForm();
                var problem=panel('wb-review-error');
                problem.appendChild(element('p','','这处内容暂时无法准确定位到源码，请刷新后重试或选择附近正文。'));
                problem.appendChild(button('关闭',removeForm));
                form=insertAfter(e.target.closest('p,li,tr,blockquote,h1,h2,h3,h4,h5,h6,pre')||owner,problem);
                problem.scrollIntoView({block:'nearest'});
            }
            return;
        }
        e.preventDefault();e.stopImmediatePropagation();
        // 表单开着时点击其他正文 = 扩大评审范围（草稿保留）；没开表单才新开。
        if(extendForm(target, blockRange(target))) return;
        removeForm();  // A positioning hint is not an unsaved review draft.
        // 普通点击 = 整段锚点（AI 拿到完整段落上下文，不再只给单行摘录——
        // 2026-11-20 用户反馈「点击之后 AI 不知道改哪些部分」）；精确范围用框选。
        var location=blockRange(target);
        if(relocating) {
            var note=document.querySelector('.wb-review-note[data-review-id="'+CSS.escape(relocating)+'"]');
            if(note) send('move',{id:relocating,start:location[0],end:location[1]},note,function(){relocating=null;});
            return;
        }
        openForm(target, location);
    },true);
    document.addEventListener('dblclick',function(e){if(state&&state.enabled&&!e.target.closest('.wb-review-ui')){e.preventDefault();e.stopImmediatePropagation();}},true);
    window.wbReview={
        setState:function(next){
            var entering=next.enabled && (!state || !state.enabled);
            if(state && state.token!==next.token){removeForm();relocating=null;pending.clear();}
            state=next;document.body.classList.toggle('wb-review-mode',!!state.enabled);
            if(!state.enabled){removeForm();relocating=null;document.querySelectorAll('.wb-review-note,.wb-review-row,.wb-review-orphans').forEach(function(n){n.remove();});return;}
            if(entering && typeof wbFinishInlineEditing==='function') wbFinishInlineEditing();
            mapBlocks();renderComments();
        },
        feedback:function(id,error){
            var request=pending.get(id);if(!request)return;pending.delete(id);
            if(error){request.error.textContent=error;request.node.querySelectorAll('button,select').forEach(function(b){b.disabled=false;});}
            else if(request.done)request.done();
        }
    };
    // Mermaid and other renderers may replace source-backed DOM after load.
    // Rebind those changes without treating our own review cards as document text.
    var refreshPending=false, root=document.getElementById('content-container');
    new MutationObserver(function(records) {
        if(!state || !state.enabled || refreshPending) return;
        var changed=records.some(function(record) {
            if(record.target.closest && record.target.closest('.wb-review-ui,.wb-review-row,.wb-review-orphans')) return false;
            return Array.from(record.addedNodes).concat(Array.from(record.removedNodes)).some(function(node) {
                return !(node.nodeType===1 && node.matches('.wb-review-ui,.wb-review-row,.wb-review-orphans'));
            });
        });
        if(!changed) return;
        refreshPending=true;requestAnimationFrame(function(){
            refreshPending=false;if(state && state.enabled){mapBlocks();if(!pending.size)renderComments();}
        });
    }).observe(root,{childList:true,subtree:true});
})();
