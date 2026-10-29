// Actual Chromium layout, image loading, native details and host link signaling.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const { chromium } = require(process.argv[2]);
const fixtures = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));

(async () => {
  const browser = await chromium.launch({executablePath: process.argv[4], headless: true});
  try {
    const page = await browser.newPage({viewport: {width: 1100, height: 760}});
    const errors = [];
    const images = [];
    page.on('pageerror', error => errors.push(error.message));
    await page.route('**/*', async route => {
      images.push(route.request().url());
      await route.fulfill({contentType: 'image/svg+xml', body:
        '<svg xmlns="http://www.w3.org/2000/svg" width="32" height="32"><rect width="32" height="32" rx="5" fill="#4f46e5"/></svg>'});
    });
    await page.setContent(fixtures.standard);
    assert.equal(await page.locator('kbd').count(), 3);
    await page.waitForFunction(() => document.querySelector('kbd img').naturalWidth > 0);
    const first = await page.locator('kbd img').first().evaluate(image => ({
      src: image.src, width: image.getBoundingClientRect().width,
      inline: getComputedStyle(image).display !== 'block',
    }));
    assert.equal(first.src, 'https://raw.githubusercontent.com/owner/project/main/docs/assets/claude-logo.svg');
    assert.equal(first.width, 16);
    assert(first.inline, 'badge image remains in the same line as its label');
    assert.equal(await page.locator('table tbody td').first().innerText(), 'Inline HTML');
    const details = page.locator('details');
    assert.equal(await details.getAttribute('open'), null);
    await details.locator('summary').click();
    assert.notEqual(await details.getAttribute('open'), null);
    assert((await page.locator('pre code').first().innerText()).includes('<img src='));
    assert.equal(await page.locator('.exec-btn,[data-wb-edit]').count(), 0);
    await page.locator('a').first().click();
    assert.deepEqual(await page.evaluate(() => window.linkEvents), ['https://docs.anthropic.com/claude/docs/claude-code']);

    let providedBadges = 0;
    if (fixtures.provided) {
      await page.setContent(fixtures.provided);
      providedBadges = await page.locator('kbd').count();
      assert(providedBadges > 20, 'the supplied full badge strip remains rendered');
      await page.waitForFunction(() => document.querySelector('kbd img').naturalWidth > 0);
      assert((await page.locator('kbd').first().innerText()).includes('Claude Code'));
      await page.locator('a').first().click();
      assert.equal((await page.evaluate(() => window.linkEvents)).length, 1);
      await page.screenshot({path: '.worknode/tmp/markdown-provided-html.png', fullPage: true});
    }
    await page.setContent(fixtures.filtered);
    await page.waitForTimeout(50);
    assert.equal(await page.evaluate(() => window.injected), undefined);
    assert.equal(await page.locator('iframe,[onerror],[onclick],[srcdoc]').count(), 0);
    assert.equal(await page.locator('a').getAttribute('href'), null);
    assert.equal(errors.length, 0, errors.join('\n'));
    assert(images.some(url => url.startsWith('https://raw.githubusercontent.com/')));
    console.log(JSON.stringify({status: 'passed', providedBadges, inlineImages: true,
      details: true, codeExamples: true, linkSignals: true, network: 'offline fixtures'}));
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
