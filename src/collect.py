"""Import one physical item's photos without renaming or moving the originals."""
import argparse
from hashlib import sha256
from pathlib import Path
import re
import shutil
import sys

from .core import DATA, LABELS, SPLITS, open_rgb
from .prepare import EXTS, campus_rows, read_rows, validate


def safe_id(value):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", value) or re.fullmatch(
        r"CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9]", value, re.I
    ):
        raise argparse.ArgumentTypeError("Use a short alphanumeric ID such as glass_012.")
    return value.casefold()


def collect(split, label, design, item, files, base=DATA):
    existing = list(campus_rows(base))
    if base == DATA and (DATA / "manifest.csv").exists():
        existing.extend(row for row in read_rows() if row["source"] == "trashnet")
    folder = base / "campus" / split / label / design / item
    if not folder.resolve().is_relative_to((base / "campus").resolve()):
        raise ValueError("Invalid destination.")
    jobs, pending, names = [], [], set()
    for file in files:
        if not file.is_file() or file.suffix.lower() not in EXTS:
            raise ValueError(f"Provide a JPG, PNG or WebP file: {file}")
        if min(open_rgb(file).size) < 32:
            raise ValueError(f"Image too small: {file}")
        dst = folder / file.name
        if dst.exists() or file.name.casefold() in names:
            raise ValueError(f"Filename already used for this item: {file.name}")
        names.add(file.name.casefold())
        pending.append(dict(path=dst.relative_to(base).as_posix(), label=label, split=split,
                            source="campus", design_id=design, item_id=item,
                            condition=file.stem.split("_")[0], sha256=sha256(file.read_bytes()).hexdigest()))
        jobs.append((file, dst))
    validate(existing + pending)
    folder.mkdir(parents=True, exist_ok=True)
    for source, dest in jobs:
        with source.open("rb") as src, dest.open("xb") as dst:
            shutil.copyfileobj(src, dst)
    print(f"Imported {len(jobs)} photos to {folder}. Run python -m src.prepare after the last item.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=SPLITS, required=True)
    parser.add_argument("--label", choices=LABELS, required=True)
    parser.add_argument("--design", type=safe_id, required=True, help="Same ID for visually near-identical products")
    parser.add_argument("--item", type=safe_id, required=True, help="A unique ID per physical item")
    parser.add_argument("files", type=Path, nargs="+")
    try:
        collect(**vars(parser.parse_args()))
    except (OSError, ValueError) as exc:
        sys.exit(str(exc))
