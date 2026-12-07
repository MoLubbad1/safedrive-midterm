from io import BytesIO
from pathlib import Path
from PIL import Image, UnidentifiedImageError
import flask
import cv2
from tensorflow import keras
import numpy as np
import json
from firebase_admin import credentials, firestore, initialize_app, storage
from datetime import datetime
import os

app = flask.Flask(__name__)

# EC2 Update
# cred = credentials.Certificate('key.json')

FIREBASE_KEY_PATH = os.getenv('FIREBASE_KEY_PATH', 'key.json')
cred = credentials.Certificate(FIREBASE_KEY_PATH)

default_app = initialize_app(cred, {'storageBucket': 'safedrive-12f49.appspot.com'})
db = firestore.client()
classifications = db.collection('classifications')

# EC2 Update - Create necessary directories and initialize files
os.makedirs('driver_images', exist_ok=True)

# EC2 Update - Initialize num.txt if it doesn't exist
if not os.path.exists('num.txt'):
    with open('num.txt', 'w') as f:
        f.write('0')

MODEL_PATH = Path(os.getenv('MODEL_PATH', Path(__file__).with_name('mobilenetv2_224.keras')))
legacy_model = MODEL_PATH.is_dir()
if legacy_model:
    # The original 64-pixel grayscale model is a TensorFlow SavedModel.
    model = keras.layers.TFSMLayer(str(MODEL_PATH), call_endpoint='serving_default')
else:
    model = keras.models.load_model(MODEL_PATH, compile=False)


category_map = {'c0': 'Safe driving', 
                'c1': 'Texting - right', 
                'c2': 'Talking on the phone - right', 
                'c3': 'Texting - left', 
                'c4': 'Talking on the phone - left', 
                'c5': 'Operating the radio', 
                'c6': 'Drinking', 
                'c7': 'Reaching behind', 
                'c8': 'Hair and makeup', 
                'c9': 'Talking to passenger'}

@app.route("/")
def home():
    return "safedrive home page"

# EC2 Update - Health check endpoint for load balancer monitoring
@app.route("/health", methods=["GET"])
def health():
    """Health check endpoint for load balancer"""
    return json.dumps({
        "status": "healthy",
        "model_loaded": model is not None
    })

@app.route("/classify-image", methods=["POST"])
def classifyImage():
    # EC2 Update - Add error handling for production
    try:
        image = flask.request.files['image']
        image_bytes = image.read()

        try:
            with Image.open(BytesIO(image_bytes)) as uploaded:
                image = uploaded.convert('RGB')
        except (OSError, UnidentifiedImageError):
            return json.dumps({"error": "Failed to decode image. Invalid image format."}), 400

        if legacy_model:
            gray = cv2.imdecode(np.frombuffer(image_bytes, np.uint8), cv2.IMREAD_GRAYSCALE)
            if gray is None:
                return json.dumps({"error": "Failed to decode grayscale image."}), 400
            pixels = cv2.resize(gray, (64, 64)).astype(np.float32)[None, ..., None]
            scores = next(iter(model(pixels).values()))
        else:
            _, height, width, channels = model.input_shape
            mode = {1: 'L', 3: 'RGB'}[channels]
            resized = image.convert(mode).resize((width, height), Image.Resampling.NEAREST)
            pixels = np.asarray(resized, dtype=np.float32).reshape(1, height, width, channels)
            scores = model(pixels, training=False)
        prediction = category_map[f'c{int(np.argmax(scores))}']

        with open("num.txt", "r") as f:
            num = f.read().strip()
        num_int = int(num) if num else 0
        
        fileName = f"driver_images/driver_image({num_int}).png"
        image.save(fileName)
        bucket = storage.bucket()
        blob = bucket.blob(fileName)
        blob.upload_from_filename(fileName)
        blob.make_public()


        date_from_pi = flask.request.form.get('date')
        time_from_pi = flask.request.form.get('time')

        the_date = date_from_pi if date_from_pi else datetime.now().strftime("%m/%d/%Y")
        the_time = time_from_pi if time_from_pi else datetime.now().strftime("%H:%M:%S")

        data = {
            "date" : the_date,
            "time" : the_time,
            "image" : blob.public_url,
            "classification" : prediction,
        }

        # EC2 Update - Use num_int + 1 for incrementing
        # with open("num.txt",'w') as file:
        #     file.write(f"{int(num) + 1}")
        with open("num.txt",'w') as f:
            f.write(f"{num_int + 1}")

        classifications.add(data)

        return json.dumps(data)
    
    # EC2 Update - Return proper error response
    except Exception as e:
        return json.dumps({"error": str(e)}), 500

if __name__ == '__main__':
    # EC2 Update - Listen on all interfaces (0.0.0.0) instead of local IP, disable debug for production
    # app.run(host="192.168.1.38", port=8000)
    app.run(host="0.0.0.0", port=8000, debug=False)