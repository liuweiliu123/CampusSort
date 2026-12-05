"""Download a pinned TrashNet archive and validate the human-assigned campus splits."""
import argparse
import csv
from collections import Counter
from hashlib import sha256
from pathlib import Path, PurePosixPath
from urllib.request import urlopen
from zipfile import ZipFile
import shutil
import sys

from .core import DATA, LABELS, SPLITS, open_rgb

URL = ("https://raw.githubusercontent.com/garythung/trashnet/"
       "6fa2b878c6c1b4304b91109070ce0edf9279bb31/data/dataset-resized.zip")
DIGEST = "0bf472790f8b20e5c950d5b5012a9d38af0d3392efd65f8ce171334fc16b07c2"
FIELDS = ["path", "label", "split", "source", "design_id", "item_id", "condition", "sha256"]
EXTS = {".jpg", ".jpeg", ".png", ".webp"}


def prepare_public():
    raw = DATA / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    archive = raw / "trashnet.zip"
    if not archive.exists():
        with urlopen(URL, timeout=90) as src, archive.with_suffix(".tmp").open("wb") as dst:
            shutil.copyfileobj(src, dst)
        archive.with_suffix(".tmp").replace(archive)
    if sha256(archive.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("TrashNet SHA-256 mismatch. Check data/raw/trashnet.zip and download again.")
    rows = []
    with ZipFile(archive) as zipped:
        for name in sorted(zipped.namelist()):
            parts = PurePosixPath(name).parts
            if len(parts) != 3 or parts[0] != "dataset-resized" or parts[1] not in LABELS:
                continue
            _, label, filename = parts
            if not filename.lower().endswith(".jpg") or filename.startswith("."):
                continue
            blob = zipped.read(name)
            dest = raw / "trashnet" / label / filename
            dest.parent.mkdir(exist_ok=True, parents=True)
            if not dest.exists() or dest.read_bytes() != blob:
                dest.write_bytes(blob)
            uid = "tn_" + dest.stem
            rows.append(dict(path=dest.relative_to(DATA).as_posix(), label=label, split="train",
                             source="trashnet", design_id=uid, item_id=uid,
                             condition="studio", sha256=sha256(blob).hexdigest()))
    if len(rows) != 2390:
        raise ValueError(f"Unexpected number of TrashNet images: {len(rows)}")
    # The upstream archive contains three byte-identical pairs with conflicting labels.
    by_hash = {}
    for row in rows:
        by_hash.setdefault(row["sha256"], set()).add(row["label"])
    unique = {r["sha256"]: r for r in rows if len(by_hash[r["sha256"]]) == 1}
    print(f"TrashNet: {len(rows)} candidate files, {len(rows) - len(unique)} excluded.")
    return list(unique.values())


def campus_rows(base=DATA):
    root = base / "campus"
    for split in SPLITS:
        for label in LABELS:
            (root / split / label).mkdir(parents=True, exist_ok=True)
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.name.startswith(".") or path.name.lower() in {"thumbs.db", "desktop.ini"}:
            continue
        parts = path.relative_to(root).parts
        if (len(parts) != 5 or parts[0] not in SPLITS or parts[1] not in LABELS
                or path.suffix.lower() not in EXTS or not path.resolve().is_relative_to(root.resolve())):
            raise ValueError(f"Expected split/label/design_id/item_id/photo.jpg, got {path}")
        split, label, design, item, _ = parts
        img = open_rgb(path)
        if min(img.size) < 32:
            raise ValueError(f"Image too small: {path}")
        yield dict(path=path.relative_to(base).as_posix(), label=label, split=split,
                   source="campus", design_id=design.casefold(), item_id=item.casefold(),
                   condition=path.stem.split("_")[0], sha256=sha256(path.read_bytes()).hexdigest())


def validate(rows):
    seen, groups, counts = {}, {}, Counter()
    for row in rows:
        split, label, source = row["split"], row["label"], row["source"]
        if label not in LABELS or split not in SPLITS or source not in {"campus", "trashnet"}:
            raise ValueError(f"Invalid manifest row: {row['path']}")
        if source == "trashnet" and split != "train":
            raise ValueError("TrashNet is training-only.")
        prior = seen.setdefault(row["sha256"], row)
        if prior is not row and (source == "campus" or prior["source"] == "campus"):
            raise ValueError(f"Repeated photo: {prior['path']} / {row['path']}")
        if source == "campus":
            for key in ["design_id", "item_id"]:
                value = row[key].strip().casefold()
                group = (split, label, row["design_id"].strip().casefold())
                if not value or groups.setdefault((key, value), group) != group:
                    raise ValueError(f"Conflicting split, label or design for {key}={value}")
        counts[(source, split, label)] += 1
    return counts


def read_rows():
    manifest = DATA / "manifest.csv"
    if not manifest.exists():
        raise ValueError("First run python -m src.prepare")
    with manifest.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    validate(rows)
    return rows


def require_coverage(rows, split):
    subset = [r for r in rows if r["source"] == "campus" and r["split"] == split]
    missing = set(LABELS) - {r["label"] for r in subset}
    if missing:
        raise ValueError(f"Missing campus {split} photos for {', '.join(sorted(missing))}. "
                         "See data/card.md. To fit the public-data demo, run python -m src.preview.")
    return subset


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    rows = prepare_public() + list(campus_rows())
    counts = validate(rows)
    manifest = DATA / "manifest.csv"
    with manifest.with_suffix(".tmp").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    manifest.with_suffix(".tmp").replace(manifest)
    print("Label order:", ", ".join(LABELS))
    for source, split in [("trashnet", "train"), *(("campus", s) for s in SPLITS)]:
        print(source, split, [counts[source, split, label] for label in LABELS])
    print("Distinct campus test items:", len({r["item_id"] for r in rows if r["split"] == "test"}))
    print("Saved", manifest)


if __name__ == "__main__":
    try:
        main()
    except ValueError as exc:
        sys.exit(str(exc))
