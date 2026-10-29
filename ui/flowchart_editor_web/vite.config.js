import { defineConfig } from 'vite';
import { libavoidWasmAsset } from './wasm_asset.mjs';

export default defineConfig({
  base: './',
  plugins:[libavoidWasmAsset()],
  build: {
    target: 'chrome100',
    cssCodeSplit: false,
    outDir: '../flowchart_assets',
    emptyOutDir: false,
    rollupOptions: { output: { format:'iife', entryFileNames: 'editor.js', assetFileNames: 'editor.[ext]' } },
  },
});
