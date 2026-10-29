// Real renderer markup: icon clicks must target source, never edit or execute it.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const { chromium } = require(process.argv[2]);
const fixtures = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));

(async () => {
  const browser = await chromium.launch({executablePath: process.argv[4], headless: true});
  try {
    const page = await browser.newPage({viewport: {width: 900, height: 650}});
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    const button = plugin => plugin.locator(':scope > .wb-plugin-copy');
    const raw = plugin => plugin.getAttribute('data-wb-plugin-source').then(value => Buffer.from(value, 'base64').toString('utf8'));

    for (const name of ['plugins', 'nestedPlugins', 'readonlyPlugin', 'instancePlugin']) {
      await page.setContent(fixtures[name]);
      // Expand generated items to make their per-instance copy buttons visible.
      await page.locator('details').evaluateAll(nodes => nodes.forEach(node => { node.open = true; }));
      const plugins = page.locator('[data-wb-plugin-source]');
      if (name === 'instancePlugin') assert.ok(await plugins.count() > 1, 'generated instance fixture is rendered');
      for (let index = 0; index < await plugins.count(); index++) {
        const plugin = plugins.nth(index);
        const expected = await raw(plugin);
        const copy = button(plugin);
        assert.equal(await copy.count(), 1, name + ': each plugin owns one copy icon');
        assert.equal(await copy.isEnabled(), true, name + ': even generated read-only instances can copy');
        const before = await page.locator('details[open]').count();
        await copy.click();
        assert.equal(await page.evaluate(() => proseEvents.pluginCopies.at(-1)), expected);
        assert.equal(await copy.getAttribute('data-copy-state'), 'copied');
        assert.equal(await copy.getAttribute('aria-label'), '已复制');
        assert.equal(await page.locator('details[open]').count(), before, 'copy must not toggle a details block');
      }
      assert.equal(await page.locator('.wb-editing, .wb-edit-preview').count(), 0);
      assert.equal(await page.evaluate(() => proseEvents.commits.length), 0);
    }

    await page.setContent(fixtures.nestedPlugins);
    const nested = page.locator('[data-wb-plugin-source]').nth(2);
    const updated = '```powershell { output: "metadata" }\n更新中文🙂\n```';
    await nested.evaluate((node, source) => { node.dataset.wbPluginSource = source; }, Buffer.from(updated).toString('base64'));
    await button(nested).click();
    assert.equal(await page.evaluate(() => proseEvents.pluginCopies[0]), updated, 'copy uses the patched source');
    await button(nested).click({button: 'right'});
    assert.equal(await page.evaluate(() => proseEvents.pluginContexts[0][5]), updated, 'context copy uses the same nested source');
    await page.screenshot({path: process.argv[5], fullPage: true});

    await page.evaluate(() => { bridge.onPluginCopyContent = (source, done) => done(false); });
    await button(nested).click();
    assert.equal(await button(nested).getAttribute('data-copy-state'), 'failed');
    assert.equal(await button(nested).isEnabled(), true, 'failed copy remains retryable');
    assert.deepEqual(errors, []);
    console.log('PASS: direct copy, nested and generated plugins, read-only mode, fresh source, feedback and no edits');
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
