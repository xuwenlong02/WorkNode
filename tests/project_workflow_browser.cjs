// Offline smoke for the actual FlowGram project-policy mode.
// node tests/project_workflow_browser.cjs <playwright-core dir> <Chrome> <canvas JSON>
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const {chromium} = require(path.resolve(process.argv[2]));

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
    await page.waitForFunction(()=>document.querySelectorAll('.project-feedback-edge svg > g > path:first-child').length===2);
    assert.equal(await feedback.count(),2);
    assert.equal(await feedback.first().evaluate(node=>getComputedStyle(node).strokeDasharray),'6px, 5px');
    await page.getByRole('button',{name:'自动布局',exact:true}).click();
    await page.locator('.connection-disclosure summary').click();
    await page.getByLabel('前置节点',{exact:true}).selectOption('node-4');
    await page.getByLabel('后续节点',{exact:true}).selectOption('node-1');
    await page.getByLabel('连线类型',{exact:true}).selectOption('feedback');
    await page.getByRole('button',{name:'添加连线',exact:true}).click();
    const data = await page.evaluate(()=>window.worknodeFlowchart.snapshot());
    assert(data.edges.some(e=>e.sourceNodeID==='node-4' && e.targetNodeID==='node-1' && e.data.style==='-.->'));
    assert.deepEqual(errors,[]);
    console.log('PASS: offline FlowGram project policy displays and edits dashed feedback');
  } finally {await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
