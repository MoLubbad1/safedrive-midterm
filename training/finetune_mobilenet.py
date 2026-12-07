"""Fine-tune the final MobileNetV2 blocks from a completed frozen-backbone run."""
import argparse
import json
from pathlib import Path
from shutil import copyfile

from tensorflow import keras

from training.prepare_data import CLASSES, check_split
from training.train_experiment import generators


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=Path('outputs/mobilenet_aug'))
    parser.add_argument('--data-dir', type=Path, default=Path('data/split'))
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--epochs', type=int, default=12)
    args = parser.parse_args()
    if args.epochs < 1 or args.output.exists():
        parser.error('Choose a positive epoch count and a new output folder')

    config = json.loads((args.source / 'config.json').read_text())
    if (config['model'] != 'mobilenet' or config['classes'] != CLASSES
            or config['manifest_sha256'] != check_split(args.data_dir)):
        parser.error('The source must be a MobileNetV2 run with the same classes and driver split')

    keras.utils.set_random_seed(config['seed'])
    train, val = generators(args.data_dir, 'mobilenet', config['augment'], config['batch_size'],
                            config.get('image_size', 128))
    checkpoint = args.source / 'best_model.keras'
    model = keras.models.load_model(checkpoint, compile=False)
    backbone = next(layer for layer in model.layers if isinstance(layer, keras.Model))
    backbone.trainable = True
    start = backbone.layers.index(backbone.get_layer('block_13_expand'))
    for index, layer in enumerate(backbone.layers):
        layer.trainable = index >= start and not isinstance(layer, keras.layers.BatchNormalization)

    learning_rate = 1e-5
    model.compile(optimizer=keras.optimizers.Adam(learning_rate),
                  loss='categorical_crossentropy', metrics=['accuracy'])
    baseline_loss = float(model.evaluate(val, return_dict=True, verbose=0)['loss'])
    args.output.mkdir(parents=True)
    best = args.output / 'best_model.keras'
    copyfile(checkpoint, best)
    config.update(epochs=args.epochs, source_run=args.source.name, first_trainable_block=13,
                  batch_norm_frozen=True, fine_tune_learning_rate=learning_rate,
                  source_val_loss=baseline_loss)
    (args.output / 'config.json').write_text(json.dumps(config, indent=2))
    model.fit(train, validation_data=val, epochs=args.epochs, callbacks=[
        keras.callbacks.ModelCheckpoint(str(best), monitor='val_loss', mode='min',
                                        initial_value_threshold=baseline_loss, save_best_only=True),
        keras.callbacks.EarlyStopping(monitor='val_loss', patience=4),
        keras.callbacks.CSVLogger(str(args.output / 'training_log.csv')),
    ])


if __name__ == '__main__':
    main()
