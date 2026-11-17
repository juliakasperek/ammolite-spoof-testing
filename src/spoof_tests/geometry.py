"""
geometry.py - Attacks: rotate or crop the photo

The tricks:
    - rotate: turn the photo, as if the fake is held at a different angle
    - crop: show only part of the gem, as if the fake only copies a small piece

The pattern itself is not changed, only where it sits in the photo.
"""

import cv2   # OpenCV: image processing


def rotate(img, strength):
    """Turn the photo around its centre.
    strength 0 = no turn, 1 = turned upside down (180 degrees)."""
    h, w = img.shape[:2]
    angle = 180 * strength
    # Work out how to turn the photo around its centre (1.0 = same size)
    turn = cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1.0)
    # Turn it. Corners that move outside the photo are cut off,
    # and empty corners are filled with black.
    return cv2.warpAffine(img, turn, (w, h))


def crop(img, strength):
    """Keep only the middle part of the photo and stretch it back to full size.
    strength 0 = keep everything, 1 = keep only the middle 30%."""
    h, w = img.shape[:2]
    keep = 1 - 0.7 * strength              # how much of the width and height to keep
    ch, cw = int(h * keep), int(w * keep)  # size of the part we keep
    top, left = (h - ch) // 2, (w - cw) // 2
    middle = img[top:top + ch, left:left + cw]
    # Stretch the middle part back up to the original size
    return cv2.resize(middle, (w, h), interpolation=cv2.INTER_CUBIC)
