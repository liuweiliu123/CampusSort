# CampusSort

Identify paper, cardboard, plastic, metal or glass from one photo. The bilingual web app runs ResNet-18 locally with ONNX Runtime Web. It accepts a camera photo, a dropped file or a selected example. Photos are never posted to a server.

**Preview status.** The included model was fine-tuned on 2,384 public TrashNet images. It has not been evaluated on independent campus photos. The five example images are training examples. Their scores cannot establish test accuracy. The scanner always selects one of the five classes, including for unfamiliar objects.

**Completed web experiment.** The [post-review web evaluation](experiments/web_evaluation/README.md) includes the corrected data, retrained A/B/C artifacts, execution log, exported model and results. B reached 60.31% accuracy and 0.5917 macro-F1 on 257 ordinary-web images; the proposed target was not met. This is re-evaluation of an already-inspected web set, not a new blind test or campus-photo accuracy. The original run is archived. The [curated libraries](datasets/README.md) include original images and a corrected membership/label map.

**Exploratory optimization.** A [validation-selected follow-up model](experiments/web_evaluation/optimization/README.md) reaches **75.49% accuracy / 0.7459 macro-F1**, an accuracy change of +15.18 percentage points over corrected B on the unchanged web set. This is exploratory re-evaluation, not a new blind test. The optimized ONNX, learned head, full search log and results are included alongside the original experiments.

![CampusSort scanner with upload, camera and five labeled training examples](preview.png)

## Run the private demo

On Windows, double-click **Start-CampusSort.cmd** with Node.js 22+ installed. Or run the following from the repository root on any platform.

```sh
npm start
```

Open [the scanner on this computer](http://127.0.0.1:4410/). No package installation, cloud API or Python environment is required for the demo. Only `docs/` is served. Close the server with Ctrl+C. If the port is already in use by CampusSort, open the existing preview.

Alternatively, run `python -m http.server 4410 --directory docs --bind 127.0.0.1`. Opening HTML directly from disk does not provide a web origin for the model.

**GitHub Codespaces** — Open the private repository, choose Code → Codespaces → Create codespace on main, run `npm start`, and open port 4410 from the Ports panel. Keep the port private. The workspace must be running to serve the app. GitHub Pages is intentionally disabled.

## Reproduce the preview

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

The first preparation downloads the [pinned TrashNet archive](https://github.com/garythung/trashnet/tree/6fa2b878c6c1b4304b91109070ce0edf9279bb31/data). Model initialization uses Torchvision's ImageNet weights. Running the preview pipeline replaces the bundled model only at the export step. The export verifies the PyTorch and ONNX outputs on the sample photos before updating the scanner.

- [Preview training log](results/preview.json) records dataset counts and training loss, not test scores.
- [Model metadata](docs/model.json) records the class order, input normalization and weight checksum.
- [Training configuration](configs/default.json) contains the label order and experiment settings.

## Run the campus experiments

The following recipe follows the original proposal's campus-photo plan. The course also permits independently curated online images for evaluation, provided they are not taken from a dataset already prepared for an ML task. The proposed 500 self-shot photos are not a universal course requirement. See the [source and count clarification](data/card.md) before changing the collection plan and provenance records.

Start with the [data card and Chinese photo import guide](data/card.md). Each image belongs to one physical item and one product design. Keep every view of the same item or nearly identical product together. After importing photos, run these commands from the project root.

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

Select A and B by validation macro-F1. Neural models use AdamW, cross-entropy, a batch size of 32 and at most six epochs per configuration. Only training uses random crop, horizontal flip and color jitter. The evaluation path uses RGB, short side 256, center crop 224 and ImageNet normalization. B and C use the same number of epochs, so the extra data in B also changes the number of optimizer steps. The shipped preview has a separate four-epoch recipe and is not the C checkpoint.

The selection lock records data, configuration and model hashes. The test command checks those hashes, writes [the final outputs](results/README.md) and refuses to overwrite an existing result directory. The optional last command deploys the selected B model to the local scanner without exposing it publicly.

Run `python -m unittest discover -s tests` for the split and metrics checks. Run `python tests/smoke_pipeline.py` to exercise all three approaches in an isolated temporary directory. It uses random pixel arrays for software testing and discards the generated scores.

## Web development

Runtime assets are committed for reproducible private previews. Run `npm ci` and `npm run vendor` to refresh the bundled JS, WebAssembly and fonts. Run `npm test` to verify the model checksum, class mapping and preprocessing. For the end-to-end test, run `npx playwright install chromium` and `npm run test:browser` with the local server running. An installed Chrome also works by setting `BROWSER_CHANNEL=chrome`. The camera test uses synthetic browser input. Screenshots are written to the ignored `artifacts/` directory.

## Attribution

- Gary Thung and Mindy Yang, [TrashNet](https://github.com/garythung/trashnet). Five original examples and the [MIT license](docs/samples/LICENSE.txt) are in `docs/samples/`.
- [Torchvision ResNet-18](https://docs.pytorch.org/vision/stable/models/generated/torchvision.models.resnet18.html), ImageNet-1K initialization. [ONNX Runtime Web](https://onnxruntime.ai/docs/tutorials/web/) provides CPU inference. DM Sans, Manrope and DM Serif Display are distributed by Fontsource. Notices are in `docs/vendor/`.
- The [homepage illustration](docs/assets/materials.png) was generated with OpenAI ImageGen using [this prompt](artwork.txt). It is interface artwork only and is excluded from training and evaluation.
