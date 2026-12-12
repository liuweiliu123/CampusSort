# CampusSort

Identify paper, cardboard, plastic, metal or glass from one photo. The bilingual web app runs ResNet-18 locally with ONNX Runtime Web. It accepts a camera photo, a dropped file or a selected example. Photos are never posted to a server.

**Data status.** The project no longer uses any ready-made ML dataset. Training, validation and test images are collected by the team from the web through [Openverse](https://openverse.org/) (openly licensed photos, mostly Flickr and Wikimedia Commons), reviewed by hand and recorded one by one in `data/sources.csv` with page URL, creator and license. The bundled model is the selected web-trained B model (test macro-F1 0.708, see [Results](#results)). The five examples in `docs/samples/` still come from the earlier TrashNet preview and will be replaced by attributed web images. The scanner always selects one of the five classes, including for unfamiliar objects.

![CampusSort scanner with upload, camera and five labeled training examples](preview.png)

## Run the private demo

On Windows, double-click **Start-CampusSort.cmd** with Node.js 22+ installed. Or run the following from the repository root on any platform.

```sh
npm start
```

Open [the scanner on this computer](http://127.0.0.1:4410/). No package installation, cloud API or Python environment is required for the demo. Only `docs/` is served. Close the server with Ctrl+C. If the port is already in use by CampusSort, open the existing preview.

Alternatively, run `python -m http.server 4410 --directory docs --bind 127.0.0.1`. Opening HTML directly from disk does not provide a web origin for the model.

**GitHub Codespaces** — Open the private repository, choose Code → Codespaces → Create codespace on main, run `npm start`, and open port 4410 from the Ports panel. Keep the port private. The workspace must be running to serve the app. GitHub Pages is intentionally disabled.

## Collect the web images

Targets per class: 200 training, 40 validation and 60 test images (1,500 in total). Start with a pilot at one fifth of that size. See the [data card](data/card.md) for labelling rules.

```sh
python -m src.webcollect search            # Openverse queries per class, downloads candidates
python -m src.webcollect sheets            # numbered contact sheets in data/candidates/sheets/
python -m src.webcollect review --label glass --sheet 0 --drop 3,9 --relabel 5:plastic --plain 1,2
python -m src.webcollect status            # reviewed images per class and background type
python -m src.webcollect assign --scale 0.2   # pilot: 40/8/12 per class
python -m src.webcollect assign            # full: 200/40/60 per class; earlier placements never move
python -m src.prepare                      # validate splits, licenses and near-duplicates, write the manifest
```

Openverse allows about 1,000 anonymous searches a day per IP address. Register a free key (`POST https://api.openverse.org/v1/auth_tokens/register/`) and export `OPENVERSE_CLIENT_ID` and `OPENVERSE_CLIENT_SECRET` (or a ready `OPENVERSE_TOKEN`) for 10,000 a day. Never commit them. `python -m src.prefilter --weights <open_clip ViT-B-32 LAION-400M .pt>` drops only obvious off-topic candidates before review and logs them as `sheet=prefilter`. `search --labels cardboard --queries ... --start-page 3` searches extra phrases or deeper result pages.

Single images found by hand can be added with `python -m src.collect` (see `--help`). Images are grouped by source (`design_id` = class + provider + creator), so one photographer's series never spans two splits. `prepare` rejects files without a license record, exact repeats and near-duplicates (64-bit difference hash, at most 6 differing bits) across splits. Each file name starts with `plain_` (uniform background, product-style) or `scene_` (real surroundings).

## Run the experiments

A GPU is optional. With about 1,500 images, a 4-core CPU needs roughly 20 to 40 minutes and a Colab T4 GPU a few minutes. [notebooks/CampusSort_Colab.ipynb](notebooks/CampusSort_Colab.ipynb) runs every step on Google Colab. Locally:

```sh
python -m venv .venv && source .venv/bin/activate   # Windows: .\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m src.prepare
python -m src.train
# Inspect results/validation.json and freeze all choices before opening the test set.
python -m src.evaluate
python -m src.export_onnx --model finetuned
```

| Experiment | Training input | Design |
|---|---|---|
| A | Web training split | kNN on L2-normalized 512-dimensional ImageNet ResNet-18 features. Choose k from 1, 3, 5 and 9. |
| B | Same as A | Replace the head. Train the head alone or fine-tune layer4 as well. Try head learning rates 0.0001 and 0.001, with one tenth of that rate for layer4. |
| C | Plain-background training images only | Rerun B's selected scope, learning rate and epoch count. Measures how much real-scene training images help. |

Select A and B by validation macro-F1. Neural models use AdamW, cross-entropy, a batch size of 32 and at most six epochs per configuration. Only training uses random crop, horizontal flip and color jitter. The evaluation path uses RGB, short side 256, center crop 224 and ImageNet normalization. C sees fewer images, so it also takes fewer optimizer steps. ImageNet-pretrained weights are used for initialization.

The selection lock records data, configuration and model hashes. The test command checks those hashes, writes [the final outputs](results/README.md), reports plain and scene test images separately and refuses to overwrite an existing result directory.

Run `python -m unittest discover -s tests` for the split, duplicate and metrics checks. Run `python tests/smoke_pipeline.py` to exercise all three approaches on random pixels in a temporary directory (it uses random initialization and discards the scores).

## Results

Official run on Google Colab (torchvision ImageNet weights, seed 441). Models were selected on validation only and the test set (300 images, 60 per class, 237 source groups) was scored once. Full numbers are in [results/final/metrics.json](results/final/metrics.json); confusion matrices in [results/final/confusion.png](results/final/confusion.png).

| Method | Test macro-F1 | Accuracy | Plain / scene macro-F1 |
|---|---:|---:|---:|
| A  kNN (k = 5) on frozen features | 0.658 | 0.663 | 0.599 / 0.712 |
| B  fine-tuned layer4 + head (lr 0.001, 4 epochs) | **0.708** | 0.713 | 0.712 / 0.701 |
| C  B's recipe, plain-background training images only | 0.462 | 0.480 | 0.516 / 0.405 |

Paired source-group bootstrap (2,000 draws): B − A = +0.049, 95% CI [−0.013, 0.110] (not significant); B − C = +0.246, 95% CI [0.176, 0.318]. B does not meet the proposed target (macro-F1 ≥ 0.80, every recall ≥ 0.70): metal recall is 0.52 and plastic 0.60, mostly confused with glass. Training has only 24 plain metal and 20 plain plastic images.

## Web development

Runtime assets are committed for reproducible private previews. Run `npm ci` and `npm run vendor` to refresh the bundled JS, WebAssembly and fonts. Run `npm test` to verify the model checksum, class mapping and preprocessing. For the end-to-end test, run `npx playwright install chromium` and `npm run test:browser` with the local server running. An installed Chrome also works by setting `BROWSER_CHANNEL=chrome`. The camera test uses synthetic browser input. Screenshots are written to the ignored `artifacts/` directory.

## Attribution

- Training and evaluation images: individual openly licensed photos found through [Openverse](https://openverse.org/). Creator, source page and license for every image are listed in `data/sources.csv`.
- The current five examples in `docs/samples/` are from Gary Thung and Mindy Yang's [TrashNet](https://github.com/garythung/trashnet) ([MIT license](docs/samples/LICENSE.txt)) and will be replaced by attributed web images.
- [Torchvision ResNet-18](https://docs.pytorch.org/vision/stable/models/generated/torchvision.models.resnet18.html), ImageNet-1K initialization. [ONNX Runtime Web](https://onnxruntime.ai/docs/tutorials/web/) provides CPU inference. DM Sans, Manrope and DM Serif Display are distributed by Fontsource. Notices are in `docs/vendor/`.
- The [homepage illustration](docs/assets/materials.png) was generated with OpenAI ImageGen using [this prompt](artwork.txt). It is interface artwork only and is excluded from training and evaluation.
