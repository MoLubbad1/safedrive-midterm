"""Split the labeled State Farm images by driver."""
import argparse
import csv
import hashlib
import json
import random
import shutil
from pathlib import Path

CLASSES = [f'c{i}' for i in range(10)]


def check_split(root):
    root = Path(root)
    manifest = root / 'split.csv'
    with manifest.open() as f:
        rows = list(csv.DictReader(f))
    drivers = {}; files = set(); counts = {}
    for row in rows:
        split, label, name, driver = (row[k] for k in ('split', 'classname', 'img', 'subject'))
        if split not in ('train', 'val', 'test') or label not in CLASSES or Path(name).name != name:
            raise ValueError('Invalid split manifest entry')
        if drivers.setdefault(driver, split) != split:
            raise ValueError(f'Driver {driver} occurs in multiple splits')
        if name in files:
            raise ValueError(f'Duplicate image: {name}')
        files.add(name)
        if not (root / split / label / name).is_file():
            raise ValueError(f'Missing image: {split}/{label}/{name}')
        counts[split, label] = counts.get((split, label), 0) + 1
    for split in ('train', 'val', 'test'):
        expected = {f"{r['classname']}/{r['img']}" for r in rows if r['split'] == split}
        actual = {str(p.relative_to(root / split)) for p in (root / split).rglob('*') if p.is_file()}
        if expected != actual or any(counts.get((split, label), 0) == 0 for label in CLASSES):
            raise ValueError(f'{split} must match the manifest and contain all ten classes')
    return hashlib.sha256(manifest.read_bytes()).hexdigest()


def prepare(images, metadata, output, seed=42, link=False):
    with Path(metadata).open() as f:
        rows = list(csv.DictReader(f))
    subjects = sorted({r['subject'] for r in rows})
    if len(subjects) < 6:
        raise ValueError('At least six drivers are needed for three splits')
    random.Random(seed).shuffle(subjects)
    n = max(1, round(len(subjects) * .15))
    groups = {'test': subjects[:n], 'val': subjects[n:2*n], 'train': subjects[2*n:]}
    assignment = {driver: split for split, drivers in groups.items() for driver in drivers}
    output = Path(output)
    if output.exists():
        raise ValueError('Output already exists; choose a new directory to avoid mixing splits')
    seen = set()
    for row in rows:
        label, name = row['classname'], row['img']
        if label not in CLASSES or Path(name).name != name or name in seen:
            raise ValueError('Invalid or duplicate image in metadata')
        if not (Path(images) / label / name).is_file():
            raise ValueError(f'Missing source image: {label}/{name}')
        seen.add(name)
    for split in groups:
        labels = {r['classname'] for r in rows if assignment[r['subject']] == split}
        if labels != set(CLASSES):
            raise ValueError(f'{split} does not contain all ten classes')
    output.mkdir(parents=True)
    with (output / 'split.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=['subject', 'classname', 'img', 'split'])
        writer.writeheader()
        for row in rows:
            split = assignment[row['subject']]
            dest = output / split / row['classname'] / row['img']
            dest.parent.mkdir(parents=True, exist_ok=True)
            source = Path(images) / row['classname'] / row['img']
            if link:
                dest.symlink_to(source.resolve())
            else:
                shutil.copy2(source, dest)
            writer.writerow({k: row[k] for k in ('subject', 'classname', 'img')} | {'split': split})
    digest = check_split(output)
    (output / 'split_info.json').write_text(json.dumps({'seed': seed, 'drivers': groups,
        'images': len(rows), 'manifest_sha256': digest}, indent=2))
    print(f'Prepared {len(rows)} images from {len(subjects)} drivers in {output}')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--images', type=Path, required=True, help='Labeled imgs/train folder')
    p.add_argument('--metadata', type=Path, required=True, help='driver_imgs_list.csv')
    p.add_argument('--output', type=Path, default=Path('data/split'))
    p.add_argument('--seed', type=int, default=42)
    p.add_argument('--link', action='store_true', help='Link to images instead of copying them')
    args = p.parse_args()
    prepare(args.images, args.metadata, args.output, args.seed, args.link)
