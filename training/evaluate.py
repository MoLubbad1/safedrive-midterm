"""Evaluate saved experiments on all held-out images and save report figures."""
import argparse
import csv
import hashlib
import json
import platform
import time
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image
from tensorflow import keras
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from training.prepare_data import CLASSES, check_split


def load_image(path, shape, condition, rng):
    h, w, channels = shape
    with Image.open(path) as image:
        image = image.convert('L' if channels == 1 else 'RGB')
        x = np.asarray(image.resize((w, h), Image.Resampling.NEAREST), dtype=np.float32)
    if channels == 1:
        x = x[..., None]
    if condition == 'dark': x *= .5
    if condition == 'bright': x *= 1.5
    if condition == 'noise': x += rng.normal(0, 15, x.shape).astype(np.float32)
    return np.clip(x, 0, 255)


def metrics(y, pred):
    return classification_report(y, pred, labels=list(range(10)), target_names=CLASSES,
                                 output_dict=True, zero_division=0)


def save_csv(path, rows):
    with path.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader(); writer.writerows(rows)


def evaluate(run, root, rows, digest, output):
    config = json.loads((run / 'config.json').read_text())
    if config['manifest_sha256'] != digest or config['classes'] != CLASSES:
        raise ValueError('The evaluation split or class order differs from training')
    checkpoint = run / 'best_model.keras'
    model = keras.models.load_model(checkpoint, compile=False)
    shape = tuple(model.input_shape[1:])
    y = np.array([CLASSES.index(r['classname']) for r in rows])
    paths = [root / 'test' / r['classname'] / r['img'] for r in rows]
    sample = load_image(paths[0], shape, 'clean', np.random.default_rng(42))[None]
    for _ in range(5): model(sample, training=False).numpy()
    times = []
    for _ in range(30):
        start = time.perf_counter(); model(sample, training=False).numpy()
        times.append((time.perf_counter()-start)*1000)
    directory = output / run.name
    directory.mkdir()
    summaries = []
    for condition in ('clean', 'dark', 'bright', 'noise'):
        rng = np.random.default_rng(42); predictions = []; confidences = []
        for start in range(0, len(paths), 32):
            x = np.stack([load_image(p, shape, condition, rng) for p in paths[start:start+32]])
            probabilities = model(x, training=False).numpy()
            predictions.extend(probabilities.argmax(axis=1).tolist())
            confidences.extend(probabilities.max(axis=1).tolist())
        report = metrics(y, predictions)
        (directory / f'{condition}_metrics.json').write_text(json.dumps(report, indent=2))
        save_csv(directory / f'{condition}_predictions.csv', [dict(image=r['img'],
            driver=r['subject'], actual=r['classname'], predicted=CLASSES[pred], confidence=float(conf))
            for r, pred, conf in zip(rows, predictions, confidences)])
        summaries.append(dict(run=run.name, model=config['model'], augment=config['augment'],
            condition=condition, images=len(y), accuracy=accuracy_score(y, predictions),
            macro_precision=report['macro avg']['precision'], macro_recall=report['macro avg']['recall'],
            macro_f1=report['macro avg']['f1-score'], median_inference_ms=float(np.median(times))))
        if condition == 'clean':
            cm = confusion_matrix(y, predictions, labels=list(range(10)))
            np.savetxt(directory / 'confusion_matrix.csv', cm, delimiter=',', fmt='%d')
            fig, ax = plt.subplots(figsize=(8,7)); ax.imshow(cm, cmap='Blues')
            ax.set(xticks=range(10), yticks=range(10), xticklabels=CLASSES, yticklabels=CLASSES,
                   xlabel='Predicted class', ylabel='Actual class', title=run.name)
            for i in range(10):
                for j in range(10): ax.text(j,i,str(cm[i,j]),ha='center',va='center',
                                           color='white' if cm[i,j]>cm.max()/2 else 'black')
            fig.tight_layout(); fig.savefig(directory/'confusion_matrix.png'); plt.close(fig)
            pred = np.array(predictions)
            selected = list(np.flatnonzero(pred==y)[:3]) + list(np.flatnonzero(pred!=y)[:3])
            fig, axes = plt.subplots(2,3,figsize=(10,6))
            for ax in axes.flat: ax.axis('off')
            for ax, idx in zip(axes.flat, selected):
                with Image.open(paths[idx]) as image: ax.imshow(image)
                ax.set_title(f'True: {CLASSES[y[idx]]}; predicted: {CLASSES[pred[idx]]}')
            fig.tight_layout(); fig.savefig(directory/'examples.png'); plt.close(fig)
    provenance = dict(config=config, checkpoint_sha256=hashlib.sha256(checkpoint.read_bytes()).hexdigest(),
        manifest_sha256=digest, platform=platform.platform(), processor=platform.processor(),
        timing='30 single-image forward passes after 5 warmups; excludes file loading and resizing',
        p95_inference_ms=float(np.percentile(times,95)), noise_seed=42,
        conditions={'dark':'brightness x0.5','bright':'brightness x1.5',
                    'noise':'Gaussian noise, standard deviation 15 on 0..255 pixels; clipped'})
    (directory/'evaluation.json').write_text(json.dumps(provenance,indent=2))
    with (run/'training_log.csv').open() as f: history=list(csv.DictReader(f))
    fig, axes=plt.subplots(1,2,figsize=(10,4))
    for ax, metric in zip(axes, ('accuracy','loss')):
        for key in (metric, 'val_'+metric): ax.plot([int(r['epoch'])+1 for r in history],
                                                  [float(r[key]) for r in history],label=key)
        ax.set(xlabel='Epoch',ylabel=metric); ax.legend()
    fig.tight_layout(); fig.savefig(directory/'training_curves.png'); plt.close(fig)
    return summaries


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--data-dir',type=Path,default=Path('data/split'))
    p.add_argument('--runs',type=Path,nargs='+',required=True)
    p.add_argument('--output',type=Path,default=Path('results'))
    args=p.parse_args()
    if args.output.exists(): p.error('Choose a new output directory to preserve earlier results')
    if len({r.name for r in args.runs}) != len(args.runs): p.error('Run folder names must be unique')
    digest=check_split(args.data_dir)
    with (args.data_dir/'split.csv').open() as f:
        rows=sorted([r for r in csv.DictReader(f) if r['split']=='test'],key=lambda r:r['img'])
    for run in args.runs:
        config=json.loads((run/'config.json').read_text())
        if config['manifest_sha256']!=digest: p.error('All runs must use the same split')
        for name in ('best_model.keras','training_log.csv'):
            if not (run/name).is_file(): p.error(f'Missing {run/name}')
    args.output.mkdir(parents=True)
    summaries=[]
    for run in args.runs: summaries.extend(evaluate(run,args.data_dir,rows,digest,args.output))
    save_csv(args.output/'comparison.csv',summaries)
    print(f'Saved evaluation of {len(rows)} held-out images per run to {args.output}')


if __name__ == '__main__':
    main()
