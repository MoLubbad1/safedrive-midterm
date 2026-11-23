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
- `training/`: the baseline CNN training code from our midterm work.
- `old_frontend/`: the earlier Flutter dashboard.
- `tests/`: checks for the baseline training code.

The classifier uses 64 × 64 grayscale images and ten State Farm categories:
safe driving, texting with either hand, phone use with either hand, operating
the radio, drinking, reaching behind, hair/makeup, and talking to a passenger.
The included model supports the application demo. The baseline training script
is a separate experiment; its checkpoint does not replace the included model
automatically.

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

## Train the baseline

Use a separate Python 3.11 or 3.12 environment with the root `requirements.txt`.
Place the State Farm images in `data/train/c0` through `c9` and
`data/val/c0` through `c9`, splitting by driver to avoid overlap.

```sh
python -m pip install -r requirements.txt
python training/train_model.py --epochs 50
python -m unittest discover -s tests -v
```

The baseline scales pixels to [0, 1], trains with Adam, and saves checkpoints
and logs in `outputs/`. The dataset is not included. Tests check code behavior;
recognition accuracy requires evaluation on held-out drivers. This is a course
prototype, not a validated safety system.
