// Offline smoke for the actual FlowGram project-policy mode.
// node tests/project_workflow_browser.cjs <playwright-core dir> <Chrome> <canvas JSON>
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const {chromium} = require(path.resolve(process.argv[2]));
const assertNoNodeIntersections = require('./flowchart_routing_browser.cjs');

// Both project templates have a straight main chain with reverse feedback.
// Test the visible path, since each connector has its own translated SVG.
async function checkMainChain(page,graph,direction) {
  await page.waitForFunction(count=>document.querySelectorAll('.flow-route-arrow').length===count,graph.edges.length);
  await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
  const lines=await page.locator('.flow-route-arrow').evaluateAll(arrows=>arrows.map(arrow=>{
    const path=arrow.parentElement.querySelector('path:first-child'),matrix=path.getScreenCTM();
    const samples=[0,.25,.5,.75,1].map(t=>{
      const {x,y}=path.getPointAtLength(path.getTotalLength()*t).matrixTransform(matrix);
      return {x,y};
    });
    return {from:arrow.dataset.flowSource,to:arrow.dataset.flowTarget,samples};
  }));
  const axis=['LR','RL'].includes(direction)?'y':'x';
  const pins=new Map();
  for(const edge of graph.edges) {
    const line=lines.find(l=>l.from===edge.sourceNodeID && l.to===edge.targetNodeID);
    assert(line);
    const {from,to,samples}=line;
    for(const [key,point] of [['out:'+from,samples[0]],['in:'+to,samples.at(-1)]]) {
      const last=pins.get(key);
      if(last) assert(Math.hypot(last.x-point.x,last.y-point.y)<.1,direction+' split anchor '+key);
      pins.set(key,point);
    }
    if(edge.data.style!=='-.->') assert(samples.every(p=>Math.abs(p[axis]-samples[0][axis])<.1),
      direction+' feedback displaced the main chain '+JSON.stringify(line));
  }
  await assertNoNodeIntersections(page);
}

(async () => {
  const browser = await chromium.launch({executablePath:process.argv[3],headless:true});
  try {
    const page = await browser.newPage({viewport:{width:1250,height:800}});
    const errors = [];
    page.on('pageerror', e=>errors.push(e.message));
    await page.route('http{,s}://**', route=>route.abort());
    await page.goto(pathToFileURL(path.resolve(__dirname,'../ui/flowchart_assets/index.html')).href);
    const graph = JSON.parse(fs.readFileSync(process.argv[4],'utf8'));
    await page.evaluate(graph=>window.worknodeFlowchart.load(graph,false,{},'project-policy'),graph);
    const feedback = page.locator('.project-feedback-edge svg > g > path:first-child');
    const count=graph.edges.filter(e=>e.data.style==='-.->').length;
    assert(count>0);
    await page.waitForFunction(n=>document.querySelectorAll('.project-feedback-edge svg > g > path:first-child').length===n,count);
    assert.equal(await feedback.count(),count);
    assert.equal(await feedback.first().evaluate(node=>getComputedStyle(node).strokeDasharray),'6px, 5px');
    await checkMainChain(page,graph,'LR');
    await page.getByRole('button',{name:'自动布局',exact:true}).click();
    for(const direction of ['TD','TB','BT','RL','LR']) {
      await page.getByLabel('布局方向',{exact:true}).selectOption(direction);
      await checkMainChain(page,graph,direction);
    }
    await page.locator('.connection-disclosure summary').click();
    const lastNode = graph.nodes.at(-1).id;
    await page.getByLabel('前置节点',{exact:true}).selectOption(lastNode);
    await page.getByLabel('后续节点',{exact:true}).selectOption('node-1');
    await page.getByLabel('连线类型',{exact:true}).selectOption('feedback');
    await page.getByRole('button',{name:'添加连线',exact:true}).click();
    const data = await page.evaluate(()=>window.worknodeFlowchart.snapshot());
    assert(data.edges.some(e=>e.sourceNodeID===lastNode && e.targetNodeID==='node-1' && e.data.style==='-.->'));
    assert.deepEqual(errors,[]);
    console.log('PASS: feedback shares port centres without bending the main chain in all five directions');
  } finally {await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
