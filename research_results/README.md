# Experiment results

These are the measured results from our CS566 Kaggle run, completed December 7, 2026. The run used TensorFlow 2.20.0 and a Kaggle T4 GPU environment. The original downloaded archive is `safedrive_results.zip`.

## Setup

State Farm has 22,424 labeled images from 26 drivers. Seed 42 assigns 18 drivers (15,457 images) to training, four (3,915 images) to validation, and four (3,052 images) to testing. Drivers do not overlap. All experiments use the same split and ten classes. Kaggle's unlabeled competition test set is not used.

The CNN takes 64 × 64 grayscale images. MobileNetV2 takes 128 × 128 RGB images, uses ImageNet weights, and trains only its classification head. Augmentation uses rotations, shifts, and zooms without horizontal flips. Runs use Adam at 0.001, batch size 32, up to 30 epochs, validation-loss checkpoint selection, learning-rate reduction, and early stopping. The two CNN runs stopped after 12 epochs; MobileNetV2 stopped after 14. The selected checkpoints are from epochs 2, 2, and 4 respectively.

## Held-out results

| Model | Accuracy | Macro precision | Macro recall | Macro F1 | Forward pass |
| --- | ---: | ---: | ---: | ---: | ---: |
| CNN | 12.32% | 1.23% | 10.00% | 2.19% | 19.81 ms |
| CNN + augmentation | 12.32% | 1.23% | 10.00% | 2.19% | 19.64 ms |
| MobileNetV2 + augmentation | 43.87% | 52.93% | 44.77% | 43.57% | 158.76 ms |

Timing is the median of 30 single-image forward passes after five warmups. It excludes loading, resizing, networking, and dashboard updates. It measures this evaluation implementation, not an optimized deployment or the complete app.

## Robustness

| Model | Clean | Half brightness | 1.5× brightness | Gaussian noise |
| --- | ---: | ---: | ---: | ---: |
| CNN | 12.32% | 13.37% | 12.32% | 12.32% |
| CNN + augmentation | 12.32% | 12.32% | 12.32% | 12.32% |
| MobileNetV2 + augmentation | 43.87% | 33.52% | 38.56% | 16.81% |

Entries are accuracy. Perturbations are applied after resizing. Noise has standard deviation 15 on the 0–255 scale; all values are clipped to that range.

## Findings and limitations

Both CNN runs failed to learn useful class distinctions. On clean test images, each predicts `c0` (safe driving) for every image. Their 12.32% accuracy is the fraction of test images in that class. The flat training and validation curves support treating these as failed training runs, not successful distracted-driving detectors. Augmentation did not fix this failure. The exact cause has not been established; a lower initial learning rate is a possible follow-up, not a tested improvement.

MobileNetV2 learned useful features but still made many errors on unseen drivers. Its best validation accuracy was 53.21%; training accuracy continued rising while validation loss worsened. The selected checkpoint uses the lowest validation loss. Brightness changes and especially noise reduced test accuracy. The comparison also changes image size and color, so it does not isolate architecture alone.

This is one fixed split and one seed, without confidence intervals or repeated trials. These results do not reproduce earlier accuracy claims for the team's bundled demo model, which was not evaluated in this experiment. The research checkpoints do not replace the demo model. These results support a research discussion, not a claim that the system is ready for real-driver safety use.

## Files

- `results/comparison.csv`: all 12 model/condition comparisons.
- `results/<run>/`: per-class metrics, per-image predictions, confusion matrices, training curves, examples, and evaluation settings.
- `outputs/<run>/`: training logs and configuration.
- `data/split/`: image/driver split manifest and split summary.
- `provenance.json`: source run and archive checksum.

The full image dataset and model checkpoint files are not included here. Checkpoints remain in the saved Kaggle run. The repository notebook contains the code to reproduce the experiment.
