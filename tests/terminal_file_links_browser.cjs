// Use the production xterm page and cell buffer, without starting a shell.
const assert = require('node:assert/strict');
const path = require('node:path');
const fs = require('node:fs');
const {pathToFileURL} = require('node:url');
const {findFileLinks} = require('../ui/terminal/file_links.js');
const {chromium} = require(process.argv[2]);

const cases = [
    ['error src/main.py:12:3: failure', ['src/main.py:12:3']],
    ['File "E:/My Project/main.py", line 7', ['File "E:/My Project/main.py", line 7']],
    [String.raw`E:\MyProject\main.py:12:3`, [String.raw`E:\MyProject\main.py:12:3`]],
    ['file:///E:/My%20Project/main.py#L20C3', ['file:///E:/My%20Project/main.py#L20C3']],
    ['main.cpp(18,4): error', ['main.cpp(18,4)']],
    ['See https://example.test/src/main.py and docs/readme.md.', ['docs/readme.md']],
    ['"E:/My Project/中文.py":4:2', ['"E:/My Project/中文.py":4:2']],
    [String.raw`\\server\share\file.dart:4`, [String.raw`\\server\share\file.dart:4`]],
    ['first.ts:2 second.py:3', ['first.ts:2', 'second.py:3']],
    ['profile.psm1:12', ['profile.psm1:12']],
    ['npm install && echo done', []],
    ['at (src/main.py:12:3)', ['src/main.py:12:3']],
    ['x'.repeat(16384), []],
];
for (const [text, expected] of cases) assert.deepEqual(findFileLinks(text).map(link => link.text), expected, text);

(async () => {
    const browser = await chromium.launch({executablePath: process.argv[3], headless: true});
    try {
        const page = await browser.newPage({viewport: {width: 1100, height: 650}});
        const errors = [];
        page.on('pageerror', error => errors.push(error.message));
        await page.addInitScript(() => {
            window.qt = {webChannelTransport: {}};
            window.terminalEvents = {links: [], directories: [], input: [], ready: false};
            window.QWebChannel = function(_, ready) {
                const signal = () => ({connect() {}});
                ready({objects: {bridge: {
                    writeData: signal(), renderData: signal(), clearTerminal: signal(),
                    terminalOptions: signal(), resetTerminal: signal(),
                    getOptions: callback => callback('{}'),
                    onReady: () => { terminalEvents.ready = true; },
                    onResize() {}, onRendered() {},
                    onData: value => terminalEvents.input.push(value),
                    onLinkActivated: value => terminalEvents.links.push(value),
                    onDirectoryChanged: value => terminalEvents.directories.push(value),
                }}});
            };
        });
        await page.goto(pathToFileURL(path.resolve(__dirname, '../ui/terminal/xterm.html')).href);
        await page.waitForFunction(() => terminalEvents.ready);

        async function write(text, columns = 90) {
            await page.mouse.move(1050, 630);
            await page.evaluate(async ({text, columns}) => {
                term.reset();
                term.resize(columns, 18);
                terminalEvents.links = [];
                await new Promise(resolve => term.write(text, resolve));
            }, {text, columns});
        }

        async function fileLink(text) {
            return page.evaluate(text => {
                const provider = WorkNodeFileLinks.registerFileLinks({
                    buffer: term.buffer, registerLinkProvider: value => value,
                }, () => {});
                let result;
                provider.provideLinks(1, links => {
                    result = links.find(link => link.text === text);
                });
                return result ? {range: result.range, text: result.text} : null;
            }, text);
        }

        async function clickCell(x, y) {
            const position = await page.evaluate(({x, y}) => {
                const rect = document.querySelector('.xterm-screen').getBoundingClientRect();
                return {x: rect.left + (x - .5) * rect.width / term.cols,
                        y: rect.top + (y - term.buffer.active.viewportY - .5) * rect.height / term.rows};
            }, {x, y});
            await page.mouse.move(position.x, position.y);
            await page.waitForTimeout(80);
            await page.mouse.click(position.x, position.y);
            return position;
        }

        const references = [
            {prefix: '', text: 'src/main.py:12:3'},
            {prefix: '提示🙂： ', text: 'src/中文/main.py:9:2'},
            {prefix: 'error ', text: '"E:/My Project/非常长的文件目录/another-directory/main.py":19:4', columns: 35},
        ];
        for (const fixture of references) {
            await write(fixture.prefix + fixture.text, fixture.columns);
            const link = await fileLink(fixture.text);
            assert.ok(link, fixture.text);
            if (fixture.columns) assert.ok(link.range.end.y > link.range.start.y, 'long file link crosses a physical row');
            const click = await clickCell(link.range.start.x, link.range.start.y);
            try {
                await page.waitForFunction(() => terminalEvents.links.length === 1, null, {timeout: 2000});
            } catch (error) {
                const output = path.resolve(__dirname, '../.worknode/ai_work/output-file-links');
                fs.mkdirSync(output, {recursive: true});
                await page.screenshot({path: path.join(output, 'terminal-click-failure.png')});
                const details = await page.evaluate(click => ({
                    events: terminalEvents, cols: term.cols, rows: term.rows,
                    screen: document.querySelector('.xterm-screen').getBoundingClientRect().toJSON(),
                    hovered: document.elementFromPoint(click.x, click.y)?.outerHTML.slice(0, 500),
                    pointer: document.querySelector('.xterm').className,
                }), click);
                throw new Error(JSON.stringify({fixture, link, click, details}), {cause: error});
            }
            assert.deepEqual(await page.evaluate(() => terminalEvents.links), [fixture.text]);
        }

        await write('\x1b]8;;file:///E:/project/main.py#L8C2\x07打开源码\x1b]8;;\x07');
        await clickCell(2, 1);
        await page.waitForFunction(() => terminalEvents.links.length === 1);
        assert.deepEqual(await page.evaluate(() => terminalEvents.links), ['file:///E:/project/main.py#L8C2']);

        await write('https://example.test/doc');
        await clickCell(3, 1);
        await page.waitForFunction(() => terminalEvents.links.length > 0, null, {timeout: 3000});
        assert.deepEqual(await page.evaluate(() => terminalEvents.links), ['https://example.test/doc']);

        await page.evaluate(async () => {
            await new Promise(resolve => term.write('\x1b]7;file:///E:/project/src\x07', resolve));
        });
        assert.deepEqual(await page.evaluate(() => terminalEvents.directories), ['file:///E:/project/src']);
        assert.deepEqual(errors, []);
        console.log('PASS: production xterm file clicks, spaces, Unicode/wide cells, wrapped paths, OSC 8 and OSC 7; no PTY spawned');
    } finally {
        await browser.close();
    }
})().catch(error => { console.error(error); process.exitCode = 1; });
