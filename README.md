# SafeDrive

SafeDrive uses computer vision to recognize distracted driving, such as texting,
drinking, or talking on the phone. A camera or demo client sends driver images
to a Flask backend, which classifies them and saves the results to Firebase.
A web dashboard shows recent classifications and distraction statistics.

This is our CS566 computer vision project at UW–Madison.
Team: Mo Lubbad, Vamshi Pagidi, and Benjamin Joseph.

## Project structure

- `safedrive_backend/`: Flask API and the trained TensorFlow model.
- `web-dashboard/`: Next.js dashboard connected to Firestore.
- `demo/`: sample images and a script that sends them to the API.
- `training/`: driver splits, CNN and MobileNetV2 training, and evaluation.
- `research_results/`: measured results, figures, training logs, and split records.
- `old_frontend/`: the earlier Flutter dashboard.
- `tests/`: checks for training, data splits, preprocessing, and evaluation.

## Classifier and measured results

The backend ships a fine-tuned MobileNetV2 that recognizes ten State Farm
driving activities. It converts images to RGB, resizes them to 224 × 224 with
nearest-neighbor interpolation, and passes pixel values from 0 to 255 to the
checkpoint. The model applies its own scaling.

On 3,052 images from four held-out drivers, the model classified **2,268 correctly
(74.31%)**, up from **1,339 (43.87%)** with the original frozen MobileNetV2.
Macro F1 rose from 43.57% to 73.85%. Accuracy under added Gaussian noise was
51.21%. The experiment used one seed and one driver split.
[Full results and limitations](research_results/README.md)

## Run the backend

Use Python 3.11 with the backend's pinned dependencies, or build its Dockerfile.
Create a virtual environment, then run from `safedrive_backend`:

```sh
python -m pip install -r requirements.txt
export FIREBASE_KEY_PATH=/path/to/service-account.json
python app.py
```

The Firebase service account needs access to the configured `safedrive-12f49`
project, its `classifications` collection, and Storage bucket. Credentials are
not included. The API uses port 8000. `GET /health` checks that the model loaded;
`POST /classify-image` accepts an image as the multipart field `image`, with
optional `date` and `time` fields. The existing backend makes uploaded demo
images public in Storage.

By default the API loads `mobilenetv2_224.keras` from the backend directory.
Set `MODEL_PATH` to select another compatible Keras classifier. To replay the
original demo with its grayscale preprocessing, set it to the absolute path of
the included `distractedDrivingModel` SavedModel directory.

## Run the dashboard

```sh
cd web-dashboard
npm ci
npm run dev
```

Open `http://localhost:3000`. The Firebase configuration is in
`web-dashboard/lib/firebase.js`; Firestore rules must allow the intended access.
Run `npm run build` to create a production build.

## Send demo images

With the backend running, run from the repository root:

```sh
python -m pip install requests
python demo/mock_photo_send.py
```

Use `--url http://HOST:8000/classify-image` to send to another backend.
The script sends the eight included images, five seconds apart.

## Research experiments

### Run on Kaggle without downloading the images

Import `notebooks/safedrive_kaggle.ipynb` into a private Kaggle Notebook. Attach
the State Farm competition data using Add Input, enable Internet and a GPU,
and run the cells in order. The notebook includes the research scripts, so it
does not need access to this private repository. Images stay on Kaggle; split
folders use links instead of copies. If the input is zipped, labeled images
are extracted on Kaggle only. Download `safedrive_results.zip` after the run
for metrics, figures, training logs, and the split manifest. The notebook has
no precomputed research results.

### Run locally

Use Python 3.11 or 3.12 in a separate virtual environment and install the root
`requirements.txt`. Run the following commands from the repository root.

### Data

Create a Kaggle account, open the State Farm Distracted Driver Detection
competition, and complete its data-access steps. Download the images and
`driver_imgs_list.csv`, then extract them under `data/raw/`. The commands below
assume the labeled images are in `data/raw/imgs/train/c0` through `c9`.
Adjust `--images` if your extracted folder is different.

```sh
python -m pip install -r requirements.txt
python -m training.prepare_data --images data/raw/imgs/train --metadata data/raw/driver_imgs_list.csv
```

This makes `data/split/` with approximately 70% of drivers for training, 15%
for validation, and 15% for testing. The exact image proportions vary by driver.
Seed 42 fixes the split. The manifest records every image and driver; all three
splits must contain every class, with no driver overlap. Test images are held
out from the labeled data. Kaggle's competition test images are not used here.
Keep this split unchanged across experiments.

### Train, select, and evaluate

The follow-up trained four candidates from the same driver split. For each RGB
resolution, train the head for six epochs, then fine-tune from block 13 for up to
12 epochs with Adam at 0.00001. Batch normalization stays frozen. Both stages
use validation loss for checkpoint selection. Run from the repository root with
fresh output directories.

```sh
for size in 128 224; do
  run="outputs/mobilenet_$size"
  python -m training.train_experiment --model mobilenet --image-size "$size" --augment --epochs 6 --output "$run"
  python -m training.finetune_mobilenet --source "$run" --output "${run}_ft"
done
python -m training.select_mobilenet --runs outputs/mobilenet_128 outputs/mobilenet_128_ft outputs/mobilenet_224 outputs/mobilenet_224_ft --output outputs/validation.json
winner=$(python -c 'import json; print(json.load(open("outputs/validation.json"))["selected"])')
python -m training.evaluate --runs "$winner" --output results
python -m unittest discover -s tests -v
```

The selection script ranks the four saved checkpoints by validation accuracy,
using macro F1 to break ties. The evaluator reads the held-out split after that
choice. Original CNN and frozen MobileNetV2 baselines are documented in the
[experiment report](research_results/README.md).

Evaluation checks that every run used the same manifest and includes the entire
test split, including the final partial batch. `results/comparison.csv` contains
accuracy and macro precision, recall, and F1. Each model folder contains per-class
metrics, predictions, a confusion matrix, training curves, and example images.
The same test images are also evaluated at half brightness, 1.5 times brightness,
and with Gaussian noise of standard deviation 15 on the 0–255 pixel scale.
Values are clipped to that range. These changes are applied after resizing.

Timing is the median of 30 single-image forward passes after five warmups. It
includes the model's scaling but excludes image loading, resizing, networking,
and dashboard updates. The evaluation records the machine and model checksum.
It is not a measurement of the complete application's response time.

The repository includes the selected application checkpoint and measured results.
Generated training outputs stay local by default.
