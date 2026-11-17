"""
compression.py - Attack: save the photo at low quality

The trick:
    Photos sent by email or chat are often saved as small, low-quality
    JPEG files. JPEG saves space by throwing away small details, which
    leaves blocky 8x8 squares. A fake made from such a photo has lost
    some of the gem's detail.
"""

import cv2   # OpenCV: image processing (and JPEG saving)


def compress(img, strength):
    """Save the photo as a JPEG at lower and lower quality, then open it again.
    strength 0 = good quality (90 out of 100), 1 = very bad quality (5 out of 100)."""
    quality = int(round(90 - 85 * strength))
    # Save to JPEG in memory (no file is written), at the chosen quality
    ok, data = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, quality])
    if not ok:
        raise RuntimeError("Could not save the photo as JPEG")
    # Open the low-quality JPEG again, so we get back a normal photo with the damage in it
    return cv2.imdecode(data, cv2.IMREAD_COLOR)
