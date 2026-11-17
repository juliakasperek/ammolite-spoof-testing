"""
colour.py - Attack: change the colours

The trick:
    Change the colours of a gem photo, for example to copy how the gem
    looks under different light, or because a printer or screen shows
    the colours wrong.

What it changes:
    - hue: moves every colour around the colour wheel (green -> yellow -> red ...)
    - saturation: makes the colours weaker (more grey)
    - brightness: makes the photo brighter

The crack pattern is not changed at all, only the colours.
"""

import cv2           # OpenCV: image processing
import numpy as np   # NumPy: maths on whole images at once


def change_colours(img, strength):
    """Change the colours of a photo.
    strength 0 = no change, 1 = very big change."""
    # HSV splits each pixel into hue (which colour), saturation (how strong
    # the colour is) and value (how bright). This makes colours easy to change.
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV).astype(np.float32)

    # Move every colour around the colour wheel. In OpenCV the wheel
    # goes from 0 to 180, so 60 steps is one third of the way round.
    hsv[..., 0] = (hsv[..., 0] + 60 * strength) % 180

    # Make colours weaker: at full strength they keep only 40% of their colour
    hsv[..., 1] *= 1 - 0.6 * strength

    # Make the photo brighter: at full strength, 40% brighter
    hsv[..., 2] *= 1 + 0.4 * strength

    # Keep numbers between 0 and 255, then change back to normal colours
    hsv = np.clip(hsv, 0, 255).astype(np.uint8)
    return cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
