"""Independent Role C hold-out check for a proposed optical authentication prototype.

Run from repository root:
    python role_c_holdout_test.py --generate --seed 20261127 --gems 8
    python role_c_holdout_test.py                # rerun on generated images

This script imports the team's source modules without changing them. It reports
only synthetic, simulated results. A positive detector result is an image
artifact alert, NOT proof of malicious intent or presentation attack detection.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
import generate_synthetic as generator  # noqa: E402
from detector import check, SCREEN_LIMIT, JPEG_LIMIT, SEAM_LIMIT  # noqa: E402
from matcher import match  # noqa: E402
from spoof_tests.screen import screen_photo  # noqa: E402
from spoof_tests.splice import splice  # noqa: E402

CUTOFF = 15  # Keep existing repo cutoff; do NOT retune on the hold-out set.


def jpeg_roundtrip(img, quality):
    ok, encoded = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, quality])
    if not ok:
        raise RuntimeError("JPEG encode failed")
    return cv2.imdecode(encoded, cv2.IMREAD_COLOR)


def persist_and_evaluate(img, reference_path, dest, gem_id, kind, family, transform):
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not cv2.imwrite(str(dest), img):
        raise OSError(f"Could not write {dest}")
    scores, caught_by = check(img)
    inliers, n_good = match(str(reference_path), str(dest))
    matcher_accept = inliers >= CUTOFF
    combo_accept = matcher_accept and not caught_by
    return {
        "specimen": gem_id,
        "truth_group": kind,
        "family": family,
        "condition": transform,
        "source_label": "synthetic hold-out (new seed)",
        "detector_alert": bool(caught_by),
        "alert_reasons": ";".join(caught_by),
        "screen_score": round(scores["screen"], 3),
        "jpeg_score": round(scores["jpeg"], 4),
        "seam_score": round(scores["seam"], 3),
        "orb_inliers": inliers,
        "orb_good_matches": n_good,
        "matcher_accept": matcher_accept,
        "matcher_and_detector_accept": combo_accept,
        "saved_image": str(dest.relative_to(ROOT)),
    }


def build_dataset(dataset, seed, count):
    if dataset.exists() and any(dataset.iterdir()):
        raise RuntimeError(f"Refusing to overwrite existing dataset: {dataset}. Use --skip-generate, or choose a fresh directory.")
    generator.MASTER_SEED = seed
    generator.NUM_GEMS = count
    generator.IMAGE_SIZE = 768
    generator.LOOKALIKE_PAIRS = [(i, i + 1) for i in range(1, count, 2)]
    generator.OUTPUT_DIR = dataset
    generator.main()


def load_dataset(dataset):
    labels = dataset / "labels.csv"
    if not labels.exists():
        raise FileNotFoundError(f"Missing {labels}; run with --generate")
    gems = defaultdict(dict)
    with labels.open(newline="", encoding="utf8") as f:
        for row in csv.DictReader(f):
            gems[row["gem_id"]][row["variation"]] = Path(row["image_path"])
    return dict(sorted(gems.items()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--generate", action="store_true", help="Create new unseen synthetic specimens")
    parser.add_argument("--seed", type=int, default=20261127)
    parser.add_argument("--gems", type=int, default=8)
    parser.add_argument("--output", default="results/role_c_holdout")
    args = parser.parse_args()
    if args.gems < 4 or args.gems % 2:
        parser.error("--gems must be even and >=4 for look-alike pairs")
    out = ROOT / args.output
    dataset = out / "holdout_images"
    if args.generate:
        build_dataset(dataset, args.seed, args.gems)
    gems = load_dataset(dataset)
    ids = list(gems)
    if len(ids) != args.gems:
        raise ValueError(f"Found {len(ids)} gems, expected {args.gems}")

    rows = []
    total = 0
    for i, gem in enumerate(ids):
        reference = gems[gem]["reference"]
        # Truly labelled synthetic variation images are appropriate for genuine acceptance tests.
        for v in ("reference", "lighting", "angle", "rotation", "crop", "focus"):
            img = cv2.imread(str(gems[gem][v]))
            rows.append(persist_and_evaluate(img, reference, out / "evaluated" / gem / f"genuine_{v}.png", gem,
                                             "genuine", "original_variations", v))
        # JPEG is commonly produced by legitimate cameras or workflows: must not be presumed an attack.
        base = cv2.imread(str(gems[gem]["angle"]))
        for quality in (95, 85, 70, 50):
            variant = jpeg_roundtrip(base, quality)
            rows.append(persist_and_evaluate(variant, reference, out / "evaluated" / gem / f"legit_jpeg_q{quality}.png", gem,
                                             "genuine", "legitimate_jpeg", f"jpeg_q{quality}"))
        # New, controlled screen-replay-like simulations, with and without extra modifications.
        for strength in (0.2, 0.5, 1.0):
            replay = screen_photo(base, strength)
            rows.append(persist_and_evaluate(replay, reference, out / "evaluated" / gem / f"replay_{strength:.1f}.png", gem,
                                             "simulated_spoof", "screen_simulation", f"screen_strength_{strength:.1f}"))
            blurred = cv2.GaussianBlur(replay, (0, 0), 1.7)
            rows.append(persist_and_evaluate(blurred, reference, out / "evaluated" / gem / f"replay_{strength:.1f}_blur.png", gem,
                                             "simulated_spoof", "screen_plus_blur", f"screen_{strength:.1f}_blur_1.7"))
            recompressed = jpeg_roundtrip(replay, 80)
            rows.append(persist_and_evaluate(recompressed, reference, out / "evaluated" / gem / f"replay_{strength:.1f}_jpeg.png", gem,
                                             "simulated_spoof", "screen_plus_jpeg", f"screen_{strength:.1f}_jpeg_80"))
        other = cv2.imread(str(gems[ids[(i+2) % len(ids)]]["reference"]))
        for strength in (0.4, 0.7):
            spliced = splice(base, other, strength)
            rows.append(persist_and_evaluate(spliced, reference, out / "evaluated" / gem / f"splice_{strength:.1f}.png", gem,
                                             "simulated_spoof", "splice_simulation", f"splice_{strength:.1f}"))
            recompressed = jpeg_roundtrip(spliced, 80)
            rows.append(persist_and_evaluate(recompressed, reference, out / "evaluated" / gem / f"splice_{strength:.1f}_jpeg.png", gem,
                                             "simulated_spoof", "splice_plus_jpeg", f"splice_{strength:.1f}_jpeg_80"))
        total += 1
        print(f"evaluated {total}/{len(ids)}: {gem}", flush=True)

    out.mkdir(parents=True, exist_ok=True)
    with (out / "holdout_scores.csv").open("w", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader(); writer.writerows(rows)

    groups = defaultdict(list)
    for r in rows:
        groups[(r["truth_group"],r["family"])].append(r)
    summary = []
    for (truth, family), subset in sorted(groups.items()):
        summary.append({
            "truth_group": truth, "family": family, "n": len(subset),
            "detector_alerts": sum(r["detector_alert"] for r in subset),
            "detector_alert_rate": round(sum(r["detector_alert"] for r in subset) / len(subset), 4),
            "matcher_accepted": sum(r["matcher_accept"] for r in subset),
            "matcher_accept_rate": round(sum(r["matcher_accept"] for r in subset) / len(subset), 4),
            "combined_accepted": sum(r["matcher_and_detector_accept"] for r in subset),
            "combined_accept_rate": round(sum(r["matcher_and_detector_accept"] for r in subset) / len(subset), 4),
        })
    with (out / "holdout_summary.csv").open("w", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, fieldnames=summary[0].keys())
        writer.writeheader(); writer.writerows(summary)

    config = {
        "seed": args.seed, "holdout_specimens": len(ids), "resolution": 768,
        "cutoff": CUTOFF, "screen_limit":SCREEN_LIMIT, "jpeg_limit":JPEG_LIMIT,"seam_limit":SEAM_LIMIT,
        "opencv": cv2.__version__, "cases": len(rows),
        "note": "Synthetic images from same generator but a seed not used by original repository. Detector limits preserved; no refitting. Labels reflect simulator intent, not validated physical attacks.",
    }
    (out / "holdout_run.json").write_text(json.dumps(config, indent=2), encoding="utf8")
    print("\n" + json.dumps(summary, indent=2))
    print(f"\nWritten to {out}")

if __name__ == "__main__":
    main()
