import cv2                 # OpenCV: opens, blurs and saves images
from pathlib import Path   # makes working with folders and file paths easier

"""
test.py - Setup check for the Ammolite spoof-testing project

Purpose:
    Confirms that Python, OpenCV and the photo folder are set up correctly.

What it does:
    1. Finds all JPG/PNG photos in data/controlled/ammolite
    2. Opens the first photo
    3. Applies a blur (a simple example of an image-manipulation attack)
    4. Saves the blurred copy to results/test_blurred.jpg
    5. Prints how many usable photos were found

How to run:
    source .venv/bin/activate
    python src/test.py

Notes:
    The original photos in data/ are never changed. All output goes to results/.
    Photos live in data/controlled/, which git ignores, so they are never committed.
"""

# Get every image file in the ammolite folder.
photos = sorted(Path("data/controlled/ammolite").glob("*"))
# Keep only image files (ignore anything else in the folder)
photos = [p for p in photos if p.suffix.lower() in [".jpg", ".jpeg", ".png"]]

# If no images were found, print a warning instead of crashing.
if not photos:
    print("No JPG or PNG photos found in data/controlled/ammolite.")
else:
    # Pick the first image in the list.
    photo = photos[0]
    img = cv2.imread(str(photo))
    # Make the results folder if it doesn't exist yet
    Path("results").mkdir(exist_ok=True)
    # Blur the image and save it into the results folder.
    # (15, 15) is the blur size: bigger numbers = blurrier
    blurred = cv2.GaussianBlur(img, (15, 15), 0)
    cv2.imwrite("results/test_blurred.jpg", blurred)
    print(f"It worked! Blurred {photo.name} - check the results folder.")
    print(f"Found {len(photos)} usable photos.")
