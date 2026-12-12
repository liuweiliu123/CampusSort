"""Rebuild the reviewed split from archived records and explicit review decisions.

This module never reads model predictions or metrics. Existing test photographs
can only stay in test or be excluded; they cannot become training/validation data.
"""
import argparse
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import json

from .core import DATA, LABELS, ROOT, save_json
from .grouping import canonical_author, connected_groups, record_id

ARCHIVE = ROOT / "archive/initial_2026_12_11"


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def write_csv(path, rows, fields=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields or list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def revise(original, decisions):
    families = {}
    known = {record_id(row) for row in original}
    referenced = set(decisions["exclude"]) | set(decisions["relabel"])
    for family, info in decisions["product_families"].items():
        for uid in info["records"]:
            if uid in families:
                raise ValueError(f"Repeated product annotation: {uid}")
            families[uid] = family
            referenced.add(uid)
    if referenced - known:
        raise ValueError(f"Unknown review IDs: {sorted(referenced - known)}")
    rows, audit = [], []
    for original_row in original:
        row = dict(original_row)
        uid = record_id(row)
        note = decisions["exclude"].get(uid, "")
        entry = dict(source_id=uid, sha256=row["sha256"], original_split=row["split"],
                     original_label=row["label"], revised_split="excluded" if note else row["split"],
                     revised_label=row["label"], reason=note, author_id=canonical_author(row.get("creator")),
                     product_family=families.get(uid, ""), group_id="")
        audit.append(entry)
        if note:
            continue
        correction = decisions["relabel"].get(uid)
        if correction:
            row["label"] = correction["label"]
            entry["revised_label"] = row["label"]
            entry["reason"] = correction["reason"]
            if row["source"] != "trashnet":
                row["path"] = f"curated/{row['split']}/{row['label']}/{row['item_id']}.jpg"
        row.update(author_id=entry["author_id"], product_family=entry["product_family"])
        rows.append(row)
    by_uid = {entry["source_id"]: entry for entry in audit}
    groups = connected_groups(rows)
    priority = {"train": 0, "val": 1, "test": 2}
    highest = defaultdict(lambda: -1)
    for row, group in zip(rows, groups):
        highest[group] = max(highest[group], priority[row["split"]])
    retained = []
    for row, group in zip(rows, groups):
        entry = by_uid[record_id(row)]
        entry["group_id"] = group
        if priority[row["split"]] < highest[group]:
            entry["revised_split"] = "excluded"
            entry["reason"] = "Author/product cluster overlaps a more protected original split; remove this lower-priority record"
            continue
        row["design_id"] = group
        row["grouping_basis"] = "connected legacy-design/canonical-author/reviewed-product cluster; physical identity unverified"
        retained.append(row)
    return retained, audit


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    original = read_csv(ARCHIVE / "data/collection.csv")
    decisions_path = DATA / "review_decisions.json"
    decisions = json.loads(decisions_path.read_text(encoding="utf-8"))
    rows, audit = revise(original, decisions)
    from .prepare import validate, require_coverage
    validate(rows)
    for split in ["train", "val", "test"]:
        require_coverage(rows, split)
    write_csv(DATA / "collection.csv", rows)
    write_csv(DATA / "revision_audit.csv", audit)
    exclusions = read_csv(ARCHIVE / "data/exclusions.csv")
    exclusions += [dict(source_id=x["source_id"], reason=x["reason"])
                   for x in audit if x["revised_split"] == "excluded"]
    write_csv(DATA / "exclusions.csv", exclusions)
    counts = Counter((r["split"], r["label"]) for r in rows)
    split_counts = [dict(label=label,
                         **{split: counts[split, label] for split in ["train", "val", "test"]},
                         **{f"{split}_groups": len({r["design_id"] for r in rows if r["split"] == split and r["label"] == label})
                            for split in ["val", "test"]}) for label in LABELS]
    write_csv(DATA / "split_counts.csv", split_counts)
    # Preserve original library snapshots; update the authoritative membership map.
    repository = ROOT.parents[1]
    by_sha = {r["sha256"]: r for r in rows}
    audit_sha = {r["sha256"]: r for r in audit}
    members = []
    for library in ["CampusSort_candidate_library", "CampusSort_final_test_selected"]:
        for image in read_csv(repository / "datasets" / library / "manifest.csv"):
            row = by_sha.get(image["sha256"])
            entry = audit_sha.get(image["sha256"])
            note = "" if row else entry["reason"] if entry else next(x["reason"] for x in exclusions if x["source_id"] == image["source_id"])
            members.append(dict(library=library, number=image["number"], relative_path=image["relative_path"],
                                source_id=image["source_id"], sha256=image["sha256"],
                                experiment_split=row["split"] if row else "excluded", exclusion_note=note,
                                original_label=image["class"], experiment_label=row["label"] if row else ""))
    write_csv(repository / "datasets/experiment_membership.csv", members)
    old_protocol = json.loads((ARCHIVE / "data/protocol.json").read_text())
    protocol = dict(revision="post_review_v1", original_pr_head="dfe48b5c58e1cbfbd34d43a48ca81644f4592595",
                    public_archive_sha256=old_protocol["public_archive_sha256"],
                    decision_sha256=sha256(decisions_path.read_bytes()).hexdigest(),
                    collection_sha256=sha256((DATA / "collection.csv").read_bytes()).hexdigest(),
                    counts=dict(Counter(r["split"] for r in rows)), sources=dict(Counter(r["source"] for r in rows)),
                    review_exclusions=sum(x["revised_split"] == "excluded" for x in audit),
                    corrected_labels=list(decisions["relabel"]),
                    split_policy="Keep original test membership except source/rule-based exclusions; remove lower-priority train/val overlaps. Never move old test into train/val.",
                    grouping="Connected components of preserved design IDs, canonical authors across all materials, and explicitly reviewed product families.",
                    grouping_limitation="Manual identity matching is not exhaustive; unlabelled, unreadable or unrecognized products may remain. Groups are not verified physical objects.",
                    interval="Paired unstratified cluster bootstrap over complete source/product clusters, including clusters with multiple materials; 2000 draws.",
                    evaluation_status="Post-review re-evaluation of an already-inspected web set, not a new blind test.",
                    selection_uses_test_predictions=False)
    save_json(DATA / "protocol.json", protocol)
    print(json.dumps(protocol, indent=2))


if __name__ == "__main__":
    main()
