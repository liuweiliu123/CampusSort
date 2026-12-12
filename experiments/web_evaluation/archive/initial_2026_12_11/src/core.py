"""Shared paths, label order, image transforms and reproducibility."""
from pathlib import Path
import json
import os
import random

import numpy as np
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
RUN = ROOT / "artifacts"
RESULTS = ROOT / "results"
DOCS = ROOT / "docs"
CFG = json.loads((ROOT / "configs/default.json").read_text(encoding="utf-8"))
LABELS = CFG["classes"]
SPLITS = ("train", "val", "test")


def save_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")


def open_rgb(path):
    with Image.open(path) as img:
        return ImageOps.exif_transpose(img).convert("RGB")


def setup(seed=None):
    import torch
    seed = CFG["seed"] if seed is None else seed
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    threads = min(6, os.cpu_count() or 1)
    torch.set_num_threads(threads)
    if os.name == "nt":
        # Avoid legacy WMIC probing on current Windows versions when fitting kNN.
        os.environ.setdefault("LOKY_MAX_CPU_COUNT", str(threads))
    torch.backends.cudnn.deterministic = True
    torch.backends.cudnn.benchmark = False
    RUN.mkdir(exist_ok=True)
    RESULTS.mkdir(exist_ok=True)
    return torch.device("cuda" if torch.cuda.is_available() else "cpu")


def transforms(augment=False):
    from torchvision import transforms as T
    cfg = CFG["image"]
    stages = [T.Resize(cfg["resize"], interpolation=T.InterpolationMode.BILINEAR)]
    if augment:
        stages += [T.RandomCrop(cfg["crop"]), T.RandomHorizontalFlip(),
                   T.ColorJitter(brightness=0.15, contrast=0.15, saturation=0.1)]
    else:
        stages += [T.CenterCrop(cfg["crop"])]
    return T.Compose(stages + [T.ToTensor(), T.Normalize(cfg["mean"], cfg["std"])])
