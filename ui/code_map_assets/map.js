/* Fixed world coordinates; D3 subdivides a region once, Cytoscape handles the viewport. */
(() => {
  'use strict';
  const container = document.getElementById('map'), empty = document.getElementById('empty');
  const tooltip = document.getElementById('tooltip'), grain = document.getElementById('grain');
  let bridge = null, revision = '', mapId = '', payload = {}, bounds = {}, nodes = new Map();
  let pending = new Set(), pointer = null, timer = null, rendering = false;
  const cy = cytoscape({container, elements: [], minZoom: .01, maxZoom: 1000000,
    layout: {name: 'preset'}, style: [], autoungrabify: true, boxSelectionEnabled: false});
  const kinds = {layer:'架构',module:'模块',group:'子系统 / 模块',dependency:'三方依赖',sdk:'SDK',external:'外部系统',
    file:'文件',class:'类 / 结构体',struct:'类 / 结构体',interface:'类 / 结构体',method:'方法',function:'方法',constructor:'方法'};
  function send(action, id = '', extra = {}) {
    const value = {action, id, revision, map_id: mapId, ...extra};
    if (bridge) bridge.action(JSON.stringify(value));
    if (window.worknodeMapTest) window.worknodeMapTest(value);
  }
  function allocate(data) {
    const added = {}, children = new Map();
    for (const node of data.nodes) {
      const group = children.get(node.parent_id) || [];
      group.push(node); children.set(node.parent_id, group);
    }
    const put = (id, rect) => { if (!bounds[id]) bounds[id] = added[id] = rect; };
    const layers = children.get('project') || [];
    put('project', [0,0,2200,Math.max(1,layers.length)*400+40]);
    layers.forEach((node,i) => put(node.id, [24,24+i*400,2152,376]));
    function place(parent) {
      const childrenHere = children.get(parent) || [], box = bounds[parent];
      if (!childrenHere.length || !box) return;
      const pad = Math.min(box[2],box[3])*.035, header = box[3]*.17;
      if (childrenHere.some(node => !bounds[node.id])) {
        const tree = d3.hierarchy({children:childrenHere}).sum(node => node.id ? Math.log2((node.weight||1)+2) : 0);
        d3.treemap().tile(d3.treemapResquarify).size([box[2]-2*pad,box[3]-header-pad]).paddingInner(pad*.65)(tree);
        tree.children.forEach(child => put(child.data.id, [box[0]+pad+child.x0,box[1]+header+child.y0,
          Math.max(1e-10,child.x1-child.x0),Math.max(1e-10,child.y1-child.y0)]));
      }
      childrenHere.forEach(child => place(child.id));
    }
    layers.forEach(node => place(node.id));
    if (Object.keys(added).length) send('geometry', '', {bounds:added});
  }
  function fit() {
    const layers = cy.nodes().filter(node => node.data('parent_id') === 'project');
    if (layers.length) cy.fit(layers, 40);
    schedule();
  }
  function focus(id) {
    pointer = null;
    const node = cy.getElementById(id);
    const box = bounds[id];
    if (node.length && box) {
      const zoom = Math.max(Math.min((container.clientWidth-140)/box[2],(container.clientHeight-140)/box[3]),
                            node.data('expandable')?Math.max(540/box[2],290/box[3]):0);
      cy.viewport({zoom,pan:{x:container.clientWidth/2-(box[0]+box[2]/2)*zoom,
                            y:container.clientHeight/2-(box[1]+box[3]/2)*zoom}});
    }
  }
  function expand(id, retry=false) {
    const node = nodes.get(id);
    if (!node || !node.expandable || pending.has(id) || (payload.errors?.[id] && !retry)) return;
    pending.add(id);
    send('expand', id, {retry});
  }
  function visible(node) {
    if (node.depth <= 2) return true;
    const parent = nodes.get(node.parent_id), box = bounds[node.parent_id];
    return !!parent && !!box && visible(parent) && box[2]*cy.zoom() > 310 && box[3]*cy.zoom() > 170;
  }
  function roads() {
    const counts = new Map();
    function representative(id) {
      while (nodes.has(id)) {
        const node = cy.getElementById(id);
        if (node.length && node.visible()) return id;
        id = nodes.get(id).parent_id;
      }
      return null;
    }
    for (const edge of payload.edges || []) {
      if (payload.roads === 'flow' && !['数据流','事件'].includes(edge.kind)) continue;
      if (payload.roads === 'dependencies' && ['数据流','事件'].includes(edge.kind)) continue;
      const source = representative(edge.source), target = representative(edge.target);
      if (!source || !target || source === target) continue;
      const key = JSON.stringify([source,target,edge.kind,edge.label]);
      const found = counts.get(key);
      if (found) found.count += edge.count || 1;
      else counts.set(key, {...edge,source,target});
    }
    cy.edges().remove();
    let index = 0;
    cy.add([...counts.values()].map(edge => ({data:{...edge,id:'visible-road-'+index++}})));
  }
  function viewport() {
    if (rendering) return;
    const zoom = cy.zoom(), extent = cy.extent();
    let deepest = null;
    cy.batch(() => {
      for (const node of payload.nodes || []) {
        const item = cy.getElementById(node.id), box = bounds[node.id];
        if (!box) continue;
        const shown = visible(node);
        const inView = box[0]+box[2] >= extent.x1 && box[1]+box[3] >= extent.y1 && box[0] <= extent.x2 && box[1] <= extent.y2;
        const label = node.label + (node.kind!=='layer' && node.depth<=2 && box[3]*zoom>100 && node.detail ? '\n'+node.detail.slice(0,65) : '');
        item.style({display:shown?'element':'none','font-size':(node.kind==='layer'?17:13)/zoom,
          'text-margin-y':18/zoom,'text-max-width':Math.max(1,box[2]-20/zoom),
          'text-margin-x':node.kind==='layer'?Math.min(0,-box[2]/2+140/zoom):0,
          'border-width':(node.id===payload.loading?3:1.2)/zoom,
          label:box[2]*zoom > 70 && box[3]*zoom > 28 ? label + (payload.loading===node.id?' · 理解中…':payload.errors?.[node.id]?' · 可重试':'') : ''});
        if (shown && inView && box[2]*zoom > 100 && box[3]*zoom > 45 && (!deepest || node.depth > deepest.depth)) deepest = node;
      }
      roads();
      cy.edges().style({'font-size':11/zoom,width:1.6/zoom,'arrow-scale':Math.max(.15,Math.min(1.2,1/zoom))});
    });
    const label = deepest ? (kinds[deepest.kind] || deepest.kind) : '架构';
    grain.textContent = '代码粒度：' + label;
    // The granularity indicator is independent of the physical zoom ratio.
    if (grain.dataset.kind !== label) { grain.dataset.kind = label; send('granularity','',{label}); }
    if (!payload.loading && !payload.busy && payload.auto_load !== false) {
      const point = pointer || {x:container.clientWidth/2,y:container.clientHeight/2};
      const probe = {x:(point.x-cy.pan().x)/zoom,y:(point.y-cy.pan().y)/zoom};
      const candidates = (payload.nodes || []).filter(node => {
        const box = bounds[node.id];
        return node.expandable && visible(node) && box && box[2]*zoom > 430 && box[3]*zoom > 200 &&
          probe.x>=box[0] && probe.y>=box[1] && probe.x<=box[0]+box[2] && probe.y<=box[1]+box[3];
      });
      candidates.sort((a,b)=>b.depth-a.depth);
      const target=candidates[0];
      if (target && (!target.expanded || target.needs_analysis)) expand(target.id);
    }
  }
  function schedule() { clearTimeout(timer); timer=setTimeout(viewport,140); }
  cy.on('zoom pan resize', schedule);
  container.addEventListener('pointermove',event=>{
    const rect=container.getBoundingClientRect();pointer={x:event.clientX-rect.left,y:event.clientY-rect.top};
  });
  container.addEventListener('pointerleave',()=>{pointer=null;});
  cy.on('tap','node', event => send('select',event.target.id()));
  cy.on('dbltap','node', event => {
    const node = event.target;
    if (node.data('expandable')) { focus(node.id()); expand(node.id(),true); }
    else send('open',node.id());
  });
  cy.on('tap','edge', event => {
    const edge=event.target.data();
    send('road','',{detail:edge.kind+' · '+edge.label+'\n'+edge.detail+'\n理解状态：'+edge.confidence+
      '\n'+(edge.evidence||[]).map(item=>item.file+':'+item.line+' · '+item.reason).join('\n')});
  });
  cy.on('mouseover','node, edge',event => {
    const item=event.target, data=item.data();
    container.style.cursor='pointer';
    tooltip.textContent=data.label+'\n'+(kinds[data.kind]||data.kind)+' · '+(data.confidence==='verified'?'有直接代码证据':data.confidence==='unknown'?'待理解':'AI 推断')+
      (data.detail?'\n'+data.detail:'');
    tooltip.style.display='block';
    const position=item.isNode()?item.renderedPosition():event.renderedPosition;
    tooltip.style.left=Math.max(8,Math.min(container.clientWidth-320,position.x+20))+'px';
    tooltip.style.top=Math.max(8,Math.min(container.clientHeight-160,position.y+20))+'px';
  });
  cy.on('mouseout','node, edge',() => {tooltip.style.display='none';container.style.cursor='';});
  window.worknodeMap = {
    render(value) {
      const data=typeof value==='string'?JSON.parse(value):value;
      rendering=true;
      const changed=data.map_id!==mapId;
      revision=data.revision; mapId=data.map_id; payload=data;
      if (changed) { bounds={};pending.clear();cy.elements().remove(); }
      Object.assign(bounds,data.geometry||{});
      nodes=new Map(data.nodes.map(node=>[node.id,node]));
      for (const [key,value] of Object.entries(data.theme||{})) document.documentElement.style.setProperty('--'+key,value);
      cy.style([
        {selector:'node',style:{shape:'rectangle',width:'data(w)',height:'data(h)',padding:0,label:'data(label)',
          color:data.theme?.text||'#25324a','text-valign':'top','text-wrap':'wrap','text-halign':'center',
          'background-color':'#5d94d4','background-opacity':.12,'border-color':'#6e9dd2','border-opacity':.8,
          'z-index-compare':'manual','z-index':'data(depth)','overlay-opacity':0}},
        {selector:'node[kind="layer"]',style:{'background-color':'#6d79a2','background-opacity':.075,'border-color':'#97a8be'}},
        {selector:'node[kind="group"], node[kind="module"]',style:{'background-color':'#4c99b4'}},
        {selector:'node[kind="dependency"], node[kind="sdk"], node[kind="external"]',style:{'background-color':'#bd9457','border-color':'#ba934d'}},
        {selector:'node[kind="file"]',style:{'background-color':'#55a99b','border-color':'#55a99b'}},
        {selector:'node[kind="class"], node[kind="struct"], node[kind="interface"]',style:{'background-color':'#9a75c0','border-color':'#9a75c0'}},
        {selector:'node[confidence="inferred"]',style:{'border-style':'dashed'}},
        {selector:'node[confidence="unknown"]',style:{'border-style':'dotted','border-color':'#9b9b9b'}},
        {selector:'node:selected',style:{'border-color':'#e99732','background-opacity':.2}},
        {selector:'edge',style:{'curve-style':'bezier','target-arrow-shape':'triangle','line-color':'#3c82b8',
          'target-arrow-color':'#3c82b8',label:'data(label)',color:data.theme?.text||'#25324a','z-index-compare':'manual','z-index':1000,
          'text-rotation':'none','text-background-color':data.theme?.background||'#ffffff','text-background-opacity':.95,'text-background-padding':3}},
        {selector:'edge[confidence="inferred"]',style:{'line-style':'dashed'}},
        {selector:'edge[kind="事件"]',style:{'line-color':'#9c69b8','target-arrow-color':'#9c69b8'}},
        {selector:'edge[kind="引用"], edge[kind="依赖"]',style:{'line-color':'#8492a3','target-arrow-color':'#8492a3','line-style':'dotted'}}
      ]);
      allocate(data);
      cy.batch(() => {
        const ids=new Set(data.nodes.map(node=>node.id));
        cy.nodes().filter(node=>!ids.has(node.id())).remove();
        for (const node of data.nodes) {
          const box=bounds[node.id];if(!box)continue;
          const properties={...node,w:box[2],h:box[3]}, current=cy.getElementById(node.id);
          if (current.length) current.data(properties);
          else cy.add({data:properties,position:{x:box[0]+box[2]/2,y:box[1]+box[3]/2},grabbable:false});
          if (node.analyzed || (node.expanded && !node.needs_analysis) || data.errors?.[node.id]) pending.delete(node.id);
        }
      });
      empty.style.display=data.nodes.length?'none':'block';
      empty.textContent=data.empty||'尚无可展示的架构。';
      tooltip.style.display='none';rendering=false;
      if(changed)fit();
      viewport();
    }, fit, focus,
    resize(){cy.resize();},
    select(id){cy.nodes().unselect();cy.getElementById(id).select();focus(id);},
    graph:cy,
    // Diagnostic copies make stability and persistence verifiable in a real browser.
    bounds(){return JSON.parse(JSON.stringify(bounds));}
  };
  new ResizeObserver(()=>cy.resize()).observe(container);
  if(typeof QWebChannel!=='undefined'&&typeof qt!=='undefined') {
    new QWebChannel(qt.webChannelTransport,channel=>{
      bridge=channel.objects.codeMapBridge;bridge.renderRequested.connect(window.worknodeMap.render);bridge.ready();
      bridge.focusRequested.connect(window.worknodeMap.focus);
      bridge.fitRequested.connect(window.worknodeMap.fit);
    });
  }
})();
