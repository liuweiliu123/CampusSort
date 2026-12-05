import { copyFileSync, mkdirSync } from 'node:fs';
import { resolve } from 'node:path';

const out = resolve('docs/vendor');
mkdirSync(out, { recursive: true });
const copy = (from, to) => copyFileSync(resolve('node_modules', from), resolve(out, to));
for (const file of ['ort.wasm.min.js', 'ort-wasm-simd-threaded.mjs', 'ort-wasm-simd-threaded.wasm']) {
  copy('onnxruntime-web/dist/' + file, file);
}
for (const [pkg, name, variant] of [
  ['@fontsource-variable', 'dm-sans', 'wght-normal'],
  ['@fontsource-variable', 'manrope', 'wght-normal'],
  ['@fontsource', 'dm-serif-display', '400-italic'],
]) {
  copy(pkg + '/' + name + '/files/' + name + '-latin-' + variant + '.woff2', name + '.woff2');
  copy(pkg + '/' + name + '/LICENSE', name + '-LICENSE.txt');
}
