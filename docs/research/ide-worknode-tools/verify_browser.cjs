// Read-only report QA with an explicitly provided Playwright and Chrome installation.
// node verify_browser.cjs <playwright-core module path> <chrome.exe>
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const { chromium } = require(process.argv[2]);

(async () => {
  const browser = await chromium.launch({ executablePath: process.argv[3], headless: true });
  const errors = [];
  const qa = path.join(__dirname, 'qa');
  fs.mkdirSync(qa, { recursive: true });
  try {
    const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } });
    page.on('pageerror', error => errors.push(error.message));
    await page.goto(pathToFileURL(path.join(__dirname, 'index.html')).href);
    const visible = () => page.locator('.cap:visible').count();
    assert.equal(await visible(), 6);
    assert.equal(await page.locator('#reports .note').count(), 3);
    await page.selectOption('#platform', 'deveco');
    assert.equal(await visible(), 3);
    await page.selectOption('#kind', 'profiler');
    assert.equal(await visible(), 1);
    await page.fill('#search', '__no_match__');
    assert.equal(await visible(), 0);
    assert.equal(await page.locator('#empty').isVisible(), true);
    await page.fill('#search', '');
    await page.selectOption('#platform', 'all');
    await page.selectOption('#kind', 'all');
    await page.locator('button[data-phase="2"]').click();
    assert.match(await page.locator('#phase-detail').innerText(), /P2 \/ 性能闭环/);
    assert.equal(await page.locator('button[data-phase="2"]').getAttribute('aria-pressed'), 'true');
    const links = await page.locator('a').evaluateAll(items => items.map(a => a.getAttribute('href')));
    for (let link of links) {
      if (!link || /^(https?:|#)/.test(link)) continue;
      link = decodeURIComponent(link.split('#')[0]);
      assert.ok(fs.existsSync(path.resolve(__dirname, link)), 'Missing report target: ' + link);
    }
    await page.locator('button[data-phase="0"]').click();
    await page.evaluate(() => window.scrollTo(0, 0));
    await page.screenshot({ path: path.join(qa, 'desktop.png'), fullPage: true });
    const desktopOverflow = await page.evaluate(() => document.documentElement.scrollWidth > innerWidth);
    assert.equal(desktopOverflow, false, 'Desktop horizontal overflow');
    await page.setViewportSize({ width: 390, height: 844 });
    const mobileOverflow = await page.evaluate(() => document.documentElement.scrollWidth > innerWidth);
    assert.equal(mobileOverflow, false, 'Mobile horizontal overflow');
    assert.equal(await visible(), 6);
    await page.screenshot({ path: path.join(qa, 'mobile.png'), fullPage: true });
    assert.deepEqual(errors, []);
    const report = { status: 'passed', browser: browser.version(), javascriptErrors: errors,
      checks: ['six cards', 'combined filters', 'empty state', 'phase switching', 'relative links',
        'desktop and mobile overflow', 'mobile cards'], relativeLinks: links.filter(l => l && !/^(https?:|#)/.test(l)).length,
      viewports: ['1440x1000', '390x844'] };
    fs.writeFileSync(path.join(qa, 'browser.json'), JSON.stringify(report, null, 2) + '\n');
    console.log(JSON.stringify(report));
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
