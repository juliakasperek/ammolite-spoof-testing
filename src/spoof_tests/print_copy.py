"""
print_copy.py - Attack: a high-quality printout of the gem

The trick:
    Someone prints a good photo of the real gem on photo paper and holds it
    up to the scanner. A good print is sharp, has no screen pixel grid, no
    JPEG squares and no pasted seam, so the single-photo checks can't see it.

What a print changes:
    - colours are a bit duller (printer ink can't show all the bright colours)
    - darks are a bit lighter (paper is never fully black)
    - a faint paper texture

The crack pattern stays, so the matcher still says "same gem".
The only thing that gives it away: when you tilt a print, its colours don't change.
"""

import cv2
import numpy as np

# Fixed starting number for the random parts, so every run gives the same result
SEED = 11


def print_copy(img, strength):
    """Make a printed copy of a photo.
    strength 0 = perfect print, 1 = cheap-looking print."""
    rng = np.random.default_rng(SEED)
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV).astype(np.float32)
    # Duller colours: at full strength the colours keep 70% of their strength
    hsv[..., 1] *= 1 - 0.3 * strength
    out = cv2.cvtColor(np.clip(hsv, 0, 255).astype(np.uint8), cv2.COLOR_HSV2BGR).astype(np.float32)
    # Lighter darks: the blackest black becomes dark grey
    out = out * (1 - 0.15 * strength) + 255 * 0.15 * strength * 0.3
    # Paper texture: very faint, soft speckles
    paper = cv2.GaussianBlur(rng.normal(0, 1, img.shape[:2]).astype(np.float32), (0, 0), 1.5)
    out += (paper * 6 * strength)[..., None]
    return np.clip(out, 0, 255).astype(np.uint8)


def tilt_flat(img, seed=0):
    """Tilt a flat copy (a print or a screen) in front of the camera.
    It gets warped, brighter or darker, and catches some glare,
    but the colours themselves don't change."""
    rng = np.random.default_rng(seed)
    s = img.shape[0]
    # Warp it a little, as if seen from a different angle
    corners = np.float32([[0, 0], [s, 0], [s, s], [0, s]])
    moved = corners + rng.uniform(-0.04, 0.04, (4, 2)).astype(np.float32) * s
    warp = cv2.getPerspectiveTransform(corners, moved)
    out = cv2.warpPerspective(img, warp, (s, s), borderMode=cv2.BORDER_REFLECT).astype(np.float32)
    # Brighter or darker (85% to 110%), the same for every colour
    out *= rng.uniform(0.85, 1.1)
    # A soft patch of glare from the room light
    cx, cy = rng.uniform(0.3, 0.7, 2) * s
    ys, xs = np.mgrid[0:s, 0:s]
    glare = np.exp(-((xs - cx) ** 2 + (ys - cy) ** 2) / (2 * (s * 0.1) ** 2))
    out += (glare * 90)[..., None]
    # New camera noise for the second photo
    out += rng.normal(0, 3, out.shape)
    return np.clip(out, 0, 255).astype(np.uint8)
