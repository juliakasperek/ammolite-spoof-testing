"""
fake_pattern.py - Attack: draw a completely fake Ammolite-looking gem

The trick:
    Someone makes a brand-new fake gem (for example printed or painted)
    that has the same colours as the real gem, but its own crack pattern.
    To a person it may look similar. The question is whether the matcher
    can tell that the pattern is different.

How it works:
    1. Find the main colour of the real gem
    2. Draw a new gem with that main colour, using the same drawing code
       as generate_synthetic.py (so it looks like our other fake gems)
"""

import cv2           # OpenCV: image processing
import numpy as np   # NumPy: maths on whole images at once

# Reuse the gem-drawing code from generate_synthetic.py
from generate_synthetic import make_gem_params, render_gem

# Fixed seed so the fake gem comes out the same every run (results can be repeated)
SEED = 99


def main_hue(img):
    """Find the main colour (hue) of a photo, from 0 to 180 like OpenCV uses."""
    hue = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)[..., 0].astype(np.float32)
    # Hue goes round in a circle (180 is the same as 0), so a normal average
    # would be wrong. Instead, turn each hue into a direction (an arrow),
    # add all the arrows up, and see which way the total points.
    angle = hue / 180 * 2 * np.pi
    total = np.arctan2(np.sin(angle).mean(), np.cos(angle).mean())
    return (total / (2 * np.pi) * 180) % 180


def fake_gem(img, seed=SEED):
    """Draw a new fake gem with the same main colour as img, but a new crack pattern."""
    rng = np.random.default_rng(seed)
    recipe = make_gem_params(rng)          # a random new gem
    recipe["base_hue"] = main_hue(img)     # copy the real gem's main colour
    fake = render_gem(recipe)
    # Make it the same size as the real photo
    h, w = img.shape[:2]
    return cv2.resize(fake, (w, h))
