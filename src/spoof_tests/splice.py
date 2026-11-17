"""
splice.py - Attack: cut and paste parts of different photos together

The trick:
    Take a photo of the real gem and replace part of it with a piece
    of a different gem. For example, someone who only has a photo of
    half of the real gem fills the rest with another gem.

The question is: how much of the real gem needs to be left
for the matcher to still say "same gem"?
"""

import cv2           # OpenCV: image processing
import numpy as np   # NumPy: maths on whole images at once

# How wide the soft edge between the two photos is, in pixels.
# A soft edge hides the cut, so the seam is harder to see.
SOFT_EDGE = 15


def splice(img, other, strength):
    """Replace the right-hand part of img with the same part of other.
    strength 0 = nothing replaced, 1 = everything replaced (so 0.5 = half and half)."""
    h, w = img.shape[:2]
    # Make the other photo the same size, so the two pieces fit together
    other = cv2.resize(other, (w, h))

    # Where the cut is: everything right of this column comes from the other photo
    cut = int(w * (1 - strength))

    # A "mask" says how much of the other photo to use at each column:
    # 0 = all real gem, 1 = all other gem, and in between near the cut
    xs = np.arange(w, dtype=np.float32)
    mask = np.clip((xs - cut) / SOFT_EDGE + 0.5, 0, 1)
    mask = mask[None, :, None]             # same mask for every row and colour

    # Mix the two photos using the mask
    out = img.astype(np.float32) * (1 - mask) + other.astype(np.float32) * mask
    return out.astype(np.uint8)
