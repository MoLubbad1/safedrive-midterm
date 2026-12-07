"""Select a checkpoint using validation accuracy, breaking ties with macro F1."""
import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path

import numpy as np
from tensorflow import keras

from training.evaluate import load_image, metrics
from training.prepare_data import CLASSES, check_split


def score(run, root, rows, digest):
    config = json.loads((run / 'config.json').read_text())
    if config['manifest_sha256'] != digest or config['classes'] != CLASSES:
        raise ValueError(f'Incompatible split or classes for {run}')
    model = keras.models.load_model(run / 'best_model.keras', compile=False)
    shape = tuple(model.input_shape[1:])
    predictions = []
    for offset in range(0, len(rows), 32):
        batch = rows[offset:offset + 32]
        images = [load_image(root / 'val' / r['classname'] / r['img'], shape, 'clean', None)
                  for r in batch]
        predictions.extend(model(np.stack(images), training=False).numpy().argmax(axis=1))
    actual = [CLASSES.index(r['classname']) for r in rows]
    correct = np.equal(actual, predictions)
    drivers = defaultdict(list)
    for row, hit in zip(rows, correct):
        drivers[row['subject']].append(hit)
    report = metrics(actual, predictions)
    return dict(run=str(run), accuracy=float(correct.mean()), macro_f1=report['macro avg']['f1-score'],
                safe_driving_recall=report['c0']['recall'],
                driver_accuracy={d: float(np.mean(hits)) for d, hits in drivers.items()})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data-dir', type=Path, default=Path('data/split'))
    parser.add_argument('--runs', type=Path, nargs='+', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    digest = check_split(args.data_dir)
    with (args.data_dir / 'split.csv').open() as f:
        rows = [r for r in csv.DictReader(f) if r['split'] == 'val']
    scores = [score(run, args.data_dir, rows, digest) for run in args.runs]
    winner = max(scores, key=lambda s: (s['accuracy'], s['macro_f1']))
    summary = json.dumps(dict(selected=winner['run'], manifest_sha256=digest, validation=scores), indent=2)
    print(summary)
    args.output.write_text(summary)
