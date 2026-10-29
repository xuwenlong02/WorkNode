// Real Chromium context-menu routing, paired with native menu/persistence tests.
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
    await page.setContent(fixtures.plugins);
    const plugins = page.locator('[data-wb-plugin-source]');
    for (let i = 0; i < 2; i++) {
      const expected = await plugins.nth(i).getAttribute('data-wb-edit');
      await plugins.nth(i).locator('summary').first().click({button: 'right'});
      const event = await page.evaluate(i => proseEvents.pluginContexts[i], i);
      assert.equal(event[0], expected);
      assert.equal(event[1], '```powershell\nWrite-Output keep\n```');
    }

    await page.setContent(fixtures.nestedPlugins);
    await page.locator('[data-wb-plugin-source]').nth(2).locator('summary').first().click({button: 'right'});
    const nested = await page.evaluate(() => proseEvents.pluginContexts[0]);
    assert.equal(nested[1], '```powershell\nWrite-Output keep\n```');
    assert.equal(nested[4], 1, 'the second identical nested plugin is the selected occurrence');

    await page.setContent(fixtures.readonlyPlugin);
    assert.equal(await page.locator('[data-wb-edit]').count(), 0);
    await page.locator('summary').first().click({button: 'right'});
    const readonly = await page.evaluate(() => proseEvents.pluginContexts[0]);
    assert.equal(readonly[0], '', 'read-only plugin headers still reach the native copy-only menu');
    assert.equal(readonly[1], '```powershell\nWrite-Output keep\n```');
    assert.equal(await page.evaluate(() => proseEvents.commits.length), 0);
    assert.deepEqual(errors, []);
    console.log('PASS: plugin headers route complete source, repeated nested occurrence and read-only copy contexts');
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
