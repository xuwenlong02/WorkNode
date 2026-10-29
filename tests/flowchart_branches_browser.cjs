const assert = require('node:assert/strict');
const {pathToFileURL} = require('node:url');
const assertNoNodeIntersections = require('./flowchart_routing_browser.cjs');

module.exports = async function verifyBranches(page, document, screenshot, workPagePath,skipWorkPagePath) {
  const snapshot = () => page.evaluate(()=>window.worknodeFlowchart.snapshot());
  const paint = () => page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
  const edges = () => page.locator('.gedit-flow-activity-edge g>path:first-child');
  const branchEndpoints = () => page.locator('.flow-route-arrow').evaluateAll(arrows=>arrows.map(arrow=>{
    const curve=arrow.parentElement.querySelector('path:first-child'), matrix=curve.getScreenCTM(),length=curve.getTotalLength();
    const start=curve.getPointAtLength(0).matrixTransform(matrix),end=curve.getPointAtLength(length).matrixTransform(matrix);
    const tip=arrow.getPointAtLength(arrow.getTotalLength()/2).matrixTransform(arrow.getScreenCTM());
    const svg=arrow.closest('svg'),box=arrow.getBBox();
    return {from:arrow.dataset.flowSource,to:arrow.dataset.flowTarget,start:{x:start.x,y:start.y},end:{x:end.x,y:end.y},
      arrowDistance:Math.hypot(tip.x-end.x,tip.y-end.y),inside:box.x>=0 && box.y>=0 &&
        box.x+box.width<=svg.width.baseVal.value+1 && box.y+box.height<=svg.height.baseVal.value+1};
  }));
  const assertSeparate = async (direction,hub,inCount=2,outCount=3) => {
    const paths = await branchEndpoints();
    const cross=['TD','TB','BT'].includes(direction)?'x':'y';
    for(const [end,key,count] of [['to','end',inCount],['from','start',outCount]]) {
      const points=paths.filter(path=>path[end]===hub).map(path=>path[key][cross]).sort((a,b)=>a-b);
      assert.equal(points.length,count,JSON.stringify({direction,end,paths,notice:await page.locator('.routing-notice').allTextContents()}));
      for(let i=1;i<points.length;i++) assert(points[i]-points[i-1]>3,
        'connections must use distinct attachment points: '+JSON.stringify({direction,end,points}));
    }
    assert(paths.every(path=>path.arrowDistance<.1 && path.inside),'arrow tips must align with each individual curve: '+JSON.stringify(paths));
    await assertNoNodeIntersections(page,false,true);
  };
  const assertSymmetry = async (direction,target=page,workPage=false) => {
    const error=await target.evaluate(({hub,direction,workPage})=>{
      const cross=['LR','RL'].includes(direction)?'y':'x',along=cross==='x'?'y':'x';
      const node=document.querySelector(`[data-flow-node-id="${CSS.escape(hub)}"],[data-node-id="${CSS.escape(hub)}"]`);
      const box=node.querySelector('.flow-node-circle').getBoundingClientRect();
      const center=cross==='y'?box.y+box.height/2:box.x+box.width/2;
      const arrows=[...document.querySelectorAll(workPage?'.flow-edge':'.flow-route-arrow')];
      let error=0;
      for(const [key,end] of [['flowSource',0],['flowTarget',6]]) {
        const samples=arrows.filter(arrow=>arrow.dataset[key]===hub).map(arrow=>{
          const path=workPage?arrow:arrow.parentElement.querySelector('path:first-child');
          return [0,.1,.25,.5,.75,.9,1].map(t=>path.getPointAtLength(path.getTotalLength()*t).matrixTransform(path.getScreenCTM()));
        }).sort((a,b)=>a[end][cross]-b[end][cross]);
        if(samples.length<2) continue;
        samples[0].forEach((p,i)=>{
          const q=samples.at(-1)[i];
          error=Math.max(error,Math.abs(p[along]-q[along]),Math.abs(p[cross]+q[cross]-2*center));
        });
      }
      return error;
    },{hub:workPage?document.nodes.find(node=>node.id===hub).data.source_id:hub,direction,workPage});
    assert(error<.2,'Parallel branches and joins must mirror each other: '+JSON.stringify({direction,workPage,error}));
  };
  const load = async (context,graph=document) => {
    await page.evaluate(({document,context})=>window.worknodeFlowchart.load(document,context==='catalogue',{},context),{document:graph,context});
    await page.waitForFunction(name=>window.worknodeFlowchart.snapshot()?.name===name,graph.name);
    await page.waitForFunction(({nodes,edges})=>document.querySelectorAll('.task-node').length===nodes &&
      document.querySelectorAll('.gedit-flow-activity-edge').length===edges &&
      [...document.querySelectorAll('.gedit-flow-activity-edge g>path:first-child')].every(path=>path.getAttribute('d')),
      {nodes:graph.nodes.length,edges:graph.edges.length});
    await paint();
    await page.getByRole('button',{name:'适应画布',exact:true}).click();
    await paint();
  };
  await load('workflow');
  const original = (await snapshot()).edges;
  const hub = document.nodes.find(node=>node.data.name==='汇总').id;
  assert.equal(original.filter(edge=>edge.targetNodeID===hub).length,2);
  assert.equal(original.filter(edge=>edge.sourceNodeID===hub).length,3);
  await assertSeparate('LR',hub);
  await assertSymmetry('LR');
  assert.equal(await page.locator('.flow-node-circle').first().evaluate(e=>getComputedStyle(e).width),'48px');
  await page.locator('.connection-disclosure summary').click();
  // The same source and target ports already carry other edges: add a second
  // predecessor to 文档 without losing either the existing edge or sibling edges.
  const output = await page.locator('[data-port-entity-id="port_output_node-0_"]').boundingBox();
  const input = await page.locator('[data-port-entity-id="port_input_node-5_"]').boundingBox();
  await page.mouse.move(output.x+output.width/2,output.y+output.height/2);
  await page.mouse.down();
  await page.mouse.move(input.x+input.width/2,input.y+input.height/2,{steps:20});
  await page.mouse.up();
  await page.waitForFunction(()=>window.worknodeFlowchart.snapshot().edges.length===6);
  const changed = await snapshot();
  assert.equal(changed.edges.filter(e=>e.targetNodeID==='node-5').length,2);
  assert.equal(changed.edges.filter(e=>e.sourceNodeID==='node-0').length,2);
  assert.equal(changed.edges.filter(e=>e.sourceNodeID===hub).length,3);
  await paint();
  await assertSeparate('LR','node-0',0,2);
  await assertSeparate('LR','node-5',2,0);
  await page.getByRole('button',{name:'撤销',exact:true}).click();
  await page.waitForFunction(()=>window.worknodeFlowchart.snapshot().edges.length===5);
  await paint();
  await assertSeparate('LR','node-0',0,1);
  await assertSeparate('LR','node-5',1,0);
  await page.getByLabel('前置节点',{exact:true}).selectOption(hub);
  await page.getByLabel('后续节点',{exact:true}).selectOption('node-0');
  await page.getByRole('button',{name:'添加连线',exact:true}).click();
  await page.getByRole('alert').filter({hasText:'循环依赖'}).waitFor();
  assert.equal((await snapshot()).edges.length,5);
  await page.locator('.connection-disclosure summary').click();
  for (const direction of ['LR','TD','TB','RL','BT']) {
    await page.getByLabel('布局方向',{exact:true}).selectOption(direction);
    const beforeLayout = (await snapshot()).nodes.map(node=>node.meta.position);
    // Only the first pass explicitly tests the layout button/undo. Changing
    // direction must arrange nodes without requiring that extra click.
    if(direction==='LR') await page.getByRole('button',{name:'自动布局',exact:true}).click();
    await paint();
    await page.waitForFunction(()=>document.querySelectorAll('.gedit-flow-activity-edge').length===5 &&
      [...document.querySelectorAll('.gedit-flow-activity-edge g>path:first-child')].every(path=>path.getAttribute('d')));
    const graph = await snapshot(), byId = new Map(graph.nodes.map(node=>[node.id,node.meta.position]));
    if(direction==='LR') {
      const afterLayout = graph.nodes.map(node=>node.meta.position);
      await page.getByRole('button',{name:'撤销',exact:true}).click();
      assert.deepEqual((await snapshot()).nodes.map(node=>node.meta.position),beforeLayout);
      await page.getByRole('button',{name:'重做',exact:true}).click();
      assert.deepEqual((await snapshot()).nodes.map(node=>node.meta.position),afterLayout);
      await paint();
    }
    if(direction==='TD') {
      await page.getByRole('button',{name:'撤销',exact:true}).click();
      assert.equal((await snapshot()).direction,'LR');
      assert.equal(await page.getByLabel('布局方向',{exact:true}).inputValue(),'LR');
      await paint();await assertSeparate('LR',hub);
      await page.getByRole('button',{name:'重做',exact:true}).click();
      assert.equal((await snapshot()).direction,'TD');
      await paint();await assertSeparate('TD',hub);
    }
    assert.equal(graph.direction,direction);
    assert.deepEqual(graph.edges,original);
    const vertical = ['TD','TB','BT'].includes(direction), key = vertical ? 'y' : 'x', sign = ['RL','BT'].includes(direction) ? -1 : 1;
    for (const edge of graph.edges) assert(sign*(byId.get(edge.targetNodeID)[key]-byId.get(edge.sourceNodeID)[key])>0,JSON.stringify({direction,graph}));
    const paths = await edges().evaluateAll(paths=>paths.map(path=>path.getAttribute('d')));
    assert.equal(new Set(paths).size,5,'branch paths must remain separate in '+direction);
    await assertSeparate(direction,hub);
    await assertSymmetry(direction);
    const boxes = await page.locator('.node-content').evaluateAll(nodes=>nodes.map(node=>{
      const circle=node.querySelector('.flow-node-circle').getBoundingClientRect(), label=node.querySelector('.flow-node-title').getBoundingClientRect();
      return {left:label.left,right:label.right,top:circle.top,bottom:node.querySelector('.flow-node-status').getBoundingClientRect().bottom};
    }));
    for (let i=0;i<boxes.length;i++) for (let j=i+1;j<boxes.length;j++) {
      const a=boxes[i],b=boxes[j];
      assert(a.right<=b.left || b.right<=a.left || a.bottom<=b.top || b.bottom<=a.top,'overlapping node labels: '+JSON.stringify({direction,a,b}));
    }
    if(screenshot) await page.screenshot({path:screenshot.replace(/\.png$/,'-branches-'+direction+'.png'),fullPage:true});
  }
  await load('catalogue');
  if(screenshot) await page.screenshot({path:screenshot.replace(/\.png$/,'-branches.png'),fullPage:true});
  if(workPagePath) {
    const workPage = await page.context().browser().newPage({viewport:{width:1120,height:760}});
    try {
      await workPage.goto(pathToFileURL(workPagePath).href);
      await workPage.waitForFunction(()=>document.querySelector('.flow-canvas')?.dataset.flowRouting==='ready');
      assert.equal(await workPage.locator('.flow-node-circle').count(),6);
      assert.equal(await workPage.locator('.flow-edge').count(),5);
      assert.equal(await workPage.locator('.flow-node-circle').first().evaluate(e=>getComputedStyle(e).width),'48px');
      const centers = await workPage.locator('.flow-node-circle').evaluateAll(nodes=>nodes.map(node=>{
        const rect=node.getBoundingClientRect();return {x:rect.x+rect.width/2,y:rect.y+rect.height/2};
      }));
      assert.equal(centers[2].x-centers[0].x,128);
      const tips=await workPage.locator('.flow-edge').evaluateAll(paths=>paths.map(path=>{
        const start=path.getPointAtLength(0),end=path.getPointAtLength(path.getTotalLength());
        return {start:[start.x,start.y],end:[end.x,end.y]};
      }));
      assert.equal(new Set(tips.slice(0,2).map(tip=>tip.end.join(','))).size,2);
      assert.equal(new Set(tips.slice(2).map(tip=>tip.start.join(','))).size,3);
      await assertNoNodeIntersections(workPage,true,true);
      await assertSymmetry('LR',workPage,true);
      if(screenshot) await workPage.locator('.flow-graph').screenshot({path:screenshot.replace(/\.png$/,'-branches-work-page.png')});
      const hubStyle=await workPage.evaluate(()=>{
        const nodes=[...document.querySelectorAll('.flow-route-content > .flow-node')];
        const style=nodes[2].style.cssText;
        nodes[2].style.left=(parseFloat(nodes[0].style.left)+24)+'px';nodes[2].style.top=nodes[0].style.top;
        return style;
      });
      await workPage.waitForFunction(()=>document.querySelector('.flow-canvas').dataset.flowRouting==='error');
      assert.equal(await workPage.locator('.flow-edge[d=""]').count(),5,'invalid geometry must clear stale arrows');
      await workPage.evaluate(style=>{document.querySelectorAll('.flow-route-content > .flow-node')[2].style.cssText=style;},hubStyle);
      await workPage.waitForFunction(()=>document.querySelector('.flow-canvas').dataset.flowRouting==='ready');
      assert.equal(await workPage.locator('.flow-edge[d=""]').count(),0,'returning to the previous valid scene must restore every arrow');
      assert.equal(await workPage.locator('.flow-route-error').count(),0);
      await assertNoNodeIntersections(workPage,true,true);
    } finally {await workPage.close();}
  }
  // A complete 3 x 3 dependency graph catches shared middle segments that a
  // simple fork cannot: every source and every destination has three lines.
  const dense=structuredClone(document);
  dense.name='多入多出';dense.edges=[];
  for(const source of dense.nodes.slice(0,3)) for(const target of dense.nodes.slice(3)) {
    dense.edges.push({sourceNodeID:source.id,targetNodeID:target.id,data:{style:'-->'}});
  }
  await load('workflow',dense);
  for(const direction of ['LR','TD','TB','RL','BT']) {
    await page.getByLabel('布局方向',{exact:true}).selectOption(direction);
    if(direction==='LR') await page.getByRole('button',{name:'自动布局',exact:true}).click();
    await paint();
    for(const node of dense.nodes.slice(0,3)) await assertSeparate(direction,node.id,0,3);
    for(const node of dense.nodes.slice(3)) await assertSeparate(direction,node.id,3,0);
    assert.equal((await snapshot()).edges.length,9);
    if(screenshot && ['LR','TD'].includes(direction)) await page.screenshot({path:screenshot.replace(/\.png$/,'-many-to-many-'+direction+'.png'),fullPage:true});
  }
  // A -> C must go around B even when all three are deliberately collinear;
  // relying on an automatic layout that happens to move B would hide this bug.
  for(const direction of ['LR','TD','RL','BT']) {
    const vertical=['TD','BT'].includes(direction),sign=['RL','BT'].includes(direction)?-1:1;
    const skip=structuredClone(document);
    skip.name='跨级避障-'+direction;skip.direction=direction;skip.autoLayout=false;skip.nodes=skip.nodes.slice(0,3);
    skip.nodes.forEach((node,index)=>{node.meta.position=vertical?{x:100,y:sign*index*188+100}:{x:sign*index*128+100,y:100};});
    const [a,b,c]=skip.nodes.map(node=>node.id);
    skip.edges=[[a,b],[b,c],[a,c]].map(([sourceNodeID,targetNodeID])=>({sourceNodeID,targetNodeID,data:{style:'-->'}}));
    await load('workflow',skip);
    await assertSeparate(direction,a,0,2);await assertSeparate(direction,c,2,0);
    await assertNoNodeIntersections(page);
    if(screenshot) await page.screenshot({path:screenshot.replace(/\.png$/,'-skip-'+direction+'.png'),fullPage:true});
  }
  // Moving a node with no edges onto a straight dependency must reroute that
  // dependency too. The routing service must observe all nodes, not just ends.
  const moving=structuredClone(document);
  moving.name='移动无关障碍物';moving.direction='LR';moving.autoLayout=false;moving.nodes=moving.nodes.slice(0,3);
  moving.nodes.forEach((node,index)=>{node.meta.position={x:100+128*index,y:index===1?230:100};});
  moving.edges=[{sourceNodeID:moving.nodes[0].id,targetNodeID:moving.nodes[2].id,data:{style:'-->'}}];
  await load('workflow',moving);
  const oldPath=await edges().first().getAttribute('d');
  const obstacleId=moving.nodes[1].id;
  const box=await page.locator(`[data-flow-node-id="${obstacleId}"] .flow-node-circle`).boundingBox();
  await page.mouse.move(box.x+box.width/2,box.y+box.height/2);await page.mouse.down();
  await page.mouse.move(box.x+box.width/2,box.y+box.height/2-130*box.width/48,{steps:20});await page.mouse.up();
  await paint();
  const blocksOldLine=await page.evaluate(ids=>{
    const circles=ids.map(id=>document.querySelector(`[data-flow-node-id="${id}"] .flow-node-circle`).getBoundingClientRect());
    const [a,b,c]=circles,oldY=a.y+a.height/2;
    return Math.abs(b.y+b.height/2-oldY)<b.height/2-1 && b.x>a.right && b.right<c.left;
  },moving.nodes.map(node=>node.id));
  assert(blocksOldLine,'the dragged obstacle must intersect the original straight dependency, including native snap adjustments');
  await paint();await assertNoNodeIntersections(page);
  assert.notEqual(await edges().first().getAttribute('d'),oldPath,'an unrelated moving node must trigger routing');
  if(screenshot) await page.screenshot({path:screenshot.replace(/\.png$/,'-moved-obstacle.png'),fullPage:true});
  await page.getByRole('button',{name:'撤销',exact:true}).click();await paint();
  assert.equal((await snapshot()).nodes.find(node=>node.id===obstacleId).meta.position.y,230,
    JSON.stringify((await snapshot()).nodes.map(node=>({id:node.id,position:node.meta.position}))));
  await assertNoNodeIntersections(page);
  const overlap=structuredClone(moving);
  overlap.name='重叠障碍物恢复';overlap.nodes[1].meta.position.y=100;overlap.nodes[2].meta.position.x=250;
  await page.evaluate(graph=>window.worknodeFlowchart.load(graph,false,{},'workflow'),overlap);
  await page.locator('.routing-notice').filter({hasText:'拉开'}).waitFor();
  assert.equal(await page.locator('.flow-route-arrow').count(),0,'unroutable diagrams must not keep stale arrows');
  await page.getByRole('button',{name:'适应画布',exact:true}).click();await paint();
  const lastId=overlap.nodes[2].id;
  const lastBox=await page.locator(`[data-flow-node-id="${lastId}"] .flow-node-circle`).boundingBox();
  await page.mouse.move(lastBox.x+lastBox.width*.7,lastBox.y+lastBox.height/2);await page.mouse.down();
  await page.mouse.move(lastBox.x+lastBox.width*.7+106*lastBox.width/48,lastBox.y+lastBox.height/2,{steps:20});await page.mouse.up();
  await page.locator('.routing-notice').waitFor({state:'hidden'});await paint();
  await assertNoNodeIntersections(page);
  if(skipWorkPagePath) {
    const workPage=await page.context().browser().newPage({viewport:{width:1120,height:760}});
    try {
      await workPage.goto(pathToFileURL(skipWorkPagePath).href);
      await workPage.waitForFunction(()=>document.querySelector('.flow-canvas')?.dataset.flowRouting==='ready');
      await assertNoNodeIntersections(workPage,true,true);
      assert.equal(await workPage.locator('[data-route-engine="libavoid"]').count(),3);
      if(screenshot) await workPage.locator('.flow-graph').screenshot({path:screenshot.replace(/\.png$/,'-skip-work-page.png')});
    } finally {await workPage.close();}
  }
  console.log('PASS: separate fan-in/out attachment points and arrowheads; automatic direction changes, undo/redo, cycle rejection and compact layouts in five directions');
  console.log('PASS: libavoid paths avoid every circle and label; collinear skip edges and unrelated moving obstacles; shared work-page routing');
};
