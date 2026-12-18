"""
run_two_angle.py - Tests the two-angle colour check against printouts and screens

The story:
    The scanner takes two photos of the stone, at angle A and angle B.
    Real Ammolite changes colour between the two. A printout or a phone screen
    does not. This script checks whether the scanner can tell them apart.

What it tries, for each of the 20 gems:
    - the real gem (should be accepted)
    - a printout of the gem, at 3 quality levels (should be rejected)
    - a phone screen showing the gem, at 3 strengths (should be rejected)

We test two versions of the scanner:
    - Old scanner: only looks at photo A (sharpness, matcher, and the screen / JPEG / seam checks)
    - New scanner: the old scanner AND the two-angle colour check

How to run:
    source venv/bin/activate
    python src/generate_synthetic.py      (only needed once)
    python src/generate_two_angle.py      (only needed once)
    python src/run_two_angle.py

Output:
    results/two_angle/      the photos that were tested
    results/two_angle_scores.csv   every score
"""

import csv
from collections import defaultdict
from pathlib import Path

import cv2

from matcher import match
from detector import check, sharpness_score, colour_shift_score, SHARP_LIMIT, COLOUR_SHIFT_LIMIT
from spoof_tests.print_copy import print_copy, tilt_flat
from spoof_tests.screen import screen_photo
from config import folder

# ---------------- Settings ----------------
GEMS_DIR = folder("synthetic_dir")      # the scanner's saved photo of each gem (reference.png)
TWO_ANGLE_DIR = folder("two_angle_dir") # the angle A and angle B photos
RESULTS_DIR = folder("results_dir")
PHOTOS_DIR = RESULTS_DIR / "two_angle"  # where the tested photos are saved
CUTOFF = 15                             # matcher score needed to say "same gem"
STRENGTHS = {"weak": 0.2, "medium": 0.5, "strong": 1.0}
# ------------------------------------------


def attempts(angle_a, angle_b, seed):
    """Everything someone could show the scanner for one gem.
    Returns a list of (what it is, strength, should it be accepted, photo A, photo B)."""
    tries = [("real gem", "-", True, angle_a, angle_b)]
    for level, s in STRENGTHS.items():
        # A printout of the gem, held up at angle A, then tilted for angle B
        printed = print_copy(angle_a, s)
        tries.append(("printout", level, False, printed, tilt_flat(printed, seed)))
        # A phone screen showing the gem, held up at angle A, then tilted for angle B
        screen = screen_photo(angle_a, s)
        tries.append(("phone screen", level, False, screen, tilt_flat(screen, seed)))
    return tries


def main():
    """Try a real gem, a printout and a phone screen for every gem, with the old
    scanner (photo A only) and the new one (with the colour check), and save the scores."""
    gem_ids = sorted(p.name for p in TWO_ANGLE_DIR.glob("gem_[0-9][0-9]"))
    if not gem_ids:
        print(f"No photos in {TWO_ANGLE_DIR}/. Run python src/generate_two_angle.py first.")
        return

    print(f"Testing {len(gem_ids)} gems (this takes about a minute)...")
    results = []
    for i, g in enumerate(gem_ids):
        saved = GEMS_DIR / g / "reference.png"                  # the scanner's saved photo
        angle_a = cv2.imread(str(TWO_ANGLE_DIR / g / "angle_a.png"))
        angle_b = cv2.imread(str(TWO_ANGLE_DIR / g / "angle_b.png"))
        folder = PHOTOS_DIR / g
        folder.mkdir(parents=True, exist_ok=True)

        for what, level, should_accept, photo_a, photo_b in attempts(angle_a, angle_b, seed=i):
            # Save both photos, e.g. "printout_weak_a.png" and "printout_weak_b.png"
            name = what.replace(" ", "_") + ("" if level == "-" else f"_{level}")
            path_a = folder / f"{name}_a.png"
            cv2.imwrite(str(path_a), photo_a)
            cv2.imwrite(str(folder / f"{name}_b.png"), photo_b)

            # Old scanner: only photo A
            sharpness = sharpness_score(photo_a)
            score, _ = match(str(saved), str(path_a))
            _, caught_by = check(photo_a)
            old_accepts = sharpness >= SHARP_LIMIT and score >= CUTOFF and not caught_by
            # New scanner: also needs the colours to change between angle A and angle B
            shift = colour_shift_score(photo_a, photo_b)
            new_accepts = old_accepts and shift >= COLOUR_SHIFT_LIMIT

            results.append({"gem": g, "attempt": what, "strength": level,
                            "should_accept": should_accept, "sharpness": round(sharpness, 1),
                            "matcher_score": score, "caught_by": " ".join(caught_by),
                            "colour_shift": round(shift, 1),
                            "old_scanner_accepts": old_accepts, "new_scanner_accepts": new_accepts})
        print(f"  {g} done")

    # Save every score to a spreadsheet file (CSV)
    out = RESULTS_DIR / "two_angle_scores.csv"
    with open(out, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=results[0].keys())
        writer.writeheader()
        writer.writerows(results)
    print(f"All scores saved to {out}")

    # Summary: one line per attempt and strength
    groups = defaultdict(list)
    for r in results:
        groups[(r["attempt"], r["strength"])].append(r)
    print(f"\n=== Two-angle test (colour change limit {COLOUR_SHIFT_LIMIT}) ===")
    print(f"{'Attempt':<14}{'Strength':<10}{'Should':<9}{'Old scanner':>12}{'New scanner':>13}   Colour change")
    print(f"{'':<33}{'accepts':>12}{'accepts':>13}   (lowest - highest)")
    for (what, level), rows in groups.items():
        old = sum(r["old_scanner_accepts"] for r in rows) / len(rows)
        new = sum(r["new_scanner_accepts"] for r in rows) / len(rows)
        shifts = [r["colour_shift"] for r in rows]
        should = "accept" if rows[0]["should_accept"] else "reject"
        print(f"{what:<14}{level:<10}{should:<9}{old:>12.0%}{new:>13.0%}   {min(shifts):.0f} - {max(shifts):.0f}")


# Only run main() when this file is run directly (not when another script imports it)
if __name__ == "__main__":
    main()
