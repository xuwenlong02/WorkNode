// Real drag-and-drop at the transformed FlowGram viewport, followed by a source round trip.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const { chromium } = require(process.argv[2]);

(async () => {
  const browser = await chromium.launch({executablePath:process.argv[3], headless:true});
  try {
    const page = await browser.newPage({viewport:{width:1100,height:680}});
    page.setDefaultTimeout(5000);
    const errors = [];
    page.on('pageerror', error=>errors.push(error.message));
    await page.goto(pathToFileURL(path.resolve(__dirname,'../ui/flowchart_assets/index.html')).href);
    const graph = JSON.parse(fs.readFileSync(process.argv[4],'utf8'));
    const snapshot = ()=>page.evaluate(()=>window.worknodeFlowchart.snapshot());
    const button = name=>page.getByRole('button',{name,exact:true});
    await page.evaluate(doc=>window.worknodeFlowchart.load(doc,false,{},'project-policy'),graph);
    await page.locator('.node-content').first().waitFor();
    await button('适应画布').click();
    const canvas = page.getByLabel('流程画布',{exact:true});
    const bounds = await canvas.boundingBox();
    for(const [index,kind] of ['脚本','用户','AI'].entries()) {
      const position = {x:135+index*178,y:110};
      await button('+ '+kind+' 节点').dragTo(canvas,{targetPosition:position});
      await page.waitForFunction(n=>window.worknodeFlowchart.snapshot().nodes.length===n,graph.nodes.length+index+1);
      const circle = await page.locator('.node-content .flow-node-circle').last().boundingBox();
      assert(Math.abs(circle.x+circle.width/2-bounds.x-position.x)<6, JSON.stringify({bounds,circle,position}));
      assert(Math.abs(circle.y+circle.height/2-bounds.y-position.y)<6, JSON.stringify({bounds,circle,position}));
      if(kind==='脚本') {
        for (const terminal of ['Git Bash','PowerShell','WSL']) await button(terminal).click();
        await page.getByLabel('任务内容',{exact:true}).fill('echo hello\n# A --> B');
      }
      await button('＋ 添加资源').click();
      await page.getByLabel('资源 1 名称',{exact:true}).fill('device');
    }
    const doc=await snapshot(), bodies=doc.nodes.slice(-3).map(node=>node.data.body);
    assert(bodies.every(body=>body.includes('worknode:resources') && body.includes('device')));
    assert(bodies[0].includes('worknode:node script wsl') && bodies[0].includes('echo hello'));
    assert(bodies[1].includes('worknode:node user'));
    assert(!bodies[2].includes('worknode:node '));
    fs.writeFileSync(process.argv[5],JSON.stringify(doc));
    await page.screenshot({path:process.argv[6]});
    await page.evaluate(doc=>window.worknodeFlowchart.load(doc,false,{},'workflow'),doc);
    await page.locator('.node-title').getByText('脚本1',{exact:true}).click();
    assert.equal(await button('WSL').getAttribute('aria-pressed'),'true');
    assert.equal(await page.getByLabel('资源 1 名称',{exact:true}).inputValue(),'device');
    await button('用户').click();
    assert((await snapshot()).nodes.at(-3).data.body.includes('worknode:node user'));
    assert.deepEqual(errors,[]);
    console.log('PASS: drag three node kinds, choose a terminal, bind resources and switch type');
  } finally {await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
