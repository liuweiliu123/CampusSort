import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { cropBox, probabilities } from '../docs/inference.mjs';

const cfg = JSON.parse(await readFile('docs/model.json', 'utf8'));
test('the shipped weights match the export and training contract', async () => {
  const bytes = await readFile('docs/model.onnx');
  const train = JSON.parse(await readFile('configs/default.json', 'utf8'));
  assert.equal(createHash('sha256').update(bytes).digest('hex'), cfg.sha256);
  assert.equal(bytes.length, cfg.bytes);
  assert.deepEqual(cfg.image, train.image);
  assert.deepEqual(cfg.labels, train.classes);
});
test('center crop preserves framing for portrait and landscape shots', () => {
  assert.deepEqual(cropBox(512,256,cfg.image),[144,16,224,224]);
  assert.deepEqual(cropBox(256,512,cfg.image),[16,144,224,224]);
  assert.deepEqual(cropBox(257,256,cfg.image),[16,16,224,224]);
});
test('extreme model outputs retain label order and score normalization', () => {
  const result = probabilities([1000,-1200,1005,0,1002],cfg.labels);
  assert.equal(result[0].name,'plastic');
  assert(Math.abs(result.reduce((acc,x) => acc+x.score,0)-1)<1e-9);
  assert.throws(()=>probabilities([NaN,1,2,3,4],cfg.labels));
});
