import { copyFile, mkdir } from 'node:fs/promises';
import { build } from 'esbuild';

const root = new URL('../', import.meta.url);
const assets = new URL('../static/jassub/', import.meta.url);
await mkdir(assets, { recursive: true });

for (const name of ['worker.js', 'jassub-worker.js', 'jassub-worker.wasm', 'jassub-worker-modern.wasm']) {
  await copyFile(new URL(('../node_modules/@scrpr/jassub/' + (name === 'worker.js' ? 'dist/browser/' : 'dist/wasm/') + name), import.meta.url), new URL(name, assets));
}

await build({
  entryPoints: [new URL('../src/player-ass.js', import.meta.url).pathname],
  outfile: new URL('../static/player-ass.js', import.meta.url).pathname,
  bundle: true,
  format: 'esm',
  platform: 'browser',
  target: ['es2020'],
  minify: true,
});
console.log('JASSUB browser runtime built into telegram_bot/static/.');
