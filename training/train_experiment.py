"""Train the CNN or an ImageNet-pretrained MobileNetV2 on the same driver split."""
import argparse
import json
from pathlib import Path
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras.preprocessing.image import ImageDataGenerator
from training.prepare_data import CLASSES, check_split
from training.train_model import create_model, compile_model, train_model


def build_model(kind, weights='imagenet', image_size=128):
    if kind == 'cnn':
        inputs = keras.Input((64, 64, 1))
        outputs = create_model()(keras.layers.Rescaling(1./255)(inputs))
    else:
        inputs = keras.Input((image_size, image_size, 3))
        base = keras.applications.MobileNetV2(input_shape=(image_size, image_size, 3),
                                              include_top=False, weights=weights)
        base.trainable = False
        x = keras.layers.Rescaling(1./127.5, offset=-1)(inputs)
        x = base(x, training=False)
        x = keras.layers.GlobalAveragePooling2D()(x)
        x = keras.layers.Dropout(.2)(x)
        outputs = keras.layers.Dense(10, activation='softmax')(x)
    return compile_model(keras.Model(inputs, outputs))


def generators(root, kind, augment, batch_size, image_size=128):
    size, color = ((64, 'grayscale') if kind == 'cnn' else (image_size, 'rgb'))
    options = dict(rotation_range=15, width_shift_range=.1,
                   height_shift_range=.1, zoom_range=.1, fill_mode='nearest') if augment else {}
    train = ImageDataGenerator(**options).flow_from_directory(
        str(root / 'train'), target_size=(size, size), color_mode=color,
        classes=CLASSES, batch_size=batch_size, shuffle=True, seed=42)
    val = ImageDataGenerator().flow_from_directory(
        str(root / 'val'), target_size=(size, size), color_mode=color,
        classes=CLASSES, batch_size=batch_size, shuffle=False)
    return train, val


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--data-dir', type=Path, default=Path('data/split'))
    p.add_argument('--model', choices=['cnn', 'mobilenet'], required=True)
    p.add_argument('--image-size', type=int, choices=[128, 224], default=None)
    p.add_argument('--augment', action='store_true')
    p.add_argument('--epochs', type=int, default=30)
    p.add_argument('--batch-size', type=int, default=32)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    if args.epochs < 1 or args.batch_size < 1:
        p.error('epochs and batch-size must be positive')
    if args.output.exists():
        p.error('Choose a new output folder so earlier runs are preserved')
    if args.model == 'cnn' and args.image_size is not None:
        p.error('--image-size applies to MobileNetV2')
    size = args.image_size or (128 if args.model == 'mobilenet' else 64)
    digest = check_split(args.data_dir)
    keras.utils.set_random_seed(42)
    model = build_model(args.model, image_size=size)
    train, val = generators(args.data_dir, args.model, args.augment, args.batch_size, size)
    args.output.mkdir(parents=True)
    config = dict(model=args.model, image_size=size, augment=args.augment, seed=42,
                  epochs=args.epochs, batch_size=args.batch_size,
                  manifest_sha256=digest, classes=CLASSES,
                  tensorflow=tf.__version__, train_images=train.samples, val_images=val.samples,
                  input_range='0..255; scaling is inside the saved model',
                  pretrained_weights='imagenet' if args.model == 'mobilenet' else None)
    (args.output / 'config.json').write_text(json.dumps(config, indent=2))
    train_model(model, train, val, args.epochs, args.output)
    print(f'Best validation-loss checkpoint: {args.output / "best_model.keras"}')


if __name__ == '__main__':
    main()
