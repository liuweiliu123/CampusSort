"""Import one hand-found web image with its source and license record.

Example:
python -m src.collect --split test --label glass --design glass-jdoe --item glass_014 \
    --condition scene --page-url https://... --creator "J. Doe" --license by --license-version 2.0 \
    --query "glass jar recycling" photo.jpg
"""
import argparse
from datetime import date
from hashlib import sha256
from pathlib import Path
import re
import shutil
import sys

from .core import CFG, DATA, LABELS, SPLITS, open_rgb
from .dedup import dhash
from .prepare import EXTS, WEB, read_sources, validate, web_rows, write_sources


def safe_id(value):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", value) or re.fullmatch(
        r"CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9]", value, re.I
    ):
        raise argparse.ArgumentTypeError("Use a short alphanumeric ID such as glass_012.")
    return value.casefold()


def collect(split, label, design, item, condition, files, meta, base=DATA):
    if condition not in CFG["conditions"]:
        raise ValueError(f"condition must be one of {CFG['conditions']}")
    if meta.get("license", "").lower() not in CFG["licenses"] or not meta.get("page_url"):
        raise ValueError("Give --page-url and a supported --license (" + ", ".join(CFG["licenses"]) + ")")
    existing = list(web_rows(base))
    sources = read_sources(base)
    folder = base / WEB / split / label / design / item
    if not folder.resolve().is_relative_to((base / WEB).resolve()):
        raise ValueError("Invalid destination.")
    jobs, pending = [], []
    for file in files:
        if not file.is_file() or file.suffix.lower() not in EXTS:
            raise ValueError(f"Provide a JPG, PNG or WebP file: {file}")
        img = open_rgb(file)
        if min(img.size) < 64:
            raise ValueError(f"Image too small: {file}")
        dst = folder / f"{condition}_{file.stem}{file.suffix.lower()}"
        if dst.exists():
            raise ValueError(f"Filename already used for this item: {dst.name}")
        rel = dst.relative_to(base).as_posix()
        pending.append(dict(path=rel, label=label, split=split, source=WEB, design_id=design,
                            item_id=item, condition=condition, sha256=sha256(file.read_bytes()).hexdigest(),
                            dhash=f"{dhash(img):016x}"))
        sources[rel] = dict(meta, path=rel, label=label, split=split, design_id=design, item_id=item,
                            condition=condition, collected_on=meta.get("collected_on") or date.today().isoformat())
        jobs.append((file, dst))
    validate(existing + pending)
    folder.mkdir(parents=True, exist_ok=True)
    for source, dest in jobs:
        with source.open("rb") as src, dest.open("xb") as dst:
            shutil.copyfileobj(src, dst)
    write_sources(sources.values(), base)
    print(f"Imported {len(jobs)} image(s) to {folder}. Run python -m src.prepare after the last item.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--split", choices=SPLITS, required=True)
    parser.add_argument("--label", choices=LABELS, required=True)
    parser.add_argument("--design", type=safe_id, required=True,
                        help="Source group: same photographer series or same product page")
    parser.add_argument("--item", type=safe_id, required=True, help="A unique ID per pictured object")
    parser.add_argument("--condition", choices=CFG["conditions"], required=True)
    for name in ["page-url", "image-url", "creator", "creator-url", "license", "license-version",
                 "license-url", "title", "query", "provider", "collector", "notes"]:
        parser.add_argument(f"--{name}", default="")
    parser.add_argument("files", type=Path, nargs="+")
    args = vars(parser.parse_args())
    fixed = {k: args.pop(k) for k in ["split", "label", "design", "item", "condition", "files"]}
    meta = {k: v for k, v in args.items()}
    try:
        collect(**fixed, meta=meta)
    except (OSError, ValueError) as exc:
        sys.exit(str(exc))
