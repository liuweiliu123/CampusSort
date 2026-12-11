"""Export a browser-ready float32 network, verifying ONNX logits before replacing the demo."""
import argparse
from hashlib import sha256
import json

import numpy as np
import onnx
import onnxruntime as ort
import torch

from .core import CFG, DOCS, LABELS, RUN, open_rgb, save_json, setup, transforms
from .models import restore


def export(name):
    setup()
    model, info = restore(name)
    example = torch.zeros(1, 3, CFG["image"]["crop"], CFG["image"]["crop"])
    dest = DOCS / "model.onnx"
    pending = dest.with_suffix(".onnx.tmp")
    torch.onnx.export(model, example, str(pending), input_names=["photo"], output_names=["logits"],
                      opset_version=17, dynamo=False, external_data=False)
    onnx.checker.check_model(str(pending))
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 3
    runtime = ort.InferenceSession(pending.read_bytes(), sess_options=opts, providers=["CPUExecutionProvider"])
    checks = {}
    for path in sorted((DOCS / "samples").glob("*.jpg")):
        x = transforms()(open_rgb(path)).unsqueeze(0)
        with torch.no_grad():
            logits = model(x).numpy()
        ort_logits = runtime.run(None, {"photo": x.numpy()})[0]
        np.testing.assert_allclose(ort_logits, logits, atol=0.0001, rtol=0.0001)
        checks[path.name] = {"label": LABELS[int(ort_logits.argmax())],
                             "scores": torch.softmax(torch.tensor(ort_logits[0]), 0).tolist(),
                             "max_logit_error": float(np.abs(logits - ort_logits).max())}
    if len(checks) < 5:
        raise ValueError("Need the five shipped smoke-test photos for export verification.")
    pending.replace(dest)
    config = {"version": 1, "stage": info["stage"], "labels": LABELS, "image": CFG["image"],
              "source": info["source"], "images": info["images"], "name": "ResNet-18",
              "sha256": sha256(dest.read_bytes()).hexdigest(), "bytes": dest.stat().st_size}
    save_json(DOCS / "model.json", config)
    save_json(RUN / "export_checks.json", checks)
    print(json.dumps(config, indent=2))
    for file, check in checks.items():
        print(file, check["label"], f"max logit difference {check['max_logit_error']:.2g}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=["preview", "finetuned"], default="preview")
    export(parser.parse_args().model)
