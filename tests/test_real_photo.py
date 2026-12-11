"""Checks for the real-photo test runner's basic image operations."""

import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from run_real_photo_tests import (
    StructureMatcher,
    colour_hist,
    colour_score,
    phash,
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


if __name__ == "__main__":
    unittest.main()
