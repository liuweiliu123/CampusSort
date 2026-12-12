"""Build data/manifest.csv from self-collected web images and validate the splits.

Every image lives at data/web/{split}/{label}/{design_id}/{item_id}/{condition}_{name}.jpg
and has one row in data/sources.csv recording where it came from and its license.
No ready-made ML dataset is used.
"""
import argparse
import csv
from collections import Counter
from hashlib import sha256
import sys

from .core import CFG, DATA, LABELS, SPLITS, open_rgb
from .dedup import dhash, near_duplicates

FIELDS = ["path", "label", "split", "source", "design_id", "item_id", "condition", "sha256", "dhash"]
SOURCE_FIELDS = ["path", "label", "split", "design_id", "item_id", "condition", "provider", "page_url",
                 "image_url", "creator", "creator_url", "license", "license_version", "license_url",
                 "title", "query", "collected_on", "collector", "notes"]
EXTS = {".jpg", ".jpeg", ".png", ".webp"}
WEB = "web"


def read_sources(base=DATA):
    path = base / "sources.csv"
    if not path.exists():
        return {}
    with path.open(encoding="utf-8", newline="") as f:
        return {row["path"]: row for row in csv.DictReader(f)}


def write_sources(rows, base=DATA):
    path = base / "sources.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=SOURCE_FIELDS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(sorted(rows, key=lambda r: r["path"]))
    tmp.replace(path)


def web_rows(base=DATA):
    root = base / WEB
    sources = read_sources(base)
    for split in SPLITS:
        for label in LABELS:
            (root / split / label).mkdir(parents=True, exist_ok=True)
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.name.startswith(".") or path.name.lower() in {"thumbs.db", "desktop.ini"}:
            continue
        parts = path.relative_to(root).parts
        if (len(parts) != 5 or parts[0] not in SPLITS or parts[1] not in LABELS
                or path.suffix.lower() not in EXTS or not path.resolve().is_relative_to(root.resolve())):
            raise ValueError(f"Expected split/label/design_id/item_id/condition_name.jpg, got {path}")
        split, label, design, item, _ = parts
        rel = path.relative_to(base).as_posix()
        condition = path.stem.split("_")[0]
        if condition not in CFG["conditions"]:
            raise ValueError(f"File name must start with {' or '.join(CFG['conditions'])}_: {rel}")
        record = sources.get(rel)
        if record is None:
            raise ValueError(f"No source record in data/sources.csv for {rel}")
        if record["license"].lower() not in CFG["licenses"] or not record["page_url"]:
            raise ValueError(f"Missing page URL or unsupported license for {rel}")
        img = open_rgb(path)
        if min(img.size) < 64:
            raise ValueError(f"Image too small: {rel}")
        yield dict(path=rel, label=label, split=split, source=WEB, design_id=design.casefold(),
                   item_id=item.casefold(), condition=condition,
                   sha256=sha256(path.read_bytes()).hexdigest(), dhash=f"{dhash(img):016x}")


def validate(rows):
    seen, groups, counts = {}, {}, Counter()
    for row in rows:
        split, label = row["split"], row["label"]
        if label not in LABELS or split not in SPLITS or row["source"] != WEB:
            raise ValueError(f"Invalid manifest row: {row['path']}")
        prior = seen.setdefault(row["sha256"], row)
        if prior is not row:
            raise ValueError(f"Repeated photo: {prior['path']} / {row['path']}")
        for key in ["design_id", "item_id"]:
            value = row[key].strip().casefold()
            group = (split, label, row["design_id"].strip().casefold())
            if not value or groups.setdefault((key, value), group) != group:
                raise ValueError(f"Conflicting split, label or design for {key}={value}")
        counts[(split, label)] += 1
    hashed = [r for r in rows if r.get("dhash")]
    for a, b, bits in near_duplicates(hashed, CFG["near_duplicate_bits"]):
        if a["split"] != b["split"] or a["label"] != b["label"]:
            raise ValueError(f"Near-duplicate images across splits or labels ({bits} bits): "
                             f"{a['path']} / {b['path']}")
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
    subset = [r for r in rows if r["split"] == split]
    missing = set(LABELS) - {r["label"] for r in subset}
    if missing:
        raise ValueError(f"Missing {split} images for {', '.join(sorted(missing))}. See data/card.md.")
    return subset


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    rows = list(web_rows())
    counts = validate(rows)
    manifest = DATA / "manifest.csv"
    with manifest.with_suffix(".tmp").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    manifest.with_suffix(".tmp").replace(manifest)
    print("Label order:", ", ".join(LABELS))
    for split in SPLITS:
        target = CFG["targets"][split]
        print(f"{split:5s}", [counts[split, label] for label in LABELS], f"target {target} per class")
    conds = Counter((r["split"], r["condition"]) for r in rows)
    print("Conditions:", {f"{s}/{c}": n for (s, c), n in sorted(conds.items())})
    print("Distinct test source groups:", len({r["design_id"] for r in rows if r["split"] == "test"}))
    print("Saved", manifest)


if __name__ == "__main__":
    try:
        main()
    except ValueError as exc:
        sys.exit(str(exc))
