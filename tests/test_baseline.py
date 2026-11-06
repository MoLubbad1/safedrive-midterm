"""Smoke checks with synthetic images, not model-performance evaluation."""

import tempfile
import unittest
from pathlib import Path
import numpy as np
from PIL import Image
from training.train_model import create_model, compile_model, create_data_generators


class BaselineTests(unittest.TestCase):
    def test_model(self):
        model = compile_model(create_model())
        self.assertEqual(model.input_shape, (None, 64, 64, 1))
        self.assertEqual(model.output_shape, (None, 10))
        x = np.zeros((2, 64, 64, 1), dtype=np.float32)
        y = np.eye(10, dtype=np.float32)[[0, 1]]
        scores = model(x, training=False).numpy()
        np.testing.assert_allclose(scores.sum(axis=1), 1, atol=1e-5)
        loss = model.train_on_batch(x, y)
        self.assertTrue(np.isfinite(loss).all())

    def test_loading(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for split in ("train", "val"):
                for i in range(10):
                    path = root / split / f"c{i}"
                    path.mkdir(parents=True)
                    Image.fromarray(np.full((80, 80, 3), i * 20, np.uint8)).save(path / "sample.png")
            train, val = create_data_generators(root / "train", root / "val", 4)
            self.assertEqual(train.class_indices, {f"c{i}": i for i in range(10)})
            self.assertEqual(train.samples, 10)
            self.assertEqual(val.samples, 10)
            x, y = val[0]
            self.assertEqual(x.shape, (4, 64, 64, 1))
            self.assertEqual(y.shape, (4, 10))
            self.assertTrue((x >= 0).all() and (x <= 1).all())
            np.testing.assert_array_equal(y.argmax(axis=1), np.arange(4))
            with self.assertRaises(ValueError):
                create_data_generators(root / "missing", root / "val")


if __name__ == "__main__":
    unittest.main()
