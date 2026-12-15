// Real offline editor: configure a resource, edit prose, and round-trip the draft.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {pathToFileURL}=require('node:url');
const {chromium}=require(process.argv[2]);

(async()=>{
  const browser=await chromium.launch({executablePath:process.argv[3],headless:true});
  try {
    const page=await browser.newPage({viewport:{width:1440,height:1080}});
    const errors=[];
    page.on('pageerror',error=>errors.push(error.message));
    await page.goto(pathToFileURL(path.resolve(__dirname,'../ui/flowchart_assets/index.html')).href);
    const document=JSON.parse(fs.readFileSync(process.argv[4],'utf8'));
    await page.evaluate(document=>window.worknodeFlowchart.load(document,false,{},'loop'),document);
    await page.locator('.node-content').last().click();
    await page.getByRole('button',{name:'＋ 添加资源',exact:true}).click();
    await page.getByLabel('资源 1 名称',{exact:true}).fill('设备 / 手机-A');
    await page.getByLabel('资源总名额',{exact:true}).fill('1');
    await page.getByLabel('本节点占用',{exact:true}).fill('1');
    await page.getByText('时间与频率限制',{exact:true}).click();
    await page.getByLabel('最长占用（秒，0 不限）',{exact:true}).fill('600');
    await page.getByLabel('最长等待（秒，0 不限）',{exact:true}).fill('300');
    await page.getByLabel('窗口内最多使用次数',{exact:true}).fill('2');
    await page.getByLabel('时间窗口（秒）',{exact:true}).fill('60');
    await page.getByRole('button',{name:'＋ 添加可用时段',exact:true}).click();
    await page.getByLabel('六',{exact:true}).uncheck();
    await page.getByLabel('日',{exact:true}).uncheck();
    await page.getByLabel('开始',{exact:true}).fill('22:00');
    await page.getByLabel('结束',{exact:true}).fill('02:00');
    await page.getByLabel('任务内容',{exact:true}).fill('在手机-A 上安装应用，完成设备测试并记录验收结论。');
    const draft=await page.evaluate(()=>window.worknodeFlowchart.snapshot());
    const {readResources}=await import(pathToFileURL(path.resolve(__dirname,'../ui/flowchart_editor_web/src/node_resources.js')));
    const parsed=readResources(draft.nodes.at(-1).data.body);
    assert.equal(parsed.error,'');
    assert.equal(parsed.resources[0].name,'设备 / 手机-A');
    assert.equal(parsed.resources[0].max_hold_seconds,600);
    assert.deepEqual(parsed.resources[0].windows,[{days:[0,1,2,3,4],start:'22:00',end:'02:00'}]);
    assert(!await page.getByLabel('任务内容',{exact:true}).inputValue().then(value=>value.includes('worknode:resources')));
    assert(parsed.body.includes('安装应用'));
    fs.writeFileSync(process.argv[5],JSON.stringify(draft,null,2),'utf8');
    await page.locator('.node-resources').scrollIntoViewIfNeeded();
    await page.screenshot({path:process.argv[6],fullPage:true});
    await page.evaluate(()=>window.worknodeFlowchart.theme({background:'#1e2230',panel:'#272b3c',text:'#e5e9f2',
      muted:'#b4bed1',border:'#454d65',accent:'#9c96ff',soft:'#35334e'}));
    await page.screenshot({path:process.argv[6].replace(/\.png$/,'-dark.png'),fullPage:true});
    await page.evaluate(draft=>window.worknodeFlowchart.load(draft,true,{},'loop'),draft);
    await page.locator('.node-content').last().click();
    assert.equal(await page.getByRole('button',{name:'＋ 添加资源',exact:true}).count(),0);
    assert(await page.getByLabel('资源 1 名称',{exact:true}).isDisabled() || await page.getByLabel('资源 1 名称',{exact:true}).getAttribute('readonly')!==null);
    assert.deepEqual(errors,[]);
    console.log('PASS: resource fields, capacity, time limits, overnight weekdays, prose round-trip and read-only mode');
  } finally {await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
