"""
The original photos are read from ZIP files and are never saved as outputs.
"""
import argparse
import csv
import hashlib
import json
import random
import re
import statistics
import zipfile
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np

# Preliminary cutoffs from the synthetic tests, not calibrated on real photos.
ORB_CUTOFF_FROM_SYNTHETIC = 15
COLOUR_CUTOFF_FROM_SYNTHETIC = 0.29
SHARPNESS_CUTOFF_FROM_SYNTHETIC = 7.0


def write_csv(path, rows, columns):
    with path.open('w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)



def load_photo_map(path):
    """Read the private mapping without copying original names into outputs."""
    if not path.is_file():
        raise ValueError(f'Photo lookup file not found: {path}')
    mapping = {}
    digest_ids = {}
    id_digests = {}
    with path.open(newline='', encoding='utf-8-sig') as file:
        reader = csv.DictReader(file)
        if not {'photo_id', 'original_image_key', 'original_sha256'}.issubset(reader.fieldnames or []):
            raise ValueError('Private photo lookup is missing required columns.')
        for row in reader:
            key = row['original_image_key']
            digest = row['original_sha256']
            photo_id = row['photo_id']
            if not re.fullmatch(r'P-[0-9A-F]{12}', photo_id):
                raise ValueError('Invalid photo ID format in private lookup.')
            if key in mapping:
                raise ValueError('Duplicate image entry in private lookup.')
            if digest in digest_ids and digest_ids[digest] != photo_id:
                raise ValueError('Exact duplicate image has two different photo IDs.')
            if photo_id in id_digests and id_digests[photo_id] != digest:
                raise ValueError('Photo ID is reused for different images.')
            mapping[key] = (photo_id, digest)
            digest_ids[digest] = photo_id
            id_digests[photo_id] = digest
    return mapping


def validate_photo_mapping(inventory, photo_map):
    """Ensure every source photo has the expected private ID and checksum."""
    for row in inventory:
        found = photo_map.get(row['image_key'])
        if found is None:
            raise ValueError('A source photograph is missing from the private lookup.')
        photo_id, expected_sha = found
        if expected_sha != row['sha256']:
            raise ValueError('A photograph differs from the one in the private lookup.')
    return {key: photo_id for key, (photo_id, _) in photo_map.items()}

def scale_image(img, max_side=1000):
    h, w = img.shape[:2]
    if max(h, w) > max_side:
        ratio = max_side / max(h, w)
        return cv2.resize(img, (max(1, int(w * ratio)), max(1, int(h * ratio))))
    return img


def decode(blob):
    img = cv2.imdecode(np.frombuffer(blob, np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError('Could not decode photo')
    return img


def colour_hist(img):
    # Use the same colour histogram as the synthetic comparison.
    img = scale_image(img)
    h, w = img.shape[:2]
    margin = int(min(h, w) * 0.12)
    if margin:
        img = img[margin:h-margin, margin:w-margin]
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    mask = cv2.inRange(hsv, (0, 32, 32), (179, 255, 255))
    if cv2.countNonZero(mask) < 100:
        return None
    hist = cv2.calcHist([hsv], [0, 1], mask, [24, 12], [0, 180, 0, 256])
    return (hist / max(float(hist.sum()), 1.0)).astype(np.float32)


def colour_score(a, b):
    if a is None or b is None:
        return None
    return float(np.clip(1.0 - cv2.compareHist(a, b, cv2.HISTCMP_BHATTACHARYYA), 0, 1))


class StructureMatcher:
    """Compare image features using the same ORB method as the team."""
    def __init__(self):
        self.orb = cv2.ORB_create(nfeatures=2000)
        self.bf = cv2.BFMatcher(cv2.NORM_HAMMING)

    def features(self, img):
        grey = cv2.cvtColor(scale_image(img), cv2.COLOR_BGR2GRAY)
        return self.orb.detectAndCompute(grey, None)

    def compare(self, a, b):
        kp1, des1 = a
        kp2, des2 = b
        if des1 is None or des2 is None:
            return 0, 0
        pairs = self.bf.knnMatch(des1, des2, k=2)
        good = [p[0] for p in pairs if len(p) == 2 and p[0].distance < .75*p[1].distance]
        if len(good) < 4:
            return 0, len(good)
        pts1 = np.float32([kp1[m.queryIdx].pt for m in good])
        pts2 = np.float32([kp2[m.trainIdx].pt for m in good])
        _, mask = cv2.findHomography(pts1, pts2, cv2.RANSAC, 5.0)
        return (int(mask.sum()) if mask is not None else 0), len(good)


def sharpness(img):
    # Match the sharpness calculation used by the current detector.
    h, w = img.shape[:2]
    margin = int(.12 * min(h, w))
    mid = img[margin:h-margin, margin:w-margin] if margin else img
    grey = cv2.cvtColor(mid, cv2.COLOR_BGR2GRAY).astype(np.float32)
    grey = cv2.GaussianBlur(grey, (0, 0), 1.0)
    return float(cv2.Laplacian(grey, cv2.CV_32F).var())


def jpeg_artifact_score(img):
    """Measure 8x8 block edges using the team's JPEG detector method."""
    grey = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)
    dx = np.abs(np.diff(grey, axis=1))
    dy = np.abs(np.diff(grey, axis=0))
    edge_x = np.arange(dx.shape[1]) % 8 == 7
    edge_y = np.arange(dy.shape[0]) % 8 == 7
    on_edges = (dx[:, edge_x].mean() + dy[edge_y, :].mean()) / 2
    elsewhere = (dx[:, ~edge_x].mean() + dy[~edge_y, :].mean()) / 2
    return float(on_edges / (elsewhere + 1e-6))


def phash(img):
    grey = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    tiny = cv2.resize(grey, (32, 32), interpolation=cv2.INTER_AREA).astype(np.float32)
    block = cv2.dct(tiny)[:8, :8].copy()
    flat = block.flatten()
    median = float(np.median(flat[1:]))
    bits = 0
    for i, value in enumerate(flat):
        if i and value > median:
            bits |= (1 << i)
    return bits


def variations(img):
    """Known-source image modifications; no physical spoof success implied."""
    yield 'brightness_70pct', cv2.convertScaleAbs(img, alpha=.7, beta=0)
    # Clip the brighter pixels instead of wrapping values above 255.
    yield 'brightness_130pct', np.uint8(np.clip(img.astype(np.float32) * 1.3, 0, 255))
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    hsv[..., 0] = ((hsv[..., 0].astype(np.int16) + 12) % 180).astype(np.uint8)
    yield 'hue_shift_12', cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
    h, w = img.shape[:2]
    affine = cv2.getRotationMatrix2D((w/2, h/2), 8, 1)
    yield 'rotation_8deg', cv2.warpAffine(img, affine, (w, h), flags=cv2.INTER_LINEAR,
                                         borderMode=cv2.BORDER_REFLECT_101)
    ok, encoded = cv2.imencode('.jpg', img, [cv2.IMWRITE_JPEG_QUALITY, 85])
    if not ok:
        raise ValueError('JPEG encode failed')
    yield 'jpeg_quality_85', decode(encoded.tobytes())
    yield 'blur_sigma_1_5', cv2.GaussianBlur(img, (0, 0), 1.5)


def med(values):
    return round(statistics.median(values), 3) if values else None


def load_archives(zip_inputs):
    """Read images from the ZIPs and identify exact duplicate files."""
    all_rows = []
    blobs = {}
    seen = {}
    for collection, path in zip_inputs:
        with zipfile.ZipFile(path) as z:
            for name in sorted(z.namelist()):
                if not name.lower().endswith(('.jpg', '.jpeg', '.png')):
                    continue
                blob = z.read(name)
                digest = hashlib.sha256(blob).hexdigest()
                uid = f'{collection}:{name}'
                duplicate = seen.get(digest, '')
                if not duplicate:
                    seen[digest] = uid
                    blobs[uid] = blob
                all_rows.append({'image_key': uid, 'collection': collection,
                                 'filename': name.rsplit('/', 1)[-1],
                                 'sha256': digest, 'duplicate_of': duplicate,
                                 'file_bytes': len(blob)})
    return all_rows, blobs


def record_image_inventory(inventory, blobs, matcher, output, photo_ids):
    """Measure each unique photo and copy its measurements to duplicates."""
    unique = [row for row in inventory if not row['duplicate_of']]

    for index, row in enumerate(unique, 1):
        image = decode(blobs[row['image_key']])
        height, width = image.shape[:2]
        keypoints, _ = matcher.features(image)
        focus_score = sharpness(image)
        jpeg_score = jpeg_artifact_score(image)

        row.update(
            width=width, height=height, orb_keypoints=len(keypoints),
            sharpness=round(focus_score, 4),
            jpeg_artifact_score=round(jpeg_score, 4),
            preliminary_sharpness_below_7=int(focus_score < SHARPNESS_CUTOFF_FROM_SYNTHETIC),
            preliminary_jpeg_above_1_10=int(jpeg_score > 1.10),
        )
        if index % 100 == 0:
            print(f'Inventory checked {index}/{len(unique)}', flush=True)

    measured = {row['image_key']: row for row in unique}
    measurement_fields = (
        'width', 'height', 'orb_keypoints', 'sharpness',
        'jpeg_artifact_score', 'preliminary_sharpness_below_7',
        'preliminary_jpeg_above_1_10',
    )
    for row in inventory:
        if row['duplicate_of']:
            original = measured[row['duplicate_of']]
            row.update({field: original[field] for field in measurement_fields})

    # Keep source paths and content hashes out of GitHub-bound CSV files.
    public_rows = [{
        'photo_id': photo_ids[row['image_key']],
        'collection': row['collection'],
        'exact_duplicate_entry': int(bool(row['duplicate_of'])),
        'file_bytes': row['file_bytes'],
        **{field: row[field] for field in measurement_fields},
    } for row in inventory]
    write_csv(output / 'real_photo_inventory.csv', public_rows, [
        'photo_id', 'collection', 'exact_duplicate_entry', 'file_bytes', *measurement_fields,
    ])
    return unique


def compare_photo_edits(sample, blobs, matcher, output, photo_ids):
    """Compare each photo with six edits made from that same source image."""
    rows = []
    original_features = {}

    for index, row in enumerate(sample, 1):
        image_key = row['image_key']
        photo = scale_image(decode(blobs[image_key]))
        orb_features = matcher.features(photo)
        colour_features = colour_hist(photo)
        original_features[image_key] = (orb_features, colour_features, phash(photo))

        for edit_name, edited_photo in variations(photo):
            inliers, good_matches = matcher.compare(
                orb_features, matcher.features(edited_photo)
            )
            similarity = colour_score(colour_features, colour_hist(edited_photo))
            rows.append({
                'collection': row['collection'],
                'photo_id': photo_ids[image_key],
                'variation': edit_name,
                'same_source_image': 1,
                'structure_inliers': inliers,
                'good_orb_matches': good_matches,
                'colour_score': round(similarity, 5) if similarity is not None else '',
                'structure_pass_synthetic_cutoff': int(inliers >= ORB_CUTOFF_FROM_SYNTHETIC),
                'colour_pass_synthetic_cutoff': (
                    int(similarity >= COLOUR_CUTOFF_FROM_SYNTHETIC)
                    if similarity is not None else ''
                ),
            })
        if index % 10 == 0:
            print(f'Known-source variations checked {index}/{len(sample)}', flush=True)

    write_csv(output / 'real_photo_variations.csv', rows, [
        'collection', 'photo_id', 'variation', 'same_source_image',
        'structure_inliers', 'good_orb_matches', 'colour_score',
        'structure_pass_synthetic_cutoff', 'colour_pass_synthetic_cutoff',
    ])
    return rows, original_features


def summarize_photo_edits(rows, output):
    groups = defaultdict(list)
    for row in rows:
        groups[(row['collection'], row['variation'])].append(row)

    summary = []
    for (collection, variation), group in sorted(groups.items()):
        colour_values = [row['colour_score'] for row in group if row['colour_score'] != '']
        summary.append({
            'collection': collection,
            'variation': variation,
            'cases': len(group),
            'median_structure_inliers': med([r['structure_inliers'] for r in group]),
            'median_colour_similarity': med(colour_values),
            'structure_passing_synthetic_cutoff': sum(
                r['structure_pass_synthetic_cutoff'] for r in group
            ),
            'colour_passing_synthetic_cutoff': sum(
                r['colour_pass_synthetic_cutoff'] for r in group
            ),
        })
    write_csv(output / 'real_photo_variation_summary.csv', summary, [
        'collection', 'variation', 'cases', 'median_structure_inliers',
        'median_colour_similarity', 'structure_passing_synthetic_cutoff',
        'colour_passing_synthetic_cutoff',
    ])


def find_candidate_pairs(microscope_photos, general_sample, features, matcher, output, photo_ids):
    """Rank visually similar photo pairs for optional manual review."""
    candidates = []

    for index, first in enumerate(microscope_photos):
        image_a = first['image_key']
        orb_a, colour_a, hash_a = features[image_a]
        for second in microscope_photos[index + 1:]:
            image_b = second['image_key']
            orb_b, colour_b, hash_b = features[image_b]
            inliers, good_matches = matcher.compare(orb_a, orb_b)
            similarity = colour_score(colour_a, colour_b)
            candidates.append({
                'collection': 'microscope', 'photo_id_a': photo_ids[image_a],
                'photo_id_b': photo_ids[image_b],
                'structure_inliers': inliers, 'good_orb_matches': good_matches,
                'colour_similarity': round(similarity, 5) if similarity is not None else '',
                'phash_hamming': (hash_a ^ hash_b).bit_count(),
                'review_status': 'not_reviewed',
            })

    # Only examine the 30 closest-looking pairs in the general-photo sample.
    # This avoids comparing every image against every other image.
    shortlisted = []
    for index, first in enumerate(general_sample):
        image_a = first['image_key']
        for second in general_sample[index + 1:]:
            image_b = second['image_key']
            hash_a = features[image_a][2]
            hash_b = features[image_b][2]
            shortlisted.append(((hash_a ^ hash_b).bit_count(), image_a, image_b))

    for distance, image_a, image_b in sorted(shortlisted)[:30]:
        orb_a, colour_a, _ = features[image_a]
        orb_b, colour_b, _ = features[image_b]
        inliers, good_matches = matcher.compare(orb_a, orb_b)
        similarity = colour_score(colour_a, colour_b)
        candidates.append({
            'collection': 'ammolite_sample', 'photo_id_a': photo_ids[image_a],
            'photo_id_b': photo_ids[image_b],
            'structure_inliers': inliers, 'good_orb_matches': good_matches,
            'colour_similarity': round(similarity, 5) if similarity is not None else '',
            'phash_hamming': distance, 'review_status': 'not_reviewed',
        })

    candidates.sort(key=lambda row: (
        row['collection'], -row['structure_inliers'], row['phash_hamming']
    ))
    selected = []
    for collection in ('microscope', 'ammolite_sample'):
        selected.extend([row for row in candidates if row['collection'] == collection][:15])

    write_csv(output / 'possible_photo_pairs_FOR_REVIEW.csv', selected, [
        'collection', 'photo_id_a', 'photo_id_b', 'structure_inliers',
        'good_orb_matches', 'colour_similarity', 'phash_hamming',
        'review_status',
    ])
    return selected


def run(args):
    output = Path(args.out)
    output.mkdir(parents=True, exist_ok=True)
    inventory, blobs = load_archives([
        ('ammolite', args.ammolite_zip),
        ('microscope', args.microscope_zip),
    ])
    # Validate the private mapping before writing any result files.
    photo_ids = validate_photo_mapping(inventory, load_photo_map(args.photo_map))
    matcher = StructureMatcher()
    unique = record_image_inventory(inventory, blobs, matcher, output, photo_ids)

    microscope_photos = [row for row in unique if row['collection'] == 'microscope']
    general_photos = [row for row in unique if row['collection'] == 'ammolite']
    rng = random.Random(args.seed)
    general_sample = sorted(
        rng.sample(general_photos, min(args.general_sample, len(general_photos))),
        key=lambda row: row['image_key'],
    )
    sample = sorted(microscope_photos, key=lambda row: row['image_key']) + general_sample

    edited_rows, features = compare_photo_edits(sample, blobs, matcher, output, photo_ids)
    summarize_photo_edits(edited_rows, output)
    candidate_pairs = find_candidate_pairs(
        microscope_photos, general_sample, features, matcher, output, photo_ids
    )

    settings = {
        'original_image_file_count': len(inventory),
        'unique_sha256_file_count': len(unique),
        'exact_duplicate_count': len(inventory) - len(unique),
        'microscope_unique_count': len(microscope_photos),
        'general_unique_count': len(general_photos),
        'general_sample_count': len(general_sample),
        'known_source_image_count': len(sample),
        'known_source_variation_tests': len(edited_rows),
        'candidate_pair_rows': len(candidate_pairs),
        'random_seed': args.seed,
        'opencv': cv2.__version__,
        'numpy': np.__version__,
        'matcher': 'grayscale ORB ratio 0.75 + RANSAC reprojection 5, from team matcher.py',
        'colour': 'HSV hue+saturation histogram Bhattacharyya similarity, matching prior baseline',
        'existing_synthetic_thresholds': {
            'orb': ORB_CUTOFF_FROM_SYNTHETIC,
            'colour': COLOUR_CUTOFF_FROM_SYNTHETIC,
            'sharpness': SHARPNESS_CUTOFF_FROM_SYNTHETIC,
        },
        'test_scope': (
            'Compares each photograph with digital edits of itself. '
            'Separate camera captures and the suggested photo pairs were not evaluated for identification.'
        ),
        'data_handling': 'Input photos accessed from ZIP in memory; no original image bytes exported.',
        'photo_references': 'Random P-IDs; filenames and SHA-256 hashes are held separately in a private lookup CSV.',
    }
    (output / 'real_photo_run.json').write_text(
        json.dumps(settings, indent=2), encoding='utf-8'
    )
    print('Finished.', json.dumps({
        'unique_images': len(unique),
        'known_source_tests': len(edited_rows),
        'candidate_pairs': len(candidate_pairs),
        'output': str(output),
    }, indent=2), flush=True)
    return settings


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--ammolite-zip', required=True, type=Path)
    p.add_argument('--microscope-zip', required=True, type=Path)
    p.add_argument('--photo-map', required=True, type=Path,
                   help='Private CSV mapping source photos to stable anonymous IDs')
    p.add_argument('--out', default=Path('results/real_photo'), type=Path)
    p.add_argument('--seed', default=20261211, type=int)
    p.add_argument('--general-sample', default=24, type=int)
    args = p.parse_args()
    run(args)


if __name__ == '__main__':
    main()
