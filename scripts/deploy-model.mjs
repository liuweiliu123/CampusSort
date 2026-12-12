// Deploy only the verified D export; keep experiment records immutable.
import { createHash } from 'node:crypto';
import { copyFile, readFile, writeFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';

const root = new URL('../', import.meta.url);
const experiment = new URL('experiments/web_evaluation/optimization/', root);
const json = async path => JSON.parse(await readFile(path, 'utf8'));
const [model, run, results, selection] = await Promise.all([
  json(new URL('docs/model.json', experiment)), json(new URL('run.json', experiment)),
  json(new URL('results/metrics.json', experiment)), json(new URL('artifacts/selection.json', experiment))
]);
const source = new URL('docs/model.onnx', experiment);
const bytes = await readFile(source);
const sha256 = createHash('sha256').update(bytes).digest('hex');
if (run.status !== 'completed' || sha256 !== model.sha256 || bytes.length !== model.bytes ||
    sha256 !== run.outputs['docs/model.onnx'] || model.name !== selection.selected.id ||
    results.head_sha256 !== selection.head_sha256 || model.stage !== 'exploratory_validation_selected') {
  throw new Error('The D export, selection and completed run must agree before deployment.');
}
for (const file of ['docs/model.json', 'results/metrics.json', 'artifacts/selection.json']) {
  const digest = createHash('sha256').update(await readFile(new URL(file, experiment))).digest('hex');
  if (digest !== run.outputs[file]) throw new Error('Changed experiment artifact: ' + file);
}
const metadata = {
  ...model, model_id: 'D', display_name: 'EfficientNetV2-S + RBF',
  evaluation: {
    images: results.test_images, groups: results.test_groups,
    accuracy: results.models.D.accuracy, macro_f1: results.models.D.macro_f1,
    status: results.evaluation_status
  }
};
await copyFile(source, new URL('docs/model.onnx', root));
await writeFile(new URL('docs/model.json', root), JSON.stringify(metadata, null, 2) + '\n');
console.log('Deployed D:', model.name, sha256);
console.log('Browser model:', fileURLToPath(new URL('docs/model.onnx', root)));
