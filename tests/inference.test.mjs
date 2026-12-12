import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { cropBox, rankScores } from '../docs/inference.mjs';

const cfg = JSON.parse(await readFile('docs/model.json', 'utf8'));
test('the scanner ships the selected D export and its recorded evaluation', async () => {
  const bytes = await readFile('docs/model.onnx');
  const dir = 'experiments/web_evaluation/optimization/';
  const source = JSON.parse(await readFile(dir + 'docs/model.json', 'utf8'));
  const results = JSON.parse(await readFile(dir + 'results/metrics.json', 'utf8'));
  assert.equal(createHash('sha256').update(bytes).digest('hex'), cfg.sha256);
  assert.equal(bytes.length, cfg.bytes);
  assert.equal(cfg.sha256, source.sha256);
  assert.equal(cfg.name, source.name);
  assert.equal(cfg.model_id, 'D');
  assert.equal(cfg.stage, 'exploratory_validation_selected');
  assert.deepEqual(cfg.image, source.image);
  assert.equal(cfg.image.crop, 384);
  assert.deepEqual(cfg.labels, source.labels);
  assert.equal(cfg.evaluation.images, results.test_images);
  assert.equal(cfg.evaluation.accuracy, results.models.D.accuracy);
  assert.equal(cfg.evaluation.macro_f1, results.models.D.macro_f1);
  assert.equal(cfg.evaluation.status, results.evaluation_status);
});
test('center crop preserves framing for portrait and landscape shots', () => {
  assert.deepEqual(cropBox(512,256,cfg.image),[128,0,256,256]);
  assert.deepEqual(cropBox(256,512,cfg.image),[0,128,256,256]);
  assert.deepEqual(cropBox(257,256,cfg.image),[0,0,384*257/385,256]);
  assert.deepEqual(cropBox(256,256,cfg.image),[0,0,256,256]);
  assert.deepEqual(cropBox(512,256,{resize:256,crop:224}),[144,16,224,224]);
});
test('raw class scores retain their values; only bar lengths are normalized', () => {
  const result = rankScores([1000,-1200,1005,0,1002],cfg.labels);
  assert.equal(result[0].name,'plastic');
  assert.equal(result[0].score,1005);
  assert.equal(result.at(-1).score,-1200);
  assert(Math.abs(result.reduce((acc,x) => acc+x.relative,0)-1)<1e-9);
  assert.equal(rankScores([-5,-4,-3,-1,-2],cfg.labels)[0].name,'metal');
  assert.throws(()=>rankScores([NaN,1,2,3,4],cfg.labels));
  assert.throws(()=>rankScores([Infinity,1,2,3,4],cfg.labels));
  assert.throws(()=>rankScores([1,2],cfg.labels));
});
