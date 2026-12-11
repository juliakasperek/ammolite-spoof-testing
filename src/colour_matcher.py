"""Basic colour comparison for the Ammolite image tests.

This compares colour distributions, not the identity of a physical specimen.
"""
import cv2
import numpy as np


def colour_features(path):
    img = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if img is None:
        raise FileNotFoundError(f"Cannot read image: {path}")
    h, w = img.shape[:2]
    if max(h, w) > 1000:
        factor = 1000 / max(h, w)
        img = cv2.resize(img, (max(1, int(w * factor)), max(1, int(h * factor))))
    # Ignore the photo edges, which may contain borders or glare.
    h, w = img.shape[:2]
    margin = int(min(h, w) * 0.12)
    if min(h, w) > 10 and margin > 0:
        img = img[margin:h-margin, margin:w-margin]
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    # Ignore pixels with little colour or very low brightness.
    mask = cv2.inRange(hsv, (0, 32, 32), (179, 255, 255))
    if cv2.countNonZero(mask) < 100:
        raise ValueError(f"Not enough coloured pixels to compare: {path}")
    hist = cv2.calcHist([hsv], [0, 1], mask, [24, 12], [0, 180, 0, 256])
    return (hist / float(hist.sum())).astype(np.float32)


def colour_similarity(hist_a, hist_b):
    """Return a score between 0 and 1; higher means more similar colours."""
    d = cv2.compareHist(hist_a, hist_b, cv2.HISTCMP_BHATTACHARYYA)
    return float(np.clip(1.0 - d, 0.0, 1.0))


def match_colour(image_a, image_b):
    return colour_similarity(colour_features(image_a), colour_features(image_b))
