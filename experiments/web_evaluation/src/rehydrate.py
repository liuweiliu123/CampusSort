"""Reconstruct reviewed image paths from the checked-in library and public photos."""
import argparse
from pathlib import Path
import shutil

from .core import DATA, ROOT
from .protocol import digest, verify_photos
from .revise_data import read_csv


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--public-root', type=Path, required=True,
                        help='Extracted pinned TrashNet dataset-resized directory (contains paper/, glass/, etc.)')
    args = parser.parse_args()
    library = ROOT.parents[1] / 'datasets/CampusSort_candidate_library'
    candidates = {r['sha256']: library / r['relative_path'] for r in read_csv(library / 'manifest.csv')}
    rows = read_csv(DATA / 'collection.csv')
    for row in rows:
        destination = DATA / row['path']
        if not destination.resolve().is_relative_to(DATA.resolve()):
            raise ValueError('Image destination is outside the experiment data directory')
        if destination.exists() and digest(destination) == row['sha256']:
            continue
        source = (args.public_root / row['label'] / Path(row['path']).name
                  if row['source'] == 'trashnet' else candidates[row['sha256']])
        if not source.is_file() or digest(source) != row['sha256']:
            raise ValueError(f'Missing or changed source image: {source}')
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)
    verify_photos(rows)
    print(f'Reconstructed and verified {len(rows)} images.')


if __name__ == '__main__':
    main()
