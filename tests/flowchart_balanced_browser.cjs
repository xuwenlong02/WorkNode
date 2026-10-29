const assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url');
const assertNoNodeIntersections=require('./flowchart_routing_browser.cjs');

module.exports=async function verifyBalanced(page,graph,workPagePath,screenshot) {
  const work=await page.context().browser().newPage({viewport:{width:1120,height:760}});
  let currentDirection='';
  try {
    await work.goto(pathToFileURL(workPagePath).href);
    for(const direction of ['LR','RL','TD','TB','BT']) {
      currentDirection=direction;
      await page.bringToFront();
      const document={...graph,direction,name:'分支平衡-'+direction};
      await page.evaluate(document=>window.worknodeFlowchart.load(document,false,{},'workflow'),document);
      await page.waitForFunction(name=>window.worknodeFlowchart.snapshot()?.name===name,document.name);
      await page.waitForFunction(()=>document.querySelectorAll('.flow-route-arrow').length===5 &&
        [...document.querySelectorAll('.gedit-flow-activity-edge g>path:first-child')].every(path=>/C/.test(path.getAttribute('d')||'')));
      await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
      const snapshot=await page.evaluate(()=>window.worknodeFlowchart.snapshot());
      const positions=Object.fromEntries(snapshot.nodes.map(node=>[node.data.name,node.meta.position]));
      const aligned=await page.locator('.flow-route-arrow').evaluateAll((arrows,ids)=>{
        const arrow=arrows.find(a=>a.dataset.flowSource===ids[0] && a.dataset.flowTarget===ids[1]);
        const path=arrow.parentElement.querySelector('path:first-child'),length=path.getTotalLength();
        const start=path.getPointAtLength(0),end=path.getPointAtLength(length),dx=end.x-start.x,dy=end.y-start.y;
        return [.1,.25,.5,.75,.9].every(t=>{
          const p=path.getPointAtLength(length*t);
          return Math.abs((p.x-start.x)*dy-(p.y-start.y)*dx)<.01;
        });
      },['分支发布','仓库检测'].map(name=>snapshot.nodes.find(n=>n.data.name===name).id));
      assert(aligned,'Aligned nodes must stay connected by a straight line, without a decorative bow');
      const cross=['LR','RL'].includes(direction)?'y':'x';
      assert.equal(positions.CodeCheck[cross],positions['输出结论'][cross]);
      assert.equal(positions['分支发布'][cross],positions['仓库检测'][cross]);
      assert(Math.abs(positions.CodeCheck[cross]-positions['分支发布'][cross])>=30);
      await assertNoNodeIntersections(page,false,true);
      await work.bringToFront();
      await work.evaluate(direction=>{
        document.querySelector('.flow-canvas').dataset.flowDirection=direction;
      },direction);
      await work.waitForFunction(positions=>{
        const canvas=document.querySelector('.flow-canvas');
        if(canvas.dataset.flowRouting!=='ready')return false;
        const elements=[...canvas.querySelectorAll('.flow-route-content > .flow-node')];
        const anchor=elements[0],expected=positions[anchor.dataset.nodeId];
        return elements.every(element=>['x','y'].every((axis,i)=>{
          const prop=i?'top':'left';
          return Math.abs(parseFloat(element.style[prop])-parseFloat(anchor.style[prop])-
            (positions[element.dataset.nodeId][axis]-expected[axis]))<.01;
        }));
      },positions);
      await assertNoNodeIntersections(work,true,true);
      assert.equal(await work.locator('.flow-edge[d=""]').count(),0);
      if(screenshot && ['LR','TD'].includes(direction)) {
        await page.screenshot({path:screenshot.replace(/\.png$/,'-balanced-editor-'+direction+'.png'),fullPage:true});
        await work.locator('.flow-graph').screenshot({path:screenshot.replace(/\.png$/,'-balanced-work-'+direction+'.png')});
      }
      // Status changes cannot reshuffle the diagram while a run is progressing.
      const before=await work.locator('.flow-node').evaluateAll(nodes=>nodes.map(n=>n.style.cssText));
      await work.locator('.flow-node-status').first().evaluate(e=>e.textContent='正在验证');
      await work.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
      assert.deepEqual(await work.locator('.flow-node').evaluateAll(nodes=>nodes.map(n=>n.style.cssText)),before);
    }
    console.log('PASS: balanced shortcut/long-branch layout; identical editor/work-page positions in five directions; progress updates retain positions');
  } catch(error) {
    console.error('Balanced layout failure',currentDirection,await page.evaluate(()=>({
      snapshot:window.worknodeFlowchart.snapshot(),notice:document.querySelector('.routing-notice')?.textContent,
      paths:[...document.querySelectorAll('.gedit-flow-activity-edge g>path:first-child')].map(p=>p.getAttribute('d'))})));
    throw error;
  } finally {await work.close();}
};
