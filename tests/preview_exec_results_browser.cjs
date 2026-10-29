// Chromium uses the actual plugin markup, result script and host-produced results.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const {chromium} = require(process.argv[2]);
const fixture = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));

(async () => {
    const browser = await chromium.launch({executablePath: process.argv[4], headless: true});
    try {
        const page = await browser.newPage({viewport: {width: 1050, height: 740}});
        const errors = [];
        page.on('pageerror', error => errors.push(error.message));
        const replay = values => page.evaluate(items => items.forEach(p => wbExecResult(...p)), values);
        await page.setContent(fixture.html);
        await replay(fixture.active);
        const result = page.locator('.exec-result').first();
        assert.equal(await result.locator('.exec-delete-btn').isDisabled(), true);
        await result.locator('.exec-stop-btn').click();
        assert.deepEqual(await page.evaluate(() => events.stopped), [fixture.active[0][6]]);
        assert.equal(await result.evaluate(el => el.open), true, 'Action buttons must not collapse output');

        // Full document replacement models switching away and back after background completion.
        await page.setContent(fixture.html);
        assert.equal(await page.locator('.exec-result').count(), 0);
        await replay(fixture.both);
        await replay(fixture.both);
        assert.equal(await page.locator('.exec-result').count(), 2, 'Replays/reruns reuse the result element');
        assert.equal(await page.locator('.collapsible-code-block').first().evaluate(el =>
            el.nextElementSibling.querySelector('pre').textContent.includes('powershell end')), true);
        assert.equal(await page.locator('.collapsible-code-block').nth(1).evaluate(el =>
            el.nextElementSibling.querySelector('pre').textContent.includes('gitbash output')), true);
        assert.equal(await result.locator('.exec-stop-btn').isVisible(), false);
        assert.equal(await result.locator('.exec-delete-btn').isEnabled(), true);
        await page.screenshot({path: process.argv[5], fullPage: true});
        const id = fixture.both[0][0];
        await result.locator('.exec-delete-btn').click();
        assert.deepEqual(await page.evaluate(() => events.deleted), [id]);
        await page.evaluate(id => wbExecRemove(id), id);
        assert.equal(await page.locator('.exec-result').count(), 1);
        await page.setContent(fixture.html);
        await replay(fixture.after_delete);
        assert.equal(await page.locator('.exec-result').count(), 1, 'Deleted results stay absent on navigation');
        assert.match(await page.locator('.exec-result pre').innerText(), /gitbash output/);
        const unsafe = [...fixture.after_delete[0]];
        unsafe[3] = '<img src=x onerror="window.injected=true"> & output';
        await replay([unsafe]);
        assert.equal(await page.locator('.exec-result img').count(), 0);
        assert.equal(await page.locator('.exec-result pre').innerText(), unsafe[3]);
        assert.deepEqual(errors, []);
        console.log('PASS: Chromium navigation replay, placement, deletion, action buttons and output escaping');
    } finally {
        await browser.close();
    }
})().catch(error => {console.error(error); process.exitCode = 1;});
