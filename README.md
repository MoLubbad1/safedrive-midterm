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

The classifier uses 64 × 64 grayscale images and ten State Farm categories:
safe driving, texting with either hand, phone use with either hand, operating
the radio, drinking, reaching behind, hair/makeup, and talking to a passenger.
The included model supports the application demo. The baseline training script
is a separate experiment; its checkpoint does not replace the included model
automatically.

## Measured research results

The completed driver-separated experiment is in [research_results](research_results/README.md).
On 3,052 held-out images, MobileNetV2 with augmentation achieved **43.87% accuracy**
and **43.57% macro F1**. Both CNN runs predicted only safe driving on clean test
images (**12.32% accuracy**), so they are documented as failed training runs.
The report includes the comparison, robustness results, confusion matrices, and
limitations. These measurements are separate from the bundled application model.

## Run the backend

Use Python 3.10 with the backend's pinned dependencies, or build its Dockerfile.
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

### Train

```sh
python -m training.train_experiment --model cnn --output outputs/cnn
python -m training.train_experiment --model cnn --augment --output outputs/cnn_aug
python -m training.train_experiment --model mobilenet --augment --output outputs/mobilenet_aug
```

Each run defaults to 30 epochs, batch size 32, and seed 42. Change `--epochs`
for a shorter run. Early stopping and checkpoint selection use validation loss;
the test set is not used for selecting a model. Use a new output folder for each
run. Each folder contains `config.json`, `training_log.csv`, and `best_model.keras`.

The CNN uses 64 x 64 grayscale inputs. MobileNetV2 uses 128 x 128 RGB inputs,
ImageNet weights, a frozen feature extractor, and a trained classification head.
Its weights download on first use. Both saved models include their own pixel
scaling and accept pixel values from 0 to 255. Augmentation applies small
rotations, shifts, and zooms, without horizontal flipping because the labels
include left/right activities.

The three runs compare the baseline, the effect of augmentation on that CNN,
and a pretrained model with augmentation. Since input size and color also differ,
the final comparison measures these complete setups, not architecture alone.
The older `training/train_model.py` is retained for the original baseline checks.
The new checkpoints do not automatically replace the application's bundled model;
that older model retains its original preprocessing.

### Evaluate and collect figures

After finishing model selection using validation data, run:

```sh
python -m training.evaluate --runs outputs/cnn outputs/cnn_aug outputs/mobilenet_aug --output results
python -m unittest discover -s tests -v
```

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

The verified run in `research_results/` supplies metrics and figures for the
project webpage. New generated results stay local by default. Full dataset images
and research model checkpoints are not committed. Tests use
synthetic images to check implementation; they do not establish recognition
accuracy. This is a course prototype, not a validated safety system.
