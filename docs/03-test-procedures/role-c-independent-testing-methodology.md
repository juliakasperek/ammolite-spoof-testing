# Role C testing methodology

## What I tested

This test checks how the current image matcher and fake-image detector handle new synthetic Ammolite images.

I wanted to check two things:
- Does the matcher still recognize the same specimen when the photo changes?
- Does the detector notice images that have been edited to simulate spoofing?

This was only a software test. No real Ammolite pieces or physical scanner were used.

## Code used

I used the team's existing Python code:
- `src/generate_synthetic.py` to make the fake specimens
- `src/matcher.py` to compare the images
- `src/detector.py` to check for suspicious image patterns
- `src/spoof_tests/screen.py` for simulated screen images
- `src/spoof_tests/splice.py` for mixing parts of two images

I used a separate script called `role_c_holdout_test.py` to run the tests and save the results. I did not change Julia's matcher or detector.

## How the test was set up

I used 8 new synthetic specimens, generated using seed `20261127`.

Each specimen had a saved reference image and several versions showing changes in lighting, angle, rotation, crop, and focus.

I also made extra images by changing JPEG quality, adding blur to screen simulations, or mixing parts of two specimens.

There were 184 tests in total:
- 48 reference images and normal variations
- 32 genuine images with JPEG compression
- 24 screen simulations
- 24 screen simulations with blur
- 24 screen simulations with JPEG compression
- 16 images made by mixing two specimens
- 16 mixed images with JPEG compression

The images were 768 by 768 pixels. They were made using the same generator as the team's earlier images, but with a different seed.

## How I checked the images

For every test, I compared the image with the saved reference for that specimen.

The matcher gives a score based on matching image features. The current code accepts a match at a score of 15 or higher.

I also ran the image through the detector. It checks for screen-like patterns, JPEG compression marks, and unusual seams.

The combined system only accepts an image when the matcher accepts it and the detector does not flag it.

I kept the team's existing thresholds. I did not adjust them to get better results.

The script saves the individual test results, a short summary, and the test settings as CSV and JSON files.

## Results from the first run

Original images and normal variations:
- 48 tested
- 0 flagged by the detector
- 48 accepted by the combined system

Genuine images with JPEG compression:
- 32 tested
- 24 flagged by the detector
- 8 accepted by the combined system

Screen simulations:
- 24 tested
- 24 flagged
- 0 accepted by the combined system

Screen simulations with blur:
- 24 tested
- 4 flagged
- 9 accepted by the combined system

Screen simulations with JPEG compression:
- 24 tested
- 24 flagged
- 0 accepted by the combined system

Mixed images from two specimens:
- 16 tested
- 12 flagged
- 4 accepted by the combined system

Mixed images with JPEG compression:
- 16 tested
- 16 flagged
- 0 accepted by the combined system

## What I noticed

The detector caught all the basic screen simulations. But after blur was added, it missed a lot of them.

It also flagged many normal JPEG-compressed images. This could be a problem if a real camera or upload process uses JPEG files.

We should test these cases further before changing the detector settings.

## Things to keep in mind

These were synthetic images, not real Ammolite photos. The test also used the same image generator as the team's original work.

Some of the genuine tests compared a reference image with itself, which is an easier test than matching two separate photos.

The screen and mixed-image cases were software simulations. They were not photos of a real display or fake physical specimens.

The detector flagging an image does not automatically mean it was an attack. Also, accepting a reused image does not by itself prove that the full system has replay protection.

So these results tell us how the current code behaved in these tests, not how secure a real Ammolite reader would be.

## How to run the test

Put `role_c_holdout_test.py` in the main repository folder, next to `README.md`.

Open PowerShell in that folder and install the project requirements:

```powershell
py -m pip install -r requirements.txt
```

Then run:

```powershell
py role_c_holdout_test.py --generate --seed 20261127 --gems 8
```

The results go in `results/role_c_holdout/`:
- `holdout_scores.csv` has every test result
- `holdout_summary.csv` has the totals for each test type
- `holdout_run.json` records the settings used

If the images have already been generated, run this without `--generate`:

```powershell
py role_c_holdout_test.py --gems 8
```

For a different seed, use a new output folder so the script doesn't overwrite existing images.

## Next steps

I want to rerun the test on my own computer and check that the numbers match.

After that, I want to try more specimens, use other image settings, and check whether ordinary camera JPEG files trigger the same alerts.

The team can use the CSV results for the report once we have checked them together.
