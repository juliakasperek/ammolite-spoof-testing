"""Compare colour and structural matching on labelled synthetic images.

The two methods use the same image pairs. The colour cutoff is chosen using
the development set, then checked on specimens held out from that set.
"""
import argparse
import csv
import json
import random
from collections import defaultdict
from itertools import combinations
from pathlib import Path

import cv2
import numpy as np
from matcher import load_gray
from colour_matcher import colour_features, colour_similarity

STRUCTURE_CUTOFF = 15  # Existing team's cutoff; do not tune on the test set.


class StructureCache:
    """Use the team's ORB matching method while reusing image features."""
    def __init__(self):
        self.orb = cv2.ORB_create(nfeatures=2000)
        self.matcher = cv2.BFMatcher(cv2.NORM_HAMMING)
        self.features = {}

    def _features(self, path):
        if path not in self.features:
            self.features[path] = self.orb.detectAndCompute(load_gray(str(path)), None)
        return self.features[path]

    def match(self, a, b):
        kp1, des1 = self._features(a)
        kp2, des2 = self._features(b)
        if des1 is None or des2 is None:
            return (0, 0)
        pairs = self.matcher.knnMatch(des1, des2, k=2)
        good = [p[0] for p in pairs if len(p) == 2 and p[0].distance < 0.75 * p[1].distance]
        if len(good) < 4:
            return (0, len(good))
        pts1 = np.float32([kp1[m.queryIdx].pt for m in good])
        pts2 = np.float32([kp2[m.trainIdx].pt for m in good])
        _, mask = cv2.findHomography(pts1, pts2, cv2.RANSAC, 5.0)
        return (int(mask.sum()) if mask is not None else 0, len(good))


def load_labels(path):
    gems = defaultdict(dict)
    twins = {}
    with path.open(newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            gem = row["gem_id"].strip()
            variation = row["variation"].strip()
            filename = Path(row["image_path"])
            if not filename.is_file():
                # The team's synthetic generator uses repo-root-relative paths.
                # A future real-image manifest may use paths beside labels.csv.
                candidates = [(Path.cwd() / filename).resolve(),
                              (path.parent / filename).resolve()]
                filename = next((p for p in candidates if p.is_file()), filename)
            if not filename.is_file():
                raise FileNotFoundError(f"Image missing: {row['image_path']}")
            if variation in gems[gem]:
                raise ValueError(f"Duplicate label: {gem}, {variation}")
            gems[gem][variation] = filename
            twin = row.get("lookalike_of", "").strip()
            if twin:
                twins[gem] = twin
    if len(gems) < 4:
        raise ValueError("Need at least four labelled specimen identities")
    for gem, variations in gems.items():
        if "reference" not in variations or len(variations) < 2:
            raise ValueError(f"{gem} needs a reference and at least one variation")
    for gem, twin in twins.items():
        if twin not in gems or twins.get(twin) != gem or gem == twin:
            raise ValueError(f"Bad look-alike labels for {gem}: {twin}")
    return dict(gems), twins


def specimen_split(gems, twins, seed):
    # Keep look-alike pairs together so they cannot leak across the split.
    paired = set()
    units = []
    for gem in sorted(gems):
        if gem in paired:
            continue
        twin = twins.get(gem)
        if twin:
            units.append(tuple(sorted((gem, twin))))
            paired.update((gem, twin))
        else:
            units.append((gem,))
            paired.add(gem)
    pair_units = [u for u in units if len(u) == 2]
    solo_units = [u for u in units if len(u) == 1]
    rng = random.Random(seed)
    rng.shuffle(pair_units)
    rng.shuffle(solo_units)
    dev = set(x for u in pair_units[:len(pair_units)//2] + solo_units[:len(solo_units)//2] for x in u)
    test = set(gems) - dev
    if len(dev) < 2 or len(test) < 2:
        raise ValueError("Not enough specimens for separate development and test sets")
    return {"development": sorted(dev), "test": sorted(test)}


def comparisons(ids, gems, twins):
    """Yield genuine, look-alike, and unrelated comparisons, each with truth label."""
    ids = sorted(ids)
    for gem in ids:
        ref = gems[gem]["reference"]
        for var, file in sorted(gems[gem].items()):
            if var != "reference":
                yield ("genuine", gem, gem, var, ref, file, 1)
    # Test both directions for look-alike specimens, including variations.
    for gem in ids:
        twin = twins.get(gem)
        if twin in ids:
            for var, file in sorted(gems[twin].items()):
                yield ("lookalike", gem, twin, var, gems[gem]["reference"], file, 0)
    for a, b in combinations(ids, 2):
        if twins.get(a) == b:
            continue
        yield ("different", a, b, "reference", gems[a]["reference"], gems[b]["reference"], 0)


def errors(rows, score_key, threshold):
    genuine = [r for r in rows if r["is_same"] == 1]
    different = [r for r in rows if r["is_same"] == 0]
    if not genuine or not different:
        raise ValueError("Need genuine and different-specimen pairs")
    frr = sum(r[score_key] < threshold for r in genuine) / len(genuine)
    far = sum(r[score_key] >= threshold for r in different) / len(different)
    return {"genuine": len(genuine), "different": len(different), "false_rejection_rate": round(frr, 4), "false_acceptance_rate": round(far, 4)}


def colour_cutoff(development_rows):
    # Choose the cutoff on development images, not the final test images.
    thresholds = [i / 200 for i in range(201)]
    ranked = []
    for t in thresholds:
        e = errors(development_rows, "colour_score", t)
        ranked.append((e["false_acceptance_rate"] + e["false_rejection_rate"],
                       e["false_acceptance_rate"], -t, t))
    return min(ranked)[-1]


def run(labels, output, seed):
    gems, twins = load_labels(labels)
    split = specimen_split(gems, twins, seed)
    output.mkdir(parents=True, exist_ok=True)
    # Cache colour and ORB features because each photo is compared many times.
    colour_cache = {}
    structure_cache = StructureCache()
    rows = []
    for dataset, identities in split.items():
        pairs = list(comparisons(identities, gems, twins))
        print(f"{dataset}: {len(identities)} identities, {len(pairs)} comparisons", flush=True)
        for i, (category, ref_id, query_id, variation, ref, image, is_same) in enumerate(pairs, 1):
            if ref not in colour_cache:
                colour_cache[ref] = colour_features(ref)
            if image not in colour_cache:
                colour_cache[image] = colour_features(image)
            colour_score = colour_similarity(colour_cache[ref], colour_cache[image])
            structure_inliers, good_matches = structure_cache.match(ref, image)
            rows.append(dict(split=dataset, category=category, enrolled_id=ref_id,
                             image_id=query_id, variation=variation, is_same=is_same,
                             reference=str(ref), test_image=str(image),
                             colour_score=round(colour_score, 6), structure_inliers=structure_inliers,
                             structure_good_matches=good_matches))
            if i % 50 == 0:
                print(f"  {i}/{len(pairs)}", flush=True)
    development = [r for r in rows if r["split"] == "development"]
    testing = [r for r in rows if r["split"] == "test"]
    colour_threshold = colour_cutoff(development)
    for r in rows:
        r["colour_accepted"] = int(r["colour_score"] >= colour_threshold)
        r["structure_accepted"] = int(r["structure_inliers"] >= STRUCTURE_CUTOFF)
    with (output / "comparison_scores.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    summary = []
    for dataset, group in (("development", development), ("test", testing)):
        for method, key, threshold in (("colour", "colour_score", colour_threshold),
                                       ("structure", "structure_inliers", STRUCTURE_CUTOFF)):
            subset = errors(group, key, threshold)
            summary.append(dict(split=dataset, matcher=method, threshold=threshold, **subset))
    with (output / "comparison_summary.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0]))
        w.writeheader()
        w.writerows(summary)
    # Show results by image variation, not just an overall error rate.
    breakdown = []
    for dataset in ("development", "test"):
        subset = [r for r in rows if r["split"] == dataset]
        groups = defaultdict(list)
        for r in subset:
            groups[(r["category"], r["variation"])].append(r)
        for (category, variation), group in sorted(groups.items()):
            for method, result_key in (("colour", "colour_accepted"),
                                       ("structure", "structure_accepted")):
                breakdown.append(dict(split=dataset, matcher=method, category=category,
                                      variation=variation, cases=len(group),
                                      accepted=sum(r[result_key] for r in group),
                                      acceptance_rate=round(sum(r[result_key] for r in group) / len(group), 4)))
    with (output / "comparison_breakdown.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(breakdown[0]))
        w.writeheader()
        w.writerows(breakdown)
    settings = {"seed": seed, "labels": str(labels), "structure_cutoff": STRUCTURE_CUTOFF,
                "colour_cutoff_from_development": colour_threshold, "identities": split,
                "note": "Synthetic-only baseline; not physical Ammolite security evidence."}
    with (output / "comparison_settings.json").open("w", encoding="utf-8") as f:
        json.dump(settings, f, indent=2)
    print("\nSUMMARY (held-out test identities)")
    for r in summary:
        if r["split"] == "test":
            print(f"{r['matcher']}: FAR={r['false_acceptance_rate']:.1%}, FRR={r['false_rejection_rate']:.1%}, cutoff={r['threshold']}")
    print(f"Saved results in {output}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--labels", type=Path, default=Path("data/synthetic/labels.csv"))
    ap.add_argument("--output", type=Path, default=Path("results/colour_structure"))
    ap.add_argument("--seed", type=int, default=20261210)
    args = ap.parse_args()
    run(args.labels, args.output, args.seed)
