# Post-review web evaluation — December 11, 2026

**Exploratory optimization.** The [optimized classifier](optimization/README.md) reaches 75.49% accuracy and 0.7459 macro-F1 on the same 257 images (+15.18 accuracy percentage points versus B). It is selected using validation only; the following A/B/C run remains an immutable reference. This follow-up is exploratory, not a new blind test.

This run corrects the three PR findings and retrains A/B/C on the revised data. It completed on an NVIDIA GeForce RTX 4060 Laptop GPU in 978.9 seconds. [run.json](run.json) records the environment, input/output hashes and step timings; [the full log](artifacts/run.log) records every validation trial. The original Kaggle experiment and results are preserved in [archive/](archive/README.md).

**This is a post-review re-evaluation of an already-inspected test set, not a new blind test.** Decisions are based on source descriptions, visible product identities and the library's existing quality rules. The original test pictures never move into training or validation. The [Chinese correction summary](REVIEW_FIXES.md), [decision ledger](data/review_decisions.json) and [per-image audit](data/revision_audit.csv) explain the changes.

## Data and selection

The split contains **2,571 training**, **58 validation** and **257 test** images. Training uses 2,315 filtered TrashNet images and 256 supplementary images. Validation/test use independently curated ordinary-web images, not an ML benchmark. These are not campus photographs. One cereal-box label changes from paper to cardboard; seven ineligible scene/portrait/illustration images are excluded. Canonical authors, reviewed product families and preserved design groups form connected clusters. The overlap policy removes 76 training and eight validation images, preserving the higher-priority original split. There are **201 test clusters**, not 201 verified physical objects. See [source records](data/collection.csv), [split counts](data/split_counts.csv), [protocol](data/protocol.json) and [data card](data/card.md).

The search grid, seed 441, preprocessing, augmentation and batch size are unchanged. A selects **k=5** by validation macro-F1. B selects **head**, head learning rate **0.001**, and **5 epochs** (validation macro-F1 0.7041). C reuses B's recipe with only the filtered public images. The equal epoch count means B/C have different optimizer-step counts. Training choices use validation only; model/data/config hashes are frozen before this run's test inference.

## Revised results

| Model | Accuracy | Macro-F1 |
|---|---:|---:|
| A: Frozen ResNet-18 features + kNN | 53.31% | 0.5281 |
| B: Public + supplementary training | 60.31% | 0.5917 |
| C: Public-only neural control | 51.75% | 0.5110 |

![Post-review confusion matrices](results/final/confusion.png)

| B class | Test images | Recall | F1 |
|---|---:|---:|---:|
| paper | 59 | 44.07% | 0.4952 |
| cardboard | 41 | 58.54% | 0.4898 |
| plastic | 47 | 40.43% | 0.5429 |
| metal | 50 | 84.00% | 0.6720 |
| glass | 60 | 73.33% | 0.7586 |

| Comparison | Macro-F1 difference | Marginal 95% interval |
|---|---:|---:|
| B-A | +0.0636 | [-0.0011, +0.1277] |
| B-C | +0.0807 | [+0.0283, +0.1336] |

B-A's interval contains zero; this run does not establish a difference. B-C's interval is entirely positive.

The proposed macro-F1 ≥ 0.80 and every-class recall ≥ 0.70 targets were **not met**. These are proposal goals, not a reported course grading threshold. The 2,000-draw paired bootstrap resamples complete author/product clusters without class stratification, preserving clusters that span materials. An interval including zero does not establish a difference. Intervals are conditional on these fitted models and describe this web sample; they do not measure training-seed variability or campus-photo performance. Unknown product identities can remain. Changes from the old scores cannot be attributed to any single fix, since data, grouping and hardware also differ.

All [257 prediction rows](results/final/predictions.csv) reproduce the [metrics](results/final/metrics.json) with an independent sklearn calculation. The repository includes [validation trials](results/validation.json), the frozen [selection lock](artifacts/selection.json), all three learned artifacts (`artifacts/knn.npz`, `finetuned.pt`, `public_only.pt`), and the selected [ONNX model](docs/model.onnx) with [metadata](docs/model.json). The root browser demo now uses the separately recorded [D optimization](optimization/README.md); the A/B/C artifacts here remain unchanged.

## Reproduce and verify

From a fresh full clone, install the root requirements in a Python environment with a matching PyTorch/Torchvision CPU or CUDA build. Then, from the repository root:

```sh
python -m pip install -r requirements.txt
python -m src.prepare
cd experiments/web_evaluation
python -m src.rehydrate --public-root ../../data/raw/trashnet
python -m src.prepare
python -m unittest discover -s tests
python tools/verify_run.py
```

The root preparation downloads the [pinned TrashNet archive](https://github.com/garythung/trashnet/tree/6fa2b878c6c1b4304b91109070ce0edf9279bb31/data); its SHA-256 is in `data/protocol.json`. Rehydration uses that archive and the checked-in candidate library, checking every retained image hash. It does not require access to the old private Kaggle input bundle. The original library folders/ZIPs retain historical labels; use [experiment_membership.csv](../../datasets/experiment_membership.csv) for corrected roles and labels. Exact experimental file bytes are preserved by Git attributes so checksums survive checkout on different platforms.

To retrain, first preserve the existing outputs in a separate directory or checkout. The following rename refuses to overwrite an existing saved results directory:

```sh
python -c "from pathlib import Path; Path('results/final').rename('results/final_saved')"
python -m src.revise_data
python -m src.rehydrate --public-root ../../data/raw/trashnet
python tests/smoke_pipeline.py
python -m src.run_experiment
python tools/verify_run.py
python tools/update_report.py
```

The runner overwrites active learned artifacts and records while preserving the historical initial-run archive. ImageNet initialization uses the pinned `resnet18-f37072fd.pth` weights (SHA-256 `f37072fd47e89c5e827621c5baffa7500819f7896bbacec160b1a16c560e07ec`); Torchvision downloads them if no local cache is supplied. Identical hardware/software is needed for the closest numerical reproduction; cross-platform bitwise identity is not promised. New methodological tuning needs a separately planned evaluation.

Validation completed: **17 unit/regression tests**, the temporary A/B/C smoke pipeline, all prediction/interval/hash checks, and five PyTorch/ONNX logit comparisons (maximum absolute error **5.72e-06**). Smoke-test random arrays are discarded; the five fixed public example images are export-equivalence checks, not test observations. The original archived source checksums also verify.

ONNX SHA-256: `2c4ad1ba66f8784fc0e1f0b769f8aeb9e37d539b8974472d1798e25d0150ff94`.
