"""
test_synthetic.py - Tests the matcher on the synthetic Ammolite dataset

Purpose:
    Answers the employer's two questions:
      1. Does the matcher recognize the SAME gem across its variations?
         (reference vs each of its 5 variations = "genuine" comparisons)
      2. Can it tell two DIFFERENT gems apart, especially look-alikes?
         ("impostor" = unrelated gems, "look-alike" = the deliberately similar pairs)

What it does:
    1. Reads data/synthetic/labels.csv (made by generate_synthetic.py)
    2. Runs the matcher on every genuine, look-alike and impostor comparison
    3. Saves every score to results/synthetic_scores.csv
    4. Prints a summary: scores per variation, and error rates at a few cut-offs
    5. Saves a chart of all scores to results/synthetic_scores.png

Key terms:
    Inliers         = the matcher's score (matching spots that line up)
    Cut-off         = minimum score to say "same gem"
    False reject    = a genuine variation scored below the cut-off (real gem rejected)
    False accept    = a different gem scored at or above the cut-off (fake accepted)

How to run:
    source venv/bin/activate
    python src/generate_synthetic.py     (only needed once)
    python src/test_synthetic.py
"""

import csv
from collections import defaultdict
from itertools import combinations
from pathlib import Path

import matplotlib                # makes the chart
matplotlib.use("Agg")            # save charts to files without opening a window
import matplotlib.pyplot as plt

from matcher import match         # our matcher from src/matcher.py

# ---------------- Settings ----------------
LABELS = Path("data/synthetic/labels.csv")   # made by generate_synthetic.py
RESULTS_DIR = Path("results")                 # where scores and the chart are saved
CUTOFFS = [10, 15, 20, 30, 50, 100]          # cut-offs to report error rates for
# Dot colours on the chart for each group
COLOURS = {"genuine": "#2a78d6", "look-alike": "#eb6834", "impostor": "#1baf7a"}
# ------------------------------------------


def load_labels():
    """Group the images by gem: {gem_id: {variation: path}} plus look-alike partners."""
    # gems:    e.g. gems["gem_01"]["focus"] = "data/synthetic/gem_01/focus.png"
    # partner: e.g. partner["gem_01"] = "gem_02" (only for look-alike gems)
    gems, partner = defaultdict(dict), {}
    with open(LABELS) as f:
        # Read labels.csv one row (one image) at a time
        for row in csv.DictReader(f):
            gems[row["gem_id"]][row["variation"]] = row["image_path"]
            if row["lookalike_of"]:
                partner[row["gem_id"]] = row["lookalike_of"]
    return gems, partner


def build_comparisons(gems, partner):
    """List every comparison to run: (group, gem A, image A, gem B, image B, variation)."""
    # 20 gems x 5 variations = 100 genuine, 8 gems x 6 twin images = 48 look-alike,
    # and 190 gem pairs minus the 4 look-alike pairs = 186 impostor. 334 in total.
    comps = []
    # Genuine: each gem's reference vs its own variations
    for g, imgs in gems.items():
        for v, path in imgs.items():
            if v != "reference":
                comps.append(("genuine", g, imgs["reference"], g, path, v))
    # Look-alike: each gem's reference vs every image of its look-alike twin
    for g, twin in partner.items():
        for v, path in gems[twin].items():
            comps.append(("look-alike", g, gems[g]["reference"], twin, path, v))
    # Impostor: references of every unrelated pair of gems
    # combinations() gives every pair once: (gem_01, gem_02), (gem_01, gem_03), ...
    for a, b in combinations(sorted(gems), 2):
        if partner.get(a) != b:
            comps.append(("impostor", a, gems[a]["reference"], b, gems[b]["reference"], "reference"))
    return comps


def summarize(results):
    """Print the results as three tables and return the scores grouped by type."""
    # Collect the scores for each group: genuine, look-alike, impostor
    by_group = defaultdict(list)
    for r in results:
        by_group[r["group"]].append(r["inliers"])

    print("\n=== Genuine: does it recognize the same gem? ===")
    # Split the genuine scores by variation, to see which change hurts matching most
    by_var = defaultdict(list)
    for r in results:
        if r["group"] == "genuine":
            by_var[r["variation"]].append(r["inliers"])
    print(f"{'Variation':<12}{'lowest':>8}{'average':>10}{'highest':>9}")
    for v, s in by_var.items():
        print(f"{v:<12}{min(s):>8}{sum(s) / len(s):>10.0f}{max(s):>9}")

    print("\n=== Different gems: can it tell them apart? ===")
    for grp in ["look-alike", "impostor"]:
        s = by_group[grp]
        print(f"{grp:<12} {len(s):>3} comparisons   highest score {max(s)}   average {sum(s) / len(s):.1f}")

    print("\n=== Error rates at different cut-offs ===")
    print(f"{'Cut-off':<9}{'False reject':>14}{'False accept (look-alike)':>27}{'False accept (impostor)':>25}")
    # For each cut-off, work out what share of comparisons would get the wrong answer
    gen = by_group["genuine"]
    for c in CUTOFFS:
        # Real gem scored too low (wrongly rejected)
        frr = sum(s < c for s in gen) / len(gen)
        # Different gem scored high enough to pass (wrongly accepted)
        fa_l = sum(s >= c for s in by_group["look-alike"]) / len(by_group["look-alike"])
        fa_i = sum(s >= c for s in by_group["impostor"]) / len(by_group["impostor"])
        print(f"{c:<9}{frr:>13.0%}{fa_l:>27.0%}{fa_i:>25.0%}")
    return by_group


def plot(by_group, path):
    """One row of dots per group, on a log scale so small and huge scores both show."""
    groups = ["genuine", "look-alike", "impostor"]
    fig, ax = plt.subplots(figsize=(9, 3.6))
    # Draw one row of dots per group (one dot = one comparison)
    for i, g in enumerate(groups):
        scores = [max(s, 1) for s in by_group[g]]          # log scale can't show 0
        # Nudge dots up and down a little so they don't sit on top of each other
        jitter = [((k * 37) % 21 - 10) / 40 for k in range(len(scores))]
        ax.scatter(scores, [i + j for j in jitter], s=36, color=COLOURS[g],
                   edgecolors="white", linewidths=1, alpha=0.9)
    # Chart labels and styling
    ax.set_xscale("log")
    ax.set_yticks(range(len(groups)))
    ax.set_yticklabels(["Same gem\n(genuine)", "Look-alike\ngem", "Unrelated\ngem"])
    ax.invert_yaxis()
    ax.set_xlabel("Matcher score (inliers, log scale)")
    ax.set_title("Matcher scores on the synthetic Ammolite dataset", loc="left")
    for side in ["top", "right", "left"]:
        ax.spines[side].set_visible(False)
    ax.grid(axis="x", color="#e1e0d9", linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(axis="y", length=0)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    print(f"\nChart saved to {path}")


def main():
    # 1. Read the labels and work out which images to compare
    gems, partner = load_labels()
    comps = build_comparisons(gems, partner)
    RESULTS_DIR.mkdir(exist_ok=True)
    print(f"Running {len(comps)} comparisons (this takes about a minute)...")

    # 2. Run the matcher on every comparison and keep each score
    results = []
    for i, (grp, ga, pa, gb, pb, v) in enumerate(comps, 1):
        inliers, good = match(pa, pb)
        results.append({"group": grp, "gem_a": ga, "gem_b": gb, "variation": v,
                        "image_a": pa, "image_b": pb, "good_matches": good, "inliers": inliers})
        # Show progress every 50 comparisons
        if i % 50 == 0:
            print(f"  {i}/{len(comps)} done")

    # 3. Save every score to a spreadsheet file (CSV)
    out = RESULTS_DIR / "synthetic_scores.csv"
    with open(out, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=results[0].keys())
        writer.writeheader()
        writer.writerows(results)
    print(f"All scores saved to {out}")

    # 4. Print the summary tables and save the chart
    by_group = summarize(results)
    plot(by_group, RESULTS_DIR / "synthetic_scores.png")


# Only run main() when this file is run directly (not when another script imports it)
if __name__ == "__main__":
    main()
