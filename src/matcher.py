"""
matcher.py - Baseline matcher for the Ammolite spoof-testing project

Purpose:
    Compares two photos and gives a score for how likely they show the same
    piece. This is our stand-in for the real scanner, so we can test whether
    attacks (blur, colour changes, fakes) can fool it.

How it works:
    1. Opens both photos, shrinks them to a manageable size, and turns them grey
       (so it compares patterns and cracks, not colour)
    2. Finds distinctive spots in each photo (corners, crack edges, pattern details)
    3. Finds which spots look alike in both photos
    4. Checks which matching spots line up in a consistent way, like the same
       surface seen from a slightly different position. These are called "inliers".
    More inliers = more likely the same piece.

How to run:
    source venv/bin/activate
    python src/matcher.py path/to/photo1.jpg path/to/photo2.jpg
"""

import sys
import cv2
import numpy as np

# Photos are shrunk so the longest side is at most this many pixels (faster)
MAX_SIZE = 1000


def load_gray(path):
    """Open a photo, shrink it if it's large, and convert it to greyscale."""
    img = cv2.imread(path)
    if img is None:
        raise FileNotFoundError(f"Could not open {path}")

    # Shrink large photos, keeping the same shape
    h, w = img.shape[:2]
    scale = MAX_SIZE / max(h, w)
    if scale < 1:
        img = cv2.resize(img, (int(w * scale), int(h * scale)))

    # Greyscale removes colour, leaving brightness patterns (texture, cracks)
    return cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)


def match(path1, path2):
    """Compare two photos. Returns (inliers, good_matches).
    inliers is the score we use: a higher number means more likely the same piece."""
    _, mask, good = line_up(load_gray(path1), load_gray(path2))
    inliers = int(mask.sum()) if mask is not None else 0
    return inliers, good


def line_up(img1, img2):
    """Work out how to line up grey photo 1 with grey photo 2.
    Returns (line_up, mask, good_matches):
      line_up = how to move photo 1 so it sits on top of photo 2 (None if it can't)
      mask    = which matches agree with that line-up (the inliers)
    detector.py also uses this, to line up two photos before comparing their colours."""
    # ORB finds up to 2000 distinctive spots per photo and describes each one
    orb = cv2.ORB_create(nfeatures=2000)
    kp1, des1 = orb.detectAndCompute(img1, None)
    kp2, des2 = orb.detectAndCompute(img2, None)

    # If either photo has no distinctive spots, they can't match
    if des1 is None or des2 is None:
        return None, None, 0

    # For each spot in photo 1, find its 2 closest look-alikes in photo 2
    matcher = cv2.BFMatcher(cv2.NORM_HAMMING)
    pairs = matcher.knnMatch(des1, des2, k=2)

    # Ratio test: keep a match only if the best look-alike is clearly better
    # than the second best (filters out vague, uncertain matches)
    good = [p[0] for p in pairs
            if len(p) == 2 and p[0].distance < 0.75 * p[1].distance]

    # Need at least 4 matches to check whether they line up consistently
    if len(good) < 4:
        return None, None, len(good)

    # Get the positions of the matching spots in each photo
    pts1 = np.float32([kp1[m.queryIdx].pt for m in good])
    pts2 = np.float32([kp2[m.trainIdx].pt for m in good])

    # RANSAC tries many possible line-ups and keeps the one most matches agree with.
    # 5.0 = a match counts as lining up if it lands within 5 pixels of where it should be.
    # Find the best way to line up photo 1 with photo 2, and count how many
    # matches agree with it (inliers). Random coincidences won't line up.
    move, mask = cv2.findHomography(pts1, pts2, cv2.RANSAC, 5.0)
    return move, mask, len(good)


if __name__ == "__main__":
    # This part only runs when you use matcher.py directly from the Terminal.
    # Other scripts (like test_synthetic.py) just use the match() function.
    # Check that exactly two photo paths were given
    if len(sys.argv) != 3:
        print("Usage: python src/matcher.py photo1.jpg photo2.jpg")
        sys.exit(1)

    inliers, good = match(sys.argv[1], sys.argv[2])
    print(f"Good matches: {good}")
    print(f"Inliers (matches that line up): {inliers}")