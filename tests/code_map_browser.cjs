/* Real Chromium: fixed coordinates, semantic granularity, lazy detail and data roads. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const {chromium} = require(process.argv[2]);
(async () => {
  const fixtures = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
  const browser = await chromium.launch({executablePath:process.argv[4],headless:true});
  try {
    const page = await browser.newPage({viewport:{width:1280,height:900}});
    const errors=[];
    page.on('pageerror',error=>errors.push(error.message));
    await page.goto(pathToFileURL(path.resolve('ui/code_map_assets/index.html')).href);
    await page.waitForFunction(()=>window.worknodeMap);
    await page.evaluate(fixtures=>{
      window.actions=[];window.fixtures=fixtures;window.loaded=new Set();window.responses=[];
      window.worknodeMapTest=event=>{
        window.actions.push(event);
        if(event.action==='expand'&&fixtures.views[event.id]&&!window.loaded.has(event.id)) {
          window.loaded.add(event.id);
          const cy=window.worknodeMap.graph, before={zoom:cy.zoom(),pan:cy.pan(),bounds:window.worknodeMap.bounds()};
          window.worknodeMap.render(fixtures.views[event.id]);
          window.responses.push({before,after:{zoom:cy.zoom(),pan:cy.pan(),bounds:window.worknodeMap.bounds()}});
        }
      };
      window.worknodeMap.render(fixtures.overview);
    },fixtures);
    await page.screenshot({path:process.argv[5]+'-overview.png'});
    assert.equal(await page.evaluate(()=>window.worknodeMap.graph.nodes('[kind="layer"]').length),3);
    assert(await page.evaluate(()=>window.worknodeMap.graph.edges().every(edge=>['数据流','事件'].includes(edge.data('kind')))));
    await page.evaluate(()=>{
      window.worknodeMap.render({...window.fixtures.overview,auto_load:false});
      window.worknodeMap.focus('ui');
    });
    await page.waitForTimeout(250);
    assert.equal(await page.evaluate(()=>window.actions.filter(event=>event.action==='expand').length),0,'stopped analysis must stay stopped while zoomed in');
    await page.evaluate(()=>window.worknodeMap.fit());
    await page.evaluate(()=>window.worknodeMap.render(window.fixtures.overview));
    const original=await page.evaluate(()=>window.worknodeMap.bounds());
    const position=async id=>page.evaluate(id=>window.worknodeMap.graph.getElementById(id).renderedPosition(),id);
    let p=await position('ui');
    await page.mouse.move(p.x,p.y);
    for(let i=0;i<12;i++) {
      if(await page.evaluate(()=>window.loaded.has('ui')))break;
      await page.mouse.wheel(0,-150);
      await page.waitForTimeout(180);
    }
    assert(await page.evaluate(()=>window.loaded.has('ui')),'wheel zoom loads the visible module: '+JSON.stringify(await page.evaluate(()=>({
      zoom:window.worknodeMap.graph.zoom(),pan:window.worknodeMap.graph.pan(),actions:window.actions,
      nodes:window.worknodeMap.graph.nodes().map(node=>({id:node.id(),box:node.renderedBoundingBox(),expanded:node.data('expanded'),needs:node.data('needs_analysis')}))}))));
    assert.equal(await page.evaluate(id=>window.worknodeMap.graph.getElementById(id).length,fixtures.ids.file),1);
    for(const id of [fixtures.ids.file,fixtures.ids.class]) {
      await page.evaluate(id=>window.worknodeMap.focus(id),id);
      await page.waitForTimeout(450);
      await page.waitForFunction(id=>window.loaded.has(id),id);
    }
    const current=await page.evaluate(()=>window.worknodeMap.bounds());
    for(const [id,rect]of Object.entries(original))assert.deepEqual(current[id],rect,'world coordinates changed: '+id);
    for(const response of await page.evaluate(()=>window.responses)) {
      assert.equal(response.after.zoom,response.before.zoom,'lazy response changed zoom');
      assert.deepEqual(response.after.pan,response.before.pan,'lazy response changed pan');
      for(const [id,rect]of Object.entries(response.before.bounds))assert.deepEqual(response.after.bounds[id],rect);
    }
    assert(await page.evaluate(id=>window.worknodeMap.graph.getElementById(id).visible(),fixtures.ids.method));
    assert((await page.locator('#grain').textContent()).includes('方法'));
    await page.screenshot({path:process.argv[5]+'-methods.png'});
    const count=await page.evaluate(()=>window.actions.filter(event=>event.action==='expand').length);
    await page.evaluate(()=>window.worknodeMap.fit());
    await page.waitForTimeout(250);
    assert.equal(await page.evaluate(()=>window.actions.filter(event=>event.action==='up').length),0,'zoom out must not replace the map');
    await page.evaluate(id=>window.worknodeMap.focus(id),fixtures.ids.class);
    await page.waitForTimeout(450);
    assert.equal(await page.evaluate(()=>window.actions.filter(event=>event.action==='expand').length),count,'revisiting analyzed regions re-ran analysis');
    assert.deepEqual(await page.evaluate(()=>window.worknodeMap.bounds()),current);
    await page.evaluate(saved=>{
      window.worknodeMap.render({map_id:'',nodes:[],edges:[]});
      window.worknodeMap.render({...window.fixtures.overview,geometry:saved});
    },current);
    assert.deepEqual(await page.evaluate(()=>window.worknodeMap.bounds()),current);
    assert.deepEqual(errors,[]);
    console.log('OK: layers, data-flow roads, wheel granularity, lazy viewport preservation, fixed coordinates, revisit and restore.');
  } finally {await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
