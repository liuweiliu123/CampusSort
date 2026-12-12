"""Validate collected training, validation and held-out web records."""
import argparse
import csv
from collections import Counter
import sys

from .core import DATA, LABELS, SPLITS
from .grouping import canonical_author

SOURCES = {'trashnet', 'curated_train', 'web'}


def validate(rows):
    seen, groups, counts = {}, {}, Counter()
    for row in rows:
        split, label, source = row['split'], row['label'], row['source']
        if label not in LABELS or split not in SPLITS or source not in SOURCES:
            raise ValueError(f"Invalid manifest record: {row['path']}")
        if source in {'trashnet', 'curated_train'} and split != 'train':
            raise ValueError('Prepared ML data is training-only.')
        if source == 'web' and split not in {'val', 'test'}:
            raise ValueError('Independent web pictures are reserved for validation/test.')
        prior = seen.setdefault(row['sha256'], row)
        if prior is not row:
            raise ValueError(f"Repeated image: {prior['path']} / {row['path']}")
        for key in ['design_id', 'item_id', 'author_id', 'product_family']:
            value = (canonical_author(row.get('creator')) if key == 'author_id'
                     else row.get(key, '').strip().casefold())
            if key == 'author_id' and row.get('author_id', value) != value:
                raise ValueError('Author ID disagrees with canonical source attribution.')
            if not value and key in {'author_id', 'product_family'}:
                continue
            group = (split, label, row['design_id'].strip().casefold()) if key == 'item_id' else split
            if not value or groups.setdefault((key, value), group) != group:
                raise ValueError(f'Conflicting split, label or design for {key}={value}')
        if source == 'web' and not (row.get('source_url') and row.get('license')):
            raise ValueError(f"Missing web provenance: {row['path']}")
        counts[(source, split, label)] += 1
    return counts


def read_rows():
    path = DATA / 'manifest.csv'
    if not path.is_file():
        raise ValueError('First run python -m src.prepare')
    with path.open(encoding='utf-8', newline='') as file:
        rows = list(csv.DictReader(file))
    validate(rows)
    return rows


def require_coverage(rows, split):
    subset = [r for r in rows if r['split'] == split and
              (split == 'train' or r['source'] == 'web')]
    missing = set(LABELS) - {r['label'] for r in subset}
    if missing:
        raise ValueError(f'Missing {split} images for {sorted(missing)}')
    return subset


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    with (DATA / 'collection.csv').open(encoding='utf-8', newline='') as file:
        rows = list(csv.DictReader(file))
    counts = validate(rows)
    from .protocol import verify_photos
    verify_photos(rows)
    for split in SPLITS:
        require_coverage(rows, split)
    with (DATA / 'manifest.csv').open('w', encoding='utf-8', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    for source in sorted(SOURCES):
        for split in SPLITS:
            values = [counts[source, split, label] for label in LABELS]
            if sum(values):
                print(source, split, dict(zip(LABELS, values)))
    print('Data identities and reviewed groups verified; post-review test membership fixed before model selection.')


if __name__ == '__main__':
    try:
        main()
    except ValueError as error:
        sys.exit(str(error))
