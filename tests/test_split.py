import csv
import tempfile
import unittest
from pathlib import Path
from training.prepare_data import prepare, check_split


class SplitTests(unittest.TestCase):
    def test_disjoint_complete_and_detects_tampering(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); images = root / 'images'; metadata = root / 'drivers.csv'
            with metadata.open('w', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=['subject', 'classname', 'img'])
                writer.writeheader()
                for driver in range(10):
                    for c in range(10):
                        name = f'{driver}_{c}.jpg'; label = f'c{c}'
                        (images / label).mkdir(parents=True, exist_ok=True)
                        (images / label / name).write_bytes(b'test')
                        writer.writerow(dict(subject=f'p{driver}', classname=label, img=name))
            prepare(images, metadata, root / 'split')
            digest = check_split(root / 'split')
            prepare(images, metadata, root / 'repeat')
            self.assertEqual(digest, check_split(root / 'repeat'))
            prepare(images, metadata, root / 'linked', link=True)
            self.assertEqual(digest, check_split(root / 'linked'))
            linked = next((root / 'linked/train').rglob('*.jpg'))
            self.assertTrue(linked.is_symlink())
            self.assertTrue(linked.resolve().is_relative_to(images.resolve()))
            with self.assertRaises(ValueError): prepare(images, metadata, root / 'split')
            (root / 'split/train/c0/extra.jpg').write_bytes(b'extra')
            with self.assertRaises(ValueError): check_split(root / 'split')
