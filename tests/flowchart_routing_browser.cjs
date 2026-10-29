const assert=require('node:assert/strict');

module.exports=async function assertNoNodeIntersections(page,workPage=false,expectCurves=false) {
  const result=await page.evaluate(workPage=>{
    const nodes=[...document.querySelectorAll('.flow-node-circle')].map(circle=>{
      const node=circle.closest('[data-flow-node-id],[data-node-id]');
      const body=circle.getBoundingClientRect();
      return {id:node.dataset.flowNodeId||node.dataset.nodeId,x:body.x+body.width/2,y:body.y+body.height/2,
        radius:body.width/2,text:[...node.querySelectorAll('.flow-node-title,.flow-node-status')].map(e=>e.getBoundingClientRect())};
    });
    const selector=workPage?'.flow-edge':'.gedit-flow-activity-edge g>path:first-child';
    const paths=[...document.querySelectorAll(selector)],collisions=[];
    const curves=paths.filter(path=>/C/.test(path.getAttribute('d')||'')).length;
    for(const path of paths) {
      const length=path.getTotalLength(),matrix=path.getScreenCTM();
      for(let distance=0;distance<=length;distance+=.75) {
        const p=path.getPointAtLength(distance).matrixTransform(matrix);
        for(const node of nodes) {
          if(Math.hypot(p.x-node.x,p.y-node.y)<node.radius-1) collisions.push({node:node.id,part:'circle',point:{x:p.x,y:p.y}});
          for(const box of node.text) if(p.x>box.left+.5 && p.x<box.right-.5 && p.y>box.top+.5 && p.y<box.bottom-.5) {
            collisions.push({node:node.id,part:'label',point:{x:p.x,y:p.y}});
          }
          if(collisions.length>5) return {count:paths.length,curves,collisions};
        }
      }
    }
    return {count:paths.length,curves,collisions};
  },workPage);
  assert(result.count>0,'Routing assertion must inspect rendered edges');
  if(expectCurves) assert(result.curves>0,'Turning connections must render smoothly, including in the offline bundle');
  assert.deepEqual(result.collisions,[],'Every point along every edge must avoid circles and labels');
};
