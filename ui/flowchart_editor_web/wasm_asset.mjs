import { readFile } from 'node:fs/promises';

// Qt's file:/ and setHtml pages cannot fetch a neighbouring WASM file reliably.
// Use the upstream loader's public URL argument with a local data URL instead.
export function libavoidWasmAsset() {
  const id = '\0worknode-libavoid-wasm';
  return {name:'worknode-libavoid-wasm',
    resolveId(source) {if(source==='virtual:libavoid-wasm') return id;},
    async load(source) {
      if(source!==id) return;
      const bytes = await readFile(new URL('./node_modules/libavoid-js/dist/libavoid.wasm',import.meta.url));
      return 'export default '+JSON.stringify('data:application/wasm;base64,'+bytes.toString('base64'));
    }};
}
