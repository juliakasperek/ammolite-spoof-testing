"""
generate_synthetic.py - Synthetic Ammolite dataset generator

Purpose:
    Creates a labelled set of fake "gems" so we can test the matcher in a
    controlled way, as requested by the employer:
      - 20 synthetic gems, each with its own ID (gem_01 ... gem_20)
      - 1 reference image + 5 variations per gem = 120 images
      - Variations change lighting, angle, rotation, crop and focus,
        but the gem's pattern (cracks, texture) stays the same
      - Some gems are deliberately made as look-alike pairs: same colours
        and a very similar crack layout, but they are different gems

How each fake gem is built (loosely based on the real Ammolite photos):
    1. Colour layer: smooth, flowing iridescent colours (greens, oranges, reds)
    2. Fracture network: dark crack lines forming irregular "tiles",
       made from a warped Voronoi pattern (like dried mud or stained glass)
    3. Fine cracks: a second, thinner and fainter crack network
    4. Ridges and grain: fine surface texture unique to each gem

How to run:
    source venv/bin/activate
    python src/generate_synthetic.py

Output:
    data/synthetic/gem_01/reference.png, lighting.png, angle.png, ...
    data/synthetic/labels.csv  (one row per image: path, gem ID, variation, look-alike partner)

Everything is generated from a fixed seed, so running it again gives the same dataset.
"""

import csv
from pathlib import Path

import cv2           # OpenCV: image processing (blur, warp, colour changes, saving)
import numpy as np   # NumPy: maths on whole images at once (an image is a grid of numbers)

# ---------------- Settings (change these if needed) ----------------
OUTPUT_DIR = Path("data/synthetic")                    # where the images are saved
NUM_GEMS = 20                                          # how many fake gems to make
LOOKALIKE_PAIRS = [(1, 2), (3, 4), (5, 6), (7, 8)]   # gem numbers that look alike
IMAGE_SIZE = 768                                       # pixels (square images)
MASTER_SEED = 42                                       # change for a different dataset
VARIATIONS = ["lighting", "angle", "rotation", "crop", "focus"]
# -------------------------------------------------------------------
#
# A note on "seeds" and "rng":
#   rng = random number generator. Giving it a fixed starting number (a "seed")
#   means it produces the same "random" numbers every time. That's why the
#   dataset comes out identical each run, so results can be repeated.


def smooth_noise(rng, size, cells, octaves=3):
    """Soft random 'clouds' between 0 and 1, built by enlarging small random grids."""
    total = np.zeros((size, size), np.float32)
    amplitude, weight = 1.0, 0.0
    # Each round ("octave") adds a finer layer of detail, at half the strength
    # of the one before. Big soft blobs + smaller blobs = natural-looking clouds.
    for o in range(octaves):
        n = cells * (2 ** o)                               # grid gets finer each round
        grid = rng.random((n, n)).astype(np.float32)       # small grid of random values
        # Stretch the small grid up to full image size; smooth resizing blends it into soft blobs
        total += amplitude * cv2.resize(grid, (size, size), interpolation=cv2.INTER_CUBIC)
        weight += amplitude
        amplitude *= 0.5
    total /= weight
    # Rescale so the darkest spot is 0 and the brightest is 1
    return (total - total.min()) / (total.max() - total.min() + 1e-6)


def crack_network(points, size, warp_x, warp_y, width):
    """Draws crack lines along the borders between Voronoi 'tiles'.
    Returns a map: 1 on a crack, fading to 0 away from it.

    Idea: scatter some points over the image. Every pixel belongs to the "tile"
    of whichever point is closest. Cracks are drawn where two tiles meet,
    which gives a pattern like dried mud or the tiles on real Ammolite."""
    # The x and y position of every pixel
    ys, xs = np.mgrid[0:size, 0:size].astype(np.float32)
    xs += warp_x            # warping makes cracks wavy instead of straight
    ys += warp_y
    d1 = np.full((size, size), np.inf, np.float32)   # distance to nearest point
    d2 = np.full((size, size), np.inf, np.float32)   # distance to second nearest
    # For every point, measure how far each pixel is from it, and keep track of
    # the closest and second-closest point for each pixel
    for px, py in points:
        d = np.sqrt((xs - px) ** 2 + (ys - py) ** 2)
        d2 = np.minimum(d2, np.maximum(d1, d))
        d1 = np.minimum(d1, d)
    # Near a border between two tiles, d1 and d2 are almost equal
    # "width" controls how thick the crack lines are
    edge = np.clip(1.0 - (d2 - d1) / width, 0, 1)
    return edge


def make_gem_params(rng):
    """Random 'recipe' for one gem.
    The recipe is just a list of random choices (colour, where the cracks go, etc.).
    The same recipe always draws the same gem, which is how a gem keeps its
    pattern across all of its variations."""
    size = IMAGE_SIZE
    return {
        "base_hue": rng.uniform(0, 180),                  # main colour (OpenCV hue 0-179)
        "hue_range": rng.uniform(40, 90),                 # how much colour varies
        "colour_seed": int(rng.integers(1e9)),            # seed for the colour clouds
        # 18-34 points for the big cracks (some just outside the image, so tiles reach the edges)
        "big_points": rng.uniform(-50, size + 50, (int(rng.integers(18, 35)), 2)),
        # 80-139 points for the fine cracks (more points = smaller tiles)
        "small_points": rng.uniform(0, size, (int(rng.integers(80, 140)), 2)),
        "warp_seed": int(rng.integers(1e9)),              # seed for how wavy the cracks are
        "grain_seed": int(rng.integers(1e9)),             # seed for the fine surface grain
        "ridge_angle": rng.uniform(0, np.pi),             # direction of the surface ridges
        "ridge_freq": rng.uniform(0.03, 0.08),            # how close together the ridges are
    }


def make_lookalike(params, rng):
    """A different gem that looks similar: same colours and ridge direction,
    big cracks nudged and partly replaced, and its own fine cracks and grain."""
    twin = dict(params)   # start with a copy of the original gem's recipe
    # Move every big-crack point a little (about 25 pixels in a random direction)
    pts = params["big_points"] + rng.normal(0, 25, params["big_points"].shape)
    # Swap about 30% of the points for brand-new random ones
    replace = rng.random(len(pts)) < 0.3
    pts[replace] = rng.uniform(0, IMAGE_SIZE, (replace.sum(), 2))
    twin["big_points"] = pts
    # Give the twin its own fine cracks, waviness and grain, so it's a different gem
    twin["small_points"] = rng.uniform(0, IMAGE_SIZE, params["small_points"].shape)
    twin["warp_seed"] = int(rng.integers(1e9))
    twin["grain_seed"] = int(rng.integers(1e9))
    return twin


def render_gem(p):
    """Builds the reference image for one gem from its recipe."""
    size = IMAGE_SIZE
    # Separate random generators for colour, warp and grain, each started
    # from the recipe's seeds, so the same recipe always gives the same picture
    c_rng = np.random.default_rng(p["colour_seed"])
    w_rng = np.random.default_rng(p["warp_seed"])
    g_rng = np.random.default_rng(p["grain_seed"])

    # 1. Colour layer
    # The image is built in HSV: hue (which colour), saturation (how strong
    # the colour is) and value (how bright). It's converted to normal colours at the end.
    hue = (p["base_hue"] + (smooth_noise(c_rng, size, 3) - 0.5) * p["hue_range"]) % 180
    sat = 170 + 85 * smooth_noise(c_rng, size, 4)
    val = 0.55 + 0.45 * smooth_noise(c_rng, size, 5)

    # 2 + 3. Cracks (big wavy network + finer, fainter one)
    # warp_x / warp_y push pixels sideways by up to 30 pixels, so the cracks bend
    warp_x = (smooth_noise(w_rng, size, 4) - 0.5) * 60
    warp_y = (smooth_noise(w_rng, size, 4) - 0.5) * 60
    big = crack_network(p["big_points"], size, warp_x, warp_y, width=9)
    small = crack_network(p["small_points"], size, warp_x * 0.5, warp_y * 0.5, width=3)

    # 4. Ridges and fine grain
    ys, xs = np.mgrid[0:size, 0:size].astype(np.float32)
    # Ridges: a gentle wave pattern running in one direction (a sine wave)
    along = xs * np.cos(p["ridge_angle"]) + ys * np.sin(p["ridge_angle"])
    ridges = 0.5 + 0.5 * np.sin(along * p["ridge_freq"] + warp_x * 0.1)
    # Grain: tiny random speckles, slightly blurred so they look like surface texture
    grain = g_rng.random((size, size)).astype(np.float32)
    grain = cv2.GaussianBlur(grain, (0, 0), 1.2)
    grain = (grain - grain.mean()) / (grain.std() + 1e-6)

    # Combine: cracks darken the surface, ridges and grain add texture
    val = val * (0.85 + 0.15 * ridges)              # ridges change brightness by up to 15%
    val = val * (1 + 0.12 * grain)                  # grain adds small speckles
    val = val * (1 - 0.8 * big) * (1 - 0.45 * small)  # big cracks very dark, fine cracks lighter
    # Stack hue, saturation and brightness into one image, then convert to normal colours
    hsv = np.dstack([hue, sat, np.clip(val, 0, 1) * 255]).astype(np.uint8)
    return cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)


# ---------------- Variations ----------------
# Each function below takes a gem's reference image and returns a changed copy,
# copying a real-world difference between two photos of the same gem.

def vary_lighting(img, rng):
    """Iridescence: colours shift with light. Also brightness change and a glare spot."""
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV).astype(np.float32)
    # Shift every colour by 15-30 steps around the colour wheel (either direction)
    hsv[..., 0] = (hsv[..., 0] + rng.choice([-1, 1]) * rng.uniform(15, 30)) % 180
    # Make the whole image 30% darker up to 25% brighter
    hsv[..., 2] *= rng.uniform(0.7, 1.25)
    out = cv2.cvtColor(np.clip(hsv, 0, 255).astype(np.uint8), cv2.COLOR_HSV2BGR).astype(np.float32)
    # Add a bright round glare spot somewhere in the middle area of the image
    size = img.shape[0]
    cx, cy = rng.uniform(0.2, 0.8, 2) * size        # centre of the glare
    ys, xs = np.mgrid[0:size, 0:size]
    glare = np.exp(-((xs - cx) ** 2 + (ys - cy) ** 2) / (2 * (size * 0.08) ** 2))
    out += glare[..., None] * 160
    return np.clip(out, 0, 255).astype(np.uint8)


def vary_angle(img, rng):
    """Viewing from a tilted angle: perspective warp."""
    s = img.shape[0]
    # The four corners of the image
    src = np.float32([[0, 0], [s, 0], [s, s], [0, s]])
    # Move each corner by up to 10% of the image size, as if the camera were tilted
    dst = src + rng.uniform(-0.1, 0.1, (4, 2)).astype(np.float32) * s
    M = cv2.getPerspectiveTransform(src, dst)
    return cv2.warpPerspective(img, M, (s, s))


def vary_rotation(img, rng):
    """Piece placed at a different rotation (and slightly different distance)."""
    s = img.shape[0]
    # Rotate around the centre by 20-160 degrees, and zoom 90%-110%
    M = cv2.getRotationMatrix2D((s / 2, s / 2), rng.uniform(20, 160), rng.uniform(0.9, 1.1))
    return cv2.warpAffine(img, M, (s, s))


def vary_crop(img, rng):
    """Only part of the piece in frame, enlarged back to full size."""
    s = img.shape[0]
    c = int(s * rng.uniform(0.6, 0.8))             # keep a square 60-80% of the original size
    x, y = rng.integers(0, s - c, 2)               # random top-left corner for that square
    return cv2.resize(img[y:y + c, x:x + c], (s, s), interpolation=cv2.INTER_CUBIC)


def vary_focus(img, rng):
    """Slightly out of focus."""
    # Gaussian blur; the bigger the number (1.5-3.0), the blurrier the image
    return cv2.GaussianBlur(img, (0, 0), rng.uniform(1.5, 3.0))


# Look up the right function by variation name, e.g. VARY["crop"] -> vary_crop
VARY = {"lighting": vary_lighting, "angle": vary_angle, "rotation": vary_rotation,
        "crop": vary_crop, "focus": vary_focus}


def add_sensor_noise(img, rng):
    """A little camera noise, so no two captures are pixel-identical."""
    noise = rng.normal(0, 3, img.shape)   # small random changes, mostly within +/-3 brightness
    return np.clip(img.astype(np.float32) + noise, 0, 255).astype(np.uint8)


def main():
    rng = np.random.default_rng(MASTER_SEED)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Make every gem's recipe; second gem of each look-alike pair copies the first
    # partner maps each look-alike gem to its twin, e.g. {1: 2, 2: 1, 3: 4, ...}
    partner = {}
    for a, b in LOOKALIKE_PAIRS:
        partner[a], partner[b] = b, a
    recipes = {}
    for g in range(1, NUM_GEMS + 1):
        if g in partner and partner[g] in recipes:
            # Its twin already has a recipe, so make a similar-but-different one
            recipes[g] = make_lookalike(recipes[partner[g]], rng)
        else:
            # Normal gem: brand-new random recipe
            recipes[g] = make_gem_params(rng)

    # Draw each gem and save its reference image plus its 5 variations.
    # rows collects one line per image for labels.csv
    rows = []
    for g in range(1, NUM_GEMS + 1):
        gem_id = f"gem_{g:02d}"                    # e.g. gem_01, gem_02, ...
        folder = OUTPUT_DIR / gem_id
        folder.mkdir(exist_ok=True)
        reference = render_gem(recipes[g])
        twin = f"gem_{partner[g]:02d}" if g in partner else ""   # blank if it has no look-alike

        # Save the reference image (with a little camera noise)
        path = folder / "reference.png"
        cv2.imwrite(str(path), add_sensor_noise(reference, rng))
        rows.append([str(path), gem_id, "reference", twin])

        # Save one image for each variation, all made from the same reference
        for v in VARIATIONS:
            path = folder / f"{v}.png"
            cv2.imwrite(str(path), add_sensor_noise(VARY[v](reference, rng), rng))
            rows.append([str(path), gem_id, v, twin])
        print(f"Made {gem_id}" + (f" (look-alike of {twin})" if twin else ""))

    # Write the labels file so the test script knows which image is which gem
    with open(OUTPUT_DIR / "labels.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["image_path", "gem_id", "variation", "lookalike_of"])
        writer.writerows(rows)
    print(f"\nDone: {len(rows)} images in {OUTPUT_DIR}/ and labels in {OUTPUT_DIR}/labels.csv")


# Only run main() when this file is run directly (not when another script imports it)
if __name__ == "__main__":
    main()
