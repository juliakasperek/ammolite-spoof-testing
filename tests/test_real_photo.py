"""Checks for the real-photo test basic image operations."""

import sys
import csv
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from run_real_photo_tests import (
    StructureMatcher,
    colour_hist,
    colour_score,
    phash,
    load_photo_map,
    validate_photo_mapping,
    variations,
)


class RealPhotoTests(unittest.TestCase):
    def setUp(self):
        self.image = np.random.default_rng(4).integers(
            0, 256, (400, 500, 3), dtype=np.uint8
        )

    def test_colour_matches_itself(self):
        histogram = colour_hist(self.image)
        self.assertAlmostEqual(colour_score(histogram, histogram), 1.0, places=5)

    def test_orb_matches_itself(self):
        matcher = StructureMatcher()
        features = matcher.features(self.image)
        inliers, _ = matcher.compare(features, features)
        self.assertGreaterEqual(inliers, 15)

    def test_variation_count_and_dimensions(self):
        edits = list(variations(self.image))
        self.assertEqual(len(edits), 6)
        self.assertEqual(len({name for name, _ in edits}), 6)
        self.assertTrue(all(image.shape == self.image.shape for _, image in edits))

    def test_perceptual_hash_is_stable(self):
        self.assertEqual(phash(self.image), phash(self.image.copy()))

    def test_private_photo_lookup(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / 'lookup.csv'
            with path.open('w', newline='', encoding='utf-8') as file:
                writer = csv.DictWriter(file, fieldnames=[
                    'photo_id', 'original_image_key', 'original_sha256'
                ])
                writer.writeheader()
                writer.writerow({
                    'photo_id': 'P-123456ABCDEF',
                    'original_image_key': 'microscope:demo.jpg',
                    'original_sha256': 'abc123',
                })
            mapping = load_photo_map(path)
            inventory = [{'image_key': 'microscope:demo.jpg', 'sha256': 'abc123'}]
            self.assertEqual(
                validate_photo_mapping(inventory, mapping)['microscope:demo.jpg'],
                'P-123456ABCDEF',
            )
            with self.assertRaises(ValueError):
                validate_photo_mapping(
                    [{'image_key': 'microscope:demo.jpg', 'sha256': 'wrong'}], mapping
                )
            with self.assertRaises(ValueError):
                validate_photo_mapping(
                    [{'image_key': 'microscope:missing.jpg', 'sha256': 'abc123'}], mapping
                )


if __name__ == "__main__":
    unittest.main()
