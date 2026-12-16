// Use the packaged editor, including project feedback edges, and reload the resulting document.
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
    const field=name=>page.getByLabel(name,{exact:true});
    const select=async name=>page.locator('.node-title').getByText(name,{exact:true}).click();
    await button('＋ 添加输出').click();
    await field('输出参数 1 名称').fill('version');
    await select('执行任务');
    await button('脚本').click();
    await button('＋ 添加输入').click();
    await button('引用上游 ▾').click();
    await button('分析 · version').click();
    await field('任务内容').fill('Write-Output ');
    await button('插入').click();
    assert.equal(await field('任务内容').inputValue(),'Write-Output $env:WN_version');
    await button('＋ 添加输出').click();
    await field('输出参数 1 名称').fill('path');
    await select('验证结果');
    await button('用户').click();
    for(const source of ['执行任务 · path','分析 · version']) {
      await button('＋ 添加输入').click();
      await button('引用上游 ▾').click();
      await button(source).click();
    }
    await button('＋ 添加输出').click();
    await field('输出参数 1 名称').fill('approved');
    await select('分析');
    await field('节点名称').fill('分析版本');
    await field('输出参数 1 名称').fill('build');
    const doc=await snapshot();
    fs.writeFileSync(process.argv[5],JSON.stringify(doc));
    await page.evaluate(doc=>window.worknodeFlowchart.load(doc,false,{},'workflow'),doc);
    await select('执行任务');
    await button('分析版本 · build ▾').waitFor();
    assert.equal(await field('输入参数 1 名称').inputValue(),'version');
    assert.equal(await field('输出参数 1 名称').inputValue(),'path');
    await field('输入参数 1 名称').scrollIntoViewIfNeeded();
    await page.screenshot({path:process.argv[6]});
    await select('验证结果');
    await button('分析版本 · build ▾').waitFor();
    await button('执行任务 · path ▾').waitFor();
    assert.equal(await field('输出参数 1 名称').inputValue(),'approved');
    await page.getByText('结论报告',{exact:true}).waitFor();
    const user=doc.nodes.find(n=>n.data.name==='验证结果');
    Object.assign(user.data,{status:'done',inputs:{path:'output.zip',version:0},outputs:{approved:false},conclusion:'只供查看的复核意见'});
    await page.evaluate(doc=>window.worknodeFlowchart.load(doc,true,{},'run'),doc);
    await select('验证结果');
    await page.getByText('只供查看的复核意见',{exact:true}).waitFor();
    const panes=page.locator('.runtime-values');
    assert.equal(await panes.count(),2);
    assert((await panes.first().innerText()).includes('output.zip'));
    assert((await panes.last().innerText()).includes('false'));
    assert(!(await panes.last().innerText()).includes('复核意见'));
    assert(!(await page.locator('.node-report').innerText()).includes('approved'));
    await page.locator('.node-report').scrollIntoViewIfNeeded();
    await page.screenshot({path:process.argv[6].replace('.png','-run.png')});
    assert.deepEqual(errors,[]);
    console.log('PASS: bind and rename direct and transitive outputs across AI, script and user nodes');
  } finally {await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
