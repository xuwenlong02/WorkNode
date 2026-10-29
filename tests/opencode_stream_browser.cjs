const assert = require('node:assert/strict');
const fs = require('node:fs');
const { chromium } = require(process.argv[2]);
(async () => {
  const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true });
  try {
    const page = await browser.newPage();
    await page.setContent('<div id="a"></div><div id="b"></div>');
    await page.evaluate(() => { window.wbAppendTarget = id => document.getElementById(id); window.injected = false; });
    const scripts = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
    await page.evaluate(scripts[0]);
    assert.equal(await page.locator('#a .stream-preview').textContent(), '<script>window.injected=true</script>\n中文流式内容');
    assert.equal(await page.evaluate(() => window.injected), false);
    await page.evaluate(scripts[1]);
    assert.equal(await page.locator('#a .stream-preview').count(), 1);
    assert.equal(await page.locator('#a .stream-preview').textContent(), 'Updated stream');
    await page.evaluate(scripts[2]);
    await page.evaluate(scripts[3]);
    assert.equal(await page.locator('#a .stream-preview').count(), 0);
    assert.equal(await page.locator('#b .stream-preview').textContent(), 'Independent stream');
    console.log('PASS: stream updates in place, escapes HTML and removes only its own run.');
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
