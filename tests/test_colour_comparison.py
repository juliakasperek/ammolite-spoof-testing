"""Checks for the colour baseline and synthetic comparison setup."""

import sys
import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))

from colour_matcher import colour_features, colour_similarity
from compare_colour_structure import StructureCache, errors, specimen_split
from matcher import match


class ComparisonTests(unittest.TestCase):
    def test_identical_colour_histogram(self):
        with tempfile.TemporaryDirectory() as folder:
            image_path = Path(folder) / "test.png"
            image = np.full((48, 48, 3), (0, 200, 100), dtype=np.uint8)
            self.assertTrue(cv2.imwrite(str(image_path), image))

            histogram = colour_features(image_path)
            self.assertAlmostEqual(colour_similarity(histogram, histogram), 1.0, places=5)

    def test_different_colour_histogram(self):
        with tempfile.TemporaryDirectory() as folder:
            red_path = Path(folder) / "red.png"
            green_path = Path(folder) / "green.png"
            cv2.imwrite(str(red_path), np.full((48, 48, 3), (0, 0, 240), np.uint8))
            cv2.imwrite(str(green_path), np.full((48, 48, 3), (0, 240, 0), np.uint8))

            similarity = colour_similarity(
                colour_features(red_path), colour_features(green_path)
            )
            self.assertLess(similarity, 0.3)

    def test_lookalike_pairs_stay_together(self):
        gems = {f"gem_{number:02d}": {} for number in range(1, 9)}
        twins = {
            "gem_01": "gem_02", "gem_02": "gem_01",
            "gem_03": "gem_04", "gem_04": "gem_03",
        }
        groups = specimen_split(gems, twins, 20261210)

        development = set(groups["development"])
        testing = set(groups["test"])
        self.assertFalse(development & testing)
        self.assertEqual(development | testing, set(gems))
        for gem, twin in twins.items():
            self.assertEqual(gem in development, twin in development)

    def test_cached_structure_score_matches_original(self):
        with tempfile.TemporaryDirectory() as folder:
            original_path = Path(folder) / "original.png"
            shifted_path = Path(folder) / "shifted.png"
            image = np.random.default_rng(42).integers(
                0, 256, (256, 256, 3), dtype=np.uint8
            )
            cv2.imwrite(str(original_path), image)
            matrix = np.float32([[1, 0, 5], [0, 1, 4]])
            cv2.imwrite(str(shifted_path), cv2.warpAffine(image, matrix, (256, 256)))

            original_score = match(str(original_path), str(shifted_path))
            cached_score = StructureCache().match(original_path, shifted_path)
            self.assertEqual(original_score, cached_score)

    def test_error_rate_calculation(self):
        cases = [
            {"is_same": 1, "score": 10},
            {"is_same": 1, "score": 3},
            {"is_same": 0, "score": 11},
            {"is_same": 0, "score": 2},
        ]
        result = errors(cases, "score", 5)
        self.assertEqual(result["false_rejection_rate"], 0.5)
        self.assertEqual(result["false_acceptance_rate"], 0.5)


if __name__ == "__main__":
    unittest.main()
