"""
screen.py - Attack: make it look like a photo of a phone screen

The trick:
    Someone shows the scanner a photo of the real gem on a phone screen
    (a "screen replay" attack, A2 on the team's attack list).

When you take a photo of a screen, the picture changes in ways you can spot:
    1. Pixel grid: you can see the tiny dark gaps between the screen's pixels
    2. Moire: wavy stripes that appear when the camera's pixels and the
       screen's pixels don't line up
    3. Colour and contrast: screens glow a bit blue, and blacks look grey
    4. Glare: light from the room reflects off the glass
    5. Soft focus: the camera is not perfectly focused on the screen

This file adds all five to a photo. The crack pattern stays,
which is why this attack may fool a matcher that only looks at the pattern.
"""

import cv2           # OpenCV: image processing
import numpy as np   # NumPy: maths on whole images at once

# Size of one screen pixel in our photo, in photo pixels
SCREEN_PIXEL = 4


def screen_photo(img, strength):
    """Make a photo look like it was taken of a phone screen.
    strength 0 = hard to notice, 1 = very obvious."""
    h, w = img.shape[:2]
    out = img.astype(np.float32) / 255     # work with numbers from 0 to 1

    # The x and y position of every pixel
    ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)

    # 1. Pixel grid: darken one row and one column out of every SCREEN_PIXEL
    on_gap = (xs % SCREEN_PIXEL == 0) | (ys % SCREEN_PIXEL == 0)
    gap_dark = 0.1 + 0.3 * strength        # gaps are 10% to 40% darker
    out[on_gap] *= 1 - gap_dark

    # 2. Moire: soft wavy stripes running at a slight slant across the photo
    stripes = 0.5 + 0.5 * np.sin((xs * np.cos(0.3) + ys * np.sin(0.3)) * 0.15)
    out *= (1 - 0.25 * strength * stripes)[..., None]

    # 3. Colour and contrast: lift the darks (blacks look grey) and add a blue tint.
    # OpenCV stores colours as blue, green, red.
    out = out * (1 - 0.2 * strength) + 0.15 * strength
    out[..., 0] *= 1 + 0.15 * strength     # more blue
    out[..., 2] *= 1 - 0.1 * strength      # less red

    # 4. Glare: a soft bright band going across the photo from corner to corner
    band = np.exp(-(((xs / w) - (ys / h)) ** 2) / 0.02)
    out += (0.35 * strength * band)[..., None]

    # 5. Soft focus: a small blur, like a camera that isn't perfectly focused
    out = cv2.GaussianBlur(out, (0, 0), 0.5 + 1.0 * strength)

    # Back to normal numbers (0 to 255)
    return (np.clip(out, 0, 1) * 255).astype(np.uint8)
