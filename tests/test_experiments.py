import tempfile
import unittest
from pathlib import Path
import numpy as np
from PIL import Image
from tensorflow import keras
from training.train_experiment import build_model, generators
from training.evaluate import metrics, load_image


class ExperimentTests(unittest.TestCase):
    def test_saved_models_keep_preprocessing(self):
        with tempfile.TemporaryDirectory() as tmp:
            for kind, shape in [('cnn', (1,64,64,1)), ('mobilenet', (1,128,128,3))]:
                model = build_model(kind, weights=None)
                x = np.full(shape,128,dtype=np.float32)
                expected = model(x,training=False).numpy()
                path=Path(tmp)/f'{kind}.keras'
                model.save(path)
                loaded=keras.models.load_model(path,compile=False)
                np.testing.assert_allclose(loaded(x,training=False),expected,rtol=1e-5,atol=1e-6)
                self.assertEqual(loaded.input_shape[1:],shape[1:])

    def test_augmentation_preserves_class_order_and_test_range(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for split in ('train','val'):
                for c in range(10):
                    folder=root/split/f'c{c}';folder.mkdir(parents=True)
                    Image.fromarray(np.full((80,80,3),128,np.uint8)).save(folder/'a.png')
            train,val=generators(root,'cnn',True,4)
            self.assertFalse(train.image_data_generator.horizontal_flip)
            self.assertEqual(val.class_indices,{f'c{i}':i for i in range(10)})
            x,y=val[0];self.assertEqual(float(x.max()),128)
            p=root/'val/c0/a.png'
            for condition in ('clean','dark','bright','noise'):
                x=load_image(p,(64,64,1),condition,np.random.default_rng(42))
                self.assertEqual(x.shape,(64,64,1))
                self.assertTrue(((0<=x)&(x<=255)).all())

    def test_metrics_with_known_errors(self):
        report=metrics([0,0,1,1],[0,1,1,1])
        self.assertAlmostEqual(report['c0']['recall'],.5)
        self.assertAlmostEqual(report['c1']['precision'],2/3)
        self.assertEqual(report['c9']['f1-score'],0)
