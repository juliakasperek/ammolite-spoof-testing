"""Role C: compare the Nov 27 and Dec 4 scanner rules on the same images.

Run AFTER role_c_holdout_test.py has saved images and holdout_scores.csv.
This does not change the matcher or detector. It only adds the Dec 4 blur/retake rule.

Example:
    python role_c_holdout_test.py --generate --seed 20261127 --gems 8 --output results/role_c_retest
    python role_c_compare_versions.py --input results/role_c_retest/holdout_scores.csv
"""
import argparse
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'src'))
from detector import SHARP_LIMIT, sharpness_score  # December 4 detector


def as_bool(value):
    if isinstance(value, bool):
        return value
    if value not in ('True', 'False'):
        raise ValueError(f'Expected True or False, got {value!r}')
    return value == 'True'


def old_decision(matched, flagged):
    return 'accepted' if matched and not flagged else 'rejected'


def new_decision(matched, flagged, sharpness):
    if sharpness < SHARP_LIMIT:
        return 'retake'
    return old_decision(matched, flagged)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', default='results/role_c_holdout/holdout_scores.csv',
                        help='CSV created by the original role_c_holdout_test.py')
    parser.add_argument('--output', default=None,
                        help='Output folder (default: same folder as input)')
    args = parser.parse_args()
    source = Path(args.input)
    if not source.is_absolute():
        source = ROOT / source
    if not source.exists():
        parser.error(f'{source} does not exist. Generate the holdout images first.')
    destination = Path(args.output) if args.output else source.parent
    if not destination.is_absolute():
        destination = ROOT / destination
    destination.mkdir(parents=True, exist_ok=True)

    with source.open(newline='', encoding='utf-8-sig') as handle:
        old_rows = list(csv.DictReader(handle))
    if not old_rows:
        parser.error('No test rows in the input CSV')

    output = []
    for old in old_rows:
        img_path = ROOT / old['saved_image'].replace('\\', '/')
        img = cv2.imread(str(img_path))
        if img is None:
            raise FileNotFoundError(f'Cannot read {img_path}. The images must still be available.')
        sharpness = sharpness_score(img)
        matched = as_bool(old['matcher_accept'])
        flagged = as_bool(old['detector_alert'])
        was_accepted = as_bool(old['matcher_and_detector_accept'])
        if was_accepted != (matched and not flagged):
            raise ValueError(f'Original CSV has an inconsistent outcome for {img_path}')
        before = old_decision(matched, flagged)
        after = new_decision(matched, flagged, sharpness)
        output.append({
            'specimen': old['specimen'],
            'truth_group': old['truth_group'],
            'family': old['family'],
            'condition': old['condition'],
            'match_score': old['orb_inliers'],
            'matcher_accept': matched,
            'detector_alert': flagged,
            'alert_reasons': old['alert_reasons'],
            'sharpness': round(sharpness, 4),
            'sharpness_limit': SHARP_LIMIT,
            'old_outcome': before,
            'new_outcome': after,
            'changed': before != after,
            'saved_image': old['saved_image'],
        })

    detail_file = destination / 'role_c_version_comparison.csv'
    with detail_file.open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=list(output[0]))
        writer.writeheader()
        writer.writerows(output)

    families = defaultdict(list)
    for row in output:
        families[(row['truth_group'], row['family'])].append(row)
    summary = []
    for (truth, family), group in sorted(families.items()):
        rec = {'truth_group': truth, 'family': family, 'tests': len(group)}
        for outcome in ('accepted', 'rejected'):
            rec['old_' + outcome] = sum(x['old_outcome'] == outcome for x in group)
        for outcome in ('accepted', 'retake', 'rejected'):
            rec['new_' + outcome] = sum(x['new_outcome'] == outcome for x in group)
        rec['changed_to_retake'] = sum(x['old_outcome'] != x['new_outcome'] and x['new_outcome'] == 'retake' for x in group)
        summary.append(rec)

    summary_file = destination / 'role_c_version_summary.csv'
    with summary_file.open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=list(summary[0]))
        writer.writeheader()
        writer.writerows(summary)

    total = {
        'tests':len(output),
        'old_accepted':sum(r['old_outcome']=='accepted' for r in output),
        'new_accepted':sum(r['new_outcome']=='accepted' for r in output),
        'new_retake':sum(r['new_outcome']=='retake' for r in output),
        'new_rejected':sum(r['new_outcome']=='rejected' for r in output),
        'sharpness_limit': SHARP_LIMIT,
        'opencv_version':cv2.__version__,
        'note':'Same synthetic images and prior match/detector decisions; new rule is sharpness-based retake. No physical attack measured.'
    }
    (destination / 'role_c_version_run.json').write_text(json.dumps(total, indent=2), encoding='utf-8')
    print('Compared',len(output),'cases using OpenCV',cv2.__version__)
    for x in summary:
        print(f"{x['family']:23s} ({x['tests']:2d}): old accept={x['old_accepted']:2d}, new accept={x['new_accepted']:2d}, retake={x['new_retake']:2d}, reject={x['new_rejected']:2d}", flush=True)
    print('Files written to',destination)


if __name__ == '__main__':
    main()
