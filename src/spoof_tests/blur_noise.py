"""
blur_noise.py - Attacks: make the photo blurry or grainy

The tricks:
    - blur: the fake is out of focus, which hides small details
    - grain: random speckles, like a cheap camera or a bad print

Both hide the fine details of the gem. The question is how much
detail the matcher needs before it stops saying "same gem".
"""

import cv2           # OpenCV: image processing
import numpy as np   # NumPy: maths on whole images at once

# Fixed seed so the grain comes out the same every run (results can be repeated)
SEED = 7


def blur(img, strength):
    """Make the photo blurry.
    strength 0 = a tiny bit blurry, 1 = very blurry."""
    # The bigger this number, the blurrier the photo (1 to 8)
    amount = 1 + 7 * strength
    return cv2.GaussianBlur(img, (0, 0), amount)


def add_grain(img, strength):
    """Add random speckles (noise) to the photo.
    strength 0 = a few faint speckles, 1 = very strong speckles."""
    rng = np.random.default_rng(SEED)
    # How strong the speckles are: each pixel can change by about 5 to 50 brightness steps
    amount = 5 + 45 * strength
    speckles = rng.normal(0, amount, img.shape)
    # Add the speckles, and keep numbers between 0 and 255
    return np.clip(img.astype(np.float32) + speckles, 0, 255).astype(np.uint8)
