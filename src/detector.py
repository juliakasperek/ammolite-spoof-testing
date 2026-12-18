"""
detector.py - The fake detector for the Ammolite spoof-testing project

Purpose:
    The matcher only checks "is this the same crack pattern?". It does not
    check "is this a real gem, or a copy?". This detector looks at ONE photo
    and looks for clues that it is a copy.

The three checks:
    1. Screen check: a phone screen is made of tiny pixels in a perfect grid.
       That grid repeats very regularly across the photo. Real gems are messy
       and never repeat that perfectly.
    2. JPEG check: low-quality JPEG photos are cut into 8x8 squares, and the
       brightness jumps a little at the edges of each square.
    3. Seam check: where two different gems are cut and pasted together,
       the colour suddenly changes along a straight line.

Each check gives a score. If a score is above its limit, the photo is called fake.

There is also a two-angle check, which needs TWO photos (angle A and angle B):
    4. Colour-shift check: real Ammolite changes colour when tilted. A printout
       or a screen doesn't. If the colours barely change between the two
       photos, it's a flat copy. This is the only check that catches a good printout.

Before those checks, there is a sharpness check:
    Blur hides the clues above (for example, it smudges a screen's pixel grid),
    and blurry photos are hard for the matcher too. So a photo that is too
    blurry is not checked at all: the scanner asks for a retake instead.

How the limits were chosen:
    Each check was run on all 120 real synthetic photos (reference + 5 variations
    for each gem). Each limit was set above the highest real score, so no real
    photo is flagged. (Highest real scores: screen 21, JPEG 1.03, seam 14.)
    The sharpness limit sits between the sharp real photos (lowest 10) and the
    blurred screen fakes (highest 6). The slightly blurry real photos ("focus",
    1 to 10) mostly fall below it, so they are asked to retake too.
    The colour-shift limit (5) sits between printouts and screens (0 to 2) and
    the real gems (18 to 25). But the real gems' colour change is made up in
    generate_two_angle.py, so this limit must be set again on real stones.

How to run (checks one photo):
    source venv/bin/activate
    python src/detector.py path/to/photo.png
"""

import sys
import cv2
import numpy as np

from matcher import line_up

# ---------------- Limits (a score above the limit = fake) ----------------
SCREEN_LIMIT = 50
JPEG_LIMIT = 1.10
SEAM_LIMIT = 17
# A sharpness score BELOW this limit = too blurry, ask for a retake
SHARP_LIMIT = 7
# Two-angle check: a colour change BELOW this limit = flat copy (print or screen)
COLOUR_SHIFT_LIMIT = 5
# --------------------------------------------------------------------------

# Part of the photo to skip on each side (12%). Photos taken at an angle or
# turned have black corners, and their sharp edges would confuse the checks.
EDGE_SKIP = 0.12


def middle_part(img):
    """Cut off the outer 12% on each side and keep the middle of the photo."""
    h, w = img.shape[:2]
    m = int(EDGE_SKIP * min(h, w))
    return img[m:h - m, m:w - m]


def sharpness_score(img):
    """How sharp the photo is. Sharp photos have lots of crisp edges (high score),
    blurry photos have soft edges (low score)."""
    grey = cv2.cvtColor(middle_part(img), cv2.COLOR_BGR2GRAY).astype(np.float32)
    # Smooth away tiny speckles first. Otherwise someone could add grain to a
    # blurry photo and it would look "sharp", because grain has lots of tiny edges.
    grey = cv2.GaussianBlur(grey, (0, 0), 1.0)
    # The Laplacian is big where brightness changes suddenly (a crisp edge)
    # and close to 0 where it changes slowly. More variety = more crisp edges.
    edges = cv2.Laplacian(grey, cv2.CV_32F)
    return float(edges.var())


def too_blurry(img):
    """True if the photo is too blurry to check, so the scanner should ask for a retake."""
    return sharpness_score(img) < SHARP_LIMIT


def screen_score(img):
    """How strongly the photo has a tiny, perfectly regular repeating pattern
    (like a screen's pixel grid). Real gems score low, screens score high."""
    grey = cv2.cvtColor(middle_part(img), cv2.COLOR_BGR2GRAY).astype(np.float32)
    # Keep only the tiny details: take away a blurred copy, so big shapes
    # like colour clouds and glare disappear
    fine = grey - cv2.GaussianBlur(grey, (0, 0), 3)

    best = 0
    # Check across (columns) and down (rows)
    for direction in (0, 1):
        # Average every column (or row) into one line of numbers.
        # Messy texture averages out, but a grid lines up and stays strong.
        line = fine.mean(axis=direction)
        # A Fourier transform splits the line into repeating waves and says
        # how strong each one is (fast waves = small repeats, like pixels)
        waves = np.abs(np.fft.rfft(line - line.mean()))
        # How often each wave repeats (0.25 = once every 4 pixels)
        speed = np.fft.rfftfreq(len(line))
        # Only look at the fast waves: patterns that repeat every 2 to 6 pixels,
        # like screen pixels. Gem texture is bigger than that.
        fast = waves[speed >= 0.15]
        # Score: how much the strongest wave stands out from a normal one
        best = max(best, fast.max() / (np.median(fast) + 1e-6))
    return float(best)


def jpeg_score(img):
    """How much the brightness jumps at the edges of 8x8 squares, compared with
    everywhere else. About 1.0 = no JPEG squares; higher = blocky JPEG."""
    grey = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)
    # How much the brightness changes from each pixel to the next one,
    # going across (dx) and going down (dy)
    dx = np.abs(np.diff(grey, axis=1))
    dy = np.abs(np.diff(grey, axis=0))
    # Find the steps that cross the edge of an 8x8 square (from pixel 7 to 8, 15 to 16, ...)
    edge_x = np.arange(dx.shape[1]) % 8 == 7
    edge_y = np.arange(dy.shape[0]) % 8 == 7
    # Average change across square edges, and everywhere else
    on_edges = (dx[:, edge_x].mean() + dy[edge_y, :].mean()) / 2
    elsewhere = (dx[:, ~edge_x].mean() + dy[~edge_y, :].mean()) / 2
    return float(on_edges / (elsewhere + 1e-6))


def seam_score(img, width=12):
    """The biggest sudden colour change along a straight line, across or down
    the photo. Real gems change colour slowly; a pasted seam changes suddenly."""
    # LAB splits a pixel into brightness (L) and colour (a, b). We only compare
    # colour, so cracks and glare (brightness) don't count as a seam.
    lab = cv2.cvtColor(middle_part(img), cv2.COLOR_BGR2LAB).astype(np.float32)
    # Ignore very dark pixels (cracks, black corners): their colour is unreliable
    usable = lab[..., 0] > 40

    best = 0
    # direction 0 looks for up-and-down seams, direction 1 for side-to-side seams
    for direction in (0, 1):
        # For every column (or row): how many usable pixels, and their total colour
        count = usable.sum(axis=direction).astype(np.float32)
        colour_a = (lab[..., 1] * usable).sum(axis=direction)
        colour_b = (lab[..., 2] * usable).sum(axis=direction)
        # Move along the photo. At each spot, compare the average colour of the
        # strip just before it with the strip just after it ("width" columns each).
        for x in range(width, len(count) - width):
            n_before, n_after = count[x - width:x].sum(), count[x:x + width].sum()
            if n_before < 50 or n_after < 50:
                continue          # not enough usable pixels to compare
            diff_a = colour_a[x - width:x].sum() / n_before - colour_a[x:x + width].sum() / n_after
            diff_b = colour_b[x - width:x].sum() / n_before - colour_b[x:x + width].sum() / n_after
            # Size of the colour change (distance between the two average colours)
            best = max(best, np.hypot(diff_a, diff_b))
    return float(best)


def colour_shift_score(img_a, img_b):
    """How much the colours changed between two photos of the same thing taken
    at two angles. Real Ammolite changes colour when tilted (high score);
    a print or a screen does not (score near 0)."""
    # 1. Line up photo B on top of photo A, so each pixel shows the same spot
    #    of the gem in both photos (same "find matching spots" idea as the matcher)
    grey_a = cv2.cvtColor(img_a, cv2.COLOR_BGR2GRAY)
    grey_b = cv2.cvtColor(img_b, cv2.COLOR_BGR2GRAY)
    move, _, _ = line_up(grey_b, grey_a)
    if move is None:
        return 0.0            # can't line them up, so we can't see any colour change
    h, w = grey_a.shape
    b_on_a = cv2.warpPerspective(img_b, move, (w, h))

    # 2. Compare the colour (hue) of each spot in both photos
    hsv_a = cv2.cvtColor(middle_part(img_a), cv2.COLOR_BGR2HSV).astype(np.float32)
    hsv_b = cv2.cvtColor(middle_part(b_on_a), cv2.COLOR_BGR2HSV).astype(np.float32)
    # Only use spots that are clearly coloured and not too dark in both photos.
    # Grey, white (glare) and black (cracks) spots have no reliable colour.
    usable = ((hsv_a[..., 1] > 80) & (hsv_b[..., 1] > 80) &
              (hsv_a[..., 2] > 60) & (hsv_b[..., 2] > 60))
    if usable.sum() < 1000:
        return 0.0            # not enough coloured spots to compare
    # Hue goes round in a circle (0 to 180, where 180 = 0), so take the short way round
    change = np.abs((hsv_b[..., 0] - hsv_a[..., 0] + 90) % 180 - 90)
    # Score: the typical (middle) colour change over all usable spots
    return float(np.median(change[usable]))


def is_flat_copy(img_a, img_b):
    """True if the colours barely changed between the two angles, like a print or screen."""
    return colour_shift_score(img_a, img_b) < COLOUR_SHIFT_LIMIT


def check(img):
    """Run all three checks on one photo.
    Returns (scores, caught_by): caught_by lists the checks that say "fake"
    (an empty list means the photo looks real)."""
    scores = {"screen": screen_score(img), "jpeg": jpeg_score(img), "seam": seam_score(img)}
    limits = {"screen": SCREEN_LIMIT, "jpeg": JPEG_LIMIT, "seam": SEAM_LIMIT}
    caught_by = [name for name in scores if scores[name] > limits[name]]
    return scores, caught_by


if __name__ == "__main__":
    # This part only runs when you use detector.py directly from the Terminal.
    if len(sys.argv) != 2:
        print("Usage: python src/detector.py photo.png")
        sys.exit(1)

    img = cv2.imread(sys.argv[1])
    if img is None:
        print(f"Could not open {sys.argv[1]}")
        sys.exit(1)
    sharpness = sharpness_score(img)
    print(f"Sharpness:    {sharpness:.1f}   (must be at least {SHARP_LIMIT})")
    if sharpness < SHARP_LIMIT:
        print("Result: TOO BLURRY - please retake the photo")
        sys.exit(0)
    scores, caught_by = check(img)
    print(f"Screen score: {scores['screen']:.1f}   (limit {SCREEN_LIMIT})")
    print(f"JPEG score:   {scores['jpeg']:.2f}   (limit {JPEG_LIMIT})")
    print(f"Seam score:   {scores['seam']:.1f}   (limit {SEAM_LIMIT})")
    print("Result: " + ("FAKE (caught by " + ", ".join(caught_by) + ")" if caught_by else "looks real"))
