import { build } from 'vite';
import { readFile, writeFile } from 'node:fs/promises';
import { libavoidWasmAsset } from './wasm_asset.mjs';

await build();
// Local QWebEngine pages must not depend on HTTP/CORS handling for ES modules.
const index = new URL('../flowchart_assets/index.html', import.meta.url);
const html = await readFile(index, 'utf8');
await writeFile(index, html.replace('type="module" crossorigin', 'defer').replaceAll('rel="stylesheet" crossorigin', 'rel="stylesheet"'));

// The work-page renderer shares the exact routing engine and measured outlines.
await build({configFile:false,plugins:[libavoidWasmAsset()],build:{target:'chrome100',
  outDir:'../markdown_assets',emptyOutDir:false,
  rollupOptions:{input:'src/work_page_routing.js',output:{format:'iife',name:'WorkNodeFlowRouting',
    entryFileNames:'flow_routing.js',assetFileNames:'flow-routing.[ext]'}}}});

// Keep dependency notices next to the shipped offline bundle.
const lock = JSON.parse(await readFile(new URL('./package-lock.json', import.meta.url),'utf8'));
const reactLicense = await readFile(new URL('./node_modules/react/LICENSE',import.meta.url),'utf8');
const notices = ['FlowGram.AI (MIT)\n' + reactLicense.replace(
  'Copyright (c) Facebook, Inc. and its affiliates.',
  'Copyright (c) 2025 Bytedance Ltd. and/or its affiliates')];
for (const [location, record] of Object.entries(lock.packages)) {
  if (!location || record.dev || location.includes('@flowgram.ai/')) continue;
  let pkg;
  try {pkg = JSON.parse(await readFile(new URL('./'+location+'/package.json',import.meta.url),'utf8'));} catch {continue;}
  let license = '';
  for (const filename of ['LICENSE','LICENSE.md','LICENSE.txt','license','LICENCE']) {
    try {license = await readFile(new URL('./'+location+'/'+filename,import.meta.url),'utf8');break;} catch { /* Try the package's next conventional license filename. */ }
  }
  notices.push(pkg.name + '@' + pkg.version + '\n' + (license || 'License: ' + (pkg.license || record.license || 'See package source')));
}
await writeFile(new URL('../flowchart_assets/third-party.licenses',import.meta.url),notices.join('\n\n--------------------\n\n'));
const avoidPackage=JSON.parse(await readFile(new URL('./node_modules/libavoid-js/package.json',import.meta.url),'utf8'));
const avoidLicense=await readFile(new URL('./node_modules/libavoid-js/LICENSE',import.meta.url),'utf8');
const jointPackage=JSON.parse(await readFile(new URL('./node_modules/@joint/core/package.json',import.meta.url),'utf8'));
const jointLicense=await readFile(new URL('./node_modules/@joint/core/LICENSE',import.meta.url),'utf8');
const layoutNotices=notices.filter(notice=>/^@dagrejs\/(dagre|graphlib)@/.test(notice));
await writeFile(new URL('../markdown_assets/flow-routing.licenses',import.meta.url),
  `libavoid-js@${avoidPackage.version}\nhttps://github.com/Aksem/libavoid-js\n`+
  'Original libavoid: https://github.com/mjwybrow/adaptagrams/tree/master/cola/libavoid\n'+
  'Engine and bindings are unmodified. Pinned npm sources and reproducible adapter build: ui/flowchart_editor_web/package-lock.json, npm ci && npm run build.\n\n'+avoidLicense+
  `\n\n--------------------\n\n@joint/core@${jointPackage.version}\nhttps://github.com/clientIO/joint\n`+
  'Unmodified straight connector (obstacle detours) and geometry modules.\n\n'+jointLicense+
  '\n\n--------------------\n\nhttps://github.com/dagrejs/dagre\nUnmodified Dagre balanced layout engine.\n\n'+layoutNotices.join('\n\n--------------------\n\n'));
