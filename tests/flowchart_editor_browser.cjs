// Offline integration: real FlowGram dragging, dependency editing, undo and read-only mode.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const {chromium} = require(process.argv[2]);

(async () => {
  const browser = await chromium.launch({executablePath:process.argv[3],headless:true});
  try {
    const page = await browser.newPage({viewport:{width:1120,height:760}});
    const errors = [], external = [];
    page.on('pageerror',e=>errors.push(e.message));
    page.on('request',r=>{if(/^https?:/.test(r.url())) external.push(r.url());});
    await page.goto(pathToFileURL(path.resolve(__dirname,'../ui/flowchart_assets/index.html')).href);
    const document = JSON.parse(fs.readFileSync(process.argv[4],'utf8'));
    await page.evaluate(document=>window.worknodeFlowchart.load(document,false,{},document.editor_context || 'workflow'),document);
    await page.locator('.node-title').first().waitFor();
    const snapshot = () => page.evaluate(()=>window.worknodeFlowchart.snapshot());
    const waitForEdge = (from,to) => page.waitForFunction(([from,to]) =>
      window.worknodeFlowchart.snapshot().edges.some(e=>e.sourceNodeID===from && e.targetNodeID===to),[from,to]);
    await page.waitForFunction(()=>window.worknodeFlowchart.snapshot()?.nodes.length===3);
    await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
    await page.getByRole('button',{name:'适应画布',exact:true}).click();
    assert.equal((await snapshot()).nodes.length,3);
    await page.waitForFunction(()=>[...document.querySelectorAll('.gedit-flow-activity-edge')].length===2 &&
      [...document.querySelectorAll('.gedit-flow-activity-edge')].every(e=>e.querySelector('g>path')?.getAttribute('d')));
    const geometry = await page.locator('.gedit-flow-activity-edge svg').evaluateAll(svgs=>svgs.map(svg=>{
      const arrow=svg.querySelector('g>path:last-child'), box=arrow.getBBox();
      return {path:svg.querySelector('g>path').getAttribute('d'),arrow:arrow.getAttribute('d'),inside:
        box.x>=0 && box.y>=0 && box.x+box.width<=svg.width.baseVal.value+1 && box.y+box.height<=svg.height.baseVal.value+1};
    }));
    assert(geometry.every(line=>line.path && line.arrow && line.inside), 'initial arrows must render inside their SVG: '+JSON.stringify(geometry));
    const field = await page.getByLabel('任务内容',{exact:true}).boundingBox();
    assert(field.width>=300 && field.height>=260,JSON.stringify(field));
    await page.getByRole('button',{name:'展开编辑',exact:true}).click();
    const expanded = page.getByRole('dialog',{name:'完整任务内容',exact:true});
    const longBody = '目标、步骤和验收要求。'.repeat(60);
    await expanded.locator('textarea').fill(longBody);
    const largeField = await expanded.locator('textarea').boundingBox();
    assert(largeField.width>=700 && largeField.height>=400,JSON.stringify(largeField));
    assert.equal((await snapshot()).nodes[0].data.body,longBody);
    if(process.argv[5]) await page.screenshot({path:process.argv[5].replace(/\.png$/,'-expanded.png'),fullPage:true});
    await expanded.getByRole('button',{name:'完成',exact:true}).click();
    assert.equal(await page.getByLabel('任务内容',{exact:true}).inputValue(),longBody);
    await page.getByLabel('任务内容',{exact:true}).fill(document.nodes[0].data.body);
    if(document.editor_context === 'loop') await page.getByText('保存后应用到当前循环的执行区',{exact:true}).waitFor();
    if(process.argv[5]) await page.screenshot({path:process.argv[5],fullPage:true});
    const before = (await snapshot()).nodes[0].meta.position;
    const circle = await page.locator('.task-node .flow-node-circle').first().boundingBox();
    const origin = {x:circle.x+circle.width/2,y:circle.y+circle.height/2};
    await page.mouse.move(origin.x,origin.y);
    await page.mouse.down();
    await page.mouse.move(origin.x+60,origin.y+65,{steps:15});
    await page.mouse.up();
    await page.waitForTimeout(200);
    const after = (await snapshot()).nodes[0].meta.position;
    assert.notDeepEqual(after,before,'dragging changes canvas coordinates: ' + JSON.stringify({before,after,errors}));
    // Replace a dependency by dragging a real FlowGram output port to an input.
    await page.locator('.connection-disclosure summary').click();
    await page.getByRole('button',{name:'删除连线 1',exact:true}).click();
    const output = await page.locator('[data-port-entity-id="port_output_node-0_"]').boundingBox();
    const input = await page.locator('[data-port-entity-id="port_input_node-1_"]').boundingBox();
    await page.mouse.move(output.x+output.width/2,output.y+output.height/2);
    await page.mouse.down();
    await page.mouse.move(input.x+input.width/2,input.y+input.height/2,{steps:20});
    await page.mouse.up();
    await page.waitForFunction(()=>window.worknodeFlowchart.snapshot().edges.some(e=>e.sourceNodeID==='node-0' && e.targetNodeID==='node-1'));
    // FlowGram groups operations within 500 ms. Treat creating a dependency and
    // subsequently dragging its endpoint as separate user gestures for Undo.
    await page.waitForTimeout(550);
    const inputC = await page.locator('[data-port-entity-id="port_input_node-2_"]').boundingBox();
    // The document changes before FlowGram paints its SVG line layer.
    const handle = await (await page.waitForFunction(target => {
      const paths = [...document.querySelectorAll('svg path')];
      const nearest = paths.filter(p=>p.getTotalLength()>50).map(p=>{
      const length=p.getTotalLength(), matrix=p.getScreenCTM();
      const end=p.getPointAtLength(length).matrixTransform(matrix);
      const point=p.getPointAtLength(length-25).matrixTransform(matrix);
      return {x:point.x,y:point.y,distance:Math.hypot(end.x-target.x,end.y-target.y)};
      }).sort((a,b)=>a.distance-b.distance)[0];
      return nearest && nearest.distance < 20 ? nearest : false;
    },{x:input.x+input.width/2,y:input.y+input.height/2})).jsonValue();
    assert(handle && handle.distance < 20,'find the existing dependency endpoint');
    await page.mouse.move(handle.x,handle.y);
    await page.mouse.down();
    await page.mouse.move(inputC.x+inputC.width/2,inputC.y+inputC.height/2,{steps:20});
    await page.mouse.up();
    await page.waitForFunction(()=>window.worknodeFlowchart.snapshot().edges.some(e=>e.sourceNodeID==='node-0' && e.targetNodeID==='node-2'),{},{timeout:5000});
    await page.getByRole('button',{name:'撤销',exact:true}).click();
    await waitForEdge('node-0','node-1');
    // The recreated edge is appended after B -> C.
    const edgeIndex = (await snapshot()).edges.findIndex(e=>e.sourceNodeID==='node-0' && e.targetNodeID==='node-1');
    await page.getByRole('button',{name:'调整连线 ' + (edgeIndex+1),exact:true}).click();
    await page.getByLabel('后续节点',{exact:true}).selectOption('node-2');
    await page.getByRole('button',{name:'应用连线调整',exact:true}).click();
    assert((await snapshot()).edges.some(e=>e.sourceNodeID==='node-0' && e.targetNodeID==='node-2'));
    assert(!(await snapshot()).edges.some(e=>e.sourceNodeID==='node-0' && e.targetNodeID==='node-1'));
    await page.getByRole('button',{name:'撤销',exact:true}).click();
    await waitForEdge('node-0','node-1');
    await page.getByRole('button',{name:'重做',exact:true}).click();
    await waitForEdge('node-0','node-2');
    await page.locator('.node-title').getByText('分析',{exact:true}).click();
    await page.getByLabel('任务内容',{exact:true}).fill('通过画布修改任务正文');
    assert.equal((await snapshot()).nodes.find(n=>n.id==='node-0').data.body,'通过画布修改任务正文');
    await page.getByRole('button',{name:'+ AI 节点',exact:true}).click();
    assert.equal((await snapshot()).nodes.length,4,JSON.stringify(errors));
    if(process.argv[6]) fs.writeFileSync(process.argv[6],JSON.stringify(await snapshot()),'utf8');
    if(process.argv[5]) await page.screenshot({path:process.argv[5],fullPage:true});
    await page.evaluate(document=>window.worknodeFlowchart.load(document,true),document);
    await page.locator('.node-title').first().waitFor();
    assert.equal(await page.getByRole('button',{name:'+ AI 节点',exact:true}).count(),0);
    assert(await page.getByLabel('任务内容',{exact:true}).getAttribute('readonly') !== null);
    const updated = structuredClone(document);
    updated.nodes[0].data.status='ai_done';updated.nodes[0].data.conclusion='本次运行结论';
    await page.evaluate(document=>window.worknodeFlowchart.runtime(document),updated);
    await page.getByText('本次运行结论',{exact:true}).waitFor();
    await page.evaluate(document=>window.worknodeFlowchart.load(document,true,{},'catalogue'),document);
    await page.getByLabel('工作流预览',{exact:true}).waitFor();
    assert.equal(await page.locator('header').count(),0);
    assert.equal(await page.locator('.tools').count(),0);
    assert.equal(await page.getByRole('button',{name:'适应画布',exact:true}).count(),1);
    assert.equal(await page.getByText('本次节点结果',{exact:true}).count(),0);
    for (let index=0;index<4;index++) {
      const next=structuredClone(document);
      next.name='selected-'+index;
      next.nodes[0].data.name='first-'+index;
      await page.evaluate(next=>window.worknodeFlowchart.load(next,true,{},'catalogue'),next);
      await page.waitForFunction(name=>window.worknodeFlowchart.snapshot()?.name===name,next.name);
      await page.getByText('first-'+index,{exact:true}).waitFor();
      assert.equal(await page.locator('.canvas').count(),1);
      assert.equal(await page.locator('.task-node').count(),3);
      assert.equal(await page.locator('.flow-node-circle').count(),3);
      await page.waitForFunction(()=>[...document.querySelectorAll('.gedit-flow-activity-edge')].every(e=>e.querySelector('g>path')?.getAttribute('d')));
    }
    if(process.argv[7]) await require('./flowchart_branches_browser.cjs')(page,JSON.parse(fs.readFileSync(process.argv[7],'utf8')),process.argv[5],process.argv[8],process.argv[9]);
    if(process.argv[10]) await require('./flowchart_balanced_browser.cjs')(page,JSON.parse(fs.readFileSync(process.argv[10],'utf8')),process.argv[11],process.argv[5]);
    assert.deepEqual(errors,[]);assert.deepEqual(external,[]);
    console.log('PASS: offline canvas, node drag, edge endpoint changes, undo/redo, source data, runtime/read-only');
  } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
