# SafeDrive midterm

Midterm-stage reconstruction of our team's distracted-driving classifier.
This repository is assembled now from the team's existing code; its commits
record this reconstruction, not the original experiment timeline.

Team: Vamshi Pagidi, Benjamin Joseph, and Mo Lubbad.

Source: [vpagidi6/Safedrive](https://github.com/vpagidi6/Safedrive).
The baseline training script comes from commit
`1cbe42d36a802c4d0fe8b41ce37985e0a8eb908c`, where it was stored at
`training/train_model.py`. It is no longer present in the source's current branch.
The upstream license is retained unchanged in `LICENSE`.

The midterm scope is State Farm data, 64 x 64 grayscale inputs, and a baseline
CNN training setup. Model comparisons, robustness experiments, test-set
evaluation, and application integration are outside this snapshot.

No dataset, trained weights, or measured experiment results are included.
Having the training script here does not establish that a training run occurred.

## Run the baseline

Use Python 3.11 or 3.12 and install `requirements.txt` in a virtual environment.
Place the State Farm images in `data/train/c0` through `c9` and
`data/val/c0` through `c9`. Split by driver, not by individual images.
The script reads these folders; it does not create or verify driver splits.
Do not use the final test images for validation or tuning.

```sh
python -m pip install -r requirements.txt
python training/train_model.py --epochs 5
```

Inputs are grayscale, resized to 64 x 64, and scaled to [0, 1]. Class order is
fixed as c0 through c9. The original CNN layers are retained. Training uses Adam
at 0.001, batch size 32, and seed 42. No augmentation is applied in this baseline.
Validation loss controls early stopping and checkpoint selection. Model files
and the epoch log are written to `outputs/` and are not tracked in Git.

The original script also included augmentation, final test evaluation, and
deployment-format exports. Those are omitted here to match the midterm scope.
Dataset split verification and full training remain dependent on the team's
actual dataset; no accuracy claim is made by this reconstruction.

## Smoke checks

`python -m unittest discover -s tests -v` checks input shape, class order,
pixel scaling, output shape, and one training batch using synthetic images.
It does not measure distracted-driving recognition performance.
