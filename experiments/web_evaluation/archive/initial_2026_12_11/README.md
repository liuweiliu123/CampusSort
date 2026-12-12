# Independent web evaluation — December 11, 2026

This directory records the completed Kaggle A/B/C experiment. `src/` and `configs/` are the exact code and configuration used in that run. The existing campus collection pipeline and browser demo remain separate.

- [Executed Kaggle version 2](https://www.kaggle.com/code/ellmore/campussort-independent-web-evaluation?scriptVersionId=381484791): private, Tesla T4, 668.7 seconds.
- [Executed Notebook](CampusSort_Kaggle_Executed.ipynb): all five code cells completed without errors.
- [Selected ONNX model](docs/model.onnx) and [metadata](docs/model.json).
- [Complete test metrics](results/final/metrics.json), [per-image predictions](results/final/predictions.csv), and [validation trials](results/validation.json).

## Data and selection

There are 2,647 training images: 2,382 filtered TrashNet images and 265 supplementary training images. The 330 independently collected ordinary-web images are split into 66 validation and 264 test images. They are grouped by source author, identified product family and reviewed similar designs before splitting. The test set contains 218 source/product groups. These groups are not verified distinct physical objects.

[Collection records](data/collection.csv) preserve source URLs, creators, permissions, labels, groups and image hashes. The [protocol](data/protocol.json) and [split counts](data/split_counts.csv) record the fixed membership. Three additional web candidates were excluded because the source described a sausage shaped like a bottle, a can-shaped sculpture, or a container with uncertain material. Two recognized product-family overlaps were removed from public training. The original prepared ML images are used only for training.

A selects k=5 on validation macro-F1. B selects head-only fitting, learning rate 0.001, and the checkpoint after four epochs. C uses B's selected recipe with only the 2,382 public images. B and C have the same epoch count and different optimizer-step counts. Test membership and model hashes were locked before evaluation; the test set was scored once in this run.

## Test results

| Model | Accuracy | Macro-F1 |
|---|---:|---:|
| A: frozen ResNet-18 features + kNN | 53.03% | 0.5277 |
| B: public + supplementary training | **61.36%** | **0.6077** |
| C: public-only neural control | 54.17% | 0.5395 |

![Independent web confusion matrices](results/final/confusion.png)

| B class | Test images | Recall | F1 |
|---|---:|---:|---:|
| Paper | 67 | 46.27% | 0.5210 |
| Cardboard | 40 | 57.50% | 0.4554 |
| Plastic | 47 | 48.94% | 0.5750 |
| Metal | 50 | 76.00% | 0.7037 |
| Glass | 60 | 78.33% | 0.7833 |

The proposed macro-F1 ≥ 0.80 and minimum class recall ≥ 0.70 targets were **not met**. B's macro-F1 difference is +0.0800 against A (95% interval [0.0205, 0.1396]) and +0.0682 against C ([0.0306, 0.1110]). The paired bootstrap uses 2,000 draws of source/product groups within each true material class. These intervals describe this collected web sample, conditional on the fitted models. They do not measure training-seed variability or campus-photo accuracy. Unrecognized same-design products may remain across groups.

## Reproduce and verify

The Notebook uses the [private input dataset](https://www.kaggle.com/datasets/ellmore/campussort-packed-training-2026-12-11). Dataset access is required for that input bundle. The [curated image libraries and matching ZIP downloads](../../datasets/README.md) are also archived in this PR, together with their train/validation/test/excluded mapping. The full public training archive and large intermediate checkpoints remain in the private Kaggle run. `campussort_bundle.bin` is a ZIP archive with a neutral extension so Kaggle preserves it as one input file. The Notebook extracts it onto local working storage and verifies every entry against `bundle_manifest.json` before fitting.

To rerun on Kaggle, import the Notebook, attach that input dataset, enable a GPU and Internet, then save and run all cells in a fresh session. The output `CampusSort_results.zip` contains the A/B/C learned artifacts, ONNX export, code, records and metrics. Download it from the saved version's Output tab. Keep this evaluated test split fixed; new tuning should use a separately planned evaluation.

For an equivalent local run, extract the input archive and work from its `campussort_bundle/` directory with the repository's `requirements.txt` installed:

```sh
python -m src.prepare
python -m unittest discover -s tests
python tests/smoke_pipeline.py
python -m src.train
python -m src.evaluate
python -m src.export_onnx --model finetuned
```

The software smoke test uses temporary random images and discards its scores. Eight unit tests and that A/B/C pipeline check passed in the Kaggle run. Downloaded prediction rows independently reproduced all three accuracies, macro-F1 scores and confusion matrices. Learned-artifact hashes matched the selection lock. The ONNX export passed five PyTorch/ONNX logit comparisons, with maximum absolute difference 2.63e-6; those five supplied training examples are not test observations.

ONNX SHA-256: `89cf6b9e4516e72370b4e0e7dfb04c23addf0568602f1252056c962da9ee0483`.
