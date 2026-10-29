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
      .wb-review-orphans {margin-top:20px;border-top:1px solid #ddd;padding-top:8px;}
      .wb-review-row>td {padding:0!important;border:0!important;}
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
        node.querySelectorAll('button').forEach(function(b) {b.disabled = true;});
        bridge.onDocumentReview(JSON.stringify(Object.assign({action:action,token:state.token,request:id},fields)));
    }
    function removeForm() {if (form) {form.remove(); form = null;}}
    function identify(node) {
        var copy=node.cloneNode(true);
        copy.querySelectorAll('.wb-review-ui,.wb-review-row').forEach(function(n){n.remove();});
        return copy.textContent.replace(/\s+/g,'');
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
        var orphans = null;
        state.comments.forEach(function(note) {
            var card=panel('wb-review-note');card.dataset.reviewId=note.id;
            var head=element('div','wb-review-head');
            head.appendChild(element('span','', note.location ? '评审意见 · 第 '+note.location[0]+(note.location[1]!==note.location[0]?'–'+note.location[1]:'')+' 行' : '原文已变更 · 待复核'));
            var actions=element('div','wb-review-actions');actions.style.marginTop='0';
            var move=button(relocating===note.id?'取消定位':'重新定位',function(){
                if(form) {var input=form.querySelector('textarea');if(input)input.focus();return;}
                relocating=relocating===note.id?null:note.id;renderComments();
            });move.dataset.reviewAction='move';actions.appendChild(move);
            var remove=button('删除',function(){send('delete',{id:note.id},card,function(){if(relocating===note.id)relocating=null;});});
            remove.dataset.reviewAction='delete';actions.appendChild(remove);head.appendChild(actions);
            card.appendChild(head);card.appendChild(element('p','wb-review-body',note.body));
            if(relocating===note.id) card.appendChild(element('p','','请点击这条意见应对应的正文行。'));
            var target=targetFor(note.location);
            if (target) insertAfter(target,card);
            else {
                if(!orphans) {orphans=element('section','wb-review-orphans');orphans.appendChild(element('h3','','需要重新定位的评审意见'));document.getElementById('content-container').appendChild(orphans);}
                card.appendChild(element('p','', '原文：'+note.anchor.exact));orphans.appendChild(card);
            }
        });
    }
    function caretAt(e) {
        if (document.caretRangeFromPoint) return document.caretRangeFromPoint(e.clientX,e.clientY);
        return null;
    }
    function clickedLine(target,e) {
        var from=Number(target.dataset.wbReviewStart),to=Number(target.dataset.wbReviewEnd),caret=caretAt(e);
        var code=target.dataset.wbReviewCode, container=code?(target.querySelector('code')||target):target;
        if (caret && container.contains(caret.startContainer)) {
            var range=document.createRange();range.selectNodeContents(container);range.setEnd(caret.startContainer,caret.startOffset);
            var fragment=range.cloneContents();
            fragment.querySelectorAll('.wb-review-ui').forEach(function(n){n.remove();});
            fragment.querySelectorAll('br').forEach(function(br){br.replaceWith(document.createTextNode('\n'));});
            var extra=(fragment.textContent.match(/\n/g)||[]).length;
            if(code) from+=extra+(code==='fence'?1:0);
            else if(target.matches('p,li,h1,h2,h3,h4,h5,h6')) from+=extra;
            else return [from,to];
            return [Math.min(from,to),Math.min(from,to)];
        }
        return [from,to];
    }
    document.addEventListener('click',function(e) {
        if(!state || !state.enabled || e.button!==0 || e.target.closest('.wb-review-ui,.wb-editing')) return;
        var target=e.target.closest('[data-wb-review-start]');
        if(!target || !mapped.has(target)) {
            var owner=e.target.closest('[data-wb-edit]');
            if(!owner || e.target.closest('summary,button,a,input,select,textarea')) return;
            e.preventDefault();e.stopImmediatePropagation();
            if(!form) {
                var problem=panel('wb-review-error');
                problem.appendChild(element('p','','这处内容暂时无法准确定位到源码，请刷新后重试或选择附近正文。'));
                problem.appendChild(button('关闭',removeForm));form=insertAfter(owner,problem);
            }
            return;
        }
        e.preventDefault();e.stopImmediatePropagation();
        if(form) {var existing=form.querySelector('textarea');if(existing)existing.focus();return;}
        var location=clickedLine(target,e);
        if(relocating) {
            var note=document.querySelector('.wb-review-note[data-review-id="'+CSS.escape(relocating)+'"]');
            if(note) send('move',{id:relocating,start:location[0],end:location[1]},note,function(){relocating=null;});
            return;
        }
        var card=panel('wb-review-form');
        card.appendChild(element('div','wb-review-head','添加评审意见 · 第 '+location[0]+(location[1]!==location[0]?'–'+location[1]:'')+' 行'));
        var input=element('textarea');input.placeholder='说明此处的问题和期望的修改…';card.appendChild(input);
        var actions=element('div','wb-review-actions');
        actions.appendChild(button('取消',removeForm));
        actions.appendChild(button('确定',function(){
            if(!input.value.trim()){input.focus();return;}
            send('add',{start:location[0],end:location[1],body:input.value},card,removeForm);
        },true));card.appendChild(actions);form=insertAfter(target,card);input.focus();
    },true);
    document.addEventListener('dblclick',function(e){if(state&&state.enabled&&!e.target.closest('.wb-review-ui')){e.preventDefault();e.stopImmediatePropagation();}},true);
    window.wbReview={
        setState:function(next){
            if(state && state.token!==next.token){removeForm();relocating=null;pending.clear();}
            state=next;document.body.classList.toggle('wb-review-mode',!!state.enabled);
            if(!state.enabled){removeForm();relocating=null;document.querySelectorAll('.wb-review-note,.wb-review-row,.wb-review-orphans').forEach(function(n){n.remove();});return;}
            mapBlocks();renderComments();
        },
        feedback:function(id,error){
            var request=pending.get(id);if(!request)return;pending.delete(id);
            if(error){request.error.textContent=error;request.node.querySelectorAll('button').forEach(function(b){b.disabled=false;});}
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
