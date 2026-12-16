// Optional browser smoke test against the application's actual edit script.
// node prose_input_browser.cjs <playwright-core path> <fixture.json> <chrome.exe>
const assert = require('node:assert/strict');
const fs = require('node:fs');
const { chromium } = require(process.argv[2]);
const fixtures = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));

(async function () {
  const browser = await chromium.launch({ executablePath: process.argv[4], headless: true });
  try {
    const page = await browser.newPage({ viewport: { width: 1000, height: 800 } });
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    await page.route('**/*', route => route.abort());
    await page.route('http://127.0.0.1/worknode-selection', route => route.fulfill({body: '<!doctype html><html></html>'}));
    await page.goto('http://127.0.0.1/worknode-selection');
    await page.context().grantPermissions(['clipboard-read','clipboard-write']);
    async function load(name) {
      await page.setContent(fixtures[name], { waitUntil: 'domcontentloaded' });
    }
    async function events() { return page.evaluate(() => window.proseEvents); }
    async function clickText(locator, offset) {
      await locator.scrollIntoViewIfNeeded();
      const point = await locator.evaluate((el, offset) => {
        const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
        const text = walker.nextNode();
        const range = document.createRange();
        range.setStart(text, offset); range.collapse(true);
        const rect = range.getBoundingClientRect();
        return { x: rect.x + 0.2, y: rect.y + rect.height / 2 };
      }, offset);
      await page.mouse.click(point.x, point.y);
    }
    async function value() { return page.locator('[data-wb-prose-input]').evaluate(el => wbEditValue(el)); }
    async function caretAtText(text) {
      await page.locator('[data-wb-prose-input]').evaluate((el, text) => {
        const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
        let node;
        while ((node = walker.nextNode())) {
          const offset = node.nodeValue.indexOf(text);
          if (offset >= 0) { window.getSelection().collapse(node, offset); return; }
        }
        throw new Error('Caret text not found: ' + text);
      }, text);
    }

    async function textPoint(locator, offset) {
      return locator.evaluate((el, offset) => {
        const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
        let text = walker.nextNode();
        while (text && offset > text.length) { offset -= text.length; text = walker.nextNode(); }
        const range = document.createRange();
        range.setStart(text, offset); range.collapse(true);
        const rect = range.getBoundingClientRect();
        return {x: rect.x + 0.2, y: rect.y + rect.height / 2};
      }, offset);
    }
    async function dragText(first, last, offset, firstOffset = 0) {
      const start = await textPoint(first, firstOffset), end = await textPoint(last, offset);
      await page.mouse.move(start.x,start.y);
      await page.mouse.down();
      await page.mouse.move(end.x,end.y,{steps:20});
      await page.mouse.up();
      return page.evaluate(() => String(getSelection()));
    }
    async function copiedText() {
      await page.keyboard.press('Control+c');
      return page.evaluate(() => navigator.clipboard.readText());
    }

    // Native disclosure controls must never become prose/source editors.
    // Cover a nested title target, unsupported Markdown/HTML, a fence that
    // splits prose ranges, and the same controls in a read-only document.
    for (const name of ['details', 'detailsHtml', 'detailsCode', 'readonlyDetails']) {
      await load(name);
      await page.evaluate(() => {
        window.detailsNode = document.querySelector('details');
        window.detailsMarkup = detailsNode.innerHTML;
      });
      const title = page.locator('summary span').first();
      const fold = page.locator('details').first();
      await title.click();
      assert.equal(await fold.evaluate(el => el.open), true, name + ': title opens the disclosure');
      assert.equal(await fold.innerHTML(), await page.evaluate(() => detailsMarkup), name + ': content stays rendered');
      assert.equal(await page.locator('.wb-editing, textarea.wb-edit-area').count(), 0);
      await title.click();
      assert.equal(await fold.evaluate(el => el.open), false, name + ': title closes it again');
      await title.dblclick();
      assert.equal(await page.locator('.wb-editing, textarea.wb-edit-area').count(), 0, name + ': double-click cannot open document source');
      assert.equal(await page.evaluate(() => detailsNode === document.querySelector('details')), true);
      await page.evaluate(() => getSelection().removeAllRanges());
      await page.locator('summary').first().focus();
      const beforeKey = await fold.evaluate(el => el.open);
      await page.keyboard.press('Enter');
      assert.equal(await fold.evaluate(el => el.open), !beforeKey, name + ': keyboard opens/closes it');
      await page.keyboard.press('Space');
      assert.equal(await fold.evaluate(el => el.open), beforeKey);
      const state = await events();
      assert.deepEqual([state.drafts, state.commits, state.previews], [[], [], []], name + ': viewing does not save document changes');
    }

    await load('details');
    await page.locator('summary span').click();
    await clickText(page.locator('p').last(), 1);
    assert.equal(await page.locator('details').count(), 1, 'an unsupported prose model keeps the document rendered');
    assert.equal(await page.locator('.wb-prose-editing').count(), 0);

    await load('detailsHtml');
    await clickText(page.locator('p').first(), 1);
    assert.equal(await page.locator('.wb-prose-editing').count(), 1);
    await page.locator('summary span').click();
    await page.locator('#outside').click();
    await page.locator('.wb-editing').waitFor({state: 'detached'});
    assert.equal(await page.locator('details').first().evaluate(el => el.open), true, 'ending an unchanged edit retains the expanded disclosure');
    assert.equal(await page.locator('details details').evaluate(el => el.open), true, 'nested disclosure state also stays intact');
    assert.deepEqual((await events()).commits, [], 'expanding a disclosure while editing does not save an open attribute');
    await page.locator('summary span').click();
    assert.equal(await page.locator('details').first().evaluate(el => el.open), false);

    await load('detailsHtml');
    await clickText(page.locator('p').first(), 1);
    await page.keyboard.insertText('新');
    await page.locator('summary span').click();
    await page.locator('#outside').click();
    await page.waitForFunction(() => proseEvents.commits.length === 1);
    const foldCommit = (await events()).commits;
    assert.equal(foldCommit.length, 1);
    assert.ok(foldCommit[0][1].startsWith('前新文 **保留**。'));
    assert.ok(foldCommit[0][1].includes('<details>\n<summary>'), 'saving nearby text preserves the authored disclosure source');
    await page.evaluate(patch => {
      if (!wbApplyProseCommit(patch)) throw new Error('disclosure prose patch rejected');
    }, fixtures._prosePatches.detailsSaved);
    assert.equal(await page.locator('.wb-editing').count(), 0);
    assert.equal(await page.locator('p').first().innerText(), '前新文 保留。');
    assert.equal(await page.locator('details').first().evaluate(el => el.open), true, 'saving an edit retains disclosure view state');
    await clickText(page.locator('p').first(), 1);
    await page.keyboard.insertText('取消');
    await page.keyboard.press('Escape');
    assert.equal(await page.locator('p').first().innerText(), '前新文 保留。');
    assert.equal(await page.locator('details').first().evaluate(el => el.open), true, 'cancelling an edit retains disclosure view state');

    // Rendered selection uses native clipboard/menu behavior, including when
    // a preceding click has already made one of the prose islands editable.
    await load('blocks');
    const selectedBlocks = await dragText(page.locator('p').first(),page.locator('p').last(),4);
    assert.ok(selectedBlocks.includes('第一段 保留。') && selectedBlocks.includes('第三段'));
    const copiedBlocks = await copiedText();
    assert.ok(copiedBlocks.includes('第一段 保留。') && copiedBlocks.includes('第三段'));
    assert.ok(!copiedBlocks.includes('**'), 'copy keeps rendered text rather than Markdown markers');
    await page.evaluate(() => document.addEventListener('contextmenu',event => {
      window.nativeCopyMenu = !event.defaultPrevented;
    },{once:true}));
    const selectedPoint = await textPoint(page.locator('p').first(),1);
    await page.mouse.click(selectedPoint.x,selectedPoint.y,{button:'right'});
    assert.equal(await page.evaluate(() => nativeCopyMenu),true);
    assert.equal((await events()).contexts.length,0,'selected text must not open Add Plugin');
    assert.equal((await events()).drafts.length,0);
    assert.equal((await events()).commits.length,0);

    await load('prose');
    await clickText(page.locator('[data-wb-prose] p'),1);
    const backwardsSelection = await dragText(page.locator('[data-wb-prose] p'),page.locator('h1'),1,2);
    assert.ok(backwardsSelection.includes('itle') && backwardsSelection.includes('原来'),'backward selection crosses the active prose boundary');
    const copiedBackwards = await copiedText();
    assert.ok(copiedBackwards.includes('itle') && copiedBackwards.includes('原来'));

    await load('prose');
    await clickText(page.locator('h1'),1);
    const titleSelection = await dragText(page.locator('h1'),page.locator('[data-wb-prose] p'),2);
    assert.ok(titleSelection.includes('Title') && titleSelection.includes('原来'), 'selection crosses the active heading boundary');
    await page.evaluate(() => window.dispatchEvent(new Event('blur')));
    assert.equal(await page.evaluate(() => String(getSelection())),titleSelection, 'leaving the window keeps an unchanged selected DOM');
    const copiedTitle = await copiedText();
    assert.ok(copiedTitle.includes('Title') && copiedTitle.includes('原来'));
    assert.equal((await events()).commits.length,0);

    await load('prosePlugin');
    await page.evaluate(() => { window.selectedPlugin = document.querySelector('[data-wb-plugin-source]'); });
    await clickText(page.locator('[data-wb-prose] p').first(),1);
    await page.keyboard.insertText('新');
    const draftSelection = await dragText(page.locator('[data-wb-prose] p').first(),page.locator('[data-wb-prose] p').last(),2);
    assert.ok(draftSelection.includes('正新文') && draftSelection.includes('尾文'), 'selection crosses the plugin boundary after editing');
    await page.waitForFunction(() => proseEvents.commits.length === 1);
    assert.equal((await events()).commits[0][1],'正新文');
    await page.evaluate(patch => wbApplyProseCommit(patch),fixtures._prosePatches.selectionSaved);
    assert.equal(await page.evaluate(() => String(getSelection())),draftSelection,'save acknowledgements keep the selected live DOM');
    const copiedDraft = await copiedText();
    assert.ok(copiedDraft.includes('正新文') && copiedDraft.includes('尾文'));
    await clickText(page.locator('[data-wb-prose] p').first(),2);
    await page.keyboard.press('Control+z');
    assert.equal(await value(),'正文','native undo survives cross-block selection, copy and a save acknowledgement');
    await page.keyboard.press('Control+y');
    assert.equal(await value(),'正新文');
    await clickText(page.locator('[data-wb-prose] p').first(),2);
    await page.keyboard.insertText('续');
    assert.equal(await value(),'正新续文','editing resumes after a cross-block selection, copy and save');
    assert.equal(await page.evaluate(() => selectedPlugin === document.querySelector('[data-wb-plugin-source]')),true);

    await load('prose');
    await clickText(page.locator('[data-wb-prose] p'),1);
    await page.keyboard.insertText('新');
    await clickText(page.locator('[data-wb-prose] p'),2);
    await page.keyboard.press('Control+z');
    assert.equal(await value(),'原来的 **正文**','ordinary caret clicks retain native undo');

    await load('taskText');
    await dragText(page.locator('.task-item-body [data-wb-prose] p').first(),page.locator('.task-item-body [data-wb-prose] p').last(),2);
    await page.evaluate(() => document.addEventListener('contextmenu',event => {
      window.nativeCopyMenu = !event.defaultPrevented;
    },{once:true}));
    const taskPoint = await textPoint(page.locator('.task-item-body [data-wb-prose] p').first(),2);
    await page.mouse.click(taskPoint.x,taskPoint.y,{button:'right'});
    assert.equal(await page.evaluate(() => nativeCopyMenu),true);
    assert.equal((await events()).pluginContexts.length,0,'selected task prose uses Copy rather than plugin source actions');

    await load('prose');
    await page.locator('[data-wb-prose] strong').dblclick();
    assert.equal(await page.evaluate(() => String(getSelection())),'正文','double-click word selection remains native');
    assert.equal(await copiedText(),'正文');

    await load('readonly');
    assert.equal((await dragText(page.locator('p'),page.locator('p'),4)).trimEnd(),'只读正文');
    assert.equal((await copiedText()).trimEnd(),'只读正文','read-only renderers support the same native copy operation');
    await page.keyboard.press('Delete');
    assert.equal(await page.locator('p').innerText(), '只读正文');
    assert.deepEqual((await events()).drafts, []);

    // Drag first, without first clicking to enter contenteditable.
    await load('prose');
    const selectedParagraph = page.locator('[data-wb-prose] p');
    assert.equal(await dragText(selectedParagraph, selectedParagraph, 3, 1), '来的');
    await page.keyboard.press('Delete');
    assert.equal((await events()).drafts.at(-1)?.[1], '原 **正文**');
    await page.keyboard.press('Control+z');
    assert.equal(await value(), '原来的 **正文**');
    await page.keyboard.press('Control+y');
    await page.keyboard.press('Control+s');
    assert.equal((await events()).commits[0][1], '原 **正文**');

    await load('blocks');
    await dragText(page.locator('p').last(), page.locator('p').first(), 1, 2);
    await page.keyboard.press('Backspace');
    assert.equal(await value(), '第段 `保留`。');
    await page.keyboard.press('Control+z');
    assert.equal(await value(), '第一段 **保留**。\n\n第二段，点击这里输入。\n\n第三段 `保留`。',
      'undo restores the completely removed middle paragraph in the Markdown draft too');

    for (const active of [null, 'h1', 'p']) {
      await load('prose');
      if (active) await clickText(page.locator(active), 1);
      await dragText(page.locator('h1'), selectedParagraph, 2, 1);
      await page.keyboard.press('Delete');
      assert.equal(await value(), '# T的 **正文**');
      await page.keyboard.press('Control+z');
      assert.equal(await value(), '# Title\n\n原来的 **正文**');
    }

    await load('prosePlugin');
    await dragText(selectedParagraph.first(), selectedParagraph.last(), 2);
    await page.keyboard.press('Delete');
    assert.equal(await page.locator('[data-wb-plugin-source]').count(), 1);
    assert.equal((await events()).drafts.length, 0, 'a selection spanning a plugin is copy-only');

    // Backspace joins actual rendered lines, including the separate heading
    // surface, while retaining native undo and the ordinary save protocol.
    await load('blocks');
    await clickText(page.locator('[data-wb-prose] p').nth(1), 0);
    const paragraphsBeforeJoin = await value();
    await page.keyboard.press('Backspace');
    assert.equal(await value(), paragraphsBeforeJoin.replace('\n\n第二段', '第二段'),
      'merging paragraphs must consume one source separator without adding blank lines');
    await page.keyboard.press('Control+z');
    assert.equal(await value(), paragraphsBeforeJoin);

    for (const name of ['rich', 'crlf']) {
      await load(name);
      await clickText(page.locator('[data-wb-prose] p').first(), 0);
      const before = await value();
      await caretAtText('第二行');
      await page.keyboard.press('Backspace');
      assert.equal(await value(), before.replace(/\r?\n第二行/, '第二行'),
        name + ': deleting a rendered line break preserves inline Markdown and newline style');
      await page.keyboard.press('Control+z');
      assert.equal(await value(), before);
    }

    await load('prose');
    await clickText(page.locator('[data-wb-prose] p'), 0);
    await page.keyboard.press('Backspace');
    assert.equal(await value(), '# Title原来的 **正文**');
    await page.keyboard.press('Backspace');
    assert.equal(await value(), '# Titl原来的 **正文**', 'continued Backspace edits the preceding line at the merge point');
    await page.keyboard.press('Control+z');
    assert.equal(await value(), '# Title\n\n原来的 **正文**', 'native undo may group consecutive Backspaces');
    await page.keyboard.press('Control+y');
    assert.equal(await value(), '# Titl原来的 **正文**');
    await page.keyboard.press('Control+z');
    await page.keyboard.press('Backspace');
    assert.equal(await page.evaluate(() => wbSaveCurrentEdit()),true,'native Qt Ctrl+S forwards to the active prose editor');
    assert.equal((await events()).commits[0][1], '# Title原来的 **正文**');
    await page.evaluate(patch => wbApplyProseCommit(patch), fixtures._prosePatches.headingJoined);
    await page.keyboard.press('Control+z');
    assert.equal(await value(), '# Title\n\n原来的 **正文**', 'undo survives an acknowledged local save');
    await page.keyboard.press('Escape');

    await load('prose');
    await clickText(page.locator('[data-wb-prose] p'), 3);
    await page.keyboard.insertText('新增');
    await page.keyboard.press('Home');
    await page.keyboard.press('Backspace');
    assert.equal(await value(), '# Title原来的新增 **正文**', 'joining must retain the current unsaved draft');
    await page.keyboard.press('Control+z');
    await page.keyboard.press('Control+z');
    assert.equal(await value(), '# Title\n\n原来的 **正文**', 'typing before the boundary merge stays undoable');
    await page.keyboard.press('Escape');
    assert.equal(await page.locator('[data-wb-prose-heading]').count(), 1);
    assert.equal(await page.locator('[data-wb-prose] p').innerText(), '原来的 正文');

    await load('prose');
    await clickText(page.locator('[data-wb-prose] p'), 3);
    await page.keyboard.insertText('草稿');
    const beforeInvalidJoin = await value();
    await page.evaluate(() => Object.values(proseJoinPlans).forEach(plan => { plan.prefix = '```text\n'; }));
    await page.keyboard.press('Home');
    await page.keyboard.press('Backspace');
    assert.equal(await value(), beforeInvalidJoin, 'a rejected join must preserve the live unsaved draft');
    assert.equal(await page.locator('[data-wb-prose-heading]').count(), 1);
    await page.keyboard.press('End');
    await page.keyboard.insertText('继续');
    assert.ok((await value()).includes('继续'), 'the original model remains live after a rejected join');

    for (const blur of [false, true]) {
      await load('prose');
      await clickText(page.locator('[data-wb-prose] p'), 0);
      await page.evaluate(() => {
        bridge.onProseJoin = (idx, previous, done) => {
          window.completeJoin = () => done(JSON.stringify(proseJoinPlans[idx + ':' + previous]));
        };
      });
      await page.keyboard.press('Backspace');
      if (blur) await page.locator('#outside').click();
      else await page.keyboard.press('Control+s');
      assert.equal((await events()).commits.length, 0, 'saving must wait for an asynchronous source join');
      await page.evaluate(() => completeJoin());
      if (blur) {
        assert.equal((await events()).commits.length, 0, 'an unchanged editor blurred before joining must not overwrite the heading');
        assert.equal(await page.locator('[data-wb-prose-heading]').count(), 1);
      } else {
        assert.equal((await events()).commits[0][1], '# Title原来的 **正文**');
      }
    }

    await load('prosePlugin');
    await page.evaluate(() => { window.boundaryPlugin = document.querySelector('[data-wb-plugin-source]'); boundaryPlugin.testState = 42; });
    await clickText(page.locator('[data-wb-prose] p').first(), 0);
    await page.keyboard.press('Backspace');
    assert.equal(await value(), '# Title正文');
    await page.keyboard.press('Escape');
    await clickText(page.locator('[data-wb-prose] p').last(), 0);
    await page.keyboard.press('Backspace');
    await page.keyboard.press('Backspace');
    assert.equal(await value(), '尾文', 'Backspace must stop at a protected plugin boundary');
    assert.equal(await page.evaluate(() => boundaryPlugin === document.querySelector('[data-wb-plugin-source]') && boundaryPlugin.testState === 42), true);

    await load('heading');
    await page.locator('[data-wb-prose-gap]').click();
    await page.keyboard.press('Backspace');
    assert.equal(await value(), '# Title', 'an empty line below a heading can also be removed');
    await page.keyboard.press('Backspace');
    assert.equal(await value(), '# Titl');

    for (const name of ['empty', 'heading', 'prose', 'plugins']) {
      await load(name);
      await page.locator('[data-wb-prose-gap]').last().click({ button: 'right' });
      assert.equal(await page.locator('[data-wb-prose-input]').count(), 0,
        name + ': right-click must not enter prose editing');
      const received = await events();
      assert.equal(received.contexts.length, 1, name + ': right-click must request the document menu');
      assert.equal(received.contexts[0][0], await page.locator('[data-wb-prose-gap]').last().getAttribute('data-wb-edit'));
      assert.equal(received.contexts[0][1], -1);
      assert.equal(received.drafts.length, 0);
      assert.equal(received.previews.length, 0);
    }
    await load('prose');
    await page.locator('[data-wb-prose] p').click({ button: 'right' });
    assert.equal(await page.locator('[data-wb-prose-input]').count(), 0);
    assert.equal((await events()).contexts.length, 1);

    await load('plugins');
    await page.locator('[data-wb-plugin-source]').first().click({ button: 'right' });
    assert.equal((await events()).pluginContexts.length, 1);
    assert.equal((await events()).contexts.length, 0);
    assert.equal(await page.locator('[data-wb-prose-input]').count(), 0);

    await load('heading');
    await page.locator('[data-wb-prose-gap]').click({ button: 'middle' });
    assert.equal(await page.locator('[data-wb-prose-input]').count(), 0);
    await page.locator('#outside').focus();
    await page.keyboard.press('Shift+Tab');
    assert.equal(await page.locator('[data-wb-prose-input]').count(), 1, 'keyboard focus still opens prose input');
    await page.locator('[data-wb-prose-input]').fill('正在编辑');
    await page.evaluate(() => {
      document.addEventListener('contextmenu', event => {
        window.editorMenuDefaultPrevented = event.defaultPrevented;
      }, { once: true, capture: true });
    });
    await page.locator('[data-wb-prose-input]').click({ button: 'right' });
    assert.equal(await page.evaluate(() => window.editorMenuDefaultPrevented), true,
      'live prose must offer the plugin menu alongside native editing actions');
    assert.equal(await page.locator('[data-wb-prose-input]').innerText(), '正在编辑');
    assert.equal((await events()).contexts.length, 1);
    assert.equal((await events()).commits.length, 0);
    await page.locator('#outside').focus();
    await page.waitForTimeout(20);
    assert.equal((await events()).commits.length, 0, 'opening QMenu must not blur-save or lose the draft');
    await page.evaluate(() => window.finishContextMenu());
    assert.equal(await value(), '正在编辑');

    await load('plugins');
    const middleGap = page.locator('[data-wb-prose-gap]').nth(1);
    await middleGap.click();
    await middleGap.click({button:'right'});
    const middle = (await events()).contexts[0];
    assert.equal(middle[0], await middleGap.getAttribute('data-wb-edit'));
    assert.notEqual(middle[0], await page.locator('[data-wb-document]').getAttribute('data-wb-edit'));
    assert.deepEqual(JSON.parse(middle[2]).insertion, {before:'',after:'',editing:true});
    assert.equal((await events()).drafts.length, 0);

    await load('prosePlugin');
    const between = page.locator('[data-wb-prose-gap]').nth(1);
    const gapRect = await between.boundingBox();
    await page.mouse.click(2, gapRect.y + gapRect.height / 2, {button:'right'});
    assert.equal((await events()).contexts[0][0], await between.getAttribute('data-wb-edit'),
      'outer whitespace must use the adjacent source gap rather than the document tail');

    await load('prose');
    await clickText(page.locator('[data-wb-prose] p'), 0);
    await page.locator('[data-wb-prose-input]').fill('中文🙂光标后文');
    const caret = await page.locator('[data-wb-prose-input]').evaluate(el => {
      const walker = document.createTreeWalker(el.querySelector('p') || el, NodeFilter.SHOW_TEXT);
      let text, offset = 4;
      while ((text = walker.nextNode()) && text.length < offset) offset -= text.length;
      const range = document.createRange(); range.setStart(text, offset); range.collapse(true);
      const rect = range.getBoundingClientRect();
      return {x:rect.x + .2, y:rect.y + rect.height / 2};
    });
    await page.mouse.click(caret.x, caret.y, {button:'right'});
    const insertion = JSON.parse((await events()).contexts[0][2]).insertion;
    assert.equal(insertion.before, '中文🙂', JSON.stringify({insertion,caret,html:await page.locator('[data-wb-prose-input]').innerHTML()}));
    assert.equal(insertion.after, '光标后文');
    assert.equal(await value(), '中文🙂光标后文', 'capturing the insertion caret cannot mutate the live source');
    await page.evaluate(() => window.finishContextMenu());
    await page.keyboard.type('X');
    assert.equal(await value(), '中文🙂X光标后文', 'cancelling the menu keeps the original caret');
    await page.keyboard.press('Control+Z');
    assert.equal(await value(), '中文🙂光标后文', 'capturing a caret must retain native undo');

    for (const name of ['empty', 'heading']) {
      await load(name);
      await page.locator('[data-wb-prose-gap]').last().click();
      const editor = page.locator('[data-wb-prose-input]');
      await editor.fill('新增中文正文\n第二行');
      await editor.press('Control+Enter');
      assert.equal((await events()).commits[0][1], '新增中文正文\n第二行');
    }
    await load('plugins');
    const before = await page.locator('[data-wb-plugin-source]').evaluateAll(nodes => nodes.map(n => n.outerHTML));
    await page.locator('[data-wb-prose-gap]').nth(1).click();
    await page.locator('[data-wb-prose-input]').fill('插件之间的散文');
    assert.deepEqual(await page.locator('[data-wb-plugin-source]').evaluateAll(nodes => nodes.map(n => n.outerHTML)), before);
    await page.locator('[data-wb-prose-input]').press('Control+Enter');
    assert.equal((await events()).commits[0][1], '插件之间的散文');

    await load('prose');
    await page.locator('[data-wb-prose] p').click();
    const editor = page.locator('[data-wb-prose-input]');
    assert.equal(await editor.innerText(), '原来的 正文');
    await editor.press('Control+End');
    await page.keyboard.insertText('，继续输入');
    await page.locator('#outside').click();
    await page.waitForFunction(() => proseEvents.commits.length === 1);
    assert.equal((await events()).commits[0][1], '原来的 **正文，继续输入**');

    await load('heading');
    await page.locator('[data-wb-prose-gap]').click();
    await page.locator('[data-wb-prose-input]').fill('应被取消');
    await page.locator('[data-wb-prose-input]').press('Escape');
    assert.equal(await page.locator('[data-wb-prose-input]').count(), 0);
    assert.equal((await events()).commits.length, 0);
    assert.equal((await events()).cancels.length, 1);

    await load('heading');
    await page.locator('[data-wb-prose-gap]').click();
    await page.waitForTimeout(160);
    const baseline = (await events()).previews.length;
    await page.locator('[data-wb-prose-input]').evaluate(el => {
      el.dispatchEvent(new CompositionEvent('compositionstart', { bubbles: true }));
      el.textContent = '中文组词';
      el.dispatchEvent(new InputEvent('input', { bubbles: true, isComposing: true, data: '中文组词' }));
      el.dispatchEvent(new KeyboardEvent('keydown', { bubbles: true, key: 'Enter', ctrlKey: true, isComposing: true }));
    });
    await page.waitForTimeout(170);
    assert.equal((await events()).previews.length, baseline);
    assert.equal((await events()).drafts.length, 0);
    assert.equal((await events()).commits.length, 0);
    await page.evaluate(() => window.dispatchEvent(new Event('blur')));
    assert.equal((await events()).commits.length, 0);
    await page.locator('[data-wb-prose-input]').evaluate(el => {
      el.dispatchEvent(new CompositionEvent('compositionend', { bubbles: true, data: '中文组词' }));
    });
    assert.equal((await events()).drafts[0][1], '中文组词');
    assert.equal((await events()).commits[0][1], '中文组词');
    await page.locator('[data-wb-prose-input]').evaluate(el => {
      el.dispatchEvent(new InputEvent('input', { bubbles: true, data: '中文组词' }));
    });
    assert.equal((await events()).drafts.length, 1, 'final IME input must not recreate a draft after commit');

    await load('rich');
    const rich = page.locator('[data-wb-prose]');
    const raw = Buffer.from(await rich.getAttribute('data-wb-prose-source'), 'base64').toString('utf8');
    const beforeMarkup = await rich.innerHTML();
    const beforeRect = await rich.boundingBox();
    await clickText(rich.locator('strong'), 1);
    assert.equal(await rich.innerHTML(), beforeMarkup, 'entering prose must retain rendered DOM');
    assert.deepEqual(await rich.boundingBox(), beforeRect, 'entering prose must not change paragraph geometry');
    assert.equal(await page.locator('textarea, .wb-edit-hint, .wb-edit-preview').count(), 0);
    assert.equal(await rich.evaluate(el => getComputedStyle(el).outlineStyle), 'none');
    await page.keyboard.insertText('新');
    assert.equal(await rich.locator('strong').innerText(), '粗新体', 'click location and inline formatting survive input');
    assert.equal(await value(), raw.replace('粗体', '粗新体'), 'unchanged code, references and line endings remain raw');
    await page.locator('#outside').click();
    await page.waitForFunction(() => proseEvents.commits.length === 1);
    assert.equal((await events()).commits[0][1], raw.replace('粗体', '粗新体'));
    assert.equal((await events()).previews.length, 0, 'prose must not request a separate preview for each keystroke');

    await load('blocks');
    const paragraphs = page.locator('[data-wb-prose] p');
    const firstHTML = await paragraphs.nth(0).innerHTML();
    const lastHTML = await paragraphs.nth(2).innerHTML();
    const blockRaw = Buffer.from(await page.locator('[data-wb-prose]').getAttribute('data-wb-prose-source'), 'base64').toString('utf8');
    await clickText(paragraphs.nth(1), 3);
    await page.keyboard.insertText('新增');
    assert.equal(await value(), blockRaw.replace('第二段', '第二段新增'));
    assert.equal(await paragraphs.nth(0).innerHTML(), firstHTML);
    assert.equal(await paragraphs.nth(2).innerHTML(), lastHTML);
    if (process.argv[5]) await page.screenshot({path: process.argv[5]});
    await page.keyboard.press('Control+z');
    assert.equal(await value(), blockRaw, 'native undo is not disrupted by live re-rendering');
    await page.keyboard.press('Control+End');
    await page.keyboard.press('Enter');
    await page.keyboard.insertText('新段落');
    assert.ok((await value()).includes('第三段 `保留`。\n\n新段落'));

    await load('lists');
    const listRaw = Buffer.from(await page.locator('[data-wb-prose]').getAttribute('data-wb-prose-source'), 'base64').toString('utf8');
    await clickText(page.locator('li').nth(1), 1);
    await page.keyboard.insertText('新');
    assert.equal(await value(), listRaw.replace('第二项', '第新二项'));

    await load('table');
    await clickText(page.locator('td').first(), 1);
    await page.keyboard.insertText('新');
    assert.ok((await value()).includes('一新 | 二'));

    await load('aligned');
    await clickText(page.locator('td').first(), 1);
    await page.keyboard.insertText('新');
    assert.ok((await value()).includes('| :--- | ---: |'), 'editing a table retains column alignment');

    await load('rich');
    await clickText(page.locator('[data-wb-prose] a'), 1);
    assert.equal(await page.locator('[data-wb-prose-input]').count(), 0, 'clicking a document link requests navigation');
    assert.equal((await events()).links[0][0], 'https://example.test/doc');
    await page.evaluate(() => {
      wbOpenProse(document.querySelector('[data-wb-prose]'));
      const node = document.querySelector('[data-wb-prose] a').firstChild;
      window.getSelection().collapse(node, 1);
    });
    await page.keyboard.insertText('新');
    assert.ok((await value()).includes('[链新接][ref]'), 'changing link text retains reference syntax and definitions');

    await load('blocks');
    await clickText(page.locator('[data-wb-prose] p').nth(1), 3);
    await page.keyboard.press('Control+s');
    assert.equal(await page.locator('[data-wb-prose-input]').count(), 1);
    assert.equal((await events()).commits.length, 0, 'saving unchanged prose preserves focus without a write');
    await page.keyboard.insertText('新增');
    await page.keyboard.press('Control+s');
    const savedCaret = JSON.parse((await events()).commits[0][2]).proseFocus;
    assert.ok(savedCaret && savedCaret.self, 'explicit save resumes the current caret rather than closing prose input');
    await load('blocksSaved');
    await page.evaluate(target => wbResumeProseEdit(target), savedCaret);
    await page.keyboard.insertText('继续');
    assert.ok((await value()).includes('第二段新增继续，点击这里输入。'));

    // A real host acknowledgement must keep the live nodes and undo stack.
    await load('blocks');
    await clickText(page.locator('[data-wb-prose] p').nth(1), 3);
    await page.keyboard.insertText('新增');
    await page.keyboard.press('Control+s');
    await page.evaluate(() => {
      window.savedEditor = document.querySelector('[data-wb-prose-input]');
      window.savedPlugin = document.querySelector('[data-wb-document]');
    });
    const commit = (await events()).commits[0];
    const savedHTML = await page.evaluate(html => {
      const doc = new DOMParser().parseFromString(html, 'text/html');
      return doc.querySelector('[data-wb-prose]').outerHTML;
    }, fixtures.blocksSaved);
    assert.equal(await page.evaluate(patch => wbApplyProseCommit(patch), {
      idx: commit[0], value: commit[1], html: savedHTML,
      source: Buffer.from(commit[1]).toString('base64'), anchor: JSON.parse(commit[2])
    }), true);
    assert.equal(await page.evaluate(() => document.querySelector('[data-wb-prose-input]') === savedEditor), true);
    await page.keyboard.press('Control+z');
    assert.ok(!(await value()).includes('新增'), 'undo crosses an explicit save without losing the browser history');
    await page.keyboard.press('Control+Shift+z');
    assert.ok((await value()).includes('第二段新增'));
    await page.keyboard.insertText('继续');
    assert.ok((await value()).includes('第二段新增继续'));
    await page.keyboard.press('Escape');
    assert.equal(await page.locator('[data-wb-prose-input]').count(), 0);
    assert.ok((await page.locator('[data-wb-prose]').innerText()).includes('第二段新增，'));
    assert.equal(await page.evaluate(() => document.querySelector('[data-wb-document]') === savedPlugin), true);

    // Typing while an asynchronous save is in flight must not be overwritten.
    await load('blocks');
    await clickText(page.locator('[data-wb-prose] p').nth(1), 3);
    await page.keyboard.insertText('新增');
    await page.keyboard.press('Control+s');
    const inflight = (await events()).commits[0];
    await page.keyboard.insertText('稍后输入');
    await page.evaluate(patch => wbApplyProseCommit(patch), {
      idx: inflight[0], value: inflight[1], html: savedHTML,
      source: Buffer.from(inflight[1]).toString('base64'), anchor: JSON.parse(inflight[2])
    });
    assert.ok((await value()).includes('第二段新增稍后输入'));
    assert.ok((await events()).drafts.at(-1)[1].includes('稍后输入'));

    await page.keyboard.press('Control+s');
    assert.equal((await events()).commits.length, 2);
    const secondSave = (await events()).commits[1];
    await page.keyboard.press('Control+z');
    await page.keyboard.press('Control+z');
    await page.keyboard.press('Control+s');
    assert.equal(await page.locator('[data-wb-prose-input]').count(), 1,
      'undoing while a save is in flight must not dismiss the editor');
    await page.evaluate(patch => wbApplyProseCommit(patch), {
      idx: secondSave[0], value: secondSave[1], html: savedHTML,
      source: Buffer.from(secondSave[1]).toString('base64'), anchor: JSON.parse(secondSave[2])
    });
    assert.equal((await events()).commits.length, 3, 'a newer save request is queued until the previous save completes');
    assert.equal((await events()).commits[2][1], blockRaw);

    await load('prosePlugin');
    await page.evaluate(() => { window.neighbourPlugin = document.querySelector('[data-wb-plugin-source]'); });
    await clickText(page.locator('[data-wb-prose] p').first(), 2);
    await page.keyboard.insertText('新增');
    await page.keyboard.press('Control+s');
    const withPlugin = (await events()).commits[0];
    await page.evaluate(patch => {
      const template = document.createElement('template');
      template.innerHTML = __wbEditBackup[patch.idx];
      const rendered = template.content.firstElementChild;
      rendered.querySelector('p').textContent = patch.value;
      rendered.dataset.wbProseSource = patch.source;
      patch.html = rendered.outerHTML;
      if (!wbApplyProseCommit(patch)) throw new Error('prose/plugin patch rejected');
    }, {idx: withPlugin[0], value: withPlugin[1], source: Buffer.from(withPlugin[1]).toString('base64')});
    assert.equal(await page.evaluate(() => neighbourPlugin === document.querySelector('[data-wb-plugin-source]')), true,
      'saving prose must retain the actual plugin node and its runtime state');
    await page.keyboard.insertText('继续');
    await clickText(page.locator('[data-wb-prose] p').last(), 1);
    await page.waitForFunction(() => proseEvents.commits.length === 2);
    const localHandoff = (await events()).commits[1];
    await page.evaluate(patch => {
      const template = document.createElement('template');
      template.innerHTML = __wbEditBackup[patch.idx];
      const rendered = template.content.firstElementChild;
      rendered.querySelector('p').textContent = patch.value;
      rendered.dataset.wbProseSource = patch.source;
      patch.html = rendered.outerHTML;
      if (!wbApplyProseCommit(patch)) throw new Error('local focus handoff rejected');
    }, {idx: localHandoff[0], value: localHandoff[1], source: Buffer.from(localHandoff[1]).toString('base64')});
    await page.keyboard.insertText('新');
    assert.equal(await value(), '尾新文', 'one click across a plugin resumes the clicked caret after a local save');
    assert.equal(await page.evaluate(() => neighbourPlugin === document.querySelector('[data-wb-plugin-source]')), true);

    // Blur replaces only this prose island, keeping neighbouring plugin nodes.
    await load('rich');
    await clickText(page.locator('[data-wb-prose] strong'), 1);
    await page.keyboard.insertText('新');
    await page.locator('#outside').click();
    await page.waitForFunction(() => proseEvents.commits.length === 1);
    const blurred = (await events()).commits[0];
    await page.evaluate(patch => {
      const el = document.querySelector('[data-wb-prose]');
      const template = document.createElement('template');
      template.innerHTML = __wbEditBackup[patch.idx];
      const rendered = template.content.firstElementChild;
      rendered.querySelector('strong').textContent = '粗新体';
      rendered.dataset.wbProseSource = patch.source;
      patch.html = rendered.outerHTML;
      window.documentBeforeSave = document.querySelector('[data-wb-document]');
      if (!wbApplyProseCommit(patch)) throw new Error('blur patch rejected');
    }, {idx: blurred[0], value: blurred[1], source: Buffer.from(blurred[1]).toString('base64')});
    assert.equal(await page.locator('[data-wb-prose-input]').count(), 0);
    assert.equal(await page.locator('[data-wb-prose] strong').innerText(), '粗新体');
    assert.equal(await page.evaluate(() => document.querySelector('[data-wb-document]') === documentBeforeSave), true);

    await load('heading');
    const headingRect = await page.locator('h1').boundingBox();
    await clickText(page.locator('h1'), 2);
    assert.deepEqual(await page.locator('h1').boundingBox(), headingRect);
    await page.keyboard.insertText('New');
    assert.equal(await value(), '# TiNewtle');
    assert.equal(await page.locator('textarea, .wb-edit-hint, .wb-edit-preview').count(), 0);

    await load('plugins');
    await page.locator('[data-wb-prose-gap]').first().click();
    await page.locator('[data-wb-prose-input]').fill('前方正文');
    await page.locator('[data-wb-prose-gap]').nth(1).click();
    await page.waitForFunction(() => proseEvents.commits.length === 1);
    const handoff = JSON.parse((await events()).commits[0][2]).proseFocus;
    assert.ok(handoff && handoff.gap, 'one click across a plugin carries its caret through the host save');
    await load('plugins');  // Simulate the host reloading the saved document.
    await page.evaluate(target => wbResumeProseEdit(target), handoff);
    assert.equal(await page.locator('[data-wb-prose-gap]').nth(1).evaluate(el => document.activeElement === el), true);

    await load('empty');
    await page.locator('[data-wb-prose-gap]').click();
    await page.locator('[data-wb-prose-input]').evaluate(el => {
      const clipboard = new DataTransfer();
      clipboard.setData('text/plain', '纯文本\n第二行');
      clipboard.setData('text/html', '<b>不应导入富文本样式</b>');
      el.dispatchEvent(new ClipboardEvent('paste', { bubbles: true, cancelable: true, clipboardData: clipboard }));
    });
    assert.equal(await value(), '纯文本\n第二行');
    assert.equal(await page.locator('[data-wb-prose-input] b').count(), 0);

    await load('crlf');
    const crlfRaw = Buffer.from(await page.locator('[data-wb-prose]').getAttribute('data-wb-prose-source'), 'base64').toString('utf8');
    await clickText(page.locator('[data-wb-prose] p').first(), 1);
    await page.keyboard.insertText('新');
    assert.equal(await value(), crlfRaw.replace('首行', '首新行'));

    await load('html');
    const htmlRaw = Buffer.from(await page.locator('[data-wb-prose]').getAttribute('data-wb-prose-source'), 'base64').toString('utf8');
    const htmlBefore = await page.locator('[data-wb-prose]').innerHTML();
    await clickText(page.locator('[data-wb-prose] span'), 1);
    assert.equal(await page.locator('[data-wb-prose]').innerHTML(), htmlBefore);
    await page.keyboard.insertText('新');
    assert.equal(await value(), htmlRaw.replace('自定义', '自新定义'), 'inline HTML retains its tags and attributes during rendered editing');
    assert.equal(await page.locator('textarea, .wb-edit-hint, .wb-edit-preview').count(), 0);

    await load('htmlBlock');
    await clickText(page.locator('section p'), 5);
    await page.keyboard.insertText('新');
    assert.ok((await value()).includes('<section title="保留">'));
    assert.ok((await value()).includes('HTML 新正文'));
    assert.equal(await page.locator('[data-wb-prose-plain]').count(), 0);

    await load('htmlMultiple');
    await clickText(page.locator('[data-wb-prose] > div').last(), 2);
    await page.keyboard.insertText('新');
    assert.ok((await value()).includes('<div title="二">第二新段</div>'));
    assert.equal(await page.locator('[data-wb-prose-plain]').count(), 0);

    await load('definitions');
    await clickText(page.locator('dd'), 2);
    await page.keyboard.insertText('新');
    assert.ok((await value()).includes(': 定义新正文'));
    assert.equal(await page.locator('[data-wb-prose-plain]').count(), 0);

    await load('definitionMultiple');
    await clickText(page.locator('dd').last(), 2);
    await page.keyboard.insertText('新');
    assert.ok((await value()).includes(': 第二新个定义'));
    assert.ok((await value()).endsWith('尾段'));
    assert.equal(await page.locator('[data-wb-prose-plain]').count(), 0);

    await load('heading');
    await clickText(page.locator('h1'), 2);
    await page.keyboard.press('Enter');
    await page.keyboard.insertText('新');
    assert.equal(await value(), '# Ti\n\n新tle', 'Enter splits a heading into normal body text at the caret');
    assert.equal(await page.locator('.wb-prose-heading-body').evaluate(el => getComputedStyle(el).fontSize), '14px');
    assert.equal(await page.locator('h1').evaluate(el => getComputedStyle(el).borderBottomWidth), '0px',
      'the heading underline must not move beneath its new body paragraph');
    await page.keyboard.press('Control+s');
    await page.evaluate(patch => wbApplyProseCommit(patch), fixtures._prosePatches.headingSplit);
    await page.keyboard.insertText('继续');
    assert.equal(await value(), '# Ti\n\n新继续tle');
    await page.keyboard.press('Control+z');
    assert.equal(await value(), '# Ti\n\n新tle');

    await load('blocks');
    await clickText(page.locator('[data-wb-prose] p').first(), 0);
    // No preceding heading in this fixture; the caret stays in the document.
    await page.keyboard.press('ArrowLeft');
    assert.equal(await page.locator('[data-wb-prose-input]').count(), 1);
    await load('prose');
    await clickText(page.locator('[data-wb-prose] p'), 0);
    await page.keyboard.press('ArrowLeft');
    assert.equal(await page.locator('h1').evaluate(el => el === document.activeElement), true,
      'arrow navigation skips empty insertion gaps between a heading and prose');
    await page.keyboard.press('ArrowRight');
    await page.keyboard.press('Control+Home');
    assert.equal(await page.locator('h1').evaluate(el => el === document.activeElement), true);
    await page.keyboard.press('Control+End');
    assert.equal(await page.locator('[data-wb-prose]').evaluate(el => el === document.activeElement), true);
    await page.keyboard.press('Control+Home');
    await page.keyboard.press('End');
    await page.keyboard.press('ArrowRight');
    await page.keyboard.insertText('新');
    assert.ok((await value()).startsWith('新原来的'));

    await load('empty');
    await page.locator('[data-wb-prose-gap]').click();
    await page.keyboard.type('## ');
    await page.keyboard.insertText('新标题');
    assert.equal(await page.locator('[data-wb-prose-input] h2').count(), 1);
    assert.equal(await value(), '## 新标题');

    await load('empty');
    await page.locator('[data-wb-prose-gap]').click();
    await page.keyboard.type('**bold**');
    assert.equal(await page.locator('[data-wb-prose-input] strong').innerText(), 'bold');
    await page.keyboard.insertText('普通');
    assert.equal(await value(), '**bold**普通', 'typing after the closing marker exits inline formatting');

    await load('table');
    await clickText(page.locator('td').first(), 1);
    await page.keyboard.press('Tab');
    await page.keyboard.insertText('新');
    assert.equal(await page.locator('td').nth(1).innerText(), '新二');
    await page.keyboard.press('Tab');
    assert.equal(await page.locator('tbody tr').count(), 2, 'Tab in the last table cell creates an editable row');
    await page.keyboard.insertText('新增行');
    assert.ok((await value()).includes('新增行'));
    await page.keyboard.press('Control+z');
    await page.keyboard.press('Control+z');
    assert.equal(await page.locator('tbody tr').count(), 1, 'inserting a table row remains undoable');

    await load('heading');
    await page.locator('[data-wb-prose-gap]').click();
    await page.locator('[data-wb-prose-input]').fill('新增 **正文**\n第二行');
    await page.keyboard.press('Control+s');
    await page.evaluate(patch => {
      window.newTextNode = document.querySelector('[data-wb-prose-input]');
      if (!wbApplyProseCommit(patch)) throw new Error('new text patch rejected');
    }, fixtures._prosePatches.newText);
    assert.equal(await page.evaluate(() => newTextNode === document.querySelector('[data-wb-prose-input]')), true);
    assert.equal(await page.locator('[data-wb-prose-gap]').count(), 2);
    await page.keyboard.insertText('继续');
    assert.ok((await value()).endsWith('第二行继续'));
    await page.keyboard.press('Escape');
    assert.equal(await page.locator('[data-wb-prose] strong').innerText(), '正文');
    assert.equal(await page.locator('[data-wb-prose-gap]').count(), 2, 'cancelling after a save retains the surrounding insertion islands');

    await load('longText');
    await clickText(page.locator('[data-wb-prose] p').nth(1000), 2);
    await page.evaluate(() => {
      window.outerReads = 0;
      window.outerDescriptor = Object.getOwnPropertyDescriptor(Element.prototype, 'outerHTML');
      Object.defineProperty(Element.prototype, 'outerHTML', {...outerDescriptor,
        get() { outerReads++; return outerDescriptor.get.call(this); }});
    });
    await page.keyboard.insertText('新');
    assert.ok((await value()).includes('第1新000段'), 'large documents still edit at the clicked position');
    const outerReads = await page.evaluate(() => {
      Object.defineProperty(Element.prototype, 'outerHTML', outerDescriptor); return window.outerReads;
    });
    assert.ok(outerReads < 20, 'each input serializes the changed paragraph rather than all 2000 paragraphs: ' + outerReads);

    await load('taskText');
    await page.evaluate(() => {
      window.taskContainer = document.querySelector('[data-wb-plugin-source]');
      window.taskCommand = document.querySelector('.exec-btn');
    });
    await clickText(page.locator('.task-item-body [data-wb-prose] strong').last(), 2);
    await page.keyboard.insertText('X');
    assert.equal(await value(), 'Body **boXld**.');
    await page.keyboard.press('Control+s');
    await page.evaluate(patch => {
      if (!wbApplyProseCommit(patch)) throw new Error('task text patch rejected');
    }, fixtures._prosePatches.taskText);
    assert.equal(await page.evaluate(() => taskContainer === document.querySelector('[data-wb-plugin-source]')), true);
    assert.equal(await page.evaluate(() => taskCommand === document.querySelector('.exec-btn')), true);
    assert.equal(await page.locator('.task-item-body [data-wb-prose] strong').first().innerText(), 'bold');
    const containerSource = Buffer.from(await page.locator('[data-wb-plugin-source]').first().getAttribute('data-wb-plugin-source'), 'base64').toString('utf8');
    assert.equal(containerSource.match(/boXld/g).length, 1, 'editing the second task updates the correct parent snapshot');

    await load('code');
    await page.locator('pre[data-wb-edit]').dblclick();
    assert.equal(await page.locator('textarea.wb-edit-area').count(), 1, 'code/plugin source editing retains its existing controls');
    assert.equal(await page.locator('.wb-edit-hint, .wb-edit-preview').count(), 2);
    assert.equal(await page.locator('[data-wb-prose-input]').count(), 0);

    await page.locator('textarea.wb-edit-area').fill('```text\nnative save\n```');
    assert.equal(await page.evaluate(() => wbSaveCurrentEdit()),true,'native Qt Ctrl+S forwards to the source editor');
    assert.equal((await events()).commits[0][1],'```text\nnative save\n```');

    async function pasteInto(selector, {image = true, text = '', html = ''} = {}) {
      return page.evaluate(({selector, image, text, html}) => {
        const el = document.querySelector(selector);
        const data = new DataTransfer();
        if (image) data.items.add(new File([new Uint8Array([137, 80, 78, 71])], 'image.png', {type: 'image/png'}));
        if (text) data.setData('text/plain', text);
        if (html) data.setData('text/html', html);
        const event = new ClipboardEvent('paste', {bubbles: true, cancelable: true, clipboardData: data});
        el.dispatchEvent(event);
        return event.defaultPrevented;
      }, {selector, image, text, html});
    }
    const tableMd = '| 项目 | 数量 |\n| :--- | ---: |\n| **一** | 2 |';
    await load('empty');
    await page.locator('[data-wb-prose-gap]').click();
    await pasteInto('[data-wb-prose-input]', {image: false, text: tableMd.replaceAll('\n', '\r\n')});
    assert.equal(await page.locator('table tbody td strong').count(), 1, 'table renders without a mode switch');
    assert.equal(await value(), tableMd);
    await page.keyboard.press('Control+z');
    assert.equal(await value(), '');
    await page.keyboard.press('Control+y');
    await clickText(page.locator('td').last(), 1);
    await page.keyboard.insertText('0');
    await page.keyboard.press('Control+s');
    assert.equal((await events()).commits[0][1], tableMd.replace('2', '20'));

    for (const name of ['empty', 'heading']) {
      await load(name);
      if (name === 'empty') {
        await page.locator('[data-wb-prose-gap]').click();
        await page.keyboard.insertText('前文');
      } else {
        await clickText(page.locator('h1'), 5);
      }
      await page.keyboard.press('Enter');
      await pasteInto('[data-wb-prose-input]', {image: false, text: tableMd});
      assert.equal(await page.locator('table').count(), 1);
      assert.equal(await value(), (name === 'empty' ? '前文' : '# Title') + '\n\n' + tableMd,
        'a table inside the new paragraph must save as a table');
    }

    await load('blocks');
    await clickText(page.locator('p').first(), 1);
    await pasteInto('[data-wb-prose-input]', {text: '项目\t数量\r\nA|B\t2\r\n'});
    assert.equal(await page.locator('tbody td').first().innerText(), 'A|B');
    assert.equal(await value(), '第\n\n| 项目 | 数量 |\n| --- | --- |\n| A\\|B | 2 |\n\n一段 **保留**。\n\n第二段，点击这里输入。\n\n第三段 `保留`。');

    await load('empty');
    await page.locator('[data-wb-prose-gap]').click();
    await pasteInto('[data-wb-prose-input]', {text: '甲 乙', html:
      '<table onclick="bad()"><tr><td>甲</td><td>乙</td></tr><tr><td>上<br>下</td><td>2<img src="bad" onerror="bad()"></td></tr></table>'});
    assert.equal(await page.locator('table').count(), 1);
    assert.equal(await page.locator('table img, table[onclick]').count(), 0);
    assert.equal(await value(), '| 甲 | 乙 |\n| --- | --- |\n| 上<br>下 | 2 |');
    assert.deepEqual((await events()).imagePastes, [], 'spreadsheet cells take precedence over a clipboard bitmap');

    await load('empty');
    await page.locator('[data-wb-prose-gap]').click();
    const mixed = '说明\n\n' + tableMd + '\n\n[ref]: https://example.test';
    await pasteInto('[data-wb-prose-input]', {image: false, text: mixed});
    assert.equal(await value(), mixed, 'preserve surrounding text and invisible Markdown definitions');

    // Image paste / drop follow Typora: the page only reports the insertion point;
    // the host saves the file and calls wbInsertImages to put the image back.
    const shot = {md: '![shot](doc.assets/shot.png)', html: '<img src="doc.assets/shot.png" alt="shot" draggable="false">'};
    const other = {md: '![other](doc.assets/other.png)', html: '<img src="doc.assets/other.png" alt="other" draggable="false">'};
    const pasteCount = async () => (await events()).imagePastes.length;

    await load('prose');
    await clickText(page.locator('[data-wb-prose] p').last(), 1);
    await caretAtText('的');                                       // 光标落在「原」和「的」之间
    assert.equal(await pasteInto('[data-wb-prose-input]'), true, 'an image paste is handed to the host');
    let [idx, bookmark] = (await events()).imagePastes[0];
    assert.equal(JSON.parse(bookmark).mode, 'prose');
    // 4 = 渲染器留在段落前的空白文本节点「\n\n」+ 「原」：和 wbProseSelectOffset 同一套数法（只数文本节点）
    assert.equal(JSON.parse(bookmark).offset, 4, 'the caret offset is recorded for the async host round trip');
    assert.equal(JSON.parse(bookmark).atStart, false);
    assert.equal(await page.evaluate(([idx, bookmark, items]) => wbInsertImages(idx, bookmark, JSON.stringify(items)), [idx, bookmark, [shot]]), true);
    assert.equal(await value(), '原来 ![shot](doc.assets/shot.png)的 **正文**', 'the image lands at the caret, spaced from the text before it');
    assert.equal(await page.locator('[data-wb-prose-input] img').getAttribute('src'), 'doc.assets/shot.png');
    assert.equal(await page.locator('[data-wb-prose-input] img').getAttribute('draggable'), 'false');
    // 文字本身走原有的文本粘贴（它自己也会 preventDefault），只看有没有报给宿主
    await pasteInto('[data-wb-prose-input]', {image: false, text: '见下图'});
    assert.equal(await pasteCount(), 1, 'plain text keeps the ordinary text paste');
    // Typora 把文字排在最后（HTML → 文件 → 位图 → 纯文字）：剪贴板同时带着字和截图，插的是图
    await pasteInto('[data-wb-prose-input]', {text: '截图工具顺带放进来的说明'});
    assert.equal(await pasteCount(), 2, 'a screenshot wins over text that rides along');
    // 图文混排的网页内容不接管：只把图挑出来会丢掉文字
    await pasteInto('[data-wb-prose-input]', {image: false, html: '<p>见下图</p><img src="https://example.test/a.png">'});
    assert.equal(await pasteCount(), 2, 'rich HTML keeps the ordinary text paste');

    await load('rich');
    await page.locator('[data-wb-prose] code').click();
    assert.equal(await page.locator('[data-wb-prose-input]').count(), 1, 'the caret can sit inside inline code');
    await pasteInto('[data-wb-prose-input]');
    assert.equal(await pasteCount(), 0, 'code keeps the plain-text paste (Typora rule)');

    await load('prosePlugin');
    const commitsBefore = (await events()).commits.length;
    assert.equal(await pasteInto('#content-container'), true, 'pasting with nothing open goes to the tail insertion island');
    [idx, bookmark] = (await events()).imagePastes.at(-1);
    const gapBookmark = JSON.parse(bookmark);
    assert.equal(gapBookmark.open, true);
    assert.equal(await page.locator('[data-wb-edit="' + idx + '"]').getAttribute('data-wb-prose-gap'), '');
    assert.equal(await page.evaluate(([idx, bookmark, items]) => wbInsertImages(idx, bookmark, JSON.stringify(items)), [idx, bookmark, [shot, other]]), true);
    await page.waitForFunction(n => proseEvents.commits.length > n, commitsBefore);   // 插完直接保存
    const tailCommits = (await events()).commits.slice(commitsBefore);
    assert.equal(tailCommits.length, 1, 'an image pasted with nothing open saves at once');
    assert.equal(tailCommits[0][1], '![shot](doc.assets/shot.png)\n\n![other](doc.assets/other.png)', 'several images take one paragraph each');

    await load('taskText');
    await page.locator('[data-wb-plugin-source]').first().dblclick({position: {x: 12, y: 12}});
    await page.locator('textarea.wb-edit-area').waitFor();
    // 假 bridge 打开的源码框里是一段占位围栏；换成真的任务清单围栏（真宿主注入的就是它）
    await page.locator('textarea.wb-edit-area').evaluate(el => { el.value = '```tasklist { name: "清单" }\n- [] First\nBody\n```'; el.setSelectionRange(el.value.length - 4, el.value.length - 4); });  // 光标在任务正文末尾（闭合围栏之前）
    const beforeSource = await pasteCount();
    assert.equal(await pasteInto('textarea.wb-edit-area'), true, 'a Markdown container source editor accepts images');
    [idx, bookmark] = (await events()).imagePastes.at(-1);
    assert.equal(JSON.parse(bookmark).mode, 'source');
    assert.equal(await page.evaluate(([idx, bookmark, items]) => wbInsertImages(idx, bookmark, JSON.stringify(items)), [idx, bookmark, [shot]]), true);
    assert.equal(await page.locator('textarea.wb-edit-area').evaluate((el, md) => el.value.endsWith(md + '\n```'), shot.md), true,
      'the Markdown image text goes in at the caret, inside the fence');
    assert.equal(await page.evaluate(() => wbSaveCurrentEdit()), true);
    assert.ok((await events()).commits.at(-1)[1].includes(shot.md), 'the Markdown image text is committed with the fence');
    assert.equal(await pasteInto('textarea.wb-edit-area', {image: false, text: '说明'}), false, 'plain text in a source editor is left to the textarea');
    assert.equal(await pasteCount(), beforeSource + 1);

    await load('code');
    await page.locator('pre[data-wb-edit]').dblclick();
    await page.locator('textarea.wb-edit-area').waitFor();
    assert.equal(await pasteInto('textarea.wb-edit-area'), false, 'command and plain code fences keep the plain-text paste');
    assert.equal(await pasteCount(), 0);

    await load('prose');
    await clickText(page.locator('[data-wb-prose] p').last(), 1);
    assert.equal(await pasteInto('[data-wb-prose-input]', {image: false, html: '<img src="https://example.test/a.png">'}), true,
      'an image copied from a web page (HTML only) is handed to the host');
    const beforeDrop = await pasteCount();
    await pasteInto('[data-wb-prose-input]', {image: false});
    assert.equal(await pasteCount(), beforeDrop, 'an empty clipboard is left alone');
    await page.locator('[data-wb-prose-input]').evaluate(el => {
      const data = new DataTransfer();
      data.items.add(new File([new Uint8Array([137, 80, 78, 71])], 'drop.png', {type: 'image/png'}));
      el.dispatchEvent(new DragEvent('drop', {bubbles: true, cancelable: true, dataTransfer: data}));
    });
    await page.waitForFunction(n => proseEvents.imagePastes.length > n, beforeDrop);
    const [dropIdx, dropBookmark, files] = (await events()).imagePastes.at(-1);
    assert.equal(JSON.parse(dropBookmark).mode, 'prose');
    const dropped = JSON.parse(files);
    assert.equal(dropped.length, 1);
    assert.equal(dropped[0].name, 'drop.png');
    assert.match(dropped[0].data, /^data:image\/png;base64,/);

    // 没在编辑时拖到某一段上：记下的是鼠标位置，等宿主回来再打开那一块、插在落点并直接保存
    async function dropOn(locator) {
      return locator.evaluate(el => {
        const rect = el.getBoundingClientRect();
        const data = new DataTransfer();
        data.items.add(new File([new Uint8Array([137, 80, 78, 71])], 'drop.png', {type: 'image/png'}));
        const event = new DragEvent('drop', {bubbles: true, cancelable: true, dataTransfer: data,
                                             clientX: rect.left + 1, clientY: rect.top + rect.height / 2});
        el.dispatchEvent(event);
        return event.defaultPrevented;
      });
    }
    const droppedItem = {md: '![drop](drop.png)', html: '<img src="drop.png" alt="drop" draggable="false">'};
    async function insertLast() {
      const [i, b] = (await events()).imagePastes.at(-1);
      return page.evaluate(([i, b, items]) => wbInsertImages(i, b, JSON.stringify(items)), [i, b, [droppedItem]]);
    }
    await load('prosePlugin');                                     // 两个正文块：代码块前后的「正文」和「尾文」
    let dropBase = await pasteCount();
    assert.equal(await dropOn(page.locator('[data-wb-prose] p').nth(1)), true, 'a drop on a paragraph is taken over');
    await page.waitForFunction(count => proseEvents.imagePastes.length > count, dropBase);
    assert.equal(JSON.parse((await events()).imagePastes.at(-1)[1]).offset, null, 'the drop point is kept as a screen position, not a text offset that may go stale');
    assert.equal(await page.locator('[data-wb-prose-input]').count(), 0, 'nothing opens before the host answers');
    let dropCommits = (await events()).commits.length;
    assert.equal(await insertLast(), true);
    await page.waitForFunction(count => proseEvents.commits.length > count, dropCommits);
    assert.ok((await events()).commits.at(-1)[1].includes('![drop](drop.png)尾文'), 'the image lands where the file was dropped and saves at once');

    // 另一段还在编辑时拖到这一段上：先让那一块收起，再插到落点
    await load('prosePlugin');
    await clickText(page.locator('[data-wb-prose] p').first(), 1);
    assert.equal(await page.locator('[data-wb-prose-input]').count(), 1);
    dropBase = await pasteCount();
    const openCancels = (await events()).cancels.length;
    assert.equal(await dropOn(page.locator('[data-wb-prose] p').nth(1)), true, 'a drop while another paragraph is open is taken over');
    await page.waitForFunction(count => proseEvents.imagePastes.length > count, dropBase);
    dropCommits = (await events()).commits.length;
    assert.equal(await insertLast(), true);
    await page.waitForFunction(count => proseEvents.commits.length > count, dropCommits);
    assert.equal((await events()).cancels.length, openCancels + 1, 'the open paragraph (unchanged) is closed first');
    assert.ok(await page.locator('[data-wb-prose-input]').evaluate(el => wbEditValue(el).includes('![drop](drop.png)尾文')),
      'the image goes to the paragraph it was dropped on (the block only waits here for the fake host to save)');

    await load('readonly');
    assert.equal(await pasteInto('#content-container'), false, 'read-only previews never take over a paste');
    await page.locator('p').click();
    assert.equal(await page.locator('[data-wb-prose-input]').count(), 0);
    assert.equal(await page.locator('[data-wb-prose-gap]').count(), 0);
    assert.equal(await page.evaluate(() => wbSaveCurrentEdit()),false,'read-only pages retain host save behavior');
    const opaque = await browser.newPage();
    opaque.on('pageerror', error => errors.push(error.message));
    await opaque.setContent(fixtures.heading);
    assert.equal(await opaque.evaluate(() => window.isSecureContext), false);
    await opaque.locator('[data-wb-prose-gap]').click();
    await opaque.locator('[data-wb-prose-input]').fill('本地预览输入');
    await opaque.locator('[data-wb-prose-input]').click({button:'right'});
    assert.equal(await opaque.evaluate(() => proseEvents.contexts.length), 1,
      'setHtml/about:blank previews must offer plugin insertion without secure-origin browser APIs');
    await opaque.close();
    assert.deepEqual(errors, []);
    console.log('PASS: native details toggles/view state, selection/clipboard/context menus, forward/backward cross-block selection, headings/paragraphs/lists/quotes/tables/HTML/task prose, local saves, Markdown input rules, navigation, undo, IME, 2000-paragraph input and stable plugin DOM');
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
