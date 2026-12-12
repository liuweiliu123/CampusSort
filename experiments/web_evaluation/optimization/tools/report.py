"""Write a concise report directly from the completed optimization outputs."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPERIMENT = ROOT.parent
REPO = EXPERIMENT.parents[1]


def read(name):
    return json.loads((ROOT / name).read_text(encoding='utf-8'))


def main():
    run, result, selection = read('run.json'), read('results/metrics.json'), read('artifacts/selection.json')
    if run['status'] != 'completed':
        raise ValueError('Run is incomplete')
    chosen = selection['selected']
    d = result['models']['D']
    b = result['models']['B']
    gain = 100*result['accuracy_gain_over_B']
    names = {'A':'Original frozen ResNet-18 + kNN', 'B':'Corrected ResNet-18 neural model',
             'C':'Public-only neural control', 'D':'Validation-selected optimized model'}
    table = '\n'.join(f"| {key}: {names[key]} | {v['accuracy']:.2%} | {v['macro_f1']:.4f} |" for key, v in result['models'].items())
    class_table = '\n'.join(
        f"| {label} | {v['support']} | {b['per_class'][label]['recall']:.2%} | {v['recall']:.2%} | "
        f"{100*(v['recall']-b['per_class'][label]['recall']):+.2f} | {b['per_class'][label]['f1']:.4f} | {v['f1']:.4f} |"
        for label, v in d['per_class'].items())
    labels = result['class_order']
    correct = {key: sum(model['confusion_matrix'][i][i] for i in range(len(labels)))
               for key, model in result['models'].items()}
    correct_changes = ', '.join(
        f"{label} {d['confusion_matrix'][i][i]-b['confusion_matrix'][i][i]:+d}"
        for i, label in enumerate(labels))
    def errors(label):
        values = d['confusion_matrix'][labels.index(label)]
        return ', '.join(f"{n} as {predicted}" for predicted, n in zip(labels, values)
                         if predicted != label and n)
    intervals = '\n'.join(f"| {key} | {v['macro_f1_difference']:+.4f} | [{v['ci95'][0]:+.4f}, {v['ci95'][1]:+.4f}] |" for key,v in result['differences'].items())
    trials = '\n'.join(f"| {t['id']} | {t['accuracy']:.2%} | {t['macro_f1']:.4f} |" for t in selection['trials'])
    checks = read('artifacts/export_checks.json')
    error = max(v['max_score_error'] for v in checks.values())
    meets = d['macro_f1'] >= .8 and all(v['recall'] >= .7 for v in d['per_class'].values())
    target = 'met' if meets else 'not met'
    text = f'''# Exploratory model optimization

The selected model reaches **{d['accuracy']:.2%} accuracy** and **{d['macro_f1']:.4f} macro-F1** on the unchanged 257-image web test set. Its accuracy difference from the corrected B model is **{gain:+.2f} percentage points**, and its macro-F1 difference is **{result['macro_f1_gain_over_B']:+.4f}**. All earlier A/B/C records, sources and learned artifacts remain unchanged.

**This is exploratory optimization on previously inspected validation/test data, not a new blind evaluation.** The new search uses only the 2,571 training images and 58 validation images for fitting and selection. No images or labels were added, removed or reassigned. The selected candidate was frozen before one new test inference pass. The entire grid, pretrained weight hashes and selection rule were [declared in config.json](config.json) before this run. The original B remains an eligible fallback.

## Method and selection

Frozen ImageNet encoders provide L2-normalized features. The search compares ResNet-18 at 224 pixels and [Torchvision EfficientNetV2-S](https://docs.pytorch.org/vision/stable/models/generated/torchvision.models.efficientnet_v2_s.html) with its documented 384-pixel preprocessing. For each encoder, three class-balanced logistic classifiers (C = 1, 10, 100) and four class-balanced one-vs-rest RBF SVMs (C = 1 or 10, gamma = 1 or 5) are fitted on training images. Feature extraction is deterministic and uses no data augmentation. The original B plus the 14 new candidates are ranked by validation macro-F1, then validation accuracy, with declaration order breaking exact ties.

The winner is **`{chosen['id']}`**, with validation accuracy **{chosen['accuracy']:.2%}** and macro-F1 **{chosen['macro_f1']:.4f}**. RBF support-vector calculations are converted to standard PyTorch/ONNX tensor operations and checked against sklearn. Exported scores are uncalibrated class scores, not calibrated confidence estimates. The search changes the encoder, image resolution and classifier together; it does not isolate the causal contribution of any one change.

| Validation candidate | Accuracy | Macro-F1 |
|---|---:|---:|
{trials}

## Exploratory test results

| Model | Accuracy | Macro-F1 |
|---|---:|---:|
{table}

![A/B/C/D confusion matrices](results/confusion.png)

| Comparison | Macro-F1 difference | Marginal 95% interval |
|---|---:|---:|
{intervals}

These paired intervals use 2,000 resamples of the same 201 complete author/product clusters, preserving mixed-material clusters. They describe test-sample uncertainty conditional on the fitted models, and do not account for training-seed variation, repeated research on this dataset or validation model-selection uncertainty. They are exploratory evidence. The web set is not a campus-photo test, product identities are not exhaustively verified, and 58 reused validation images give limited protection against selection overfitting.

There are only 8–17 validation images per class for 15 eligible candidates. Freezing the winner before a new inference pass does not restore blindness to a test set already inspected during the research process. A [separate prospective evaluation protocol](../../independent_evaluation/README.md) records fixed B/D model hashes, new-source collection and deduplication rules, and one primary paired comparison. **No new evaluation data have been collected and that independent evaluation has not been run.**

## Class tradeoffs and proposal targets

| Class | Test images | B recall | D recall | Recall change (pp) | B F1 | D F1 |
|---|---:|---:|---:|---:|---:|---:|
{class_table}

D increases correct predictions from {correct['B']} to {correct['D']} of {result['test_images']}, a net {correct['D']-correct['B']:+d}. The per-class changes in correct counts are: {correct_changes}. Paper, plastic and glass recall improve; cardboard and metal recall decrease. These are descriptive changes on the existing set, not separate claims of statistically significant per-class improvement.

Lower recall can coexist with higher F1. Cardboard precision increases from {b['per_class']['cardboard']['precision']:.2%} to {d['per_class']['cardboard']['precision']:.2%}, and metal precision from {b['per_class']['metal']['precision']:.2%} to {d['per_class']['metal']['precision']:.2%}; both lose recall. Plastic shows the opposite precision tradeoff ({b['per_class']['plastic']['precision']:.2%} to {d['per_class']['plastic']['precision']:.2%}) while recall rises. All five class F1 values rise on this set, but this does not mean every metric or every class's recall improves. D was selected for validation macro-F1, without an every-class recall constraint.

The observed D errors for cardboard are {errors('cardboard')}; for metal they are {errors('metal')}. These confusion counts identify weaknesses, not a proven causal explanation. Backbone, resolution and classifier changed together, so the comparison cannot attribute any class tradeoff to one component without a controlled experiment.

The original joint proposal target (macro-F1 ≥ 0.80 and every-class recall ≥ 0.70) is **{target}**: macro-F1 is {max(0, .8-d['macro_f1']):.4f} below 0.80, and cardboard recall is {100*max(0, .7-d['per_class']['cardboard']['recall']):.2f} percentage points below 70%. **These are this project's proposal goals, not an instructor-defined course passing threshold.** A newly collected and locked test set is needed for a fresh blind assessment; further experiments must not silently reuse these results as unseen evidence.

## Artifacts and reproduction

The [selected ONNX model](docs/model.onnx), [model metadata](docs/model.json), learned head in `artifacts/selected_head.npz` (when a new candidate wins), [selection lock](artifacts/selection.json), [per-image predictions](results/predictions.csv), [metrics](results/metrics.json), [full execution log](artifacts/run.log) and [run record](run.json) are included. The root browser demo now uses this D export, with 384-pixel inputs and uncalibrated score display. Run `npm run deploy:model` from the repository root to verify and restore the same export without changing experiment records.

Follow the parent experiment's [data preparation instructions](../README.md) first. Run from `experiments/web_evaluation/` with the repository requirements installed:

```sh
python -m unittest discover -s optimization/tests
python optimization/tools/verify.py
python optimization/tools/predict.py path/to/photo.jpg
```

To reproduce training, use a separate checkout/output copy and preserve the existing `optimization/results` directory before running:

```sh
python -m optimization.run
python optimization/tools/verify.py
python optimization/tools/report.py
```

The runner refuses to overwrite existing test results. Pretrained weights are downloaded to the ignored repository `artifacts/torch_hub/` cache, with full SHA-256 hashes pinned in the configuration. This run completed in **{run['elapsed_seconds']:.1f} seconds** on the recorded **{run['gpu']}**, with pretrained weights already cached. Software versions and exact source/input/output hashes are recorded in `run.json`. Numerical identity across different hardware is not promised.

Validation: three new regression tests cover sklearn-to-PyTorch classification equivalence, selection split isolation and the declared grid. The recorded selection is independently recomputed from all 15 validation prediction vectors. All 257 test rows independently reproduce sklearn metrics and the paired intervals; A/B/C predictions are unchanged. The ONNX model passes **{len(checks)}** PyTorch/ONNX probes, with maximum absolute score error **{error:.3g}**. Probes use validation and fixed public examples, never new selection decisions from the test set.
'''
    (ROOT / 'README.md').write_text(text, encoding='utf-8', newline='\n')
    marker = '**Exploratory optimization.**'
    note = (f"{marker} The [optimized classifier](optimization/README.md) reaches {d['accuracy']:.2%} accuracy and {d['macro_f1']:.4f} macro-F1 on the same 257 images ({gain:+.2f} accuracy percentage points versus B). It is selected using validation only; the following A/B/C run remains an immutable reference. This follow-up is exploratory, not a new blind test.\n\n")
    parent = EXPERIMENT / 'README.md'
    body = parent.read_text(encoding='utf-8')
    if marker not in body:
        first, rest = body.split('\n\n', 1)
        parent.write_text(first+'\n\n'+note+rest, encoding='utf-8', newline='\n')
    root_readme = REPO / 'README.md'
    body = root_readme.read_text(encoding='utf-8')
    if marker not in body:
        anchor = '![CampusSort scanner'
        note = (f"{marker} A [validation-selected follow-up model](experiments/web_evaluation/optimization/README.md) reaches **{d['accuracy']:.2%} accuracy / {d['macro_f1']:.4f} macro-F1**, an accuracy change of {gain:+.2f} percentage points over corrected B on the unchanged web set. This is exploratory re-evaluation, not a new blind test. The optimized ONNX, learned head, full search log and results are included alongside the original experiments.\n\n")
        root_readme.write_text(body.replace(anchor, note+anchor, 1), encoding='utf-8', newline='\n')
    print('Generated optimization report and linked it from the project READMEs.')


if __name__ == '__main__':
    main()
