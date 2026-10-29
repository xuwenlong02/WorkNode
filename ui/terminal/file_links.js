/* File links are navigation requests; terminal text is never executed. */
(function(root) {
    'use strict';
    const extensions = /\.(?:pyi?|dart|ets|[cm]?jsx?|tsx?|json5?|md|markdown|txt|log|ya?ml|toml|xml|html?|s?css|less|vue|svelte|rs|go|java|kts?|[ch](?:pp|xx)?|cc|mm?|swift|sh|bash|zsh|ps(?:1|m1)|bat|cmd|sql|gradle|properties|ini|conf|cfg|lock|cmake|ipynb|rb|php|cs|fsx?|exs?|erl|hrl|lua|r|pl|proto|svg)$/i;
    const special = /^(?:Dockerfile|Makefile|CMakeLists\.txt|README|LICENSE|\.gitignore|\.env)$/i;

    function isFileReference(value) {
        let path = value.replace(/^File\s+(["'])(.*?)\1,\s*line\s+\d+$/, '$2');
        path = path.replace(/(?::\d+(?::\d+)?|\(\d+(?:,\d+)?\)|#L\d+(?:C\d+)?(?:-L?\d+)?)$/, '');
        path = path.replace(/^(["'`])(.*)\1$/, '$2');
        if (/^[a-z][a-z0-9+.-]*:\/\//i.test(path)) return /^file:\/\//i.test(path);
        return /[\\/]/.test(path) || extensions.test(path) || special.test(path);
    }

    function findFileLinks(text) {
        const matches = [];
        const urls = Array.from(text.matchAll(/[a-z][a-z0-9+.-]*:\/\/[^\s<>"'`]+/gi));
        const patterns = [
            /File\s+(["'])[^"'\r\n]+\1,\s*line\s+\d+/g,
            /(["'`])[^"'`\r\n]+\1(?::\d+(?::\d+)?|\(\d+(?:,\d+)?\)|#L\d+(?:C\d+)?(?:-L?\d+)?)?/g,
            /[^\s<>"'`]+/g
        ];
        for (const pattern of patterns) {
            for (const match of text.matchAll(pattern)) {
                let value = match[0], start = match.index;
                while (/[.,;:!?，。；：！？]$/.test(value) ||
                       (value.endsWith(')') && value.split(')').length > value.split('(').length) ||
                       (value.endsWith(']') && value.split(']').length > value.split('[').length)) {
                    value = value.slice(0, -1);
                }
                while (value.length > 1 && ({'(': ')', '[': ']', '{': '}'})[value[0]] === value.at(-1)) {
                    value = value.slice(1, -1);
                    start++;
                }
                const end = start + value.length;
                if (!isFileReference(value) || matches.some(link => start < link.end && end > link.start)) continue;
                if (urls.some(url => !/^file:/i.test(url[0]) && start < url.index + url[0].length && end > url.index)) continue;
                matches.push({start, end, text: value});
            }
        }
        return matches.sort((left, right) => left.start - right.start);
    }

    function windowedText(terminal, row) {
        const buffer = terminal.buffer.active;
        let first = row, last = row;
        for (let count = 0; first > 0 && count < 16 && buffer.getLine(first).isWrapped; count++) first--;
        for (let count = 0; count < 16 && buffer.getLine(last + 1)?.isWrapped; count++) last++;
        if ((first > 0 && buffer.getLine(first).isWrapped) || buffer.getLine(last + 1)?.isWrapped) return null;
        let text = '';
        const positions = [];
        for (let index = first; index <= last; index++) {
            const line = buffer.getLine(index);
            if (!line) break;
            let length = line.length;
            if (index === last) {
                while (length && !line.getCell(length - 1).getChars() && line.getCell(length - 1).getWidth() !== 0) length--;
            }
            for (let column = 0; column < length; column++) {
                const cell = line.getCell(column), width = cell.getWidth();
                if (!width) continue;
                let value = cell.getChars();
                // A double-width character at the next wrapped row can leave
                // one padding cell. It is not a space inside the file name.
                if (!value && column === line.length - 1 && index < last &&
                        buffer.getLine(index + 1).getCell(0).getWidth() === 2) continue;
                value = value || ' ';
                const range = {start: {x: column + 1, y: index + 1}, end: {x: column + width, y: index + 1}};
                for (let unit = 0; unit < value.length; unit++) positions.push(range);
                text += value;
                if (text.length > 16384) return null;
            }
        }
        return {text, positions};
    }

    function registerFileLinks(terminal, activate) {
        return terminal.registerLinkProvider({
            provideLinks(row, callback) {
                const window = windowedText(terminal, row - 1);
                if (!window) return callback([]);
                const links = [];
                for (const found of findFileLinks(window.text)) {
                    const start = window.positions[found.start]?.start;
                    const end = window.positions[found.end - 1]?.end;
                    if (!start || !end || row < start.y || row > end.y) continue;
                    links.push({range: {start, end}, text: found.text, activate});
                }
                callback(links);
            }
        });
    }

    const api = {findFileLinks, registerFileLinks};
    if (typeof module !== 'undefined' && module.exports) module.exports = api;
    else root.WorkNodeFileLinks = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);
