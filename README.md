# CampusSort

Identify paper, cardboard, plastic, metal or glass from one photo. The bilingual web app runs ResNet-18 locally with ONNX Runtime Web. It accepts a camera photo, a dropped file or a selected example. Photos are never posted to a server.

**Preview status.** The included model was fine-tuned on 2,384 public TrashNet images. It has not been evaluated on independent campus photos. The five example images are training examples. Their scores cannot establish test accuracy. The scanner always selects one of the five classes, including for unfamiliar objects.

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
.venv\Scripts\Activate.ps1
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

## Web development

Runtime assets are committed for reproducible private previews. Run `npm ci` and `npm run vendor` to refresh the bundled JS, WebAssembly and fonts. Run `npm test` to verify the model checksum, class mapping and preprocessing. For the end-to-end test, run `npx playwright install chromium` and `npm run test:browser` with the local server running. An installed Chrome also works by setting `BROWSER_CHANNEL=chrome`. The camera test uses synthetic browser input. Screenshots are written to the ignored `artifacts/` directory.

## Attribution

- Gary Thung and Mindy Yang, [TrashNet](https://github.com/garythung/trashnet). Five original examples and the [MIT license](docs/samples/LICENSE.txt) are in `docs/samples/`.
- [Torchvision ResNet-18](https://docs.pytorch.org/vision/stable/models/generated/torchvision.models.resnet18.html), ImageNet-1K initialization. [ONNX Runtime Web](https://onnxruntime.ai/docs/tutorials/web/) provides CPU inference. DM Sans, Manrope and DM Serif Display are distributed by Fontsource. Notices are in `docs/vendor/`.
- The homepage illustration was generated with OpenAI ImageGen. It is interface artwork only and is excluded from training and evaluation.
