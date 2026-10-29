// Exercise the real document click bridge in Chromium, including editable views.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const { chromium } = require(process.argv[2]);
const fixtures = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));

(async () => {
  const browser = await chromium.launch({executablePath: process.argv[4], headless: true});
  try {
    const page = await browser.newPage();
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    await page.route('**/*', route => route.abort());
    await page.setContent(fixtures.links);
    const initial = page.url();
    const hrefs = await page.locator('a').evaluateAll(nodes => nodes.map(node => node.getAttribute('href')));
    for (let index = 0; index < hrefs.length; index++) {
      await page.locator('a').nth(index).click();
      assert.equal(await page.locator('[data-wb-prose-input]').count(), 0);
      assert.equal(await page.evaluate(index => proseEvents.links[index][0], index), hrefs[index]);
      assert.equal(page.url(), initial, 'the source page stays loaded');
    }
    await page.locator('a').nth(0).evaluate(el => el.target = '_blank');
    await page.locator('a').nth(0).click({modifiers: ['Control']});
    await page.locator('a').nth(3).click({button: 'middle'});
    assert.equal(await page.evaluate(() => proseEvents.links.length), hrefs.length + 2);
    assert.equal(browser.contexts()[0].pages().length, 1, 'target=_blank is routed through the host signal');

    await page.setContent(fixtures.links);
    await page.evaluate(() => { window.readyBridge = bridge; bridge = null; });
    await page.locator('a').first().click();
    assert.equal(await page.evaluate(() => proseEvents.links.length), 0);
    await page.evaluate(() => { bridge = readyBridge; wbFlushLinkRequests(); });
    assert.equal(await page.evaluate(() => proseEvents.links.length), 1, 'early clicks are delivered after WebChannel initialization');

    await page.setContent(fixtures.links);
    await page.evaluate(() => {
      const paragraph = document.querySelector('[data-wb-prose]');
      wbOpenProse(paragraph);
      const text = paragraph.querySelector('a').firstChild;
      window.getSelection().collapse(text, 0);
    });
    await page.keyboard.insertText('新');
    await page.locator('a').nth(3).click();
    assert.equal(await page.evaluate(() => proseEvents.commits.length), 1, 'a live draft is committed before opening a link');
    assert.equal(await page.evaluate(() => proseEvents.links.length), 1);

    await page.setContent(fixtures.links);
    await page.evaluate(() => {
      const anchor = document.createElement('a');
      anchor.id = 'session-action'; anchor.href = '#';
      anchor.textContent = '查看待确认卡片';
      anchor.setAttribute('onclick', 'window.sessionCardsRequested = true; return false;');
      document.body.appendChild(anchor);
    });
    await page.locator('#session-action').click();
    assert.equal(await page.evaluate(() => window.sessionCardsRequested), true);
    assert.equal(await page.evaluate(() => proseEvents.links.length), 0, 'host action links retain their existing bridge handler');
    assert.equal(page.url(), initial);

    await page.setContent(fixtures.links);
    await page.evaluate(() => {
      const anchor = document.querySelector('a');
      anchor.href = 'javascript:window.documentLinkScriptRan=true';
    });
    await page.locator('a').first().click();
    assert.equal(await page.evaluate(() => !!window.documentLinkScriptRan), false);
    assert.equal(await page.evaluate(() => proseEvents.links.length), 0);

    await page.setContent(fixtures.links);
    await page.evaluate(() => {
      const card = document.createElement('div'); card.className = 'ask-user-block'; card.id = 'ask-card-42';
      document.body.appendChild(card); card.appendChild(document.querySelector('a'));
    });
    await page.locator('#ask-card-42 a').click();
    assert.deepEqual(await page.evaluate(() => proseEvents.links[0]), [hrefs[0], 'card-42']);
    assert.deepEqual(errors, []);
    console.log('PASS: local/relative/absolute/URL/anchor link signals, editable prose, Ctrl/middle clicks, target=_blank, early bridge, draft save, host actions and card context');
  } finally {
    await browser.close();
  }
})().catch(error => {console.error(error); process.exitCode = 1;});
