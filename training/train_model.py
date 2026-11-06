"""Baseline training adapted from vpagidi6/Safedrive; see README for provenance."""

import argparse
from pathlib import Path
import numpy as np
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers, models
from tensorflow.keras.preprocessing.image import ImageDataGenerator

IMG_SIZE = 64
IMG_CHANNELS = 1
NUM_CLASSES = 10
BATCH_SIZE = 32
EPOCHS = 50

def create_model():
    """
    Create the baseline CNN from the team training script.
    
    Architecture:
    - Input: (64, 64, 1) grayscale images
    - Conv2D(32) -> BatchNorm -> Conv2D(32) -> BatchNorm -> MaxPool -> Dropout(0.3)
    - Conv2D(64) -> BatchNorm -> Conv2D(64) -> BatchNorm -> MaxPool -> Dropout(0.3)
    - Flatten -> Dense layers -> Output(10 classes)
    """
    model = models.Sequential([
        # First Conv Block
        layers.Conv2D(32, (3, 3), activation='relu', input_shape=(IMG_SIZE, IMG_SIZE, IMG_CHANNELS)),
        layers.BatchNormalization(),
        layers.Conv2D(32, (3, 3), activation='relu', padding='same'),
        layers.BatchNormalization(),
        layers.MaxPooling2D((2, 2), padding='same'),
        layers.Dropout(0.3),
        
        # Second Conv Block
        layers.Conv2D(64, (3, 3), activation='relu', padding='same'),
        layers.BatchNormalization(),
        layers.Conv2D(64, (3, 3), activation='relu', padding='same'),
        layers.BatchNormalization(),
        layers.MaxPooling2D((2, 2), padding='same'),
        layers.Dropout(0.3),
        
        # Flatten and Dense layers
        layers.Flatten(),
        layers.Dense(128, activation='relu'),
        layers.Dropout(0.5),
        layers.Dense(64, activation='relu'),
        layers.Dropout(0.5),
        layers.Dense(NUM_CLASSES, activation='softmax')
    ])
    
    return model

def compile_model(model):
    """Compile the model with optimizer and loss function."""
    model.compile(
        optimizer=keras.optimizers.Adam(learning_rate=0.001),
        loss='categorical_crossentropy',
        metrics=['accuracy']
    )
    return model


def create_data_generators(train_dir, val_dir, batch_size=BATCH_SIZE):
    """Load existing class folders without augmentation for the baseline."""
    classes = [f"c{i}" for i in range(NUM_CLASSES)]
    for folder in (train_dir, val_dir):
        if not all((Path(folder) / label).is_dir() for label in classes):
            raise ValueError(f"{folder} must contain class folders c0 through c9.")
    datagen = ImageDataGenerator(rescale=1. / 255)
    train = datagen.flow_from_directory(
        train_dir, target_size=(IMG_SIZE, IMG_SIZE), classes=classes,
        batch_size=batch_size, class_mode='categorical',
        color_mode='grayscale', shuffle=True, seed=42)
    val = datagen.flow_from_directory(
        val_dir, target_size=(IMG_SIZE, IMG_SIZE), classes=classes,
        batch_size=batch_size, class_mode='categorical',
        color_mode='grayscale', shuffle=False)
    if train.samples == 0 or val.samples == 0:
        raise ValueError("Training and validation folders must contain images.")
    return train, val


def train_model(model, train_generator, val_generator, epochs=EPOCHS,
                output_dir="outputs"):
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    callbacks = [
        keras.callbacks.EarlyStopping(
            monitor='val_loss', patience=10, restore_best_weights=True),
        keras.callbacks.ReduceLROnPlateau(
            monitor='val_loss', factor=0.5, patience=5, min_lr=0.00001),
        keras.callbacks.ModelCheckpoint(
            str(output_dir / 'best_model.keras'), monitor='val_loss',
            save_best_only=True),
        keras.callbacks.CSVLogger(str(output_dir / 'training_log.csv')),
    ]
    return model.fit(
        train_generator, epochs=epochs, validation_data=val_generator,
        callbacks=callbacks, verbose=1)


def main():
    parser = argparse.ArgumentParser(description="Train the SafeDrive baseline CNN.")
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument("--output-dir", type=Path, default=Path("outputs"))
    parser.add_argument("--epochs", type=int, default=EPOCHS)
    parser.add_argument("--batch-size", type=int, default=BATCH_SIZE)
    args = parser.parse_args()
    if args.epochs < 1 or args.batch_size < 1:
        parser.error("epochs and batch-size must be positive")
    np.random.seed(42)
    tf.random.set_seed(42)
    train, val = create_data_generators(
        args.data_dir / "train", args.data_dir / "val", args.batch_size)
    model = compile_model(create_model())
    model.summary()
    train_model(model, train, val, args.epochs, args.output_dir)
    model.save(str(args.output_dir / "baseline.keras"))


if __name__ == "__main__":
    main()
