"""
run_real_photos.py - Runs the fake detector on the real Ammolite photos

Purpose:
    The detector's limits were set on synthetic gems. This script checks how
    the same checks behave on real photos of real stones:
      Part 1: every real photo is a real gem, so the scanner SHOULD accept it.
              Any photo the detector calls "fake" is a false alarm.
      Part 2: fakes made from a sample of the real photos (phone screen, JPEG
              copy, cut-and-paste, printout). The scanner SHOULD catch these.

    The matcher is not used here: there is only one photo per stone, so there is
    nothing to compare against. This only tests the single-photo checks in
    detector.py (sharpness, screen, JPEG, seam).

What it makes (in the results folder, ignored by git, no photos are saved):
    real_photo_detector.csv   every score, one row per photo or fake
    printed summary           share accepted / asked to retake / flagged by each check

How to run (from the project folder):
    source venv/bin/activate
    python src/run_real_photos.py

    The photo folder is real_photos_dir in config.yaml.
"""

import csv
import random
from collections import Counter, defaultdict
from pathlib import Path

import cv2

from config import folder
from detector import check, sharpness_score, SHARP_LIMIT
from spoof_tests.compression import compress
from spoof_tests.print_copy import print_copy
from spoof_tests.screen import screen_photo
from spoof_tests.splice import splice

PHOTOS_DIR = folder("real_photos_dir")    # set in config.yaml
RESULTS_DIR = folder("results_dir")
FAKE_SAMPLE = 40                          # how many real photos to make fakes from
STRENGTHS = {"medium": 0.5, "strong": 1.0}
SEED = 2026                               # fixed, so every run picks the same sample


def outcome(img):
    """What the scanner's single-photo checks say about one photo."""
    sharp = sharpness_score(img)
    scores, caught_by = check(img)
    if sharp < SHARP_LIMIT:
        result = "retake"
    elif caught_by:
        result = "flagged as fake"
    else:
        result = "accepted"
    return result, sharp, scores, caught_by


def row(kind, attack, strength, photo_number, img):
    """Run the checks on one photo and return one line for the results file."""
    result, sharp, scores, caught_by = outcome(img)
    return {"kind": kind, "attack": attack, "strength": strength, "photo": photo_number,
            "height": img.shape[0], "width": img.shape[1],
            "sharpness": round(sharp, 2), "screen_score": round(scores["screen"], 2),
            "jpeg_score": round(scores["jpeg"], 3), "seam_score": round(scores["seam"], 2),
            "caught_by": "+".join(caught_by), "result": result}


def summary(rows, title):
    """Print a small table: share accepted / retake / flagged, and which checks fired."""
    print(f"\n{title}")
    print(f"{'what':28} {'n':>4} {'accepted':>9} {'retake':>7} {'flagged':>8}   flagged by")
    groups = defaultdict(list)
    for r in rows:
        name = r["attack"] + ("" if r["strength"] == "-" else f" ({r['strength']})")
        groups[name].append(r)
    for name, rs in groups.items():
        n = len(rs)
        count = Counter(r["result"] for r in rs)
        fired = Counter(c for r in rs for c in r["caught_by"].split("+") if c)
        print(f"{name:28} {n:>4} {count['accepted'] / n:>9.0%} {count['retake'] / n:>7.0%} "
              f"{count['flagged as fake'] / n:>8.0%}   "
              + ", ".join(f"{c} {k / n:.0%}" for c, k in fired.most_common()))


def main():
    """Check every real photo, then fakes made from a sample of them, and print a summary."""
    # Photos are numbered (photo 1, 2, ...) so no file names end up in the results
    paths = sorted(p for p in PHOTOS_DIR.iterdir() if p.suffix.lower() in (".jpg", ".jpeg", ".png"))
    if not paths:
        print(f"No photos found in {PHOTOS_DIR}/. Set real_photos_dir in config.yaml.")
        return
    RESULTS_DIR.mkdir(exist_ok=True)

    # Part 1: real photos, as they are
    print(f"Part 1: checking {len(paths)} real photos (all should be accepted)...")
    rows = [row("real", "real photo", "-", i + 1, cv2.imread(str(p))) for i, p in enumerate(paths)]

    # Part 2: fakes made from a fixed random sample of the real photos
    rng = random.Random(SEED)
    sample = sorted(rng.sample(range(len(paths)), min(FAKE_SAMPLE, len(paths))))
    print(f"Part 2: making fakes from {len(sample)} real photos (all should be caught)...")
    for k, i in enumerate(sample):
        img = cv2.imread(str(paths[i]))
        # Cut-and-paste uses the next photo in the sample, resized to the same size
        j = sample[(k + 1) % len(sample)]
        other = cv2.resize(cv2.imread(str(paths[j])), (img.shape[1], img.shape[0]))
        for level, s in STRENGTHS.items():
            for attack, fake in [("phone screen", screen_photo(img, s)),
                                 ("JPEG copy", compress(img, s)),
                                 ("cut-and-paste", splice(img, other, s)),
                                 ("printout", print_copy(img, s))]:
                rows.append(row("fake", attack, level, i + 1, fake))

    out = RESULTS_DIR / "real_photo_detector.csv"
    with open(out, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    real = [r for r in rows if r["kind"] == "real"]
    summary(real, "PART 1 - Real photos (should be ACCEPTED)")
    # Same photos again, but ignoring the JPEG check. This shows what would happen
    # if the real scanner saves JPEGs and the JPEG check has to be turned off.
    no_jpeg = []
    for r in real:
        others = [c for c in r["caught_by"].split("+") if c and c != "jpeg"]
        result = "retake" if r["result"] == "retake" else ("flagged as fake" if others else "accepted")
        no_jpeg.append({**r, "attack": "real photo, JPEG check off", "caught_by": "+".join(others),
                        "result": result})
    summary(no_jpeg, "PART 1b - Same real photos if the JPEG check is turned off")
    summary([r for r in rows if r["kind"] == "fake"], "PART 2 - Fakes made from real photos (should be CAUGHT)")
    print(f"\nScores saved to {out}")


if __name__ == "__main__":
    main()
