# SafeDrive experiment results

## Fine-tuning on the original driver split

The bundled 224 × 224 RGB MobileNetV2 classified 2,268 of 3,052 held-out images
correctly (74.31%). The original frozen MobileNetV2 classified 1,339 correctly
(43.87%). Safe-driving recall rose from 17.02% to 90.96%, and macro F1 rose
from 43.57% to 73.85%. Accuracy improved for all four held-out drivers, with
individual scores ranging from 59.2% to 88.2%.

| Validation candidate | Frozen backbone | After fine-tuning |
| --- | ---: | ---: |
| 128 × 128 RGB | 51.49% | 71.93% |
| 224 × 224 RGB | 58.42% | 78.77% |

Each local run used TensorFlow 2.16.2, seed 42, batch size 32 and the original
split manifest. We trained the classifier head for six epochs, then fine-tuned
from block 13 with Adam at 0.00001 for up to 12 epochs, keeping batch
normalization frozen. Validation loss selected the checkpoint within each run.
Validation accuracy selected the 224-pixel fine-tuned checkpoint from epoch 8.

| Held-out condition | Accuracy | Macro F1 |
| --- | ---: | ---: |
| Clean | 74.31% | 73.85% |
| Half brightness | 66.35% | 62.51% |
| 1.5× brightness | 70.28% | 69.95% |
| Gaussian noise | 51.21% | 49.57% |

The clean median forward pass took 40.19 ms on the local Mac GPU. The original
baselines below ran on a Kaggle T4. Timing excludes image decoding, resizing,
networking and storage. The follow-up reused the same four test drivers after
the baseline errors had been reviewed. An independent driver cohort would
give a stronger estimate of performance on new drivers.

The backend includes the exact evaluated checkpoint. Its SHA-256 checksum,
runtime, validation comparison, per-image predictions and training logs are
in the [fine-tuning records](fine_tuning/).

## Original Kaggle experiment

The original runs used TensorFlow 2.20.0 on a Kaggle T4 on December 7, 2026.

### Setup

State Farm has 22,424 labeled images from 26 drivers. Seed 42 assigns 18 drivers (15,457 images) to training, four (3,915 images) to validation, and four (3,052 images) to testing. Drivers do not overlap. All experiments use the same split and ten classes. Kaggle's unlabeled competition test set is not used.

The CNN takes 64 × 64 grayscale images. MobileNetV2 takes 128 × 128 RGB images, uses ImageNet weights, and trains only its classification head. Augmentation uses rotations, shifts, and zooms without horizontal flips. Runs use Adam at 0.001, batch size 32, up to 30 epochs, validation-loss checkpoint selection, learning-rate reduction, and early stopping. The two CNN runs stopped after 12 epochs; MobileNetV2 stopped after 14. The selected checkpoints are from epochs 2, 2, and 4 respectively.

### Held-out results

| Model | Accuracy | Macro precision | Macro recall | Macro F1 | Forward pass |
| --- | ---: | ---: | ---: | ---: | ---: |
| CNN | 12.32% | 1.23% | 10.00% | 2.19% | 19.81 ms |
| CNN + augmentation | 12.32% | 1.23% | 10.00% | 2.19% | 19.64 ms |
| MobileNetV2 + augmentation | 43.87% | 52.93% | 44.77% | 43.57% | 158.76 ms |

Timing is the median of 30 single-image forward passes after five warmups. It excludes loading, resizing, networking, and dashboard updates. It measures this evaluation implementation, not an optimized deployment or the complete app.

### Robustness

| Model | Clean | Half brightness | 1.5× brightness | Gaussian noise |
| --- | ---: | ---: | ---: | ---: |
| CNN | 12.32% | 13.37% | 12.32% | 12.32% |
| CNN + augmentation | 12.32% | 12.32% | 12.32% | 12.32% |
| MobileNetV2 + augmentation | 43.87% | 33.52% | 38.56% | 16.81% |

Entries are accuracy. Perturbations are applied after resizing. Noise has standard deviation 15 on the 0–255 scale; all values are clipped to that range.

### Findings and limitations

Both CNN runs failed to learn useful class distinctions. On clean test images, each predicts `c0` (safe driving) for every image. Their 12.32% accuracy is the fraction of test images in that class. The flat training and validation curves support treating these as failed training runs, not successful distracted-driving detectors. Augmentation did not fix this failure. The exact cause has not been established; a lower initial learning rate is a possible follow-up, not a tested improvement.

MobileNetV2 learned useful features but still made many errors on unseen drivers. Its best validation accuracy was 53.21%; training accuracy continued rising while validation loss worsened. The selected checkpoint uses the lowest validation loss. Brightness changes and especially noise reduced test accuracy. The comparison also changes image size and color, so it does not isolate architecture alone.

### Original files

- `results/comparison.csv`: all 12 model/condition comparisons.
- `results/<run>/`: per-class metrics, per-image predictions, confusion matrices, training curves, examples, and evaluation settings.
- `outputs/<run>/`: training logs and configuration.
- `data/split/`: image/driver split manifest and split summary.
- `provenance.json`: source run and archive checksum.
