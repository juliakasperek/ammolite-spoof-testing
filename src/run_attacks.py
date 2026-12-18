"""
run_attacks.py - Tests how the scanner handles changed photos, other gems, and fakes

The story:
    The scanner has a saved photo of every real gem (the "reference").
    Someone shows it a new photo. The scanner must say "accept" (same real gem)
    or "reject". We change the new photo in different ways and check the answer.

The changes are split into three groups, because each group has a different right answer:
    1. Normal changes: the real gem, photographed a bit differently
       (colour/lighting, rotated, cropped, blurry, grainy).
       Right answer: ACCEPT. Rejecting a real gem is a mistake.
    2. Different gem: a gem that is not the real one (a brand-new fake pattern).
       Right answer: REJECT.
    3. Spoofing: a copy of the real gem's photo (phone screen, phone screen + blur,
       low-quality JPEG copy, cut-and-paste). The pattern is right, but it is not
       the real gem. Right answer: REJECT.

We test two versions of the scanner:
    - Matcher only: accepts if the matcher score is at or above CUTOFF
    - Full scanner: first asks for a retake if the photo is too blurry, then needs
      the matcher to say "same gem" AND the fake detector (detector.py) to say "looks real"

So the full scanner can give three answers: accepted, asked to retake, or rejected.
A retake is not a mistake for a real gem (the owner just takes the photo again),
and it never lets a fake in.

What it does:
    1. Reads data/synthetic/labels.csv (made by generate_synthetic.py)
    2. False alarm test: runs the detector on all 120 real photos, to check
       it doesn't call real gems fake (and counts how many are asked to retake)
    3. For each of the 20 gems:
         - the saved photo is the gem's reference.png
         - the new photo is the gem's angle.png (a different photo of the same gem)
         - makes every change from the new photo, at 3 strengths
         - compares each changed photo with the saved photo using the matcher
         - runs the sharpness check and the detector on each changed photo
    4. Saves the changed photos to results/attacks/, every score to
       results/attack_scores.csv, and a chart to results/attack_scores.png
    5. Prints a summary for each group: how often the matcher alone gave the right
       answer, and how often the full scanner accepted, asked to retake, or rejected

How to run:
    source venv/bin/activate
    python src/generate_synthetic.py     (only needed once)
    python src/run_attacks.py
"""

import csv
from collections import defaultdict
from pathlib import Path

import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from matcher import match
from detector import check, sharpness_score, SHARP_LIMIT
from test_synthetic import load_labels
from spoof_tests.colour import change_colours
from spoof_tests.geometry import rotate, crop
from spoof_tests.blur_noise import blur, add_grain
from spoof_tests.compression import compress
from spoof_tests.screen import screen_photo
from spoof_tests.splice import splice
from spoof_tests.fake_pattern import fake_gem
from config import folder

# ---------------- Settings ----------------
RESULTS_DIR = folder("results_dir")          # set in config.yaml
FAKES_DIR = RESULTS_DIR / "attacks"          # where the changed photos are saved
CUTOFF = 15                                   # score needed to say "same gem" (from test_synthetic.py)
STRENGTHS = {"weak": 0.2, "medium": 0.5, "strong": 1.0}
# How many gems along to pick the "other" gem for cut-and-paste.
# 10 means gem_01 uses gem_11, so it's never its look-alike twin.
SPLICE_OFFSET = 10
# Dot colours on the chart
COLOURS = {"accepted": "#eb6834", "asked to retake": "#d9a400",
           "rejected by detector": "#2a78d6", "rejected by matcher": "#8a8a85"}
# ------------------------------------------

# The three groups, which changes belong to each, and the right answer for each
GROUPS = {
    "normal change": ["no change", "colour", "rotate", "crop", "blur", "grain"],
    "different gem": ["fake pattern"],
    "spoofing": ["screen", "screen + blur", "compression", "splice"],
}
RIGHT_ANSWER = {"normal change": "accept", "different gem": "reject", "spoofing": "reject"}
# Look up the group of each change, e.g. GROUP_OF["screen"] -> "spoofing"
GROUP_OF = {name: group for group, names in GROUPS.items() for name in names}

# The changes that take a photo and a strength. Name -> function.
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
    """Make every changed photo from one new photo.
    Returns a list of (change name, strength name, changed photo)."""
    fakes = [("no change", "-", photo)]      # the untouched photo, to compare against
    for name, attack in SIMPLE_ATTACKS.items():
        for level, s in STRENGTHS.items():
            fakes.append((name, level, attack(photo, s)))
    # Phone screen with a light blur on top (blur amount 1.7, like in Muddassir's test).
    # Blur smudges the screen's pixel grid, so this is harder to catch.
    for level, s in STRENGTHS.items():
        fakes.append(("screen + blur", level, blur(screen_photo(photo, s), 0.1)))
    # Cut-and-paste needs a second gem's photo
    for level, s in STRENGTHS.items():
        fakes.append(("splice", level, splice(photo, other, s)))
    # The fully fake gem has no strength: it's always a whole new pattern
    fakes.append(("fake pattern", "-", fake_gem(photo)))
    return fakes


def outcome(r):
    """What the full scanner did with one photo."""
    if r["too_blurry"]:
        return "asked to retake"
    if not r["accepted_by_matcher"]:
        return "rejected by matcher"
    return "rejected by detector" if r["caught_by"] else "accepted"


def is_right(accepted, group):
    """True if accepting (or rejecting) was the right answer for this group."""
    return accepted == (RIGHT_ANSWER[group] == "accept")


def false_alarm_test(gems):
    """Run the detector on every real photo. A real photo called fake is a false alarm."""
    real = [path for imgs in gems.values() for path in imgs.values()]
    alarms, retakes = [], defaultdict(int)
    for path in real:
        img = cv2.imread(path)
        # Count photos that would be asked to retake, by photo type (e.g. "focus")
        if sharpness_score(img) < SHARP_LIMIT:
            retakes[Path(path).stem] += 1
        _, caught_by = check(img)
        if caught_by:
            alarms.append((path, caught_by))
    print(f"\n=== False alarms: real photos the detector called fake ===")
    print(f"{len(alarms)} of {len(real)} real photos ({len(alarms) / len(real):.0%})")
    for path, caught_by in alarms:
        print(f"  {path} (caught by {', '.join(caught_by)})")
    print(f"\n=== Real photos that would be asked to retake (sharpness under {SHARP_LIMIT}) ===")
    print(f"{sum(retakes.values())} of {len(real)} real photos: "
          + (", ".join(f"{n} {kind}" for kind, n in retakes.items()) or "none"))


def summarize(results):
    """Print one table per group: how often the matcher alone gave the right answer,
    and what the full scanner did (accepted, asked to retake, or rejected)."""
    rows_by_change = defaultdict(list)
    for r in results:
        rows_by_change[(r["attack"], r["strength"])].append(r)

    def line(name, level, rows):
        """Print one row: matcher-only right answers, then what the full scanner did."""
        matcher_only = sum(r["right_matcher_only"] for r in rows) / len(rows)
        share = lambda result: sum(outcome(r) == result for r in rows) / len(rows)
        rejected = share("rejected by matcher") + share("rejected by detector")
        # Which detector checks said "fake" (only for photos that got that far)
        checks = sorted({c for r in rows if outcome(r) == "rejected by detector" for c in r["caught_by"]})
        print(f"{name:<15}{level:<9}{matcher_only:>13.0%}   {share('accepted'):>9.0%}{share('asked to retake'):>9.0%}"
              f"{rejected:>10.0%}   {', '.join(checks) or '-'}")

    print(f"\n=== Results (matcher cut-off {CUTOFF}, sharpness limit {SHARP_LIMIT}) ===")
    print("Matcher only = how often the matcher alone gave the right answer")
    print("Accepted / Retake / Rejected = what the full scanner did")
    for group in GROUPS:
        print(f"\n--- {group.upper()} (right answer: {RIGHT_ANSWER[group]}) ---")
        print(f"{'Change':<15}{'Strength':<9}{'Matcher only':>13}   {'Accepted':>9}{'Retake':>9}{'Rejected':>10}   Caught by")
        for (attack, level), rows in rows_by_change.items():
            if GROUP_OF[attack] == group:
                line(attack, level, rows)
        # One total line for the whole group
        line("ALL", "", [r for r in results if r["group"] == group])

    # Put the rows in group order for the chart
    return {key: rows_by_change[key] for group in GROUPS for key in rows_by_change
            if GROUP_OF[key[0]] == group}


def plot(rows_by_change, path):
    """One row of dots per change and strength, sorted into the three groups,
    coloured by what the full scanner did with each photo."""
    labels = list(rows_by_change)
    fig, ax = plt.subplots(figsize=(9, 0.32 * len(labels) + 1.6))
    for i, key in enumerate(labels):
        rows = rows_by_change[key]
        scores = [max(r["score"], 1) for r in rows]        # log scale can't show 0
        colours = [COLOURS[outcome(r)] for r in rows]
        # Nudge dots up and down a little so they don't sit on top of each other
        jitter = [((k * 37) % 21 - 10) / 60 for k in range(len(scores))]
        ax.scatter(scores, [i + j for j in jitter], s=22, c=colours,
                   edgecolors="white", linewidths=0.6)
    # A line between groups, and the group name with its right answer
    groups = [GROUP_OF[a] for a, _ in labels]
    for i, g in enumerate(groups):
        if i == 0 or g != groups[i - 1]:
            if i > 0:
                ax.axhline(i - 0.5, color="#5a5a55", linewidth=0.8)
            ax.text(0.41, i - 0.45, f"{g.upper()}  (should {RIGHT_ANSWER[g]})",
                    transform=ax.get_yaxis_transform(), ha="left", va="top",
                    fontsize=8, fontweight="bold", color="#5a5a55")
    # Dashed line at the cut-off: dots to the left of it were rejected by the matcher
    ax.axvline(CUTOFF, color="#5a5a55", linestyle="--", linewidth=1.2)
    ax.text(CUTOFF * 1.08, -0.9, f"cut-off {CUTOFF}", color="#5a5a55", fontsize=8)
    # Legend: one entry per colour
    for name, colour in COLOURS.items():
        ax.scatter([], [], s=22, c=colour, label=name)
    ax.legend(loc="lower right", frameon=False, fontsize=8)
    # Chart labels and styling
    ax.set_xscale("log")
    ax.set_yticks(range(len(labels)))
    ax.set_yticklabels([a if l == "-" else f"{a} ({l})" for a, l in labels], fontsize=8)
    ax.invert_yaxis()
    ax.set_xlabel("Matcher score vs the saved photo (inliers, log scale)")
    ax.set_title("What does the full scanner do with each photo?", loc="left")
    for side in ["top", "right", "left"]:
        ax.spines[side].set_visible(False)
    ax.grid(axis="x", color="#e1e0d9", linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(axis="y", length=0)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    print(f"\nChart saved to {path}")


def main():
    """Make every fake and normal change, test each one, and save the scores and chart."""
    # 1. Read the labels: gems["gem_01"]["angle"] = path to that photo
    gems, _ = load_labels()
    gem_ids = sorted(gems)
    FAKES_DIR.mkdir(parents=True, exist_ok=True)

    # 2. Check the detector doesn't call real photos fake
    false_alarm_test(gems)

    print(f"\nMaking changed photos for {len(gem_ids)} gems and testing them (this takes about a minute)...")
    results = []
    for i, g in enumerate(gem_ids):
        saved = gems[g]["reference"]                       # the scanner's saved photo
        photo = cv2.imread(gems[g]["angle"])               # the new photo of the same gem
        # The other gem for cut-and-paste, e.g. gem_01 uses gem_11
        other_id = gem_ids[(i + SPLICE_OFFSET) % len(gem_ids)]
        other = cv2.imread(gems[other_id]["reference"])

        # 3. Make every changed photo, save it, compare it with the saved photo,
        #    and run the sharpness check and the detector
        folder = FAKES_DIR / g
        folder.mkdir(exist_ok=True)
        for attack, level, fake in make_fakes(photo, other):
            # File name like "screen_blur_strong.png" (spaces and "+" become underscores)
            name = attack.replace(" + ", "_").replace(" ", "_") + ("" if level == "-" else f"_{level}")
            path = folder / f"{name}.png"
            cv2.imwrite(str(path), fake)
            score, _ = match(saved, str(path))
            checks, caught_by = check(fake)
            sharpness = sharpness_score(fake)
            group = GROUP_OF[attack]
            accepted_by_matcher = score >= CUTOFF
            # The full scanner accepts only if the photo is sharp enough, the matcher
            # says "same gem", and the detector says "looks real"
            accepted_full = sharpness >= SHARP_LIMIT and accepted_by_matcher and not caught_by
            results.append({"gem": g, "group": group, "right_answer": RIGHT_ANSWER[group],
                            "attack": attack, "strength": level, "score": score,
                            "accepted_by_matcher": accepted_by_matcher,
                            "sharpness": round(sharpness, 2),
                            "too_blurry": sharpness < SHARP_LIMIT,
                            "screen_score": round(checks["screen"], 2),
                            "jpeg_score": round(checks["jpeg"], 3),
                            "seam_score": round(checks["seam"], 2),
                            "caught_by": caught_by,
                            "accepted_full_scanner": accepted_full,
                            "right_matcher_only": is_right(accepted_by_matcher, group),
                            "fake_image": str(path)})
        print(f"  {g} done")

    # 4. Save every score to a spreadsheet file (CSV)
    out = RESULTS_DIR / "attack_scores.csv"
    with open(out, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(results[0].keys()) + ["outcome"])
        writer.writeheader()
        for r in results:
            writer.writerow({**r, "caught_by": " ".join(r["caught_by"]), "outcome": outcome(r)})
    print(f"All scores saved to {out}")
    print(f"Changed photos saved to {FAKES_DIR}/")

    # 5. Print the summary and save the chart
    rows_by_change = summarize(results)
    plot(rows_by_change, RESULTS_DIR / "attack_scores.png")


# Only run main() when this file is run directly (not when another script imports it)
if __name__ == "__main__":
    main()
