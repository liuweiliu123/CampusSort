# CampusSort

Identify paper, cardboard, plastic, metal or glass from one photo. The bilingual web app runs **model D: EfficientNetV2-S + RBF** locally with ONNX Runtime Web. It accepts a camera photo, a dropped file or a selected example. Photos are never posted to a server.

**Browser model.** The included D model was fitted using 2,571 public and supplementary training images and selected using 58 validation images. Its 384 × 384 input, normalization, class order and weight checksum are recorded in [the deployed metadata](docs/model.json). The first scan loads an approximately 89 MB model. The interface displays uncalibrated class scores, which can be negative; neither the scores nor the bar lengths are probabilities. The scanner always selects one of the five classes, including for unfamiliar objects. The five sample photos are demonstrations from the training data, not test evidence.

**Completed web experiment.** The [post-review web evaluation](experiments/web_evaluation/README.md) includes the corrected data, retrained A/B/C artifacts, execution log, exported model and results. B reached 60.31% accuracy and 0.5917 macro-F1 on 257 ordinary-web images; the proposed target was not met. This is re-evaluation of an already-inspected web set, not a new blind test or campus-photo accuracy. The original run is archived. The [curated libraries](datasets/README.md) include original images and a corrected membership/label map.

**Exploratory optimization.** A [validation-selected follow-up model](experiments/web_evaluation/optimization/README.md) reaches **75.49% accuracy / 0.7459 macro-F1**, an accuracy change of +15.18 percentage points over corrected B on the unchanged web set. This is exploratory re-evaluation, not a new blind test. The optimized ONNX, learned head, full search log and results are included alongside the original experiments.

**Course report and video.** Read the [final report (PDF)](report/final_report.pdf) or watch the [CampusSort presentation and browser demo](https://mediaspace.illinois.edu/media/t/1_we4rx4uh) (5:10). The [report folder](report/README.md) also includes the editable Word file and a page guide for Gradescope.

![CampusSort scanner with upload, camera and five labeled training examples](preview.png)

## Run the private demo

On Windows, double-click **Start-CampusSort.cmd** with Node.js 22+ installed. Or run the following from the repository root on any platform.

```sh
npm start
```

Open [the scanner on this computer](http://127.0.0.1:4410/). No package installation, cloud API or Python environment is required for the demo. Only `docs/` is served. Close the server with Ctrl+C. If the port is already in use by CampusSort, open the existing preview.

Alternatively, run `python -m http.server 4410 --directory docs --bind 127.0.0.1`. Opening HTML directly from disk does not provide a web origin for the model.

**GitHub Codespaces** — Open the private repository, choose Code → Codespaces → Create codespace on main, run `npm start`, and open port 4410 from the Ports panel. Keep the port private. The workspace must be running to serve the app. GitHub Pages is intentionally disabled.

## Deploy the recorded D model

The default scanner already includes the selected D export. To restore it after another experiment, run this from the repository root:

```sh
npm run deploy:model
npm test
```

The deployment script verifies the model bytes, completed run, selection and result hashes before copying the export into `docs/`. It leaves the experiment records unchanged. The About panel names D and reports its exploratory web evaluation. See [the D experiment](experiments/web_evaluation/optimization/README.md) for training and evaluation reproduction.

## Reproduce the historical preview

Use a Python environment with PyTorch and Torchvision for your platform. The included Windows run used CPU PyTorch 2.11, Torchvision 0.26, Python 3.14 and seed 441. A compatible CUDA installation is detected automatically.

```sh
python -m venv .venv
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
# macOS or Linux instead: source .venv/bin/activate
python -m pip install -r requirements.txt
python -m src.prepare
python -m src.preview
python -m src.export_onnx --model preview
```

The first preparation downloads the [pinned TrashNet archive](https://github.com/garythung/trashnet/tree/6fa2b878c6c1b4304b91109070ce0edf9279bb31/data). Model initialization uses Torchvision's ImageNet weights. This is the historical ResNet-18 preview recipe, not the D model used by default. Its final export command replaces the bundled scanner model. Run `npm run deploy:model` to restore the recorded D export afterwards.

- [Preview training log](results/preview.json) records dataset counts and training loss, not test scores.
- [Model metadata](docs/model.json) records the class order, input normalization and weight checksum.
- [Historical ResNet-18 configuration](configs/default.json) contains the original pipeline settings. D uses its separate [optimization configuration](experiments/web_evaluation/optimization/config.json).

## Reproduce the original campus-photo plan

The following recipe follows the original proposal's campus-photo plan. The course also permits independently curated online images for evaluation, provided they are not taken from a dataset already prepared for an ML task. The proposed 500 self-shot photos are not a universal course requirement. See the [source and count clarification](data/card.md) before changing the collection plan and provenance records.

This historical workflow has no completed campus evaluation. Start with the [original Chinese photo import guide](data/history/campus-plan.md); the [current data card](data/card.md) describes the completed web experiment and D model. In the historical plan, each image belongs to one physical item and one product design. Keep every view of the same item or nearly identical product together. After importing photos, run these commands from the project root.

```sh
python -m src.prepare
python -m src.train
# Inspect results/validation.json and freeze all choices before opening the test set.
python -m src.evaluate
python -m src.export_onnx --model finetuned
```

| Experiment | Training input | Design |
|---|---|---|
| A | TrashNet and campus training | kNN on L2-normalized 512-dimensional ImageNet ResNet-18 features. Choose k from 1, 3, 5 and 9. |
| B | Same as A | Replace the head. Train the head alone or fine-tune layer4 as well. Try head learning rates 0.0001 and 0.001, with one tenth of that rate for layer4. |
| C | TrashNet only | Rerun B's selected scope, learning rate and epoch count without campus training photos. |

Select A and B by validation macro-F1. Neural models use AdamW, cross-entropy, a batch size of 32 and at most six epochs per configuration. Only training uses random crop, horizontal flip and color jitter. The evaluation path uses RGB, short side 256, center crop 224 and ImageNet normalization. B and C use the same number of epochs, so the extra data in B also changes the number of optimizer steps. The historical preview has a separate four-epoch recipe and is not the C checkpoint; D is a separate experiment with 384-pixel preprocessing.

The selection lock records data, configuration and model hashes. The test command checks those hashes, writes [the final outputs](results/README.md) and refuses to overwrite an existing result directory. The optional last command replaces the scanner's D model with the selected B model. Use `npm run deploy:model` to restore D.

Run `python -m unittest discover -s tests` for the split and metrics checks. Run `python tests/smoke_pipeline.py` to exercise all three approaches in an isolated temporary directory. It uses random pixel arrays for software testing and discards the generated scores.

## Web development

Runtime assets are committed for reproducible private previews. Run `npm ci` and `npm run vendor` to refresh the bundled JS, WebAssembly and fonts. Run `npm test` to verify the D export, class mapping, preprocessing and raw score handling. For the end-to-end test, run `npx playwright install chromium` and `npm run test:browser` with the local server running. Use `PORT` for an alternate server port and `CAMPUSSORT_BASE_URL` for its matching test URL. An installed Chrome also works by setting `BROWSER_CHANNEL=chrome`. Tests cover all five sample classes, raw score display, English/Chinese model information, upload, a simulated camera, local-only requests and responsive layouts.

Then run `python tests/browser_model_parity.py` with NumPy and ONNX Runtime installed to compare browser WASM and Python ONNX scores on the exact same captured browser tensors. Browser Canvas resampling can differ from Pillow; this check verifies runtime equivalence without claiming identical image interpolation. Screenshots, input captures and parity results are written to the ignored `artifacts/` directory.

## Attribution

- Gary Thung and Mindy Yang, [TrashNet](https://github.com/garythung/trashnet). Five original examples and the [MIT license](docs/samples/LICENSE.txt) are in `docs/samples/`.
- [Torchvision EfficientNetV2-S](https://docs.pytorch.org/vision/stable/models/generated/torchvision.models.efficientnet_v2_s.html) and [ResNet-18](https://docs.pytorch.org/vision/stable/models/generated/torchvision.models.resnet18.html), ImageNet initialization. [ONNX Runtime Web](https://onnxruntime.ai/docs/tutorials/web/) provides CPU inference. DM Sans, Manrope and DM Serif Display are distributed by Fontsource. Notices are in `docs/vendor/`.
- The [homepage illustration](docs/assets/materials.png) was generated with OpenAI ImageGen using [this prompt](artwork.txt). It is interface artwork only and is excluded from training and evaluation.
