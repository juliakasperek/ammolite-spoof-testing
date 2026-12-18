"""
generate_two_angle.py - Makes two-angle test photos of the synthetic gems

Purpose:
    Real Ammolite changes colour when you tilt it (green can turn orange or red),
    and different patches change by different amounts. A printout or a phone screen
    does not do this: tilting it only makes it brighter, darker, or adds glare.

    So the scanner can take two photos at two angles (angle A and angle B) and check
    that the colours changed. This script makes those two photos for every
    synthetic gem, so we can test that check.

What it does, for each of the 20 gems:
    1. Angle A: the gem's reference photo, taken again (slightly moved, new camera noise)
    2. Angle B: the gem tilted, so each patch shifts its colour by its own amount
       (between MIN_SHIFT and MAX_SHIFT steps on the colour wheel), and the
       photo is a little warped and brighter or darker

How to run:
    source venv/bin/activate
    python src/generate_synthetic.py      (only needed once, makes the gems)
    python src/generate_two_angle.py

Output:
    data/two_angle/gem_01/angle_a.png, angle_b.png, ... (ignored by git, run again to remake)

Note: how much real Ammolite shifts colour is made up here. It needs to be measured
on real stones before these numbers mean anything for the real scanner.
"""

from pathlib import Path

import cv2
import numpy as np

from generate_synthetic import smooth_noise, add_sensor_noise
from config import folder

# ---------------- Settings ----------------
GEMS_DIR = folder("synthetic_dir")      # where the gems from generate_synthetic.py are
OUTPUT_DIR = folder("two_angle_dir")    # where the two-angle photos are saved
MIN_SHIFT = 10                          # smallest colour change when tilted (colour wheel steps, 0-180)
MAX_SHIFT = 35                          # biggest colour change when tilted
SEED = 2026                             # fixed starting number, so every run gives the same photos
# ------------------------------------------


def retake(img, rng, wobble):
    """Take the photo again from a slightly different position: warp it a little
    (corners move by up to "wobble" of the size) and add new camera noise."""
    s = img.shape[0]
    corners = np.float32([[0, 0], [s, 0], [s, s], [0, s]])
    moved = corners + rng.uniform(-wobble, wobble, (4, 2)).astype(np.float32) * s
    warp = cv2.getPerspectiveTransform(corners, moved)
    out = cv2.warpPerspective(img, warp, (s, s), borderMode=cv2.BORDER_REFLECT)
    return add_sensor_noise(out, rng)


def tilt_colours(img, rng):
    """Shift the colours like real Ammolite does when tilted: every patch moves
    around the colour wheel, but each patch by a different amount."""
    s = img.shape[0]
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV).astype(np.float32)
    # A soft "map" from 0 to 1 that says how much each patch shifts
    patches = smooth_noise(rng, s, 3)
    shift = MIN_SHIFT + (MAX_SHIFT - MIN_SHIFT) * patches
    # Some gems shift one way around the colour wheel, some the other way
    direction = rng.choice([-1, 1])
    hsv[..., 0] = (hsv[..., 0] + direction * shift) % 180
    # Tilting also changes the brightness a little (85% to 110%)
    hsv[..., 2] *= rng.uniform(0.85, 1.1)
    hsv = np.clip(hsv, 0, 255).astype(np.uint8)
    return cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)


def main():
    """Make an angle A and an angle B photo for every synthetic gem."""
    # Only folders named exactly like gem_01 ... gem_20 (skips copies like "gem_14 2")
    gems = sorted(p for p in GEMS_DIR.glob("gem_[0-9][0-9]") if p.is_dir())
    if not gems:
        print(f"No gems found in {GEMS_DIR}/. Run python src/generate_synthetic.py first.")
        return

    for i, folder in enumerate(gems):
        # Each gem gets its own starting number, so each gem tilts in its own way
        rng = np.random.default_rng(SEED + i)
        reference = cv2.imread(str(folder / "reference.png"))
        out = OUTPUT_DIR / folder.name
        out.mkdir(parents=True, exist_ok=True)
        # Angle A: same colours, slightly moved. Angle B: colours shifted, moved a bit more.
        cv2.imwrite(str(out / "angle_a.png"), retake(reference, rng, 0.02))
        cv2.imwrite(str(out / "angle_b.png"), retake(tilt_colours(reference, rng), rng, 0.04))
        print(f"Made {folder.name}")
    print(f"\nDone: two photos per gem in {OUTPUT_DIR}/")


# Only run main() when this file is run directly (not when another script imports it)
if __name__ == "__main__":
    main()
