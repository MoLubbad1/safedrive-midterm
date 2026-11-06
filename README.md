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
