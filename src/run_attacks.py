"""
run_attacks.py - Tests whether the fakes in spoof_tests/ can fool the matcher

The story:
    The scanner has a saved photo of every real gem (the "reference").
    An attacker does not have the gem, but has their own photo of it.
    They use a trick (an attack) to turn that photo into a fake, and show
    the fake to the scanner. Does the scanner say "yes, same gem"?

What it does:
    1. Reads data/synthetic/labels.csv (made by generate_synthetic.py)
    2. For each of the 20 gems:
         - the saved photo is the gem's reference.png
         - the attacker's photo is the gem's angle.png (a different photo of the same gem)
         - makes every fake from the attacker's photo, at 3 strengths
         - compares each fake with the saved photo using the matcher
    3. A fake "fooled" the matcher if it scored at or above CUTOFF
    4. Saves the fakes to results/attacks/, every score to results/attack_scores.csv,
       and a chart to results/attack_scores.png
    5. Prints a summary: for each attack, how often it fooled the matcher

How to run:
    source venv/bin/activate
    python src/generate_synthetic.py     (only needed once)
    python src/run_attacks.py
"""

import csv
from collections import defaultdict
from pathlib import Path

import cv2                       # OpenCV: opens and saves photos
import matplotlib                # makes the chart
matplotlib.use("Agg")            # save charts to files without opening a window
import matplotlib.pyplot as plt

from matcher import match                    # our matcher from src/matcher.py
from test_synthetic import load_labels       # reads labels.csv
from spoof_tests.colour import change_colours
from spoof_tests.geometry import rotate, crop
from spoof_tests.blur_noise import blur, add_grain
from spoof_tests.compression import compress
from spoof_tests.screen import screen_photo
from spoof_tests.splice import splice
from spoof_tests.fake_pattern import fake_gem

# ---------------- Settings ----------------
RESULTS_DIR = Path("results")
FAKES_DIR = RESULTS_DIR / "attacks"          # where the fake photos are saved
CUTOFF = 15                                   # score needed to say "same gem" (from test_synthetic.py)
STRENGTHS = {"weak": 0.2, "medium": 0.5, "strong": 1.0}
# How many gems along to pick the "other" gem for cut-and-paste.
# 10 means gem_01 uses gem_11, so it's never its look-alike twin.
SPLICE_OFFSET = 10
# ------------------------------------------

# The attacks that take a photo and a strength. Name -> function.
SIMPLE_ATTACKS = {
    "colour": change_colours,
    "rotate": rotate,
    "crop": crop,
    "blur": blur,
    "grain": add_grain,
    "compression": compress,
    "screen": screen_photo,
}


def make_fakes(photo, other):
    """Make every fake from one attacker photo.
    Returns a list of (attack name, strength name, fake photo)."""
    fakes = [("no attack", "-", photo)]      # the untouched photo, to compare against
    for name, attack in SIMPLE_ATTACKS.items():
        for level, s in STRENGTHS.items():
            fakes.append((name, level, attack(photo, s)))
    # Cut-and-paste needs a second gem's photo
    for level, s in STRENGTHS.items():
        fakes.append(("splice", level, splice(photo, other, s)))
    # The fully fake gem has no strength: it's always a whole new pattern
    fakes.append(("fake pattern", "-", fake_gem(photo)))
    return fakes


def summarize(results):
    """Print one line per attack and strength: scores and how often it fooled the matcher."""
    groups = defaultdict(list)
    for r in results:
        groups[(r["attack"], r["strength"])].append(r["score"])

    print(f"\n=== Did the fakes fool the matcher? (cut-off {CUTOFF}) ===")
    print(f"{'Attack':<14}{'Strength':<10}{'lowest':>8}{'average':>10}{'highest':>9}{'fooled':>9}")
    for (attack, level), s in groups.items():
        fooled = sum(x >= CUTOFF for x in s) / len(s)
        print(f"{attack:<14}{level:<10}{min(s):>8}{sum(s) / len(s):>10.0f}{max(s):>9}{fooled:>9.0%}")
    return groups


def plot(groups, path):
    """One row of dots per attack and strength, with a line at the cut-off."""
    labels = list(groups)
    fig, ax = plt.subplots(figsize=(9, 0.32 * len(labels) + 1.2))
    for i, key in enumerate(labels):
        scores = [max(s, 1) for s in groups[key]]          # log scale can't show 0
        # Orange dot = fooled the matcher, grey dot = caught
        colours = ["#eb6834" if s >= CUTOFF else "#8a8a85" for s in groups[key]]
        # Nudge dots up and down a little so they don't sit on top of each other
        jitter = [((k * 37) % 21 - 10) / 60 for k in range(len(scores))]
        ax.scatter(scores, [i + j for j in jitter], s=22, c=colours,
                   edgecolors="white", linewidths=0.6)
    # Dashed line at the cut-off: dots to the right of it fooled the matcher
    ax.axvline(CUTOFF, color="#2a78d6", linestyle="--", linewidth=1.2)
    ax.text(CUTOFF * 1.08, -0.9, f"cut-off {CUTOFF}", color="#2a78d6", fontsize=8)
    # Chart labels and styling
    ax.set_xscale("log")
    ax.set_yticks(range(len(labels)))
    ax.set_yticklabels([a if l == "-" else f"{a} ({l})" for a, l in labels], fontsize=8)
    ax.invert_yaxis()
    ax.set_xlabel("Matcher score vs the saved photo (inliers, log scale)   orange = fooled the matcher")
    ax.set_title("Can the fakes fool the matcher?", loc="left")
    for side in ["top", "right", "left"]:
        ax.spines[side].set_visible(False)
    ax.grid(axis="x", color="#e1e0d9", linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(axis="y", length=0)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    print(f"\nChart saved to {path}")


def main():
    # 1. Read the labels: gems["gem_01"]["angle"] = path to that photo
    gems, _ = load_labels()
    gem_ids = sorted(gems)
    FAKES_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Making fakes for {len(gem_ids)} gems and testing them (this takes about a minute)...")

    results = []
    for i, g in enumerate(gem_ids):
        saved = gems[g]["reference"]                       # the scanner's saved photo
        photo = cv2.imread(gems[g]["angle"])               # the attacker's photo
        # The other gem for cut-and-paste, e.g. gem_01 uses gem_11
        other_id = gem_ids[(i + SPLICE_OFFSET) % len(gem_ids)]
        other = cv2.imread(gems[other_id]["reference"])

        # 2. Make every fake, save it, and compare it with the saved photo
        folder = FAKES_DIR / g
        folder.mkdir(exist_ok=True)
        for attack, level, fake in make_fakes(photo, other):
            # File name like "screen_strong.png" (spaces become underscores)
            name = attack.replace(" ", "_") + ("" if level == "-" else f"_{level}")
            path = folder / f"{name}.png"
            cv2.imwrite(str(path), fake)
            score, _ = match(saved, str(path))
            results.append({"gem": g, "attack": attack, "strength": level, "score": score,
                            "fooled": score >= CUTOFF, "fake_image": str(path)})
        print(f"  {g} done")

    # 3. Save every score to a spreadsheet file (CSV)
    out = RESULTS_DIR / "attack_scores.csv"
    with open(out, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=results[0].keys())
        writer.writeheader()
        writer.writerows(results)
    print(f"All scores saved to {out}")
    print(f"Fake photos saved to {FAKES_DIR}/")

    # 4. Print the summary and save the chart
    groups = summarize(results)
    plot(groups, RESULTS_DIR / "attack_scores.png")


# Only run main() when this file is run directly (not when another script imports it)
if __name__ == "__main__":
    main()
