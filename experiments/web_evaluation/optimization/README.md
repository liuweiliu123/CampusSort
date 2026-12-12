# Exploratory model optimization

The selected model reaches **75.49% accuracy** and **0.7459 macro-F1** on the unchanged 257-image web test set. Its accuracy difference from the corrected B model is **+15.18 percentage points**, and its macro-F1 difference is **+0.1542**. All earlier A/B/C records, sources and learned artifacts remain unchanged.

**This is exploratory optimization on previously inspected validation/test data, not a new blind evaluation.** The new search uses only the 2,571 training images and 58 validation images for fitting and selection. No images or labels were added, removed or reassigned. The selected candidate was frozen before one new test inference pass. The entire grid, pretrained weight hashes and selection rule were [declared in config.json](config.json) before this run. The original B remains an eligible fallback.

## Method and selection

Frozen ImageNet encoders provide L2-normalized features. The search compares ResNet-18 at 224 pixels and [Torchvision EfficientNetV2-S](https://docs.pytorch.org/vision/stable/models/generated/torchvision.models.efficientnet_v2_s.html) with its documented 384-pixel preprocessing. For each encoder, three class-balanced logistic classifiers (C = 1, 10, 100) and four class-balanced one-vs-rest RBF SVMs (C = 1 or 10, gamma = 1 or 5) are fitted on training images. Feature extraction is deterministic and uses no data augmentation. The original B plus the 14 new candidates are ranked by validation macro-F1, then validation accuracy, with declaration order breaking exact ties.

The winner is **`efficientnet_v2_s_rbf_C1.0_g1.0`**, with validation accuracy **77.59%** and macro-F1 **0.7871**. RBF support-vector calculations are converted to standard PyTorch/ONNX tensor operations and checked against sklearn. Exported scores are uncalibrated class scores, not calibrated confidence estimates. The search changes the encoder, image resolution and classifier together; it does not isolate the causal contribution of any one change.

| Validation candidate | Accuracy | Macro-F1 |
|---|---:|---:|
| reference_B | 70.69% | 0.7041 |
| resnet18_linear_C1.0_gNone | 70.69% | 0.7032 |
| resnet18_linear_C10.0_gNone | 65.52% | 0.6434 |
| resnet18_linear_C100.0_gNone | 60.34% | 0.5935 |
| resnet18_rbf_C1.0_g1.0 | 70.69% | 0.7102 |
| resnet18_rbf_C1.0_g5.0 | 74.14% | 0.7399 |
| resnet18_rbf_C10.0_g1.0 | 72.41% | 0.7201 |
| resnet18_rbf_C10.0_g5.0 | 72.41% | 0.7176 |
| efficientnet_v2_s_linear_C1.0_gNone | 68.97% | 0.6993 |
| efficientnet_v2_s_linear_C10.0_gNone | 70.69% | 0.7251 |
| efficientnet_v2_s_linear_C100.0_gNone | 70.69% | 0.7244 |
| efficientnet_v2_s_rbf_C1.0_g1.0 | 77.59% | 0.7871 |
| efficientnet_v2_s_rbf_C1.0_g5.0 | 77.59% | 0.7688 |
| efficientnet_v2_s_rbf_C10.0_g1.0 | 77.59% | 0.7871 |
| efficientnet_v2_s_rbf_C10.0_g5.0 | 77.59% | 0.7688 |

## Exploratory test results

| Model | Accuracy | Macro-F1 |
|---|---:|---:|
| A: Original frozen ResNet-18 + kNN | 53.31% | 0.5281 |
| B: Corrected ResNet-18 neural model | 60.31% | 0.5917 |
| C: Public-only neural control | 51.75% | 0.5110 |
| D: Validation-selected optimized model | 75.49% | 0.7459 |

![A/B/C/D confusion matrices](results/confusion.png)

| Comparison | Macro-F1 difference | Marginal 95% interval |
|---|---:|---:|
| D-B | +0.1542 | [+0.0892, +0.2202] |
| D-A | +0.2178 | [+0.1523, +0.2872] |

These paired intervals use 2,000 resamples of the same 201 complete author/product clusters, preserving mixed-material clusters. They describe test-sample uncertainty conditional on the fitted models, and do not account for training-seed variation, repeated research on this dataset or validation model-selection uncertainty. They are exploratory evidence. The web set is not a campus-photo test, product identities are not exhaustively verified, and 58 reused validation images give limited protection against selection overfitting.

There are only 8–17 validation images per class for 15 eligible candidates. Freezing the winner before a new inference pass does not restore blindness to a test set already inspected during the research process. A [separate prospective evaluation protocol](../../independent_evaluation/README.md) records fixed B/D model hashes, new-source collection and deduplication rules, and one primary paired comparison. **No new evaluation data have been collected and that independent evaluation has not been run.**

## Class tradeoffs and proposal targets

| Class | Test images | B recall | D recall | Recall change (pp) | B F1 | D F1 |
|---|---:|---:|---:|---:|---:|---:|
| paper | 59 | 44.07% | 79.66% | +35.59 | 0.4952 | 0.7520 |
| cardboard | 41 | 58.54% | 56.10% | -2.44 | 0.4898 | 0.6389 |
| plastic | 47 | 40.43% | 80.85% | +40.43 | 0.5429 | 0.7755 |
| metal | 50 | 84.00% | 72.00% | -12.00 | 0.6720 | 0.7500 |
| glass | 60 | 73.33% | 83.33% | +10.00 | 0.7586 | 0.8130 |

D increases correct predictions from 155 to 194 of 257, a net +39. The per-class changes in correct counts are: paper +21, cardboard -1, plastic +19, metal -6, glass +6. Paper, plastic and glass recall improve; cardboard and metal recall decrease. These are descriptive changes on the existing set, not separate claims of statistically significant per-class improvement.

Lower recall can coexist with higher F1. Cardboard precision increases from 42.11% to 74.19%, and metal precision from 56.00% to 78.26%; both lose recall. Plastic shows the opposite precision tradeoff (82.61% to 74.51%) while recall rises. All five class F1 values rise on this set, but this does not mean every metric or every class's recall improves. D was selected for validation macro-F1, without an every-class recall constraint.

The observed D errors for cardboard are 16 as paper, 2 as plastic; for metal they are 3 as paper, 4 as plastic, 7 as glass. These confusion counts identify weaknesses, not a proven causal explanation. Backbone, resolution and classifier changed together, so the comparison cannot attribute any class tradeoff to one component without a controlled experiment.

The original joint proposal target (macro-F1 ≥ 0.80 and every-class recall ≥ 0.70) is **not met**: macro-F1 is 0.0541 below 0.80, and cardboard recall is 13.90 percentage points below 70%. **These are this project's proposal goals, not an instructor-defined course passing threshold.** A newly collected and locked test set is needed for a fresh blind assessment; further experiments must not silently reuse these results as unseen evidence.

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

The runner refuses to overwrite existing test results. Pretrained weights are downloaded to the ignored repository `artifacts/torch_hub/` cache, with full SHA-256 hashes pinned in the configuration. This run completed in **147.7 seconds** on the recorded **NVIDIA GeForce RTX 4060 Laptop GPU**, with pretrained weights already cached. Software versions and exact source/input/output hashes are recorded in `run.json`. Numerical identity across different hardware is not promised.

Validation: three new regression tests cover sklearn-to-PyTorch classification equivalence, selection split isolation and the declared grid. The recorded selection is independently recomputed from all 15 validation prediction vectors. All 257 test rows independently reproduce sklearn metrics and the paired intervals; A/B/C predictions are unchanged. The ONNX model passes **15** PyTorch/ONNX probes, with maximum absolute score error **2.34e-05**. Probes use validation and fixed public examples, never new selection decisions from the test set.
